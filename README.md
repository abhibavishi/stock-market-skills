# stock-market-skills

Stock market analysis skills for [Claude Code](https://code.claude.com) — a plugin marketplace.

## Plugins

### stock-analyst

An equity research analyst skill. Given a ticker, a portfolio, or a market
question, it produces **descriptive, data-backed analysis plus best / median /
worst scenario projections** — and applies a **reward:risk > 2:1 gate** to every
single-stock read.

It **never** makes buy, sell, or hold recommendations. It analyses what the data
shows and projects conditional scenarios; the decision stays with you.

**What it does**
- **Single-stock deep dive** — business, fundamentals, valuation vs. peers/history, technicals, scenario projections, risk-reward, key risks.
- **Technical analysis** — RSI, MACD, moving averages, support/resistance, scenario triggers.
- **Portfolio review** — concentration, sector exposure, beta, diversification, scenario return bands (descriptive only).
- **Market & news synthesis** — what moved and why, plus a best/median/worst outlook.

**How it works** — a small Python CLI (`market.py`, backed by Yahoo Finance via
`yfinance`) fetches structured data and computes the mechanical math (indicators,
valuation ratios, scenario bands, portfolio metrics); Claude does the analysis and
writes the report. Works for US and international tickers (use the exchange suffix,
e.g. `RELIANCE.NS` for NSE India).

## Install

```
/plugin marketplace add abhibavishi/stock-market-skills
/plugin install stock-analyst@stock-market-skills
```

Then just ask naturally — "analyze NVDA", "is TSLA overvalued?", "review my
portfolio: 10 AAPL, 5 MSFT", "what's moving the market?".

## Requirements

- **Python 3.10+** available on your PATH.
- On first use the skill creates a local virtualenv and installs its dependencies
  (`yfinance`, `pandas`, `numpy`) from `scripts/requirements.txt` — no API key
  required. Market data comes from Yahoo Finance and may be delayed.

## Disclaimer

This plugin is for **research and educational purposes only**. It is **not
personalized investment advice**, and its author is not a licensed financial
advisor. It does not make buy, sell, or hold recommendations; it presents
descriptive analysis and conditional scenario projections. Market data may be
delayed and projections are not guarantees — verify independently before acting.
The skill never places trades or moves money.

## License

[MIT](LICENSE)
