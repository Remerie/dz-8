from datetime import datetime
from decimal import Decimal

from bank.services.account_service import AccountService
from bank.services.interest_service import InterestService

D = Decimal


def test_monthly_interest(empty_repo, funded_account, clock):
    service = AccountService(empty_repo, clock)
    savings = service.open_account("s", "c1", "savings", annual_rate=D("0.12"))
    savings.deposit(D("1000"))
    interest = InterestService(empty_repo, clock)
    interest.accrue_monthly()
    assert savings.balance == D("1010")
    assert savings.get_history()[-1].type == "interest"
    assert savings.get_history()[-1].date == clock()
    assert funded_account.balance == D("1000")
    interest.accrue_monthly()
    assert savings.balance == D("1010")
    clock.value = datetime(2026, 2, 1)
    interest.accrue_monthly()
    assert savings.balance == D("1020.10")


def test_skip_frozen_and_zero(empty_repo, client_with_two_accounts, clock):
    service = AccountService(empty_repo, clock)
    frozen = service.open_account("s1", "c1", "savings")
    frozen.deposit(D("1000"))
    service.freeze_account("s1")
    zero = service.open_account("s2", "c1", "savings")
    InterestService(empty_repo, clock).accrue_monthly()
    assert frozen.balance == D("1000")
    assert zero.balance == D("0")
    assert zero.get_history() == []
