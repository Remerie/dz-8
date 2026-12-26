from datetime import datetime
from decimal import Decimal

import pytest

from bank.models.customer import Customer
from bank.services.account_service import AccountService
from bank.services.interest_service import InterestService
from bank.services.report_service import ReportService
from bank.services.transfer_service import TransferService

D = Decimal


@pytest.mark.integration
def test_customer_full_workflow(empty_repo, clock, currency_stub):
    empty_repo.add_customer(Customer("1", "Иван Иванов", "ivan@example.com"))
    accounts = AccountService(empty_repo, clock)
    debit = accounts.open_account("d", "1")
    savings = accounts.open_account("s", "1", "savings", annual_rate=D("0.12"))
    credit = accounts.open_account("cr", "1", "credit", credit_limit=D("500"))
    start = clock()
    debit.deposit(D("1000"))
    savings.deposit(D("500"))
    credit.deposit(D("100"))
    transfers = TransferService(empty_repo, currency_stub, clock)
    transfers.transfer("d", "s", D("200"))
    transfers.transfer("cr", "d", D("150"))
    clock.value = datetime(2026, 2, 1, 12)
    InterestService(empty_repo, clock).accrue_monthly()
    report = ReportService(empty_repo, currency_stub)
    assert (debit.balance, savings.balance, credit.balance) == (D("950"), D("707"), D("-50"))
    assert report.total_balance("1") == D("1607")
    assert [tx.type for tx in report.statement("s", start, clock())] == [
        "deposit", "transfer_in", "interest",
    ]


@pytest.mark.integration
def test_cross_currency_between_customers(empty_repo, clock, currency_stub):
    empty_repo.add_customer(Customer("1", "Иван", "ivan@example.com"))
    empty_repo.add_customer(Customer("2", "Анна", "anna@example.com"))
    accounts = AccountService(empty_repo, clock)
    source = accounts.open_account("a", "1", currency="USD")
    target = accounts.open_account("b", "2", currency="EUR")
    source.deposit(D("100"))
    TransferService(empty_repo, currency_stub, clock).transfer("a", "b", D("25"))
    report = ReportService(empty_repo, currency_stub)
    assert report.total_balance("1", "USD") == D("75")
    assert report.total_balance("2", "EUR") == D("50")
