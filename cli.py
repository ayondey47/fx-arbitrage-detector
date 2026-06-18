#!/usr/bin/env python3
"""Command-line interface for fxkit.

Rates are BASE:QUOTE:RATE (one base unit buys RATE quote units):

    python cli.py --rate USD:EUR:0.9 --rate EUR:GBP:0.86 --rate GBP:USD:1.32
    python cli.py --csv rates.csv --fee 0.001
    python cli.py --rate USD:EUR:0.9 ... --cross USD:GBP

CSV columns: base,quote,rate.
"""
import argparse
import csv

from fxkit import RateTable, find_triangular_arbitrage


def _build(rate_args, csv_path):
    table = RateTable()
    if csv_path:
        with open(csv_path, newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                table.add(row["base"], row["quote"], float(row["rate"]))
    for spec in rate_args or []:
        base, quote, rate = spec.split(":")
        table.add(base, quote, float(rate))
    return table


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="FX cross-rate & arbitrage tool.")
    parser.add_argument("--rate", action="append", metavar="BASE:QUOTE:RATE")
    parser.add_argument("--csv", help="CSV with base,quote,rate")
    parser.add_argument("--fee", type=float, default=0.0, help="fee per leg (0.001=10bps)")
    parser.add_argument("--cross", metavar="BASE:QUOTE", help="print one cross rate")
    args = parser.parse_args(argv)

    table = _build(args.rate, args.csv)
    if not table.currencies:
        parser.error("provide --rate and/or --csv")

    print(f"Currencies: {', '.join(table.currencies)}")

    if args.cross:
        b, q = args.cross.upper().split(":")
        cr = table.cross_rate(b, q)
        print(f"{b}->{q}: {cr:.6f}" if cr is not None else f"{b}->{q}: no path")
        return 0

    opps = find_triangular_arbitrage(table, fee=args.fee)
    if not opps:
        print(f"No triangular arbitrage (fee {args.fee*100:.3f}%/leg).")
        return 0
    print(f"{len(opps)} arbitrage opportunit(ies):")
    for o in opps:
        print(f"  {' -> '.join(o.cycle)}   x{o.net_multiplier:.6f}  "
              f"(+{o.profit_pct:.4f}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
