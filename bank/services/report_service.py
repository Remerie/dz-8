from datetime import datetime
from decimal import Decimal

from bank.external.currency_api import CurrencyAPI, convert
from bank.repositories.memory_repo import MemoryRepository


class ReportService:
    def __init__(self, repo: MemoryRepository, currency_api: CurrencyAPI):
        self.repo = repo
        self.currency_api = currency_api

    def statement(self, account_id: str, start: datetime, end: datetime):
        if start > end:
            raise ValueError("Invalid statement period")
        return [
            tx for tx in self.repo.get_account(account_id).get_history()
            if start <= tx.date <= end
        ]

    def total_balance(self, customer_id: str, currency: str = "RUB") -> Decimal:
        customer = self.repo.get_customer(customer_id)
        total = Decimal("0")
        for account_id in customer.accounts:
            account = self.repo.get_account(account_id)
            total += convert(account.balance, account.currency, currency, self.currency_api)
        return total
