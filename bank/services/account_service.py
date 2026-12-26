from datetime import datetime

from bank.models.account import DebitAccount, SavingsAccount, CreditAccount
from bank.repositories.memory_repo import MemoryRepository


class AccountService:
    def __init__(self, repo: MemoryRepository, clock=datetime.now):
        self.repo = repo
        self.clock = clock

    def open_account(self, account_id, owner_id, account_type="debit", currency="RUB", **options):
        types = {"debit": DebitAccount, "savings": SavingsAccount, "credit": CreditAccount}
        if account_type not in types:
            raise ValueError("Unknown account type")
        account = types[account_type](account_id, owner_id, currency, clock=self.clock, **options)
        self.repo.add_account(account)
        return account

    def close_account(self, account_id):
        account = self.repo.get_account(account_id)
        if account.balance != 0:
            raise ValueError("Account balance must be zero")
        account.is_frozen = True
        self.repo.remove_account(account_id)

    def freeze_account(self, account_id):
        self.repo.get_account(account_id).is_frozen = True

    def unfreeze_account(self, account_id):
        self.repo.get_account(account_id).is_frozen = False
