from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from bank.models.transaction import Transaction


def test_transaction_fields(clock):
    tx = Transaction(clock(), "deposit", Decimal("10.50"))
    assert tx.date == clock()
    assert tx.type == "deposit"
    assert tx.amount == Decimal("10.50")
    assert tx.status == "success"
    with pytest.raises(FrozenInstanceError):
        tx.amount = Decimal("1")
