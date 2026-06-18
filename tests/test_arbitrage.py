import pytest

from fxkit import RateTable, find_triangular_arbitrage


def test_add_and_rate():
    t = RateTable()
    t.add("USD", "EUR", 0.9)
    assert t.rate("USD", "EUR") == pytest.approx(0.9)


def test_inverse_auto_added():
    t = RateTable()
    t.add("USD", "EUR", 0.9)
    assert t.rate("EUR", "USD") == pytest.approx(1 / 0.9)


def test_no_inverse_when_disabled():
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    assert t.rate("EUR", "USD") is None


def test_same_currency_is_one():
    t = RateTable()
    t.add("USD", "EUR", 0.9)
    assert t.rate("USD", "USD") == 1.0
    assert t.cross_rate("EUR", "EUR") == 1.0


def test_case_insensitive():
    t = RateTable()
    t.add("usd", "eur", 0.9)
    assert t.rate("USD", "EUR") == pytest.approx(0.9)


def test_cross_rate_via_pivot():
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    t.add("EUR", "GBP", 0.86, add_inverse=False)
    # USD->GBP via EUR = 0.9 * 0.86
    assert t.cross_rate("USD", "GBP") == pytest.approx(0.9 * 0.86)


def test_cross_rate_forced_via():
    t = RateTable()
    t.add("USD", "EUR", 0.9)
    t.add("EUR", "GBP", 0.86)
    assert t.cross_rate("USD", "GBP", via="EUR") == pytest.approx(0.9 * 0.86)


def test_cross_rate_no_path():
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    assert t.cross_rate("GBP", "JPY") is None


def test_no_arbitrage_consistent_rates():
    # Perfectly consistent triangle: product == 1, no arbitrage.
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    t.add("EUR", "GBP", 0.8, add_inverse=False)
    t.add("GBP", "USD", 1 / (0.9 * 0.8), add_inverse=False)
    assert find_triangular_arbitrage(t) == []


def test_arbitrage_detected():
    # Cycle product > 1.
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    t.add("EUR", "GBP", 0.9, add_inverse=False)
    t.add("GBP", "USD", 1.3, add_inverse=False)  # 0.9*0.9*1.3 = 1.053
    opps = find_triangular_arbitrage(t)
    assert len(opps) == 1
    assert opps[0].product == pytest.approx(0.9 * 0.9 * 1.3)
    assert opps[0].profit_pct == pytest.approx(5.3, abs=1e-6)


def test_arbitrage_cycle_starts_and_ends_same():
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    t.add("EUR", "GBP", 0.9, add_inverse=False)
    t.add("GBP", "USD", 1.3, add_inverse=False)
    cyc = find_triangular_arbitrage(t)[0].cycle
    assert cyc[0] == cyc[-1]
    assert len(cyc) == 4


def test_fee_can_erase_thin_arbitrage():
    t = RateTable()
    t.add("USD", "EUR", 0.9, add_inverse=False)
    t.add("EUR", "GBP", 0.9, add_inverse=False)
    t.add("GBP", "USD", 1.236, add_inverse=False)  # ~0.16% gross
    assert find_triangular_arbitrage(t, fee=0.0)        # exists without fee
    assert find_triangular_arbitrage(t, fee=0.01) == []  # 1%/leg wipes it out


def test_cycle_deduplicated():
    # A consistent-but-profitable triangle should be reported once, not 3x.
    t = RateTable()
    t.add("USD", "EUR", 1.0, add_inverse=False)
    t.add("EUR", "GBP", 1.0, add_inverse=False)
    t.add("GBP", "USD", 1.1, add_inverse=False)
    assert len(find_triangular_arbitrage(t)) == 1


def test_fee_validation():
    t = RateTable()
    t.add("USD", "EUR", 0.9)
    with pytest.raises(ValueError):
        find_triangular_arbitrage(t, fee=1.0)


def test_rate_must_be_positive():
    t = RateTable()
    with pytest.raises(ValueError):
        t.add("USD", "EUR", 0)
