# FX Arbitrage Detector

[![tests](https://github.com/ayondey47/fx-arbitrage-detector/actions/workflows/tests.yml/badge.svg)](https://github.com/ayondey47/fx-arbitrage-detector/actions/workflows/tests.yml)

A dependency-free tool for currency cross rates and **triangular arbitrage**.
Build a rate table from quoted pairs, derive any cross rate (directly or through
a pivot currency), and detect cycles `A → B → C → A` where chaining three
conversions returns more than you started with — net of an optional per-leg fee.

## Install

Python 3.10+ standard library only.

```bash
git clone https://github.com/ayondey47/fx-arbitrage-detector.git
cd fx-arbitrage-detector
```

## Usage

Rates are `BASE:QUOTE:RATE` (one base unit buys RATE quote units):

```bash
python cli.py --rate USD:EUR:0.9 --rate EUR:GBP:0.9 --rate GBP:USD:1.3
#   1 arbitrage opportunit(ies):
#     EUR -> GBP -> USD -> EUR   x1.053000  (+5.3000%)

# Derive a single cross rate
python cli.py --rate USD:EUR:0.9 --rate EUR:GBP:0.86 --cross USD:GBP
#   USD->GBP: 0.774000

# Apply a 10 bps fee per leg
python cli.py --csv rates.csv --fee 0.001
```

CSV columns: `base,quote,rate`.

## Library use

```python
from fxkit import RateTable, find_triangular_arbitrage

t = RateTable()
t.add("USD", "EUR", 0.9)        # also stores the inverse EUR->USD
t.add("EUR", "GBP", 0.9)
t.add("GBP", "USD", 1.3)

t.cross_rate("USD", "GBP")               # via a pivot if no direct quote
find_triangular_arbitrage(t, fee=0.001)  # [ArbitrageOpportunity(...)]
```

Each opportunity reports the cycle, gross `product`, `net_multiplier` after
fees, and `profit_pct`. Cycles are de-duplicated (rotations counted once) and
sorted by net profit.

## Tests

```bash
python -m pytest
```

15 tests cover rate storage and auto-inverse, case-insensitivity, cross rates
via a pivot and a forced intermediate, the no-path case, no-arbitrage on a
consistent triangle, a detected 5.3% cycle, the cycle being reported once, and
a fee large enough to erase a thin opportunity.

## License

MIT — see [LICENSE](LICENSE).
