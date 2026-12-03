import re
from dataclasses import dataclass
from decimal import Decimal
from typing import TypedDict

from fincopilot_financial_domain.errors import FinancialValidation

MIN_MINOR = -(2**63)
MAX_MINOR = 2**63-1
CURRENCIES = {"USD": 2, "EUR": 2}


class MoneyJSON(TypedDict):
    amount_minor: str
    currency: str
    currency_exponent: int


@dataclass(frozen=True, slots=True)
class Money:
    amount_minor: int
    currency: str
    currency_exponent: int

    def __post_init__(self) -> None:
        if type(self.amount_minor) is not int or not MIN_MINOR <= self.amount_minor <= MAX_MINOR:
            raise FinancialValidation("Money requires bounded integer minor units")
        if type(self.currency) is not str or CURRENCIES.get(self.currency) != self.currency_exponent or type(self.currency_exponent) is not int:
            raise FinancialValidation("Unsupported currency/exponent")

    @classmethod
    def from_major(cls, value: str | Decimal, currency: str, exponent: int) -> "Money":
        cls(0, currency, exponent)
        if isinstance(value, str):
            if len(value) > 96 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value):
                raise FinancialValidation("Money requires a plain exact decimal")
            value = Decimal(value)
        if type(value) is not Decimal or not value.is_finite():
            raise FinancialValidation("Money rejects non-exact values")
        parts = value.as_tuple()
        if not isinstance(parts.exponent, int) or not -32 <= parts.exponent <= 32 or len(parts.digits) > 64:
            raise FinancialValidation("Decimal input exceeds bounds")
        coefficient = int("".join(str(digit) for digit in parts.digits))
        power = parts.exponent + exponent
        if power >= 0:
            minor = coefficient * 10**power
        else:
            minor, remainder = divmod(coefficient, 10**(-power))
            if remainder:
                raise FinancialValidation("Fractional minor units require an explicit rounding policy")
        return cls(-minor if parts.sign else minor, currency, exponent)

    def compatible(self, other: "Money") -> None:
        if not isinstance(other, Money) or (self.currency,self.currency_exponent)!=(other.currency,other.currency_exponent):
            raise FinancialValidation("Cross-currency operation requires explicit conversion")

    def __add__(self, other: "Money") -> "Money":
        self.compatible(other)
        return Money(self.amount_minor+other.amount_minor,self.currency,self.currency_exponent)

    def __sub__(self, other: "Money") -> "Money":
        self.compatible(other)
        return Money(self.amount_minor-other.amount_minor,self.currency,self.currency_exponent)

    def to_json(self) -> MoneyJSON:
        return {"amount_minor":str(self.amount_minor),"currency":self.currency,"currency_exponent":self.currency_exponent}
