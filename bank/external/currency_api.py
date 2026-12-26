from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_HALF_UP

from bank.exceptions import CurrencyServiceError


class CurrencyAPI(ABC):
    @abstractmethod
    def get_rate(self, from_currency: str, to_currency: str) -> Decimal:
        pass


def convert(amount: Decimal, from_currency: str, to_currency: str,
            api: CurrencyAPI) -> Decimal:
    if from_currency == to_currency:
        return amount
    rate = api.get_rate(from_currency, to_currency)
    if not isinstance(rate, Decimal) or not rate.is_finite() or rate <= 0:
        raise CurrencyServiceError("Invalid currency rate")
    return (amount * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
