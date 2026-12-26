from decimal import Decimal

from bank.exceptions import AccountNotFoundError
from bank.models.account import Account
from bank.models.customer import Customer


class MemoryRepository:
    def __init__(self):
        self._customers: dict[str, Customer] = {}
        self._accounts: dict[str, Account] = {}
        self._daily_totals = {}

    def add_customer(self, customer: Customer):
        if customer.customer_id in self._customers:
            raise ValueError("Customer already exists")
        self._customers[customer.customer_id] = customer

    def get_customer(self, customer_id: str) -> Customer:
        if customer_id not in self._customers:
            raise ValueError(f"Customer {customer_id} not found")
        return self._customers[customer_id]

    def add_account(self, account: Account):
        customer = self.get_customer(account.owner_id)
        if account.account_id in self._accounts:
            raise ValueError("Account already exists")
        self._accounts[account.account_id] = account
        customer.accounts.append(account.account_id)

    def get_account(self, account_id: str) -> Account:
        if account_id not in self._accounts:
            raise AccountNotFoundError(f"Account {account_id} not found")
        return self._accounts[account_id]

    def remove_account(self, account_id: str):
        account = self.get_account(account_id)
        self.get_customer(account.owner_id).accounts.remove(account_id)
        del self._accounts[account_id]

    def all_accounts(self) -> list[Account]:
        return list(self._accounts.values())

    def daily_total(self, customer_id, day):
        return self._daily_totals.get((customer_id, day), Decimal("0"))

    def record_transfer(self, customer_id, day, amount):
        self._daily_totals[customer_id, day] = self.daily_total(customer_id, day) + amount
