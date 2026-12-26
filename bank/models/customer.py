import re
from dataclasses import dataclass, field


@dataclass
class Customer:
    customer_id: str
    full_name: str
    email: str
    accounts: list[str] = field(default_factory=list, init=False)

    def __post_init__(self):
        if not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", self.email):
            raise ValueError("Invalid email")
