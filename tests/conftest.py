from datetime import datetime
from decimal import Decimal

import pytest

from bank.external.currency_api import CurrencyAPI
from bank.models.customer import Customer
from bank.repositories.memory_repo import MemoryRepository
from bank.services.account_service import AccountService


class FixedClock:
    def __init__(self, value):
        self.value = value

    def __call__(self):
        return self.value


class CurrencyStub(CurrencyAPI):
    def get_rate(self, from_currency, to_currency):
        return Decimal("2")


@pytest.fixture(scope="module")
def currency_stub():
    return CurrencyStub()


@pytest.fixture(scope="function")
def clock():
    return FixedClock(datetime(2026, 1, 31, 12))


@pytest.fixture(scope="function")
def empty_repo():
    return MemoryRepository()


@pytest.fixture
def client_with_two_accounts(empty_repo, clock):
    customer = Customer("c1", "Иван Иванов", "ivan@example.com")
    empty_repo.add_customer(customer)
    service = AccountService(empty_repo, clock)
    service.open_account("a1", customer.customer_id)
    service.open_account("a2", customer.customer_id)
    return customer


@pytest.fixture
def funded_account(empty_repo, client_with_two_accounts):
    account = empty_repo.get_account("a1")
    account.deposit(Decimal("1000"))
    return account
