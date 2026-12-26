from decimal import Decimal

import pytest

from bank.exceptions import AccountFrozenError, AccountNotFoundError
from bank.models.account import DebitAccount, SavingsAccount, CreditAccount
from bank.services.account_service import AccountService


@pytest.mark.parametrize("kind, cls", [
    ("debit", DebitAccount), ("savings", SavingsAccount), ("credit", CreditAccount),
])
def test_open_account(empty_repo, client_with_two_accounts, clock, kind, cls):
    account = AccountService(empty_repo, clock).open_account("new", "c1", kind, "USD")
    assert isinstance(account, cls)
    assert account.currency == "USD"
    assert empty_repo.get_account("new") is account
    assert "new" in client_with_two_accounts.accounts


def test_unknown_type(empty_repo, client_with_two_accounts, clock):
    with pytest.raises(ValueError, match="Unknown account type"):
        AccountService(empty_repo, clock).open_account("new", "c1", "wrong")


def test_close(empty_repo, client_with_two_accounts, clock):
    service = AccountService(empty_repo, clock)
    old = empty_repo.get_account("a2")
    service.close_account("a2")
    assert client_with_two_accounts.accounts == ["a1"]
    with pytest.raises(AccountNotFoundError, match="Account a2 not found"):
        empty_repo.get_account("a2")
    with pytest.raises(AccountFrozenError, match="Account a2 is frozen"):
        old.deposit(Decimal("1"))


def test_close_nonzero(empty_repo, funded_account, clock):
    with pytest.raises(ValueError, match="Account balance must be zero"):
        AccountService(empty_repo, clock).close_account("a1")
    assert empty_repo.get_account("a1") is funded_account


def test_freeze_and_unfreeze(empty_repo, funded_account, clock):
    service = AccountService(empty_repo, clock)
    service.freeze_account("a1")
    with pytest.raises(AccountFrozenError, match="Account a1 is frozen"):
        funded_account.deposit(Decimal("1"))
    service.unfreeze_account("a1")
    funded_account.deposit(Decimal("1"))
    assert funded_account.balance == Decimal("1001")
