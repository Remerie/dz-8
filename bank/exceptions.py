class InsufficientFundsError(Exception):
    pass


class InvalidAmountError(Exception):
    pass


class AccountFrozenError(Exception):
    pass


class AccountNotFoundError(Exception):
    pass


class DailyLimitExceededError(Exception):
    pass


class WithdrawalLimitError(Exception):
    pass


class CurrencyServiceError(Exception):
    pass
