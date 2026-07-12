#!/usr/bin/env python3
"""market.py — data + deterministic math layer for the stock-analyst skill.

Fetches structured market data from Yahoo Finance (via yfinance) and computes
mechanical quantities (technical indicators, valuation ratios, scenario price
bands, portfolio metrics). It makes NO judgments and gives NO recommendations —
it only returns numbers as JSON for the skill to interpret.

Every subcommand prints a single JSON object to stdout. On failure it prints
{"error": {...}} and exits non-zero so the caller can fall back to web search.

Subcommands:
  quote TICKER
  fundamentals TICKER
  history TICKER [--period 1y] [--interval 1d]
  technicals TICKER [--period 1y]
  scenarios TICKER [--horizon-months 12] [--lookback 2y]
  portfolio (--holdings JSON | --file PATH) [--horizon-months 12]
"""

import argparse
import json
import logging
import math
import sys

# ---- dependency guard -------------------------------------------------------
try:
    import numpy as np
    import pandas as pd
    import yfinance as yf
    # yfinance logs delisting/404 noise to stderr; keep our JSON the only output.
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
except ModuleNotFoundError as e:  # pragma: no cover
    sys.stdout.write(json.dumps({
        "error": {
            "type": "dependencies_missing",
            "message": f"Missing Python package: {e.name}. From the skill root run: "
                       f"python3 -m venv .venv && .venv/bin/pip install -r scripts/requirements.txt, "
                       f"then call scripts via .venv/bin/python.",
        }
    }))
    sys.exit(3)


# ---- helpers ----------------------------------------------------------------
def _num(x):
    """Coerce to a finite float, else None."""
    if x is None:
        return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return f


def _round(x, n=2):
    f = _num(x)
    return None if f is None else round(f, n)


def _pct(x, n=1):
    """Format a ratio (0.14) as a percent number (14.0)."""
    f = _num(x)
    return None if f is None else round(f * 100, n)


def _sanitize(obj):
    """Recursively convert numpy types and scrub NaN/inf so json is valid."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return _num(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float):
        return _num(obj)
    return obj


def emit(obj):
    sys.stdout.write(json.dumps(_sanitize(obj), indent=2, allow_nan=False))
    sys.stdout.write("\n")


def fail(kind, message, **extra):
    payload = {"type": kind, "message": message}
    payload.update(extra)
    emit({"error": payload})
    sys.exit(1)


def get_info(sym):
    t = yf.Ticker(sym)
    try:
        info = t.info or {}
    except Exception:  # yfinance can raise on network / parse issues
        info = {}
    return t, info


def get_history(t, period="1y", interval="1d"):
    try:
        h = t.history(period=period, interval=interval, auto_adjust=True)
    except Exception:
        return None
    if h is None or h.empty:
        return None
    return h


def _looks_valid(info, hist):
    """A bad ticker returns an essentially empty info dict and no history."""
    has_price = _num(info.get("regularMarketPrice") or info.get("currentPrice")) is not None
    return has_price or (hist is not None and not hist.empty)


def last_price(info, hist):
    p = _num(info.get("currentPrice") or info.get("regularMarketPrice"))
    if p is None and hist is not None and not hist.empty:
        p = _num(hist["Close"].iloc[-1])
    return p


def dividend_yield_pct(info, price):
    """Annual dividend yield as a percent. Computed from dividendRate/price
    (unambiguous) to avoid yfinance's fraction-vs-percent field ambiguity."""
    rate = _num(info.get("dividendRate"))
    if rate and price:
        return _round(rate / price * 100)
    return _round(info.get("dividendYield"))  # yfinance 1.5.x: already a percent


# ---- technical indicators ---------------------------------------------------
def rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - 100 / (1 + rs)


def macd(close):
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    line = ema12 - ema26
    signal = line.ewm(span=9, adjust=False).mean()
    return line, signal, line - signal


def atr(hist, period=14):
    high, low, close = hist["High"], hist["Low"], hist["Close"]
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()


def annualized_vol(close, trading_days=252):
    rets = np.log(close / close.shift(1)).dropna()
    if len(rets) < 20:
        return None
    rets = rets.iloc[-trading_days:]
    return _num(rets.std(ddof=1) * math.sqrt(trading_days))


# ---- subcommands ------------------------------------------------------------
def cmd_quote(args):
    t, info = get_info(args.ticker)
    hist = get_history(t, period="5d")
    if not _looks_valid(info, hist):
        fail("no_data", f"No data for ticker '{args.ticker}'. Check the symbol.",
             ticker=args.ticker)
    emit({
        "ticker": args.ticker.upper(),
        "name": info.get("longName") or info.get("shortName"),
        "currency": info.get("currency"),
        "price": last_price(info, hist),
        "previous_close": _num(info.get("previousClose")),
        "day_low": _num(info.get("dayLow")),
        "day_high": _num(info.get("dayHigh")),
        "volume": _num(info.get("volume") or info.get("regularMarketVolume")),
        "market_cap": _num(info.get("marketCap")),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "exchange": info.get("exchange"),
        "as_of": "live (may be delayed ~15m)",
        "source": "yfinance / Yahoo Finance",
    })


def cmd_fundamentals(args):
    t, info = get_info(args.ticker)
    hist = get_history(t, period="1mo")
    if not _looks_valid(info, hist):
        fail("no_data", f"No fundamentals for ticker '{args.ticker}'.",
             ticker=args.ticker)
    price = last_price(info, hist)
    emit({
        "ticker": args.ticker.upper(),
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "price": price,
        "market_cap": _num(info.get("marketCap")),
        "valuation": {
            "pe_trailing": _round(info.get("trailingPE")),
            "pe_forward": _round(info.get("forwardPE")),
            "peg": _round(info.get("pegRatio") or info.get("trailingPegRatio")),
            "price_to_sales": _round(info.get("priceToSalesTrailing12Months")),
            "price_to_book": _round(info.get("priceToBook")),
            "ev_to_ebitda": _round(info.get("enterpriseToEbitda")),
            "ev_to_revenue": _round(info.get("enterpriseToRevenue")),
        },
        "profitability": {
            "gross_margin_pct": _pct(info.get("grossMargins")),
            "operating_margin_pct": _pct(info.get("operatingMargins")),
            "net_margin_pct": _pct(info.get("profitMargins")),
            "roe_pct": _pct(info.get("returnOnEquity")),
            "roa_pct": _pct(info.get("returnOnAssets")),
        },
        "growth": {
            "revenue_growth_pct": _pct(info.get("revenueGrowth")),
            "earnings_growth_pct": _pct(info.get("earningsGrowth")),
        },
        "balance_sheet": {
            "total_cash": _num(info.get("totalCash")),
            "total_debt": _num(info.get("totalDebt")),
            "debt_to_equity": _round(info.get("debtToEquity")),
            "current_ratio": _round(info.get("currentRatio")),
            "free_cashflow": _num(info.get("freeCashflow")),
        },
        "per_share": {
            "trailing_eps": _round(info.get("trailingEps")),
            "forward_eps": _round(info.get("forwardEps")),
            "book_value": _round(info.get("bookValue")),
            "dividend_yield_pct": dividend_yield_pct(info, price),
        },
        "analyst_data": {
            "note": "Reported third-party analyst figures, surfaced as data (not a recommendation from this tool).",
            "target_low": _round(info.get("targetLowPrice")),
            "target_mean": _round(info.get("targetMeanPrice")),
            "target_high": _round(info.get("targetHighPrice")),
            "recommendation_key": info.get("recommendationKey"),
            "number_of_analysts": _num(info.get("numberOfAnalystOpinions")),
        },
        "source": "yfinance / Yahoo Finance",
    })


def cmd_history(args):
    t, _ = get_info(args.ticker)
    hist = get_history(t, period=args.period, interval=args.interval)
    if hist is None:
        fail("no_data", f"No price history for '{args.ticker}' "
                        f"(period={args.period}, interval={args.interval}).",
             ticker=args.ticker)
    closes = hist["Close"]
    rows = [
        {
            "date": idx.strftime("%Y-%m-%d"),
            "open": _round(r["Open"]),
            "high": _round(r["High"]),
            "low": _round(r["Low"]),
            "close": _round(r["Close"]),
            "volume": _num(r["Volume"]),
        }
        for idx, r in hist.iterrows()
    ]
    emit({
        "ticker": args.ticker.upper(),
        "period": args.period,
        "interval": args.interval,
        "count": len(rows),
        "summary": {
            "first_close": _round(closes.iloc[0]),
            "last_close": _round(closes.iloc[-1]),
            "min_close": _round(closes.min()),
            "max_close": _round(closes.max()),
            "change_pct": _pct(closes.iloc[-1] / closes.iloc[0] - 1),
        },
        "candles": rows,
        "source": "yfinance / Yahoo Finance",
    })


def cmd_technicals(args):
    t, info = get_info(args.ticker)
    hist = get_history(t, period=args.period)
    if hist is None or len(hist) < 30:
        fail("no_data", f"Insufficient price history for technicals on "
                        f"'{args.ticker}'.", ticker=args.ticker)
    close = hist["Close"]
    price = _num(close.iloc[-1])

    def sma(n):
        return _round(close.rolling(n).mean().iloc[-1]) if len(close) >= n else None

    def ema(n):
        return _round(close.ewm(span=n, adjust=False).mean().iloc[-1])

    rsi_val = _round(rsi(close).iloc[-1], 1)
    macd_line, macd_signal, macd_hist = macd(close)
    atr_val = _round(atr(hist).iloc[-1])
    sma200 = sma(200)

    # simple pivot-based support/resistance from recent windows
    def window_low(n):
        return _round(hist["Low"].iloc[-n:].min()) if len(hist) >= n else None

    def window_high(n):
        return _round(hist["High"].iloc[-n:].max()) if len(hist) >= n else None

    emit({
        "ticker": args.ticker.upper(),
        "price": _round(price),
        "moving_averages": {
            "sma_20": sma(20), "sma_50": sma(50), "sma_200": sma200,
            "ema_20": ema(20), "ema_50": ema(50),
        },
        "momentum": {
            "rsi_14": rsi_val,
            "rsi_state": ("overbought" if rsi_val and rsi_val >= 70
                          else "oversold" if rsi_val and rsi_val <= 30
                          else "neutral"),
            "macd": _round(macd_line.iloc[-1], 3),
            "macd_signal": _round(macd_signal.iloc[-1], 3),
            "macd_histogram": _round(macd_hist.iloc[-1], 3),
            "macd_state": "bullish" if _num(macd_hist.iloc[-1]) and _num(macd_hist.iloc[-1]) > 0 else "bearish",
        },
        "volatility": {"atr_14": atr_val},
        "levels": {
            "week_52_high": _num(info.get("fiftyTwoWeekHigh")) or window_high(len(hist)),
            "week_52_low": _num(info.get("fiftyTwoWeekLow")) or window_low(len(hist)),
            "recent_resistance_20d": window_high(20),
            "recent_support_20d": window_low(20),
            "recent_resistance_60d": window_high(60),
            "recent_support_60d": window_low(60),
        },
        "state_flags": {
            "above_sma_200": (price > sma200) if (price and sma200) else None,
            "above_sma_50": (price > sma(50)) if (price and sma(50)) else None,
        },
        "source": "yfinance / Yahoo Finance",
    })


def cmd_scenarios(args):
    t, info = get_info(args.ticker)
    hist = get_history(t, period=args.lookback)
    if not _looks_valid(info, hist):
        fail("no_data", f"No data to build scenarios for '{args.ticker}'.",
             ticker=args.ticker)
    price = last_price(info, hist)
    if price is None:
        fail("no_data", f"No current price for '{args.ticker}'.", ticker=args.ticker)

    horizon_years = args.horizon_months / 12.0
    methods = {}

    # 1) analyst target dispersion (reported data)
    lo, mean, hi = (_num(info.get("targetLowPrice")),
                    _num(info.get("targetMeanPrice")),
                    _num(info.get("targetHighPrice")))
    if lo or mean or hi:
        methods["analyst_targets"] = {
            "note": "Reported third-party analyst target range, surfaced as data.",
            "worst": _round(lo), "median": _round(mean), "best": _round(hi),
            "implied_return_worst_pct": _pct(lo / price - 1) if lo else None,
            "implied_return_median_pct": _pct(mean / price - 1) if mean else None,
            "implied_return_best_pct": _pct(hi / price - 1) if hi else None,
            "number_of_analysts": _num(info.get("numberOfAnalystOpinions")),
        }

    # 2) volatility bands (lognormal, NO drift assumption -> median == spot)
    vol = annualized_vol(hist["Close"]) if hist is not None else None
    if vol is not None:
        hv = vol * math.sqrt(horizon_years)
        methods["volatility_bands"] = {
            "note": f"Lognormal +/-1sigma & +/-2sigma over {args.horizon_months}m from "
                    f"historical volatility. No drift assumed (median = spot).",
            "annualized_vol_pct": _pct(vol),
            "worst": _round(price * math.exp(-2 * hv)),   # -2 sigma
            "low": _round(price * math.exp(-1 * hv)),     # -1 sigma
            "median": _round(price),
            "high": _round(price * math.exp(1 * hv)),     # +1 sigma
            "best": _round(price * math.exp(2 * hv)),     # +2 sigma
        }

    # 3) multiple-range: forward EPS x historical trailing P/E range
    trailing_eps = _num(info.get("trailingEps"))
    forward_eps = _num(info.get("forwardEps")) or trailing_eps
    if trailing_eps and trailing_eps > 0 and forward_eps and forward_eps > 0 and hist is not None:
        pe_series = (hist["Close"] / trailing_eps).dropna()
        if len(pe_series) >= 30:
            trough_pe = _num(np.nanpercentile(pe_series, 10))
            peak_pe = _num(np.nanpercentile(pe_series, 90))
            cur_pe = _num(info.get("forwardPE")) or _num(price / trailing_eps)
            methods["multiple_range"] = {
                "note": "Forward EPS x historical trailing-P/E range (10th/current/90th "
                        "pct). Approximate: trailing-derived multiples applied to forward EPS.",
                "forward_eps": _round(forward_eps),
                "trough_pe": _round(trough_pe), "current_pe": _round(cur_pe), "peak_pe": _round(peak_pe),
                "worst": _round(forward_eps * trough_pe) if trough_pe else None,
                "median": _round(forward_eps * cur_pe) if cur_pe else None,
                "best": _round(forward_eps * peak_pe) if peak_pe else None,
            }

    # reconciled best/median/worst = mean of available methods at each tier
    def gather(tier_keys):
        vals = []
        for m in methods.values():
            for k in tier_keys:
                v = _num(m.get(k))
                if v is not None:
                    vals.append(v)
                    break
        return vals

    worst_vals = gather(["worst"])
    median_vals = gather(["median"])
    best_vals = gather(["best"])

    def avg(vals):
        return _round(sum(vals) / len(vals)) if vals else None

    # worst = deepest downside across methods (conservative — a genuine worst case,
    # not an averaged-away tail); median & best = mean across methods (realistic,
    # not the single most bullish method). One coherent worst number is shared by
    # the scenario table and the risk-reward gate below.
    reconciled = None
    if worst_vals or median_vals or best_vals:
        worst = _round(min(worst_vals)) if worst_vals else None
        median = avg(median_vals)
        best = avg(best_vals)
        reconciled = {
            "worst": worst,
            "median": median,
            "best": best,
            "worst_return_pct": _pct(worst / price - 1) if worst is not None else None,
            "median_return_pct": _pct(median / price - 1) if median is not None else None,
            "best_return_pct": _pct(best / price - 1) if best is not None else None,
            "methods_used": list(methods.keys()),
            "basis": "worst = deepest across methods; median & best = mean across methods",
        }

    # risk-reward gate: reward (upside to reconciled best) vs risk (downside to
    # reconciled worst, i.e. the deepest scenario worst). Descriptive metric, NOT a
    # buy/sell call. Hurdle: reward:risk > 2:1 (risk:reward better than 1:2).
    # Guard: with ONLY the volatility method, the ratio is just lognormal skew
    # (~e^(2*sigma*sqrt(T))), not a multi-method edge — so do not assert it clears.
    risk_reward = None
    if reconciled and reconciled.get("best") is not None and reconciled.get("worst") is not None:
        reward = reconciled["best"] - price
        risk = price - reconciled["worst"]
        rr = reward / risk if (risk > 0 and reward > 0) else None
        vol_only = reconciled["methods_used"] == ["volatility_bands"]
        meets = bool(rr is not None and rr > 2.0 and not vol_only)
        if vol_only:
            assessment = "volatility_only"    # skew, not an edge — cannot "clear"
        elif rr is not None and rr > 2.0:
            assessment = "clears_hurdle"       # reward:risk exceeds 2:1
        elif risk <= 0:
            assessment = "insufficient_downside"   # worst case >= current price
        elif reward <= 0:
            assessment = "no_upside"          # best case <= current price
        else:
            assessment = "below_hurdle"       # positive but reward:risk <= 2:1
        note = ("Reward = upside from current price to reconciled best (mean of "
                "methods); Risk = downside to reconciled worst (deepest across "
                "methods). Descriptive scenario metric, not a recommendation.")
        if vol_only:
            note += (" Only the volatility method was available, so this ratio is "
                     "volatility skew, not a multi-method signal — it does not "
                     "establish a favorable setup.")
        risk_reward = {
            "note": note,
            "reward_pct": _pct(reward / price),
            "risk_pct": _pct(risk / price),
            "reward_to_risk": _round(rr, 2) if rr is not None else None,
            "hurdle": "reward:risk > 2:1  (risk:reward better than 1:2)",
            "meets_hurdle": meets,
            "single_method": vol_only,
            "assessment": assessment,
        }

    if not methods:
        fail("no_scenario_inputs",
             f"No analyst, volatility, or multiple data available for '{args.ticker}'.",
             ticker=args.ticker)

    emit({
        "ticker": args.ticker.upper(),
        "current_price": _round(price),
        "horizon_months": args.horizon_months,
        "methods": methods,
        "reconciled": reconciled,
        "risk_reward": risk_reward,
        "disclaimer": "Conditional scenario ranges, not price targets or recommendations.",
        "source": "yfinance / Yahoo Finance",
    })


def cmd_portfolio(args):
    if args.file:
        with open(args.file) as fh:
            holdings = json.load(fh)
    elif args.holdings:
        holdings = json.loads(args.holdings)
    else:
        fail("bad_input", "Provide --holdings JSON or --file PATH.")
    if not isinstance(holdings, list) or not holdings:
        fail("bad_input", "Holdings must be a non-empty JSON array of "
                          '{"ticker","shares"} objects.')

    horizon_years = args.horizon_months / 12.0
    positions, closes_by_ticker, missing = [], {}, []
    for h in holdings:
        sym = str(h.get("ticker", "")).upper()
        shares = _num(h.get("shares"))
        if not sym or shares is None:
            missing.append(h)
            continue
        t, info = get_info(sym)
        hist = get_history(t, period="1y")
        price = last_price(info, hist)
        if price is None:
            missing.append({"ticker": sym, "reason": "no price"})
            continue
        if hist is not None and not hist.empty:
            closes_by_ticker[sym] = hist["Close"]
        positions.append({
            "ticker": sym,
            "shares": _round(shares, 4),
            "price": _round(price),
            "value": _round(shares * price),
            "sector": info.get("sector") or "Unknown",
            "beta": _num(info.get("beta")),
        })

    if not positions:
        fail("no_data", "No valid positions could be priced.", skipped=missing)

    total = sum(p["value"] for p in positions)
    for p in positions:
        p["weight_pct"] = _pct(p["value"] / total)

    # sector breakdown
    sectors = {}
    for p in positions:
        sectors[p["sector"]] = sectors.get(p["sector"], 0) + p["value"]
    sector_breakdown = {s: _pct(v / total) for s, v in
                        sorted(sectors.items(), key=lambda kv: -kv[1])}

    # concentration
    weights = [p["value"] / total for p in positions]
    hhi = sum(w * w for w in weights)
    top = max(positions, key=lambda p: p["value"])

    # portfolio beta (coverage-aware)
    beta_num = sum((p["value"] / total) * p["beta"] for p in positions if p["beta"] is not None)
    beta_cov = sum((p["value"] / total) for p in positions if p["beta"] is not None)
    port_beta = _round(beta_num / beta_cov) if beta_cov > 0 else None

    # scenario bands from weighted historical portfolio volatility (no drift)
    scenario = None
    if closes_by_ticker:
        df = pd.DataFrame(closes_by_ticker).dropna()
        if len(df) >= 30:
            rets = np.log(df / df.shift(1)).dropna()
            w = np.array([p["value"] / total for p in positions if p["ticker"] in df.columns])
            w = w / w.sum()
            port_ret = rets[[p["ticker"] for p in positions if p["ticker"] in df.columns]].values @ w
            ann_vol = _num(port_ret.std(ddof=1) * math.sqrt(252))
            if ann_vol is not None:
                hv = ann_vol * math.sqrt(horizon_years)
                scenario = {
                    "note": f"Best/median/worst portfolio value over {args.horizon_months}m "
                            f"from weighted historical volatility (+/-2sigma / +/-1sigma / spot). "
                            f"No drift assumed.",
                    "annualized_vol_pct": _pct(ann_vol),
                    "worst": _round(total * math.exp(-2 * hv)),
                    "low": _round(total * math.exp(-1 * hv)),
                    "median": _round(total),
                    "high": _round(total * math.exp(1 * hv)),
                    "best": _round(total * math.exp(2 * hv)),
                    "worst_return_pct": _pct(math.exp(-2 * hv) - 1),
                    "best_return_pct": _pct(math.exp(2 * hv) - 1),
                }

    emit({
        "positions": sorted(positions, key=lambda p: -p["value"]),
        "total_value": _round(total),
        "position_count": len(positions),
        "sector_breakdown_pct": sector_breakdown,
        "concentration": {
            "top_holding": top["ticker"],
            "top_holding_weight_pct": _pct(top["value"] / total),
            "hhi": _round(hhi, 4),
            "effective_holdings": _round(1 / hhi, 1) if hhi else None,
            "diversification": ("concentrated" if hhi > 0.25
                                else "moderate" if hhi > 0.15 else "diversified"),
        },
        "portfolio_beta": port_beta,
        "beta_coverage_pct": _pct(beta_cov),
        "scenario_bands": scenario,
        "skipped": missing,
        "disclaimer": "Descriptive risk metrics and conditional scenario ranges only. "
                      "Not advice; no buy/sell/hold recommendation.",
        "source": "yfinance / Yahoo Finance",
    })


def build_parser():
    p = argparse.ArgumentParser(description="Stock-analyst data + math layer.")
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("quote"); q.add_argument("ticker"); q.set_defaults(fn=cmd_quote)
    f = sub.add_parser("fundamentals"); f.add_argument("ticker"); f.set_defaults(fn=cmd_fundamentals)

    h = sub.add_parser("history")
    h.add_argument("ticker")
    h.add_argument("--period", default="1y")
    h.add_argument("--interval", default="1d")
    h.set_defaults(fn=cmd_history)

    tc = sub.add_parser("technicals")
    tc.add_argument("ticker")
    tc.add_argument("--period", default="1y")
    tc.set_defaults(fn=cmd_technicals)

    sc = sub.add_parser("scenarios")
    sc.add_argument("ticker")
    sc.add_argument("--horizon-months", type=int, default=12, dest="horizon_months")
    sc.add_argument("--lookback", default="2y")
    sc.set_defaults(fn=cmd_scenarios)

    pf = sub.add_parser("portfolio")
    pf.add_argument("--holdings")
    pf.add_argument("--file")
    pf.add_argument("--horizon-months", type=int, default=12, dest="horizon_months")
    pf.set_defaults(fn=cmd_portfolio)
    return p


def main():
    args = build_parser().parse_args()
    try:
        args.fn(args)
    except SystemExit:
        raise
    except Exception as e:  # last-resort structured error for graceful fallback
        fail("unexpected", f"{type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
