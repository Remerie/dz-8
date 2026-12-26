from decimal import Decimal

from bank.exceptions import DailyLimitExceededError
from bank.external.currency_api import CurrencyAPI, convert
from bank.models.account import validate_amount
from bank.repositories.memory_repo import MemoryRepository


class TransferService:
    def __init__(self, repo: MemoryRepository, currency_api: CurrencyAPI, clock,
                 daily_limit: Decimal = Decimal("100000")):
        validate_amount(daily_limit)
        self.repo = repo
        self.currency_api = currency_api
        self.clock = clock
        self.daily_limit = daily_limit

    def transfer(self, source_id, target_id, amount: Decimal):
        validate_amount(amount)
        source = self.repo.get_account(source_id)
        target = self.repo.get_account(target_id)
        if source is target:
            raise ValueError("Source and target must differ")
        source._check_active()
        target._check_active()
        at = self.clock()
        day = at.date()
        total = self.repo.daily_total(source.owner_id, day)
        if total + amount > self.daily_limit:
            raise DailyLimitExceededError("Daily transfer limit exceeded")

        received = convert(amount, source.currency, target.currency, self.currency_api)
        validate_amount(received)
        source_state, target_state = source._snapshot(), target._snapshot()
        try:
            source.withdraw(amount, at=at, kind="transfer_out")
            target.deposit(received, at=at, kind="transfer_in")
        except Exception:
            source._restore(source_state)
            target._restore(target_state)
            raise
        self.repo.record_transfer(source.owner_id, day, amount)
        return received
