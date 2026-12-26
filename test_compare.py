import io
import unittest
from datetime import UTC, datetime
from decimal import Decimal

from compare import HEADER, SAMPLE, price, report, usage

NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)
RATE = dict(model_id="test", currency="USD", tier="standard",
            basis="standard-uncached-text-first-party", stale=False,
            verified_at="2026-12-26T06:00:00Z", next_rate_on=None,
            input_usd_per_million="0.75", output_usd_per_million="4.5")


def feed(*rows):
    return dict(schema_version=1, dataset="api_prices", rates=list(rows))


class CostTest(unittest.TestCase):
    def test_both_gpt_rows_and_unchanged_claude_spend(self):
        with SAMPLE.open(encoding="utf-8", newline="") as file:
            bill = usage(file, "gpt-5.4")
        self.assertEqual(bill, (Decimal("116.50"), Decimal(88), 16_000_000, 3_200_000))
        output = report(bill, "gpt-5.4", "test", price(feed(RATE), "test", NOW))
        for expected in ["$28.50", "$26.40", "$54.90", "-61.60"]:
            self.assertIn(expected, output)

    def test_more_expensive_target(self):
        with SAMPLE.open(encoding="utf-8") as file:
            bill = usage(file, "claude-sonnet-4-6")
        output = report(bill, "claude-sonnet-4-6", "test", [Decimal(4), Decimal(20)])
        self.assertIn("$126.00", output)
        self.assertIn("+9.50", output)

    def test_no_partial_bills(self):
        good = ",".join(HEADER) + "\n2026-11-01,m,1,2,0.01\n"
        for invalid in ["", "m,3,4,5", "2026-11-01,m,1,2,NaN", "2026-11-01,x,1,2,-1",
                        "2026-11-01,m,1.5,2,1", "2026-11-01,m,0,0,1"]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                usage(io.StringIO(good + invalid + "\n"), "m")
        with self.assertRaises(ValueError):
            usage(io.StringIO(good), "missing")
        with self.assertRaises(ValueError):
            usage(io.StringIO(good.replace("cost_usd", "cost_eur")), "m")

    def test_missing_or_ambiguous_price(self):
        for data in [feed(), feed(RATE, RATE), feed(RATE) | {"schema_version": 2}]:
            with self.assertRaises(ValueError):
                price(data, "test", NOW)

    def test_ineligible_rate(self):
        for change in [dict(stale=True), dict(verified_at="2026-12-24T11:59:59Z"),
                       dict(verified_at="2026-12-26T12:00:01Z"), dict(next_rate_on="2026-12-26"),
                       dict(tier="batch"), dict(currency="EUR"), dict(basis="cached"),
                       dict(input_usd_per_million="0"), dict(output_usd_per_million="NaN")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                price(feed(RATE | change), "test", NOW)
