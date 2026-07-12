# Single-Stock Deep Dive

Full research report on one ticker: what the data shows + best/median/worst
scenarios. No recommendation, no lean (see the Iron Rule in SKILL.md).

## Steps

1. `fundamentals TICKER` — valuation, profitability, growth, balance sheet, per-share, reported analyst data.
2. `technicals TICKER` — trend, momentum, levels.
3. `scenarios TICKER --horizon-months 12` — the three price/return bands.
4. Web-search recent news: last earnings + guidance, major developments, sector backdrop. Attribute and date sources.
5. Write the report using the template below.

## Reading the numbers (descriptive, not directional)

- **Valuation:** compare each multiple to the stock's own history *and* sector peers. State whether it sits at a premium or discount and by roughly how much — a fact, not a judgment about whether to buy.
- **Profitability/growth:** margins and growth trend up/flat/down; how they compare to the multiple being paid.
- **Balance sheet:** net cash vs. leverage; can it fund itself. Flag high debt-to-equity or weak current ratio.
- **Technical:** where price sits vs. the 50/200-day SMA; RSI/MACD state; distance to 52-week high/low and key levels.

## Scenario section (the core)

Present the `scenarios` output as a table. Each band names its drivers and source
method. Add one line per scenario stating the assumption behind it.

| Scenario | Price | Implied return | Drivers (source) |
|----------|-------|----------------|------------------|
| Best | high band | +x% | high analyst target / peak multiple / +2σ |
| Median | mid band | ~x% | mean target / current multiple / spot |
| Worst | low band | −x% | low analyst target / trough multiple / −2σ |

- Median volatility band assumes **no drift** (median ≈ spot) by design — say so.
- If a method was skipped (e.g. no analyst coverage), say which and why.
- Never collapse the three into "so it's a buy." The range IS the answer.

### Risk-reward (required)

Report the `risk_reward` block from the `scenarios` output (see the Risk-reward
gate in SKILL.md). State the ratio and the verdict plainly:

- clears: "reward:risk ≈ 2.6:1 — clears the 2:1 hurdle."
- fails: "reward:risk ≈ 1.4:1 — does not clear the 2:1 hurdle."
- volatility-only (`single_method: true`): report the ratio but say it reflects
  volatility skew, not an edge — it does not clear the hurdle.

Reward = upside to reconciled best; Risk = downside to reconciled (deepest) worst.
Descriptive only — clearing the hurdle is not "buy."

## Report template

```
# {TICKER} — {Company} · Deep Dive
*Data: yfinance + web · retrieved {date} · quotes may be delayed*

## Business snapshot
Sector/industry, market cap, what it does, last price.

## Findings
- Valuation: multiples vs. own history and peers (premium/discount).
- Profitability & growth: margins, growth, returns.
- Balance sheet: cash vs. debt, liquidity.
- Technical: trend, momentum, key levels.

## Scenario projections (12-month)
[best/median/worst table + one line of assumptions each]
**Risk-reward:** reward:risk = X:1 — clears / does not clear the 2:1 hurdle.

## Key risks / what to watch
Concrete, descriptive: catalysts, earnings date, macro/FX, concentration, what
would move it between scenarios.

## Sources
Data + each news item, attributed and dated.

{DISCLAIMER}
```
