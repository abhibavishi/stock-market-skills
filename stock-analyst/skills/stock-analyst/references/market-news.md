# Market & News Synthesis

Summarize what's moving a market, sector, or theme + a best/median/worst outlook.
Web-search-led, with hard numbers from `market.py` on indices/ETFs. Descriptive,
no recommendations (see the Iron Rule).

## Steps

1. Clarify scope: whole market, a sector, a theme, or news around specific tickers.
2. Web-search for the drivers: index moves, macro (rates, inflation, jobs), major earnings, sector news. Attribute and date everything.
3. Pull hard numbers on the relevant proxies:
   - Broad market: `quote SPY`, `quote QQQ` (+ `scenarios SPY` for outlook bands).
   - Sector: the matching SPDR (XLK tech, XLF financials, XLE energy, XLV health, XLY discretionary, XLP staples, XLI industrials, XLU utilities, XLRE real estate, XLB materials, XLC comms).
   - Named tickers: `quote`/`technicals`/`scenarios` per ticker.
4. Synthesize: what moved, why, and the conditional outlook.

## Outlook (descriptive, conditional)

Use the index/ETF `scenarios` volatility bands for a best/median/worst framing:

- **Best case:** which drivers would have to break favorably (e.g. softer inflation, strong guidance) and the +σ band.
- **Base case:** current trajectory continues.
- **Worst case:** which risks would have to materialize (e.g. rate shock, weak earnings) and the −σ band.

Never conclude with "so buy the dip" or "rotate into X." Present drivers +
scenarios; the reader decides.

## Output

```
# Market Synthesis — {scope}
*Data: yfinance + web · retrieved {date}*

**What moved & why:** index/sector levels + the drivers behind them (attributed).
**Earnings/macro in focus:** dated, sourced.
**Themes:** what the data and news point to.

**Outlook (best / median / worst):** conditional scenarios with the σ-bands and
the drivers each depends on.

{DISCLAIMER}
```
