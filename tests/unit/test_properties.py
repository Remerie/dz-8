from datetime import datetime
from decimal import Decimal

from hypothesis import given, strategies as st

from bank.external.currency_api import CurrencyAPI
from bank.models.account import DebitAccount
from bank.models.customer import Customer
from bank.repositories.memory_repo import MemoryRepository
from bank.services.transfer_service import TransferService

D = Decimal


class NoRateAPI(CurrencyAPI):
    def get_rate(self, from_currency, to_currency):
        raise AssertionError("Same-currency transfer must not request a rate")


def clock():
    return datetime(2026, 1, 1)


@given(st.lists(st.integers(min_value=-10000, max_value=10000), max_size=50))
def test_balance_matches_valid_operations(changes):
    account = DebitAccount("a", "c", clock=clock)
    expected = D("0")
    for cents in changes:
        amount = D(cents) / 100
        if amount > 0:
            account.deposit(amount)
            expected += amount
        elif amount < 0 and expected + amount >= 0:
            account.withdraw(-amount)
            expected += amount
        assert account.balance == expected


@given(st.integers(min_value=1, max_value=100000), st.integers(min_value=1, max_value=100000))
def test_transfer_preserves_total(initial, requested):
    repo = MemoryRepository()
    repo.add_customer(Customer("c", "Client", "client@example.com"))
    source = DebitAccount("a", "c", clock=clock)
    target = DebitAccount("b", "c", clock=clock)
    repo.add_account(source)
    repo.add_account(target)
    source.deposit(D(initial) / 100)
    total = source.balance + target.balance
    TransferService(repo, NoRateAPI(), clock).transfer("a", "b", D(min(initial, requested)) / 100)
    assert source.balance + target.balance == total
