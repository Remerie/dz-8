from datetime import datetime
from decimal import Decimal

import pytest

from bank.services.account_service import AccountService
from bank.services.report_service import ReportService

D = Decimal


def test_statement_inclusive_dates(empty_repo, funded_account, clock, currency_stub):
    start = clock()
    clock.value = datetime(2026, 2, 1)
    funded_account.withdraw(D("10"))
    end = clock()
    clock.value = datetime(2026, 2, 2)
    funded_account.deposit(D("5"))
    report = ReportService(empty_repo, currency_stub)
    assert [tx.amount for tx in report.statement("a1", start, end)] == [D("1000"), D("10")]
    with pytest.raises(ValueError, match="Invalid statement period"):
        report.statement("a1", end, start)


def test_total_balance(empty_repo, funded_account, clock, currency_stub):
    service = AccountService(empty_repo, clock)
    usd = service.open_account("usd", "c1", currency="USD")
    usd.deposit(D("10"))
    credit = service.open_account("credit", "c1", "credit")
    credit.withdraw(D("20"))
    service.freeze_account("a1")
    assert ReportService(empty_repo, currency_stub).total_balance("c1", "RUB") == D("1000")
