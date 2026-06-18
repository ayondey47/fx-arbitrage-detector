"""FX cross rates and triangular-arbitrage detection.

A rate ``USD->EUR = 0.9`` means one USD buys 0.9 EUR. Cross rates are derived by
chaining; triangular arbitrage exists on a cycle A->B->C->A when the product of
the three rates exceeds 1 (net of an optional fee per leg).
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class ArbitrageOpportunity:
    cycle: Tuple[str, ...]   # e.g. ("USD", "EUR", "GBP", "USD")
    product: float           # gross multiplier before fees
    net_multiplier: float    # after per-leg fees
    profit_pct: float        # (net_multiplier - 1) * 100


class RateTable:
    """A directed table of exchange rates between currencies."""

    def __init__(self) -> None:
        self._rates: Dict[str, Dict[str, float]] = {}

    def add(self, base: str, quote: str, rate: float, *, add_inverse: bool = True) -> None:
        """Add ``base->quote = rate``. By default also stores the inverse."""
        if rate <= 0:
            raise ValueError("rate must be positive")
        base, quote = base.upper(), quote.upper()
        self._rates.setdefault(base, {})[quote] = rate
        if add_inverse:
            self._rates.setdefault(quote, {}).setdefault(base, 1.0 / rate)

    @property
    def currencies(self) -> List[str]:
        return sorted(self._rates.keys())

    def rate(self, base: str, quote: str) -> Optional[float]:
        """Direct rate ``base->quote`` if known, else ``None``."""
        base, quote = base.upper(), quote.upper()
        if base == quote:
            return 1.0
        return self._rates.get(base, {}).get(quote)

    def cross_rate(self, base: str, quote: str, *, via: Optional[str] = None) -> Optional[float]:
        """Derive ``base->quote``, directly or through one intermediate.

        If *via* is given, force that intermediate; otherwise try the direct
        rate first, then any single pivot currency that bridges the two.
        """
        base, quote = base.upper(), quote.upper()
        if base == quote:
            return 1.0
        if via is None:
            direct = self.rate(base, quote)
            if direct is not None:
                return direct
            for pivot in self._rates.get(base, {}):
                leg2 = self.rate(pivot, quote)
                if leg2 is not None:
                    return self._rates[base][pivot] * leg2
            return None
        via = via.upper()
        leg1, leg2 = self.rate(base, via), self.rate(via, quote)
        if leg1 is None or leg2 is None:
            return None
        return leg1 * leg2


def find_triangular_arbitrage(
    table: RateTable, *, fee: float = 0.0, min_profit: float = 1e-9
) -> List[ArbitrageOpportunity]:
    """Return triangular-arbitrage cycles with net profit above *min_profit*.

    *fee* is a proportional cost per conversion leg (0.001 = 10 bps). Each unique
    cycle is reported once (rotations are de-duplicated).
    """
    if not 0.0 <= fee < 1.0:
        raise ValueError("fee must be in [0, 1)")

    currencies = table.currencies
    seen = set()
    out: List[ArbitrageOpportunity] = []

    for a, b, c in permutations(currencies, 3):
        r1 = table.rate(a, b)
        r2 = table.rate(b, c)
        r3 = table.rate(c, a)
        if r1 is None or r2 is None or r3 is None:
            continue
        # Canonical key: rotate so the lexicographically smallest is first.
        rotations = [(a, b, c), (b, c, a), (c, a, b)]
        canonical = min(rotations)
        if canonical in seen:
            continue
        seen.add(canonical)

        product = r1 * r2 * r3
        net = product * (1.0 - fee) ** 3
        if net - 1.0 > min_profit:
            cycle = canonical + (canonical[0],)
            out.append(ArbitrageOpportunity(
                cycle=cycle,
                product=product,
                net_multiplier=net,
                profit_pct=(net - 1.0) * 100.0,
            ))

    out.sort(key=lambda o: o.net_multiplier, reverse=True)
    return out
