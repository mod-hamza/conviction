"""Cash and position accounting for one long-only holding."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Portfolio:
    cash: float
    fee: float  # commission as a fraction of notional
    shares: int = 0

    def buy(self, shares: int, price: float) -> float:
        """Buy and return the commission. Borrowing is an error, not a warning."""
        commission = shares * price * self.fee
        cost = shares * price + commission
        if shares <= 0 or cost > self.cash + 1e-6:
            raise ValueError(f"cannot buy {shares} shares for {cost:.2f} with cash {self.cash:.2f}")
        self.cash -= cost
        self.shares += shares
        return commission

    def sell_all(self, price: float) -> float:
        """Close the position and return the commission."""
        if self.shares <= 0:
            raise ValueError("nothing to sell: short positions are not allowed")
        commission = self.shares * price * self.fee
        self.cash += self.shares * price - commission
        self.shares = 0
        return commission

    def receive_dividend(self, per_share: float) -> float:
        amount = self.shares * per_share
        self.cash += amount
        return amount

    def equity(self, price: float) -> float:
        return self.cash + self.shares * price
