# What if you switched just one model?

This [three-row usage CSV](tech-meridian-example.csv) contains **$116.50** of sample API charges. GPT-5.4 accounts for $88.00 across two rows. Claude Sonnet 4.6 accounts for $28.50. Try replacing one of them while keeping the rest of the bill unchanged.

## Try it in your browser

[Open the same example in Tech Meridian](https://techmeridian.news/models/spend-analyzer#example). Expand **Rates and alternatives** under a model to inspect token prices and sources. Switch between **Same provider** and **All providers** to compare candidates. Your CSV stays in the browser.

The browser can suggest replacements across the whole bill. The Python example below isolates a single switch so you can test one workload at a time.

## Run locally

Download the files together and run these commands from their directory with Python 3.11 or later. No dependencies, API keys or model calls.

```sh
python3 compare.py
python3 compare.py --swap claude-sonnet-4-6 claude-haiku-4-5-20251001
```

The script fetches the same [public price feed](https://techmeridian.news/api/public/v1/prices) for every run. Your rows and model choices stay on your machine.

| One change per run | Reported charge | Replacement estimate | New bill | Change |
|---|---:|---:|---:|---:|
| GPT-5.4 → GPT-5.4 mini | $88.00 | $26.40 | $54.90 | −$61.60 |
| Claude Sonnet 4.6 → Claude Haiku 4.5 | $28.50 | $9.50 | $97.50 | −$19.00 |

These examples use rates checked on December 26, 2026 UTC. Live results can change. For the GPT switch, 16 million input tokens at $0.75 and 3.2 million output tokens at $4.50 per million cost $26.40. Add $28.50 of unchanged usage to get $54.90.

## Use your own data

```sh
python3 compare.py usage.csv --swap gpt-5.4 gpt-5.4-mini
python3 -m unittest
```

Use a UTF-8 file with the exact header and order shown in the sample. Supply ISO dates, exact model IDs, nonnegative integer token counts and USD amounts. Each row needs some token usage. Convert provider-specific exports to this format first. The tests run offline.

Use standard uncached text usage only. The script rejects missing, ambiguous or stale rates, including prices checked over 48 hours ago. It treats token counts as period totals. Those totals cannot establish whether individual requests fit a model's context or pricing tier. Check request limits and [pricing notes](https://techmeridian.news/models/data-api) separately.

Tokenization, output quality and retries can change after switching. The estimate holds token counts fixed and excludes caching, batch discounts, tool charges and taxes. Test representative requests before changing production traffic.
