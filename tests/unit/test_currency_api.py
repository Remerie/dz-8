from decimal import Decimal
from unittest.mock import Mock

import pytest

from bank.exceptions import CurrencyServiceError
from bank.external.currency_api import CurrencyAPI, convert

D = Decimal


def test_abstract_api():
    with pytest.raises(TypeError):
        CurrencyAPI()


def test_convert_stub(currency_stub):
    assert convert(D("10"), "USD", "EUR", currency_stub) == D("20.00")


def test_same_currency():
    api = Mock(spec=CurrencyAPI)
    assert convert(D("10"), "RUB", "RUB", api) == D("10")
    api.get_rate.assert_not_called()


@pytest.mark.parametrize("rate", [D("0"), D("-1"), D("NaN"), D("Infinity"), 2.0])
def test_invalid_rate(rate):
    api = Mock(spec=CurrencyAPI)
    api.get_rate.return_value = rate
    with pytest.raises(CurrencyServiceError, match="Invalid currency rate"):
        convert(D("10"), "USD", "EUR", api)


def test_rounding():
    api = Mock(spec=CurrencyAPI)
    api.get_rate.return_value = D("0.335")
    assert convert(D("1"), "USD", "EUR", api) == D("0.34")
