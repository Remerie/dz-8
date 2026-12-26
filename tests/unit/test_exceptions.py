import pytest

from bank import exceptions


@pytest.mark.parametrize("error", [
    exceptions.InsufficientFundsError, exceptions.InvalidAmountError,
    exceptions.AccountFrozenError, exceptions.AccountNotFoundError,
    exceptions.DailyLimitExceededError, exceptions.WithdrawalLimitError,
    exceptions.CurrencyServiceError,
])
def test_exception_message(error):
    # Возникновение каждого исключения в бизнес-логике проверяется в профильных тестах.
    with pytest.raises(error, match="example"):
        raise error("example")
