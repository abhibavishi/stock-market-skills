# Portfolio / Holdings Review

Descriptive risk analysis of a set of holdings + best/median/worst portfolio
scenarios. No rebalancing directives, no "trim/add X" (see the Iron Rule).

## Steps

1. Collect holdings from the user: ticker + shares (or ticker + value). If they give weights or a total, convert to approximate shares, or pass values.
2. `portfolio --holdings '[{"ticker":"AAPL","shares":10}, ...]'` (or `--file path.json`).
3. Interpret the metrics descriptively; write the report.

## Reading the metrics (descriptive only)

- **Weights & concentration:** top-holding weight, HHI, and effective number of holdings. HHI > 0.25 = concentrated, 0.15–0.25 = moderate, < 0.15 = diversified. State the fact ("top holding is 47% of the book"), not an instruction to reduce it.
- **Sector breakdown:** flag single-sector dominance as a risk description (e.g. "100% technology — sector-concentrated"), not a call to diversify.
- **Portfolio beta:** > 1 = more volatile than the market, < 1 = less. Note beta coverage (some names may lack a beta).
- **Scenario bands:** best/median/worst portfolio *value* over the horizon from weighted historical volatility (no drift). Frame as "in a −2σ market-like move, the book is worth ≈ $X (−y%)."

## What NOT to do

- No "you're overexposed, consider trimming NVDA."
- No "add a bond ETF to diversify."
- Instead: "The book is 100% technology and beta 1.38 — concentrated and more volatile than the market. In the worst scenario it draws down ≈32%." Let the user decide.

## Output

```
# Portfolio Review
*Data: yfinance · retrieved {date} · {N} holdings · quotes may be delayed*

**Holdings** (table: ticker, shares, value, weight)
**Total value:** $...

**Concentration:** top holding, HHI, effective holdings, label.
**Sector exposure:** breakdown %.
**Risk:** portfolio beta (+ coverage).

**Scenario projections (12-month portfolio value)**
| Scenario | Value | Return |
|----------|-------|--------|
| Best (+2σ) | ... | +...% |
| Median | ... | 0% |
| Worst (−2σ) | ... | −...% |

**Observations:** descriptive risk notes (concentration, single-sector, beta).

{DISCLAIMER}
```
