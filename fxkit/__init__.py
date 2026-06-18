"""fxkit — dependency-free FX cross-rate and triangular-arbitrage tool.

Build a rate table from quoted currency pairs, derive any cross rate, and detect
triangular arbitrage cycles where chaining three conversions returns more than
you started with.
"""
from .arbitrage import RateTable, ArbitrageOpportunity, find_triangular_arbitrage

__all__ = ["RateTable", "ArbitrageOpportunity", "find_triangular_arbitrage"]
