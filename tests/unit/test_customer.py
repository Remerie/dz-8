import pytest

from bank.models.customer import Customer


def test_new_customer():
    customer = Customer("1", "Иван Иванов", "ivan@example.com")
    assert (customer.customer_id, customer.full_name, customer.email) == (
        "1", "Иван Иванов", "ivan@example.com")
    assert customer.accounts == []
    customer.accounts.append("a")
    assert not Customer("2", "Анна", "anna@example.org").accounts


@pytest.mark.parametrize("email", ["", "invalid", "a@", "@host.ru", "a@host", "a b@host.ru", "a@host..ru"])
def test_invalid_email(email):
    with pytest.raises(ValueError, match="Invalid email"):
        Customer("1", "Иван", email)
