from datetime import datetime
from decimal import Decimal

from bank.external.currency_api import CurrencyAPI
from bank.models.customer import Customer
from bank.repositories.memory_repo import MemoryRepository
from bank.services.account_service import AccountService
from bank.services.interest_service import InterestService
from bank.services.report_service import ReportService
from bank.services.transfer_service import TransferService


class CurrencyStub(CurrencyAPI):
    def get_rate(self, from_currency, to_currency):
        return Decimal("2")


now = datetime(2026, 1, 31, 12)
clock = lambda: now
repo = MemoryRepository()
api = CurrencyStub()
repo.add_customer(Customer("c1", "Иван Иванов", "ivan@example.com"))
accounts = AccountService(repo, clock)
debit = accounts.open_account("d", "c1", "debit")
savings = accounts.open_account("s", "c1", "savings", annual_rate=Decimal("0.12"))
credit = accounts.open_account("cr", "c1", "credit", credit_limit=Decimal("500"))
debit.deposit(Decimal("1000"))
savings.deposit(Decimal("500"))
credit.deposit(Decimal("100"))

def show_balances():
    print(f"Дебетовый: {debit.balance:.2f} RUB")
    print(f"Накопительный: {savings.balance:.2f} RUB")
    print(f"Кредитный: {credit.balance:.2f} RUB")


print("1. Создание клиента и пополнение трёх счетов")
show_balances()
transfers = TransferService(repo, api, clock)
transfers.transfer("d", "s", Decimal("200"))
transfers.transfer("cr", "d", Decimal("150"))
print("\n2. Переводы: d -> s 200 RUB; cr -> d 150 RUB")
show_balances()

start = now
now = datetime(2026, 2, 1, 12)
InterestService(repo, clock).accrue_monthly()
print("\n3. Начисление процентов за месяц (12% годовых)")
show_balances()

report = ReportService(repo, api)
print("\n4. Выписка по накопительному счёту")
for tx in report.statement("s", start, now):
    print(f"{tx.date:%Y-%m-%d} | {tx.type:12s} | {tx.amount:7.2f} RUB | {tx.status}")
print(f"\nОбщий баланс клиента: {report.total_balance('c1'):.2f} RUB")
