import pytest

from bank.exceptions import AccountNotFoundError
from bank.models.account import DebitAccount
from bank.models.customer import Customer


def test_empty_repository(empty_repo):
    assert empty_repo.all_accounts() == []
    with pytest.raises(AccountNotFoundError, match="Account a not found"):
        empty_repo.get_account("a")
    with pytest.raises(ValueError, match="Customer c not found"):
        empty_repo.get_customer("c")


def test_add_and_remove_account(empty_repo, client_with_two_accounts):
    customer = client_with_two_accounts
    assert empty_repo.get_customer("c1") is customer
    assert customer.accounts == ["a1", "a2"]
    empty_repo.remove_account("a1")
    assert customer.accounts == ["a2"]
    assert [a.account_id for a in empty_repo.all_accounts()] == ["a2"]
    with pytest.raises(AccountNotFoundError, match="Account a1 not found"):
        empty_repo.get_account("a1")


def test_duplicate_ids(empty_repo, client_with_two_accounts):
    with pytest.raises(ValueError, match="Customer already exists"):
        empty_repo.add_customer(Customer("c1", "Другой", "other@example.com"))
    with pytest.raises(ValueError, match="Account already exists"):
        empty_repo.add_account(DebitAccount("a1", "c1"))
    with pytest.raises(ValueError, match="Customer missing not found"):
        empty_repo.add_account(DebitAccount("new", "missing"))
    assert client_with_two_accounts.accounts == ["a1", "a2"]
