# Technical / Chart Analysis

Describe price action and momentum, then present scenario *triggers* — never
entry/exit calls (see the Iron Rule in SKILL.md).

## Steps

1. `technicals TICKER --period 1y` — SMAs/EMAs, RSI, MACD, ATR, 52-week + recent levels.
2. `history TICKER --period 6mo` if you need the recent trajectory or to describe a pattern.
3. Describe; don't prescribe.

## Reading the indicators (what each means, descriptively)

- **Moving averages:** price above the 200-day = longer-term uptrend; above 50-day = intermediate uptrend. Golden/death cross = 50 crossing 200. State position, not action.
- **RSI(14):** >70 overbought, <30 oversold, 40–60 neutral. Overbought ≠ "sell" — it's a description of momentum extension.
- **MACD:** histogram > 0 = bullish momentum, < 0 = bearish; watch signal-line crossovers. Describe the state.
- **ATR:** typical daily range in dollars — use it to size how wide the scenario bands are, and to describe volatility.
- **Levels:** 52-week high/low and recent 20/60-day support/resistance are the reference points price is trading between.

## Scenario triggers (descriptive framing)

Frame the outlook as conditional levels, not instructions:

- **Upside scenario:** *if* price holds above {support} and clears {resistance}, the next reference level is {52w high / prior peak}.
- **Base scenario:** range-bound between {support} and {resistance}.
- **Downside scenario:** *if* price breaks below {support}, the next reference level is {lower support / 200-day / 52w low}.

Never write "buy at X" or "take profits at Y." Write "the level to watch is X."

### Risk-reward

Prefer the **tool-computed** ratio: run `scenarios` and report its `risk_reward`
block — state `reward_to_risk` and whether it clears **2:1** (risk:reward better
than 1:2). See the gate in SKILL.md.

If you also describe chart levels, keep it observational, never a trade setup: note
how far the next reference level *above* sits versus the next level *below*. If the
distance up is not at least ~2× the distance down, say the levels don't frame a
2:1 reward-to-risk. Never phrase any of this as an entry, stop, or target.

## Output

```
# {TICKER} · Technical Read
*Data: yfinance · retrieved {date} · quotes may be delayed*

**Trend:** position vs. 50/200-day, higher-highs/lower-lows.
**Momentum:** RSI + MACD state.
**Volatility:** ATR, recent range.

**Levels to watch**
| Type | Level |
|------|-------|
| Resistance | ... |
| Support | ... |
| 52-week high / low | ... |

**Scenario triggers:** upside / base / downside as conditional levels above.

{DISCLAIMER}
```
