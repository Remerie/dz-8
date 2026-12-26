from datetime import datetime
from decimal import Decimal

import pytest

from bank.exceptions import (
    AccountFrozenError, InsufficientFundsError, InvalidAmountError, WithdrawalLimitError,
)
from bank.models.account import DebitAccount, SavingsAccount, CreditAccount

D = Decimal


@pytest.mark.parametrize("account_type", [DebitAccount, SavingsAccount, CreditAccount])
def test_deposit_history(account_type, clock):
    account = account_type("a", "c", clock=clock)
    account.deposit(D("10.25"))
    assert account.balance == D("10.25")
    tx = account.get_history()[0]
    assert (tx.date, tx.type, tx.amount, tx.status) == (clock(), "deposit", D("10.25"), "success")
    history = account.get_history()
    history.clear()
    assert len(account.get_history()) == 1


@pytest.mark.parametrize("amount", [D("0"), D("-1"), D("NaN"), D("Infinity"), 1.5])
@pytest.mark.parametrize("method", ["deposit", "withdraw"])
def test_invalid_amount(amount, method, funded_account):
    with pytest.raises(InvalidAmountError, match="Amount must be"):
        getattr(funded_account, method)(amount)
    assert funded_account.balance == D("1000")
    assert len(funded_account.get_history()) == 1


@pytest.mark.parametrize("amount, ok", [(D("1000"), True), (D("1000.01"), False)])
def test_debit_boundary(funded_account, amount, ok):
    if ok:
        funded_account.withdraw(amount)
        assert funded_account.balance == D("0")
        assert funded_account.get_history()[-1].type == "withdraw"
    else:
        with pytest.raises(InsufficientFundsError, match="Insufficient funds"):
            funded_account.withdraw(amount)
        assert funded_account.balance == D("1000")


@pytest.mark.parametrize("amount, ok", [(D("500"), True), (D("500.01"), False)])
def test_credit_boundary(clock, amount, ok):
    account = CreditAccount("a", "c", credit_limit=D("500"), clock=clock)
    if ok:
        account.withdraw(amount)
        assert account.balance == -D("500")
    else:
        with pytest.raises(InsufficientFundsError, match="Insufficient funds"):
            account.withdraw(amount)
        assert account.balance == D("0")


def test_savings_limit_resets(clock):
    account = SavingsAccount("a", "c", clock=clock)
    account.deposit(D("100"))
    for _ in range(3):
        account.withdraw(D("10"))
    with pytest.raises(WithdrawalLimitError, match="Monthly withdrawal limit"):
        account.withdraw(D("10"))
    assert account.balance == D("70")
    clock.value = datetime(2026, 2, 1)
    account.withdraw(D("10"))
    assert account.balance == D("60")


def test_failed_withdrawal_does_not_count(clock):
    account = SavingsAccount("a", "c", clock=clock)
    account.deposit(D("10"))
    with pytest.raises(InsufficientFundsError, match="Insufficient funds"):
        account.withdraw(D("11"))
    for _ in range(3):
        account.withdraw(D("1"))
    assert account.balance == D("7")


@pytest.mark.parametrize("method,args", [
    ("deposit", (D("1"),)), ("withdraw", (D("1"),)), ("get_history", ()),
])
def test_frozen_account(funded_account, method, args):
    funded_account.is_frozen = True
    with pytest.raises(AccountFrozenError, match="Account a1 is frozen"):
        getattr(funded_account, method)(*args)
    assert funded_account.balance == D("1000")


@pytest.mark.parametrize("rate", [D("-0.01"), D("NaN"), 0.1])
def test_invalid_savings_rate(rate):
    with pytest.raises(ValueError, match="Invalid annual rate"):
        SavingsAccount("a", "c", annual_rate=rate)


def test_invalid_credit_limit():
    with pytest.raises(InvalidAmountError, match="Amount must be"):
        CreditAccount("a", "c", credit_limit=D("0"))
