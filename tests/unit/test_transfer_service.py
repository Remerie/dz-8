from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock

import pytest

from bank.exceptions import (
    AccountFrozenError, AccountNotFoundError, CurrencyServiceError,
    DailyLimitExceededError, InsufficientFundsError, InvalidAmountError, WithdrawalLimitError,
)
from bank.external.currency_api import CurrencyAPI
from bank.models.customer import Customer
from bank.services.account_service import AccountService
from bank.services.transfer_service import TransferService

D = Decimal


@pytest.fixture
def api():
    return Mock(spec=CurrencyAPI)


def test_transfer_same_currency(empty_repo, funded_account, clock, api):
    service = TransferService(empty_repo, api, clock)
    service.transfer("a1", "a2", D("100"))
    other = empty_repo.get_account("a2")
    assert funded_account.balance == D("900")
    assert other.balance == D("100")
    assert funded_account.get_history()[-1].type == "transfer_out"
    assert other.get_history()[-1].type == "transfer_in"
    api.get_rate.assert_not_called()


@pytest.fixture
def foreign_account(empty_repo, funded_account, clock):
    empty_repo.add_customer(Customer("c2", "Анна", "anna@example.org"))
    return AccountService(empty_repo, clock).open_account("foreign", "c2", currency="USD")


def test_conversion(empty_repo, funded_account, foreign_account, clock, api):
    api.get_rate.return_value = D("0.02")
    service = TransferService(empty_repo, api, clock)
    assert service.transfer("a1", "foreign", D("100")) == D("2.00")
    assert funded_account.balance == D("900")
    assert foreign_account.balance == D("2.00")
    api.get_rate.assert_called_once_with("RUB", "USD")


def test_currency_failure(empty_repo, funded_account, foreign_account, clock, api):
    api.get_rate.side_effect = CurrencyServiceError("API unavailable")
    service = TransferService(empty_repo, api, clock)
    with pytest.raises(CurrencyServiceError, match="API unavailable"):
        service.transfer("a1", "foreign", D("100"))
    assert funded_account.balance == D("1000")
    assert foreign_account.balance == D("0")
    assert len(funded_account.get_history()) == 1
    assert foreign_account.get_history() == []
    assert empty_repo.daily_total("c1", clock().date()) == D("0")
    api.get_rate.assert_called_once_with("RUB", "USD")


@pytest.mark.parametrize("mutate_first", [False, True])
def test_atomic_rollback(empty_repo, funded_account, clock, api, monkeypatch, mutate_first):
    target = empty_repo.get_account("a2")
    original_deposit = target.deposit

    def fail(*args, **kwargs):
        if mutate_first:
            original_deposit(*args, **kwargs)
        raise RuntimeError("Deposit failed")

    with monkeypatch.context() as patch:
        patch.setattr(target, "deposit", fail)
        with pytest.raises(RuntimeError, match="Deposit failed"):
            TransferService(empty_repo, api, clock).transfer("a1", "a2", D("100"))
    assert funded_account.balance == D("1000")
    assert target.balance == D("0")
    assert len(funded_account.get_history()) == 1
    assert target.get_history() == []
    assert empty_repo.daily_total("c1", clock().date()) == D("0")


def test_daily_limit_per_client_and_reset(empty_repo, funded_account, clock, api):
    service = TransferService(empty_repo, api, clock, daily_limit=D("100"))
    service.transfer("a1", "a2", D("100"))  # ровно лимит
    with pytest.raises(DailyLimitExceededError, match="Daily transfer limit"):
        # Второй счёт того же клиента и новый объект сервиса.
        TransferService(empty_repo, api, clock, D("100")).transfer("a2", "a1", D("0.01"))
    assert funded_account.balance == D("900")
    clock.value = datetime(2026, 2, 1)
    service.transfer("a2", "a1", D("100"))
    assert funded_account.balance == D("1000")


def test_daily_limit_independent_clients(empty_repo, funded_account, foreign_account, clock, api):
    api.get_rate.return_value = D("1")
    service = TransferService(empty_repo, api, clock, D("100"))
    service.transfer("a1", "foreign", D("100"))
    service.transfer("foreign", "a1", D("100"))
    assert funded_account.balance == D("1000")


def test_insufficient_funds(empty_repo, funded_account, clock, api):
    with pytest.raises(InsufficientFundsError, match="Insufficient funds"):
        TransferService(empty_repo, api, clock).transfer("a1", "a2", D("1001"))
    assert funded_account.balance == D("1000")
    assert empty_repo.get_account("a2").balance == D("0")
    assert empty_repo.daily_total("c1", clock().date()) == D("0")


@pytest.mark.parametrize("account_id", ["a1", "a2"])
def test_frozen_transfer(empty_repo, funded_account, clock, api, account_id):
    empty_repo.get_account(account_id).is_frozen = True
    with pytest.raises(AccountFrozenError, match=f"Account {account_id} is frozen"):
        TransferService(empty_repo, api, clock).transfer("a1", "a2", D("1"))


def test_self_transfer(empty_repo, funded_account, clock, api):
    with pytest.raises(ValueError, match="Source and target must differ"):
        TransferService(empty_repo, api, clock).transfer("a1", "a1", D("1"))


def test_missing_transfer_account(empty_repo, funded_account, clock, api):
    with pytest.raises(AccountNotFoundError, match="Account missing not found"):
        TransferService(empty_repo, api, clock).transfer("a1", "missing", D("1"))


def test_zero_transfer(empty_repo, funded_account, clock, api):
    with pytest.raises(InvalidAmountError, match="Amount must be"):
        TransferService(empty_repo, api, clock).transfer("a1", "a2", D("0"))


def test_savings_rollback_preserves_withdrawal_quota(empty_repo, client_with_two_accounts, clock, api, monkeypatch):
    savings = AccountService(empty_repo, clock).open_account("s", "c1", "savings")
    savings.deposit(D("100"))
    savings.withdraw(D("10"))
    savings.withdraw(D("10"))
    target = empty_repo.get_account("a2")
    service = TransferService(empty_repo, api, clock)
    with monkeypatch.context() as patch:
        patch.setattr(target, "deposit", Mock(side_effect=RuntimeError("Deposit failed")))
        with pytest.raises(RuntimeError, match="Deposit failed"):
            service.transfer("s", "a2", D("10"))
    service.transfer("s", "a2", D("10"))
    with pytest.raises(WithdrawalLimitError, match="Monthly withdrawal limit"):
        service.transfer("s", "a2", D("10"))
    assert savings.balance == D("70")
    assert target.balance == D("10")
    assert empty_repo.daily_total("c1", clock().date()) == D("10")
