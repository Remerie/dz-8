from datetime import datetime
from decimal import Decimal

from bank.exceptions import (
    AccountFrozenError, InsufficientFundsError, InvalidAmountError,
    WithdrawalLimitError,
)
from bank.models.transaction import Transaction


def validate_amount(amount: Decimal):
    if not isinstance(amount, Decimal) or not amount.is_finite() or amount <= 0:
        raise InvalidAmountError("Amount must be a positive finite Decimal")


class Account:
    _minimum_balance = Decimal("0")

    def __init__(self, account_id: str, owner_id: str, currency: str = "RUB",
                 *, clock=datetime.now):
        self.account_id = account_id
        self.owner_id = owner_id
        self.currency = currency
        self.is_frozen = False
        self._balance = Decimal("0")
        self._history: list[Transaction] = []
        self._clock = clock

    @property
    def balance(self) -> Decimal:
        return self._balance

    def _check_active(self):
        if self.is_frozen:
            raise AccountFrozenError(f"Account {self.account_id} is frozen")

    def deposit(self, amount: Decimal, *, at=None, kind="deposit"):
        self._check_active()
        validate_amount(amount)
        transaction = Transaction(at if at is not None else self._clock(), kind, amount)
        self._balance += amount
        self._history.append(transaction)

    def _check_withdrawal(self, at: datetime):
        pass

    def withdraw(self, amount: Decimal, *, at=None, kind="withdraw"):
        self._check_active()
        validate_amount(amount)
        at = at if at is not None else self._clock()
        self._check_withdrawal(at)
        if self._balance - amount < self._minimum_balance:
            raise InsufficientFundsError("Insufficient funds")
        self._balance -= amount
        self._history.append(Transaction(at, kind, amount))

    def get_history(self) -> list[Transaction]:
        self._check_active()
        return self._history.copy()

    def _snapshot(self):
        return self._balance, self._history.copy()

    def _restore(self, snapshot):
        self._balance, self._history = snapshot


class DebitAccount(Account):
    pass


class SavingsAccount(Account):
    def __init__(self, account_id: str, owner_id: str, currency: str = "RUB",
                 *, annual_rate: Decimal = Decimal("0.12"), clock=datetime.now):
        super().__init__(account_id, owner_id, currency, clock=clock)
        if not isinstance(annual_rate, Decimal) or not annual_rate.is_finite() or annual_rate < 0:
            raise ValueError("Invalid annual rate")
        self.annual_rate = annual_rate

    def _check_withdrawal(self, at: datetime):
        count = sum(
            tx.type in ("withdraw", "transfer_out")
            and (tx.date.year, tx.date.month) == (at.year, at.month)
            for tx in self._history
        )
        if count >= 3:
            raise WithdrawalLimitError("Monthly withdrawal limit exceeded")


class CreditAccount(Account):
    def __init__(self, account_id: str, owner_id: str, currency: str = "RUB",
                 *, credit_limit: Decimal = Decimal("10000"), clock=datetime.now):
        super().__init__(account_id, owner_id, currency, clock=clock)
        validate_amount(credit_limit)
        self.credit_limit = credit_limit
        self._minimum_balance = -credit_limit
