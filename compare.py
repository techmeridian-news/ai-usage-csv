"""Reprice one model's share of a local USD usage CSV. Python 3.11+."""

import argparse
import csv
import json
import re
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen

PRICES = "https://techmeridian.news/api/public/v1/prices"
SAMPLE = Path(__file__).with_name("tech-meridian-example.csv")
HEADER = ["date", "model", "input_tokens", "output_tokens", "cost_usd"]


def usage(file, source):
    rows = csv.reader(file, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("Use these columns in order: " + ",".join(HEADER))
    total = selected = Decimal(0)
    incoming = outgoing = 0
    for row in rows:
        try:
            day, model, inputs, outputs, usd = row
            date.fromisoformat(day)
            if not model.strip() or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", usd):
                raise ValueError
            if not all(re.fullmatch("[0-9]+", n) for n in (inputs, outputs)):
                raise ValueError
            count_in, count_out = int(inputs), int(outputs)
            if not count_in + count_out:
                raise ValueError
        except ValueError:
            raise ValueError(f"Invalid CSV row at line {rows.line_num}") from None
        total += Decimal(usd)
        if model == source:
            selected += Decimal(usd)
            incoming += count_in
            outgoing += count_out
    if not incoming + outgoing:
        raise ValueError(f"No usage for {source}")
    return total, selected, incoming, outgoing


def price(data, target, now):
    if data["schema_version"] != 1 or data["dataset"] != "api_prices":
        raise ValueError("Unexpected price dataset")
    matches = [r for r in data["rates"] if r["model_id"] == target]
    if len(matches) != 1:
        raise ValueError(f"Expected one rate for {target}, found {len(matches)}")
    row = matches[0]
    if (row["currency"] != "USD" or row["tier"] != "standard"
            or row["basis"] != "standard-uncached-text-first-party"):
        raise ValueError("Use a standard uncached USD text rate")
    checked = datetime.fromisoformat(row["verified_at"])
    if (row["stale"] is not False or checked.tzinfo is None
            or not timedelta(0) <= now - checked <= timedelta(hours=48)
            or (row["next_rate_on"] and date.fromisoformat(row["next_rate_on"]) <= now.date())):
        raise ValueError(f"No fresh price for {target}")
    rates = [Decimal(str(row[k])) for k in ("input_usd_per_million", "output_usd_per_million")]
    if not all(rate.is_finite() and rate > 0 for rate in rates):
        raise ValueError("Invalid rate")
    return rates


def report(bill, source, target, rates):
    total, selected, incoming, outgoing = bill
    ri, ro = rates
    estimate = (incoming * ri + outgoing * ro) / 1_000_000
    other = total - selected
    return (
        f"Reported bill          ${total:.2f}\n"
        f"  {source}   ${selected:.2f} ({incoming:,} in, {outgoing:,} out)\n"
        f"  Other usage          ${other:.2f}\n"
        f"{target} at ${ri} in / ${ro} out per million tokens\n"
        f"  Replacement estimate ${estimate:.2f}\n"
        f"Estimated bill         ${other + estimate:.2f}\n"
        f"Change in USD          {estimate - selected:+.2f}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", default=SAMPLE)
    parser.add_argument("--swap", nargs=2, metavar=("FROM", "TO"),
                        default=["gpt-5.4", "gpt-5.4-mini"])
    args = parser.parse_args()
    source, target = args.swap
    with args.csv.open(encoding="utf-8-sig", newline="") as file:
        bill = usage(file, source)
    # The same public GET for every file. No CSV fields enter the request.
    with urlopen(PRICES, timeout=15) as response:
        data = json.load(response, parse_float=Decimal)
    rates = price(data, target, datetime.now(UTC))
    print(report(bill, source, target, rates))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, csv.Error, InvalidOperation) as error:
        raise SystemExit(f"Cannot compare usage — {error}") from None
