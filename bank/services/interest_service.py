from decimal import Decimal, ROUND_HALF_UP

from bank.models.account import SavingsAccount
from bank.repositories.memory_repo import MemoryRepository


class InterestService:
    def __init__(self, repo: MemoryRepository, clock):
        self.repo = repo
        self.clock = clock

    def accrue_monthly(self):
        at = self.clock()
        for account in self.repo.all_accounts():
            if not isinstance(account, SavingsAccount) or account.is_frozen:
                continue
            if any(
                tx.type == "interest"
                and (tx.date.year, tx.date.month) == (at.year, at.month)
                for tx in account.get_history()
            ):
                continue
            interest = (account.balance * account.annual_rate / Decimal("12")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if interest > 0:
                account.deposit(interest, at=at, kind="interest")
