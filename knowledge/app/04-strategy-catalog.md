# 04 — The strategy catalog: every signal and signal family the app measures

Written Dec 14, 2026 from the code on `main` (last commit read: `5ac57fe02d13`), the stored
formula/model files in `tradingagents/learned/`, the operator's settings files under
`~/.tradingagents`, CLAUDE.md, `docs/STRATEGIES.md`, `docs/research/` and `knowledge/`. Every number
below was read from code or from a file on this PC on Dec 14, 2026 unless it is quoted with its own date.

---

## In one minute

A "strategy" in this app is three things glued together: **a signal** (a rule that looks at closed
candles and says buy, sell or nothing), **a timeframe** (15m, 30m, 1h, 4h or 1d) and **a stop and a
target** (the "close it, I was wrong" and "close it, I won" prices). The signal only decides when to
go in; every trade is closed by its stop or its target, never by the signal turning.

There are two kinds of signal:

1. **The nightly grid's 130 fixed rules** — the list `backtest_report.SIGNALS`. Every night GitHub
   measures all 130 on every coin and every timeframe, against 110 stop/target pairs each (plus 3
   thresholds for three momentum rules): 14,960 combinations per coin per timeframe. They are 7
   original rules, 15 classics (`signals_ext`), 53 researched rules (`signals_ext2`), 45 confluence
   rules (15 setups × 3 strictness levels, `signals_conf`) and 10 non-linear combinations
   (`signals_cascade`).
2. **Families that are found or generated per coin, measured once and filed as a "group"** in Stored
   strategies — never re-measured by the nightly run:
   * `lx_` **"Sep 25 Strat"** — 5,020 learned formulas (each a recipe built from the 130 rules plus
     filters), one set per coin and timeframe.
   * `ml_` **"Sep 27 ML"** — 474 decision-tree models, one set per coin and timeframe.
   * `pt_` **"Oct 21"** — the Pro Trader research: 8 literature families, 58 settings (+6 random
     "luck" settings that are never stored).
   * `cq_` **"Oct 22"** — the confluence research: a trigger plus one or two confirmations (1,116
     combinations on 15m-1h crypto, 548 on 4h/1d) plus the 52 confluence setups, 12,861 picks stored.
   * `cp_` the **Crypto-Predictor switches** — the 7 rules of the operator's other app, 528 switch
     settings; measured on GitHub but **never** filed into Stored strategies.

Every family is routed by its **name prefix** inside `auto_trader.signal_for` (the live runner, last
candle) and `auto_trader._dirs_for_backtest` (the backtest, every candle), so the grid and the runner
compute one rule one way. An unknown name always abstains (returns "nothing"), never guesses.

**What is trading today:** none of these. Every runner room was switched off on Nov 11, 2026; the
operator's settings file lists 285 strategy keys with **0 coins switched on**. The only rooms with tabs
are the three "skill rooms" (#D7EN8BNV, #RSS7CUKH, #7T3VJU82), which follow Backtest v4's skill
strategies — a different engine (covered in another chapter; pointers in section 12).

**What every result says:** before fees the average trade of every family is about $0.00; after Gate's
0.075% fee each way plus the buy-sell gap (median about $0.23 per $100 round trip) every family loses.
Measured searches (Crypto-Predictor Oct 19, Pro Trader Oct 20, confluence Oct 22, learned formulas
Sep 28, ML Sep 28, reviewed GitHub repos Nov 18, 2026) all found that strategies chosen on past days
do no better than random entries on days they never saw.

---

## Contents

1. [How a strategy is named, routed and computed](#1-how-a-strategy-is-named-routed-and-computed)
2. [The nightly grid: what is measured, where, and how big](#2-the-nightly-grid-what-is-measured-where-and-how-big)
3. [THE BIG TABLE — all 130 nightly-grid signals](#3-the-big-table--all-130-nightly-grid-signals)
4. [The confluence setups (`cf_`) in detail](#4-the-confluence-setups-cf_-in-detail)
5. [The non-linear cascades (`cx_`) in detail](#5-the-non-linear-cascades-cx_-in-detail)
6. [Sep 25 Strat — learned formulas (`lx_`)](#6-sep-25-strat--learned-formulas-lx_)
7. [Sep 27 ML — decision-tree models (`ml_`)](#7-sep-27-ml--decision-tree-models-ml_)
8. [Pro Trader research — group "Oct 21" (`pt_`)](#8-pro-trader-research--group-oct-21-pt_)
9. [Confluence research — group "Oct 22" (`cq_`)](#9-confluence-research--group-oct-22-cq_)
10. [Crypto-Predictor switches (`cp_`)](#10-crypto-predictor-switches-cp_)
11. [`strategies.py` — the old SPX bot's exposure strategies](#11-strategiespy--the-old-spx-bots-exposure-strategies)
12. [Other strategy families measured outside the grid (pointers)](#12-other-strategy-families-measured-outside-the-grid-pointers)
13. [How Stored strategies groups the families (`rows_index.GROUPS`)](#13-how-stored-strategies-groups-the-families-rows_indexgroups)
14. [Who trades what today](#14-who-trades-what-today)
15. [Results across all families, side by side](#15-results-across-all-families-side-by-side)
16. [The guards (tests) that hold the catalog together](#16-the-guards-tests-that-hold-the-catalog-together)
17. [Open questions / things that looked wrong](#17-open-questions--things-that-looked-wrong)

---

## 1. How a strategy is named, routed and computed

### 1.1 Plain words

Every signal is a little machine: give it a list of closed candles (open, high, low, close, volume,
time) and it hands back, for every candle, **+1 (buy), −1 (sell short) or 0 (nothing)**. A candle may
only look at itself and the candles before it — never the future. The backtest asks the machine about
every candle in history; the live runner asks it about the newest closed candle only. Because both
call the very same function, what was measured is what would trade.

### 1.2 Where it lives

| piece | file:function |
|---|---|
| live runner's signal (last candle) | `tradingagents/auto_trader.py:signal_for` (line ~1826) |
| backtest's signal (every candle) | `tradingagents/auto_trader.py:_dirs_for_backtest` (line ~4070) |
| the original seven rules | `auto_trader.py:sig_mom6`, `sig_mom15`, `sig_trend50`, `sig_sweep`, `sig_rsi14`, `sig_ict_fvg` (+ inline every-bar versions in `_dirs_for_backtest`) |
| the registry the nightly grid walks | `tradingagents/backtest_report.py:SIGNALS` (130 names), `THRESH_SIGNALS`, `THRESHOLDS`, `BARRIERS` |
| deployed strategy recipes | `auto_trader.STRATEGY_SPECS` (534 committed keys on Dec 14, 2026) + runtime keys in `runtime_specs.json` |
| turning a measured row into a key | `tradingagents/strategy_keys.py:key_for` / `spec_for` |

### 1.3 Routing order (both functions use the same order)

1. `lx_` → `signals_learned.spec_for` / `dirs_for` (unknown name → all zeros)
2. `cp_` → `signals_cpw`
3. `pt_` → `signals_pro`
4. `cq_` → `signals_cq`
5. `ml_` → `signals_ml`
6. `signals_conf.CONF_SIGNALS` (the 45 `cf_` + 10 `cx_`), **longest name first**, so `cf_mom_l1_1h`
   is never swallowed by `cf_mom`. Rules marked `needs_funding` get the funding history.
7. `signals_ext2.EXTRA_SIGNALS2` (53), longest name first
8. `signals_ext.EXTRA_SIGNALS` (15), longest name first
9. the original seven, by prefix: `fvg_`/`ict_fvg`, `rsi14*`, `trend50*`, `sweep30*`/`sweep_1h`/`sweep_rt`,
   `mom6*`, `mom15_*`, `fade15_*`
10. anything else → 0 (abstain)

Matching is "the key equals the name, or starts with the name plus `_`". The grid calls a signal by
the key `<signal>_bt_<tf>` (`market_sweep.py` line ~1413) or `<name>_gh_<tf>` (the GitHub shard); a
deployed key is `<signal>_<tf>_sl<x>tp<y>`, e.g. `willr14_30m_sl2tp05` = Williams %R on 30-minute
candles, stop 2.0%, target 0.5% (digits after `sl`/`tp` are a percent with the point dropped:
`sl12tp12` = 1.2% / 1.2%). `rsi14` is measured under the literal key `rsi14_1h` (historical quirk,
see `_dirs_for_backtest`).

The four "named" families (`pt_`, `cp_`, `cq_`, and the learned ones) carry their settings **inside
the name** and are read by a regular expression, never by splitting on `_` (RCA-2026-09-24-G: a split
once read `cf_soup1_1h` as the signal `cf`; guard `tests/test_an_underscored_signal_keeps_its_id.py`).

### 1.4 The shared contract every rule keeps

* One direction per candle: 1, −1, 0.
* No look-ahead: candle i reads candles ≤ i. Swing points ("fractals", "pivots") are published only
  when they are confirmed (a 2-2 fractal at bar i−2 is known at bar i).
* A missing input stream (no opens, no volume, no timestamps, no funding) makes the rule **abstain**
  (all zeros), never guess.
* Lookback limits: `market_sweep.CONTEXT_BARS` is 300, so the confluence and learned rules keep every
  lookback ≤ 200 bars; the Pro Trader and `cq_` blocks are **fixed-window** (no recursive averages) and
  ≤ 250 bars (`pro_indicators.MAX_LOOKBACK`), so the runner's 299 closed candles and the backtest's deep
  window compute bit-identical values.

### 1.5 How a trade is opened and closed (all grid families)

The signal never closes a trade. In `auto_trader.backtest_strategy`: signal at the candle close →
entry at the next candle's open (on Gate with a recorded book: the recorded best ask for a long / bid
for a short at the entry minute, `book_fill_price`) → one position at a time → exit at the fixed
stop or target (or liquidation), stop first when both are hit inside one candle; Backtest v2 walks the
minutes inside the exit candle so the first price touched wins (both in one minute = stop, counted
`unclear`). Every trade pays fee + slippage both ways + funding over the hold. Since Oct 13, 2026 v2
also re-enters on the signal of the candle a trade closed in (`reenter`). The engine is covered in
detail in the backtest chapter; this chapter is about the entry rules.

---

## 2. The nightly grid: what is measured, where, and how big

### 2.1 Plain words

Every night (the supervisor presses Backtest v2's UPDATE once every 24 hours, `daily_update.py`),
GitHub's 60 machines (three accounts) measure **every one of the 130 signals on every Gate contract and
every timeframe** over the last 30 days (plus 300 candles of lead-in), with exits settled by the
minute. The rows land in Backtest v2's store and the Stored strategies list.

### 2.2 The grid's dimensions (from `backtest_report.py`)

| dimension | values |
|---|---|
| signals | 130 (`SIGNALS`) |
| thresholds | only for `mom6`, `mom15`, `fade15` (`THRESH_SIGNALS`): 15m 0.1/0.2/0.3%, 30m 0.2/0.3/0.4%, 1h 0.2/0.3/0.5%, 4h 0.4/0.6/0.8%, 1d 0.8/1.0/1.5% (`THRESHOLDS`) |
| timeframes | 15m, 30m, 1h, 4h, 1d (`TFS`; `1m` is a download frame only and is refused by `pairs_for`) |
| stop/target pairs | 10 stops × 11 targets = **110 per timeframe** (`BARRIERS`), plus any pair a deployed strategy uses (`pairs_for(tf, deployed)`) |
| sizing | v2: flat only (`SIZINGS_BY_RES = {"1m": ("flat",)}`, Sep 24, 2026); v1: flat and martingale (`SIZINGS`) — v1 is switched off |
| bar floor | 2 bars (`MIN_BARS`, the physical minimum, Sep 09, 2026) |

The barrier lists (fractions; × 100 for percent):

| tf | stops | targets |
|---|---|---|
| 15m | .1 .2 .3 .4 .5 .6 .8 1.0 1.2 1.5 % | .2 .3 .4 .6 .8 1.0 1.2 1.5 2.0 2.5 3.0 % |
| 30m | .2 .3 .4 .5 .6 .8 1.0 1.2 1.5 2.0 % | .3 .5 .8 1.0 1.2 1.5 2.0 2.5 3.0 4.0 5.0 % |
| 1h, 4h | .3 .5 .7 1.0 1.2 1.5 2.0 2.5 3.0 4.0 % | .4 .6 1.0 1.5 2.0 2.5 3.0 4.0 5.0 6.0 8.0 % |
| 1d | 1.0 1.5 2.0 2.5 3.0 4.0 5.0 6.0 7.0 8.0 % | 2 3 4 5 6 8 10 12 15 18 20 % |

(1h and 4h share one list on purpose: the `analyze1hr4hr` skill's rows must exist in the app.)

**Combinations per coin per timeframe:** 127 signals × 1 + 3 signals × 3 thresholds = 136 direction
series × 110 pairs = **14,960** (flat). Pairs with target above stop: 71 (15m), 79 (30m), 71 (1h), 71
(4h), 83 (1d); with target at least twice the stop: 55 / 62 / 55 / 55 / 65.

### 2.3 What is KEPT

Every combination is measured, but `backtest_report.store_keeps` (every write of a v2 pair file since
Oct 27, 2026) and `index_keeps` (the list) keep a row only if **TP > SL** (`target_over_stop`, Oct 06,
2026) **and one win after fees pays at least two losses after fees** (`pays_two_to_one`, `PAY_RATIO = 2.0`,
cost = `rt_paid`, what the row's own trades really paid, else `cost_of_tp`; Oct 16, 2026). Without a
per-minute order book, a combination whose coin-wide round trip eats 50% or more of its target is not
measured at all (`skips_by_coin_cost`, `GATE_BLOCK = 0.50`).

### 2.4 Where and when

| what | where |
|---|---|
| the GitHub run | `.github/workflows/sweep.yml` → `.github/scripts/sweep_shard.py:run_pair` (signals default `br.SIGNALS`; funding passed to every rule) |
| the local/PC path (UPDATE THIS BACKTEST, windows) | `tradingagents/market_sweep.py:run_pair`, `window_rows`, `trades_for` |
| schedule | `tradingagents/daily_update.py` presses `btupdate_v2` when the last real run is 24 h old (`EVERY_S`) |
| store | `~/.tradingagents/v2/` (pair files, `rows.db` index) — see the storage chapter |
| screen | Backtest v2 → Stored strategies (group "Classic" for the 75 older rules, "Preset Confluence" for `cf_`/`cx_`) |

---

## 3. THE BIG TABLE — all 130 nightly-grid signals

Reading the table: **long** is described; the **short** is the mirror image unless the row says
otherwise. "Level" = fires on every candle while the condition holds; "event" = fires only on the candle
it happens. All rules are in the nightly grid (v2, flat, 110 stop/target pairs each). The last column
notes formerly deployed use from `docs/STRATEGIES.md` (Sep 21, 2026) where known; nothing is deployed
today (section 14).

### 3.1 The original seven (`auto_trader.py`)

| # | name | entry rule (long) | parameters | notes |
|---|---|---|---|---|
| 1 | `mom6` | 6-candle return above +threshold → long; below −threshold → short (level, with the move) | threshold grid (§2.2); live default `MOM6_THRESHOLD` 0.6% | measured on BTC 4h Aug 2025-Aug 2026: +$513.98 per $10 base (comment in `auto_trader.py`, MEXC era, ladder) |
| 2 | `mom15` | 15-candle return above +threshold → long (level) | threshold grid | |
| 3 | `fade15` | the exact opposite of `mom15`: a 15-candle rise → short, a fall → long | threshold grid | 2 deployed rows had a 100× threshold unit bug, fixed Sep 23, 2026 (RCA-2026-09-23-C) |
| 4 | `trend50` | close above its 50-candle simple average (average includes the current candle) → long, otherwise short — **a signal on every candle** (always in) | 50 | fresh 50-close sum each candle since Oct 18, 2026 (UNIS flat-price drift fix) |
| 5 | `rsi14` | Wilder RSI(14) under 30 → long, over 70 → short (level) | 14 / 30 / 70 | grid key `rsi14_1h` |
| 6 | `sweep30` | the candle's low pierces the lowest low of the previous 30 candles and closes back above it → long (stops grabbed, fade the reclaim); mirror at the 30-candle high | 30 | `sweep_1h`, `sweep_rt` are older deployed aliases |
| 7 | `fvg` | ICT fair-value gap: a bullish gap (low[i] > high[i−2]) is remembered; a later close at or below the gap's midpoint within 60 candles → long; bearish mirror; one trade per gap | 60-candle expiry | BTC 4h study: +$367.22, 12/13 green (MEXC era) |

### 3.2 The fifteen classics (`signals_ext.py`, `EXTRA_SIGNALS`, Aug 19, 2026)

These take `(high, low, close)` only.

| # | name | entry rule (long) | parameters | notes |
|---|---|---|---|---|
| 8 | `fib618` | swing = highest high / lowest low of the previous 50 candles; in an up-swing (high came after low), a candle that trades down through `high − 0.618×range` and closes back above it → long; down-swing mirror → short | level 0.618, look 50 | |
| 9 | `fib382` | same at 38.2% | 0.382, 50 | on PI 1h it fired 1,021 times vs 621 for 61.8% |
| 10 | `sr_bounce` | support = lowest low of previous 40 candles; a low within 0.2% of it and a close above it → long; same at resistance → short | look 40, tol 0.2% | |
| 11 | `sr_break` | close above the previous 40-candle high → long; below the 40-candle low → short (with the break) | 40 | |
| 12 | `donchian20` | `sr_break` with 20 candles | 20 | |
| 13 | `pivot` | floor-trader pivot from the previous candle (P = (H+L+C)/3, S1 = 2P−H, R1 = 2P−L); dip to S1 and close above → long; poke R1 and close below → short | — | |
| 14 | `bb20` | close below SMA20 − 2σ → long; above +2σ → short (mean reversion, level) | 20, 2σ | formerly deployed (10 rows, FASTSTOCK/GPNSTOCK) |
| 15 | `bbbreak` | the inverse of `bb20` (breakout) | 20, 2σ | |
| 16 | `keltner` | EMA20 ± 1.5×ATR14 (Wilder); close below the lower line → long; above upper → short (fade) | 20, 1.5 | formerly deployed (4 rows) |
| 17 | `atrbreak` | close-to-close move larger than 1×ATR14 → trade in that direction | mult 1.0 | |
| 18 | `macd` | MACD line (EMA12−EMA26) crosses above its 9 signal → long; below → short (event) | 12/26/9 | |
| 19 | `emacross` | EMA9 crosses EMA21 (event) | 9/21 | |
| 20 | `stoch14` | Stochastic %K(14) under 20 → long, over 80 → short (level) | 14, 20/80 | identical to `willr14` on every candle (§17) |
| 21 | `cci20` | CCI(20) under −100 → long, over +100 → short (level) | 20, ±100 | |
| 22 | `engulf` | the candle's high exceeds the higher of the previous two closes and its low undercuts the lower → trade in the direction of this close vs the previous close | — | a range-engulf on closes, not the textbook body engulf |

### 3.3 The fifty-three researched rules (`signals_ext2.py`, `EXTRA_SIGNALS2`, Aug 19, 2026)

These take the full candle `(opens, high, low, close, volume, ts)`. Volume- and clock-based rules
abstain without those streams.

**Trend systems (12)**

| # | name | entry rule (long) | parameters |
|---|---|---|---|
| 23 | `supertrend` | ATR(10)×3 trailing band around the mid-price; fires on the flip candle when close crosses the band (not on the very first trend) | n 10, mult 3.0 |
| 24 | `psar` | Parabolic SAR reversal candle (price crosses SAR) | step 0.02, cap 0.2 |
| 25 | `ichimoku` | Tenkan(9) crosses above Kijun(26) while close is above the cloud (span A/B drawn from 26 candles back, span B 52) | 9/26/52 |
| 26 | `adx14` | +DI crosses −DI while ADX(14) ≥ 20 | 14, floor 20 |
| 27 | `aroon25` | Aroon-up crosses above Aroon-down | 25 |
| 28 | `vortex14` | VI+ crosses above VI− | 14 |
| 29 | `hull20` | Hull moving average slope turns up (event) | 20 |
| 30 | `kama10` | close crosses above Kaufman adaptive MA (fast 2, slow 30) | 10 |
| 31 | `trix15` | 1-candle change of a triple EMA crosses zero upward | 15 |
| 32 | `gmma` | Guppy: every fast EMA (3,5,8,10,12,15) above every slow EMA (30,35,40,45,50,60), on the candle the alignment starts | — |
| 33 | `heikin` | Heikin-Ashi candle colour flips to green (needs opens) | — |
| 34 | `lrslope` | 20-candle least-squares slope changes sign to positive | 20 |

**Momentum / oscillators (10)**

| # | name | entry rule (long) | parameters | notes |
|---|---|---|---|---|
| 35 | `willr14` | Williams %R(14) under −80 → long, over −20 → short (level) | 14 | = `stoch14` exactly; formerly deployed 24 rows |
| 36 | `stochrsi` | Stochastic of RSI(14) crosses up out of 20 (short: crosses down out of 80) | 14 | |
| 37 | `ultosc` | Ultimate Oscillator (7/14/28) under 30 → long, over 70 → short (level) | — | 15m seed (Sep 25) |
| 38 | `ao` | Awesome Oscillator (SMA5 − SMA34 of mid-price) crosses zero up | 5/34 | |
| 39 | `fisher` | Fisher transform below −1.5 turning up → long; above +1.5 turning down → short | 10 | |
| 40 | `crsi` | Connors RSI (RSI3 + streak-RSI2 + 100-candle percent rank)/3 under 10 → long, over 90 → short (level) | — | seed for 15m/30m/1h |
| 41 | `tsi` | True Strength Index (25/13) crosses its 7 signal line | — | |
| 42 | `rsidiv` | close below the lowest close of the previous 40 candles while RSI(14) is ≥ 3 points higher than at that low → long (bullish divergence); mirror at highs | look 40, RSI 14 | |
| 43 | `macddiv` | close below the 40-candle lowest close while the MACD histogram is higher than there by ≥ 5% of the histogram's 40-candle span → long; mirror | look 40 | formerly deployed (6 rows) |
| 44 | `elder` | Elder impulse: EMA13 rising AND MACD histogram rising → long when that state starts (both falling → short) | 13 + 12/26/9 | |

**Mean reversion (6)**

| # | name | entry rule (long) | parameters | notes |
|---|---|---|---|---|
| 45 | `zscore20` | z = (close − SMA20)/σ20 crosses from ≥ −2 to below −2 → long; from ≤ +2 to above +2 → short (event) | 20, k 2 | formerly deployed 10 rows |
| 46 | `rsi2` | RSI(2) under 5 → long, over 95 → short (level) | — | |
| 47 | `ibs` | internal bar strength (close−low)/(high−low) under 0.15 → long, over 0.85 → short; one candle only | 0.15/0.85 | 4h seed; most-used trigger in Sep 25 Strat (493 legs) |
| 48 | `prank` | close cheaper than 95 of the previous 100 closes (rank < 0.05) → long; dearer than 95 → short | 100 | formerly deployed 19 rows |
| 49 | `vwaprev` | % distance from the UTC-day-anchored VWAP, z-scored over 50 candles, crosses below −2 → long, above +2 → short (needs volume and time) | 50, k 2 | seed for 30m/1h |
| 50 | `gapfade` | open more than 1.5×ATR14 away from the previous close → trade back toward it | 1.5 | almost never fires on perpetuals (open = previous close) |

**Breakouts (6)**

| # | name | entry rule (long) | parameters |
|---|---|---|---|
| 51 | `orb` | opening-range breakout: the UTC day's first ~6 hours set a high/low; the first later close above → long (below → short), one per day | 6 h |
| 52 | `nr7` | previous candle had the narrowest range of the last 7; close above its high → long, below its low → short | 7 |
| 53 | `squeeze` | TTM squeeze: Bollinger(20,2) inside Keltner(20,1.5 ATR) for ≥ 6 candles, then on release long if close > SMA20 else short | 20, run 6 |
| 54 | `fractal5` | close breaks the last confirmed Williams fractal high → long (low → short) | 5-bar fractal |
| 55 | `nhigh50` | close above every close of the previous 50 → long; below every one → short (level) | 50 |
| 56 | `insidebrk` | previous candle was an inside bar; close beyond the mother candle's high → long (low → short) | — |

**ICT / smart-money (7)**

| # | name | entry rule (long) | parameters | notes |
|---|---|---|---|---|
| 57 | `orderblock` | 3 same-colour candles whose bodies total > 2×ATR14 mark an impulse; the last opposite candle within the 10 before it is the block; a retest (low into the block, close above its bottom) within 40 candles → long | life 40 | 30m seed |
| 58 | `bos` | break of structure in the SAME direction as the standing trend (close beyond the last fractal swing, second break onward) | — | |
| 59 | `choch` | change of character: the first break AGAINST the standing trend | — | |
| 60 | `eqraid` | two consecutive fractal highs within 0.1% = equal highs; a candle pokes above and closes back below → short; mirror below equal lows → long | tol 0.1% | formerly deployed (PDDSTOCK 1h) |
| 61 | `turtle` | Turtle Soup: candle breaks the previous 20-candle high but closes back below → short; mirror → long | 20 | |
| 62 | `ote` | after a new impulse swing (fractals), a close inside the 62-79% retracement zone within 30 candles → trade in the impulse's direction; one per swing | life 30 | formerly deployed (XPIN 1h) |
| 63 | `killzone` | 6-candle return beyond ±0.3%, only on candles opening 12:00-16:00 UTC (with the move) | thresh 0.3% | formerly deployed (CTC 4h) |

**Candle patterns (5)**

| # | name | entry rule (long) |
|---|---|---|
| 64 | `hammer` | after 3 falling closes, lower wick ≥ 2× body and close in the top 40% of the range → long; shooting star after 3 rising closes → short |
| 65 | `doji` | a wide doji (range > ATR14, body ≤ 10% of range) after a 3-close run fades the run |
| 66 | `soldiers` | three white soldiers (3 green candles, body > 50% of range, closing in the top 30%, rising closes) → long; three black crows → short |
| 67 | `pinbar` | a candle ≥ 1.2×ATR14 with a lower wick > 66% of its range → long (upper wick → short) |
| 68 | `dbltop` | two fractal lows within 0.25% at least 5 candles apart, then a close above the high between them (neckline) → long; double top → short |

**Volume (7)** — all abstain without volume

| # | name | entry rule (long) | parameters |
|---|---|---|---|
| 69 | `obv20` | on-balance volume crosses above its 20-candle average | 20 |
| 70 | `cmf20` | Chaikin money flow (20) crosses zero upward | 20 |
| 71 | `mfi14` | money-flow index under 20 → long, over 80 → short (level) | 14 |
| 72 | `force13` | Elder force index EMA(13) crosses zero upward | 13 |
| 73 | `volspike` | volume > 3× its previous 20-candle average and body > 60% of range → trade in the candle's direction | mult 3 |
| 74 | `volclimax` | volume > 3× average on a reversal candle after 3 one-way closes → fade the run | mult 3 |
| 75 | `relvolbrk` | close above the previous 20-candle high on volume ≥ 2× average → long (low → short) | 20, 2× |

### 3.4 The forty-five confluence rules (`signals_conf.py`, Aug 25-27, 2026)

15 setups, each registered three times: `cf_x` (setup alone), `cf_x_l1` (level 1), `cf_x_l2` (level 2).
Details and the level gates are in section 4.

| # | setup (×3 levels) | setup rule (long) |
|---|---|---|
| 76-78 | `cf_mom` | 48-candle return > +3% with close above SMA200 |
| 79-81 | `cf_donch` | close above the previous 20-candle high and above SMA200, with volume ≥ 1.5× its 20 average OR Chaikin money flow > +0.05 |
| 82-84 | `cf_maobv` | SMA5 crosses above SMA50 by 0.1%, with OBV's 5-average above its 50-average |
| 85-87 | `cf_triple` | the candle close > SMA20 > SMA50 > SMA200 flips on (previous close was below SMA20) |
| 88-90 | `cf_chan` | a quiet 50-candle channel (high−low ≤ 5% of the low) broken by 0.2% and held for two closes |
| 91-93 | `cf_soup` | ICT Turtle Soup: a confirmed 10-bar swing low is wicked below and closed back above; within 5 candles price turns up leaving a bullish gap |
| 94-96 | `cf_emarsi` | EMA20 > EMA50 > EMA200 with close above EMA200, RSI(14) pulled back to 40-50 in the last 5 candles and re-crosses 50, Chaikin flow > +0.05 |
| 97-99 | `cf_ttm` | TTM squeeze on for ≥ 3 candles then off; close above SMA20 and above the upper band → long |
| 100-102 | `cf_soup1` | Connors-Raschke Turtle Soup +1: a new 20-candle low whose previous 20-candle low is ≥ 4 candles old, closing above its own low |
| 103-105 | `cf_eqhl` | equal lows (a 3-bar pivot within 0.1×ATR200) swept and closed back above, then within 3 candles a bullish gap |
| 106-108 | `cf_bosfvg` | 4h ranking: close breaks the last 5-bar swing high above SMA200, the breaking leg (≤ 20 candles) holds a bullish gap; a later candle trading back into the gap within 10 candles → long |
| 109-111 | `cf_fundfade` | funding at or above the 95th percentile of the trailing 90 days AND ≥ 0.05%, and the close below the previous low → short; mirror for a negative extreme → long. **Reads funding** (`needs_funding`) |
| 112-114 | `cf_obretest` | close breaks the 5-bar swing high; the leg's lowest candle (narrower than 2×ATR200) is the order block; a retest into it while price is in the swing's lower half, within 15 candles → long |
| 115-117 | `cf_diadx` | +DI crosses −DI with ADX ≥ 25 and close above the 200-candle EMA |
| 118-120 | `cf_stflip` | Supertrend(10,3) flips up, RSI(14) 50-70, ADX ≥ 25 (short: RSI 30-50) |

### 3.5 The ten non-linear combinations (`signals_cascade.py`, Sep 11, 2026)

| # | name | rule |
|---|---|---|
| 121 | `cx_first` | soup1, else mom, else soup, else donch — the first that fires wins |
| 122 | `cx_firstr` | the same four in reverse priority: donch, soup, mom, soup1 |
| 123 | `cx_any2` | 2 of (soup1, mom, soup, donch) agree on one side and outnumber the other |
| 124 | `cx_maj3` | 3 of (soup1, mom, soup, donch, ttm) agree |
| 125 | `cx_esc` | 2 of the five agree AND level 1 agrees → that; else 3 of five |
| 126 | `cx_veto` | soup1, cancelled when mom points the other way (formerly deployed, FASTSTOCK 1h) |
| 127 | `cx_lvl` | soup1 when level 1 agrees, or when mom agrees |
| 128 | `cx_4h` | bosfvg, else obretest, else stflip, else diadx |
| 129 | `cx_fast` | soup, else ttm, else soup1 (meant for 15m/30m) |
| 130 | `cx_both` | soup1 AND mom agree (the linear control) |

---

## 4. The confluence setups (`cf_`) in detail

**What it is.** On Aug 25, 2026 the operator asked for "the best confluence out there" from reliable
sources; six researchers and a verifier produced a ledger with a 1-hour list (10 setups) and a 4-hour list.
The ten were built and measured on BTC 1h over 364 days (6,160 combinations) before being added; the five
from the 4-hour list (`bosfvg`, `fundfade`, `obretest`, `diadx`, `stflip`) were added Aug 27, 2026 when the
operator noticed they were missing.

**Where.** `tradingagents/signals_conf.py`: setups `_mom` … `_stflip`, table `_SETUPS`, gates `_level1`,
`_level2_hits`, wrapper `_gated(name, level)`, registry `CONF_SIGNALS` (55 entries incl. the 10 `cx_`).
One shared indicator bundle per frame (`_bundle`, cached in `_CACHE`): ATR14/20, ATR200 (fixed-window
`_atr_window`), RSI14 (Wilder), SMA5/20/50/200, EMA20/50, EMA200 over a 250-bar window (`_ema_window`,
`EMA_WINDOW = 250`), σ20, DMI/ADX14, Supertrend, 20/50-bar rolling extremes, confirmed pivots of 10, 5 and
3 bars, volume SMA20, CMF20, OBV SMA5/50.

**The three levels.**

* **Level 0 (`cf_x`)** — the setup alone.
* **Level 1 (`cf_x_l1`)** — the setup AND price on the right side of SMA200 AND a bullish (bearish)
  engulfing candle in the last 3 candles. The engulfing is the "continuous market" form: opposite colours,
  close beyond the previous candle's OPEN, body at least as big. (The textbook gap form fired once a year:
  8,757 of 8,759 BTC 1h candles open exactly at the previous close.)
* **Level 2 (`cf_x_l2`)** — level 1 AND at least 2 of 6 independent "levels" within 0.3×ATR14 of the
  close: a 5-bar swing high/low; SMA50 or SMA200; the 50% or 61.8% retracement of the 50-candle range; a
  Bollinger edge; yesterday's classic pivot/R1/S1; the 200-candle volume point of control (40 buckets).
  Needs timestamps.

**Deviations from the research, said in code:** the BTC study's 720-bar (`cf_mom`) and 480-bar (`cf_donch`)
trend gates became SMA200 because of the 300-bar context limit, so those two rows do not match the published
BTC numbers to the cent; `bosfvg`/`obretest` enter at the next candle's open instead of a resting limit, and
use the grid's stop/target, not the leg's.

**Results.** Of 197 market rows that stayed green in June, July and August separately (the "Preset
Confluence" artifact, Sep 11, 2026), 166 were `cf_soup1`, 16 `cf_mom`, 8 `cf_soup`, 7 `cf_mom_l1` — which is
why the cascades lead with soup1 and mom. `cf_obretest` was the 15m seed of Sep 25 Strat; the operator's
former main room had `cf_obretest` 30m keys in practice (section 14). The confluence research of Oct 22,
2026 reused 52 of these 55 as `cq_ex…` entries (section 9).

**Status.** In the nightly grid; filed under the "Preset Confluence" group; nothing switched on.

**Guards.** `tests/test_signals_conf.py`, `tests/test_signals_conf4.py` (funding is a real input to
`cf_fundfade`), `tests/test_signal_filter_index.py` (the partial index for `?signal=cf_fundfade`).

---

## 5. The non-linear cascades (`cx_`) in detail

**What it is.** The operator, Sep 11, 2026: *"make sure the formula for the strategy is not linear ... if
confluence 1 is met then open else if confluence 2 is met open as well"*. Ten rules built from the
`signals_conf` setups: priority cascades (first that fires wins), votes (N of M on one side and more than
the other side — a tie is no trade), a veto, and escalators.

**Where.** `tradingagents/signals_cascade.py:build_cascades(setups, bundle, level1, level2_hits, ok, zeros)`
— pieces are passed in to avoid an import cycle; it returns `{name: rule}` which `signals_conf` merges into
`CONF_SIGNALS`. Member lists: `LEAD = (soup1, mom, soup, donch)`, `VOTERS5 = LEAD + (ttm,)`,
`FOURHOUR = (bosfvg, obretest, stflip, diadx)`, `FAST = (soup, ttm, soup1)`. A member that raises casts
no vote (zeros) rather than silencing the cascade. All members are computed from ONE shared bundle.

**Exact rules:** see table 3.5. None reads funding (`needs_funding=False`).

**Status.** In the nightly grid, "Preset Confluence" group (they were wrongly in "Classic" until Sep 12,
2026 because the group was the single range `cf_`; now `PRESET_PREFIXES = ("cf_", "cx_")`). `cx_first` (154
legs) and `cx_fast` (137) are among the most-used triggers inside Sep 25 Strat formulas.

**Guard.** `tests/test_signals_cascade.py`.

---

## 6. Sep 25 Strat — learned formulas (`lx_`)

**What it is (plain).** Instead of one rule for every coin, a computer search found a separate recipe for
each coin and timeframe — "use stoch14, but only when volume is 1.5× normal and it is the US afternoon", or
"rsi2, else cf_mom_l1". The operator, Sep 25, 2026: *"each coin should have different formula because a
formula will work for 1 coin but will not work on other coin ... tp is greater than sl"*.

**Where.**

| piece | file |
|---|---|
| what a formula IS and how it turns into directions | `tradingagents/signals_learned.py` (`PREFIX = "lx_"`, `spec_for`, `for_pair`, `dirs_for`, `compose`, `FILTERS`, `Features`, `describe`) |
| the search loop | `tradingagents/formula_learner.py` (`learn_pair`, `barrier_pairs`, `breakeven_winrate`, `SEEDS`) |
| GitHub run | `.github/workflows/learn.yml` (inputs `shards`, `timeframes`, `coin_list`, `days`, `base`) |
| landing | `python -m tradingagents.learn_collect <run_id> [owner/repo]` (re-execs itself in the v2 environment) |
| old-data check | `tradingagents/learn_verify.py` → `learned/sep25_verified.json` |
| the formula file | `tradingagents/learned/sep25.json` (6.3 MB, committed) — re-read on every change (mtime), so a running runner picks up new formulas |

**A formula is data** (JSON), named `lx_<COIN>_<tf>_<n>`, with `join`:

* `and` — one leg: trigger fires AND every confirm holds;
* `cascade` — several legs, first that fires wins;
* `vote` — `need` of listed signals agree on one side, then the confirms.

A trigger, `agree` or `veto` ingredient is any of the 130 grid signals (computed with `_dirs_for_backtest`).
The non-signal confirms (`FILTERS`): `trend` (EMA 50/100/200, with or against), `htf` (slow EMA 100/200
rising over 20 candles), `session` (start hour 0/6/12/13/18 UTC, 6/8/12 hours long, measured at the next
candle's open), `atr` (ATR% percentile band over 150 candles: 0-0.5, 0.5-1, 0.2-0.8), `volx` (volume ≥ 1.2/1.5/2×
its prior 20 average), `stretch` (close ≥ 1/1.5/2 ATR away from EMA20 on the fading side). Every lookback ≤ 200
(`MAX_LOOKBACK`). Unknown confirm kinds never let a trade through.

**How the search works** (`formula_learner`, one coin + timeframe):

1. Split into TRAIN (~150 days) | VALIDATE (30 days) | UNSEEN (last 30 days) — `LEARN_DAYS = 180`,
   `VALIDATE_DAYS = 30`, `UNSEEN_DAYS = 30`, `MIN_LEARN_DAYS = 30`, `WARM_BARS = 300`.
2. Round 1: every signal alone at its best TP > SL pair on TRAIN (12 pairs tried, `SEARCH_PAIRS`), plus the
   timeframe's `SEEDS` (15m: cf_obretest, doji, ultosc, crsi, rsidiv, macddiv; 30m: vwaprev, crsi, zscore20,
   macddiv, orderblock; 1h: vwaprev, zscore20, crsi, fvg, rsi2, bb20, ote; 4h: ibs, orb, willr14, killzone,
   mom6; 1d: none).
3. Each round refines the best (`BEAM = 6`, `TOP_TRIGGERS = 10`): add/drop a confirm, swap trigger, join into a
   cascade, vote; the best 12 (`GRADE_PER_ROUND`) go through the real engine on VALIDATE; a round is kept only if
   VALIDATE improved. Stop after 2 dry rounds (`DRY_ROUNDS`) or 8 (`MAX_ROUNDS`).
4. Keep up to 3 (`KEEP`) that pass: TP > SL, stop under 80% of liquidation (`STOP_LIQ_SHARE`), the cost under 50%
   of the target, profitable on VALIDATE with enough trades, win rate above the pair's own break-even, and
   profitable in nested windows (90, 180 days, full).
5. Only then grade on UNSEEN, minute-exact; stored as `learned.unseen` and never used to choose (the Sep 26
   change after a 2-way split let the unseen period choose: "learn 50% → unseen 50% → never seen 38.7%").

**The run on file:** run 36385068191, collected Sep 28, 2026 9:20am: **5,020 formulas on 729 coins**
(1h 1,356, 30m 1,319, 15m 1,140, 4h 1,052, 1d 153); joins: 3,315 cascade, 1,581 and, 124 vote. Most-used
triggers: ibs 493, fvg 289, stoch14 251, zscore20 249, rsi2 241, vwaprev 182, ote 179, crsi 165, ultosc 164,
cx_first 154. The report (`sep25_report.json`) has 5,357 coin+timeframe lines: 1,529 "not enough history: 0
days", 1,017 "nothing passed the validate-period and nested checks", 151 "no TP > SL pair clears the cost gate".

**Results.**
* Summed from `sep25.json`'s own `learned.unseen` (Dec 14, 2026): **165,661 unseen trades, 60,901 wins
  (36.8%), −$20,162.67; 1,928 of 5,020 formulas profitable on their unseen 30 days.**
* `sep25_verified.json` (Sep 28, 2026 8:23pm): on the 90 days BEFORE the learner's window (Dec 01, 2025 -
  Mar 01, 2026), with fee + slippage + funding: 1,112 passed, 2,548 failed, 1,223 too young, 137 funding
  unreadable.

**Status.** Filed into Backtest v2 as group **"Sep 25 Strat"** (`rows_index.GROUPS["sep25"]`, prefix `lx_`);
**not re-measured by the nightly update**; the learned rows keep their own rule on every door (TP strictly above
SL, stop inside 80% of liquidation — `backtest_report.LEARNED_FAMILIES = ("lx_", "ml_")`, `is_learned`). The
group "Sep 25 Strat · passed old-data test" was removed Sep 28, 2026. No `lx_` key is deployed.

**Guard.** `tests/test_sep25_learned_formulas.py`.

---

## 7. Sep 27 ML — decision-tree models (`ml_`)

**What it is (plain).** For each coin and timeframe, a small machine-learning model looks at 20 price clues
(recent returns, RSI, volatility, distance from averages, candle shape, volume ratio, hour, weekday) and
scores "if I buy (or sell) now, will the target be hit before the stop?". It trades only its most confident
moments. The operator, Sep 27, 2026: *"use machine learning on what's best strategy i want tp higher than sl"*,
choosing "Decision trees".

**Where.**

| piece | file |
|---|---|
| model → directions | `tradingagents/signals_ml.py` (`PREFIX = "ml_"`, `MODEL_FILE = learned/sep27_ml.json.gz`, `spec_for`, `compose`, `dirs_for`, `describe`) |
| clues | `tradingagents/ml_features.py` (`VERSION = 2`, `MAX_WINDOW = 200`, `FEATURES`) |
| trees | `tradingagents/ml_trees.py` (numpy gradient boosting: `N_TREES = 30`, `DEPTH = 3`, `LR = 0.1`, `MIN_LEAF = 40`, `BINS = 32`, `SUBSAMPLE = 0.8`, `SEED = 7`, `L2 = 1.0`; thresholds rounded to 6 significant digits so JSON round-trips exactly) |
| learner | `tradingagents/ml_learner.py` |
| GitHub | `.github/workflows/ml.yml`; land with `python -m tradingagents.learn_collect --ml <run_id> [owner/repo]` |

**Clues** (`FEATURES`, 20, finite windows only): `ret_1, ret_3, ret_6, ret_12, ret_24, ret_48`, `rsi_14`,
`atrpct_14`, `retstd_20`, `range_20`, `range_50`, `dist_sma_20/50/200`, `body`, `upper_wick`, `lower_wick`,
`vol_ratio_20`, `hour`, `dow` (both at the NEXT candle's open). **No funding clue** since VERSION 2 (Sep 28,
2026): the runner never passes funding, so a funding clue read 0 live while the grid read the real rate. A
model of another VERSION or clue count abstains everywhere.

**How it learns** (`ml_learner`): TRAIN (to 150 days; 1d to 690) | VALIDATE 30 | UNSEEN 30 (`LEARN_DAYS` 180,
1d 720). Labels per TRAIN candle: does an entry at the next open hit TP before SL (stop if both in one bar);
unresolved labels at TRAIN's end are dropped (purge). One model per side. Candidates = pair × confidence quantile
(`QUANTILES` 0.98/0.95/0.90/0.80 = the model's top 2/5/10/20% of TRAIN scores) × sides (both/long/short); the
best 12 (`GRADE_TOP`) go through the real engine on VALIDATE and must clear: enough trades, win rate above
break-even, profit > 0, and the **Wilson lower bound** at z ≈ 2.394 (90% shared across 12 tries) above
break-even. Keep up to 3 with different trades; grade on UNSEEN minute-exact, never used to choose.

**The run on file:** run 36486668855, collected Sep 28, 2026 8:21pm: **474 models on 224 coins** (1h 185, 30m
106, 15m 104, 4h 79; none on 1d); sides long 261, both 177, short 36; quantile 0.8: 175, 0.9: 131, 0.95: 116,
0.98: 52. Report: 4,965 coin+timeframe lines, 2,896 "nothing passed the validate-period check", 1,115 "not enough
history".

**Results.** Summed from the file's `learned.unseen` (Dec 14, 2026): **15,566 unseen trades, 6,590 wins (42.3%),
−$229.49; 217 of 474 profitable.** Example #`ml_0G_1h_1` (long only, top 2%, TP 2% / SL 1.2%): validate 8 of 10 won
+$11.96 (Wilson low 42.6% vs break-even 42.5%), unseen 8 of 22 won −$4.34.

**Status.** Group **"Sep 27 ML"** (`GROUPS["sep27ml"]`); not re-measured nightly. Five `ml_` keys were committed
to `STRATEGY_SPECS` on Sep 29, 2026 (`_OPERATORS_V2_SEP29_ML`: ALUMINUM 15m ×3, LEAD 15m, MNT 30m) and armed in
practice in the old main room; they are listed in the settings file today but no coin is switched on.

**Guards.** `tests/test_sep27_ml.py`, `tests/test_the_v2_sep29_ml_deploy_adds_five.py`.

---

## 8. Pro Trader research — group "Oct 21" (`pt_`)

**What it is (plain).** Eight textbook trading ideas from published research (breakouts, momentum, moving-average
crosses …), each with at most 3 knobs set in advance, measured on every coin with a deep history and compared
with random entries. The operator, Oct 20, 2026: *"think of your self as a professional trader, meaning you will
need to research on proven and working indicators out there"*. Survey: `docs/research/2026-10-20-pro-trader-survey.md`.

**Where.** `tradingagents/signals_pro.py` (`FAMILIES`, `variants`, `spec_for`, `parts_of`, `words`, `dirs_for`,
`Ctx` cache of 4 frames), `tradingagents/pro_indicators.py` (fixed-window `sma`, `rolling_std`, `rolling_max/min`,
`atr`, `roc`, `donchian`, `efficiency`, `pct_rank`, `rsi`, `zscore`, `rolling_vwap`, `vol_ratio`, `ema_fixed`;
`MAX_LOOKBACK = 250`), research `pro_search.py`, `pro_report.py`, `pro_checks.py`, `pro_page.py`, store
`pro_store.py`; GitHub `.github/workflows/pro.yml` → `.github/scripts/pro_shard.py` (research) /
`pro_store_shard.py` (store).

**Name grammar.** `pt_<family>_<letter><digit>…` — e.g. `pt_tsm_l0e0s0`; digit 0 = the literature default.
Regex `pt_([a-z]+)_((?:[a-z][0-9])+)(?=_|$)`.

| family | rule (long; short mirrored) | knobs (digit 0 first) | variants | lookback |
|---|---|---|---|---|
| `brk` closing breakout | close above every close of the previous N closes (level) | n bars 20/55; g gate on 200-bar trend yes/no; c calm (20-bar volatility in lowest half of 200) no/yes | 8 | 220 |
| `tsm` time-series momentum | price above where it was each lookback candles ago | l lookbacks (90)/(30)/(30,90)/(30,90,180); e hold/flip; s both/long-only | 16 | 182 |
| `ses` breakout in busy hours | 20-close breakout with 200 trend, only candles closing 12:00-21:00 UTC (eu-us) or 9:30am-4pm New York (us) | w eu-us/us; d weekdays only yes/no | 4 | 201 |
| `sqz` squeeze breakout | within 5 candles after Bollinger bandwidth was in its lowest q of 120, close beyond the k-candle box; once per side per 10 candles | q 0.2/0.1; k 20/10; g gate yes/no | 8 | 211 |
| `abn` big-candle continuation | a candle moving ≥ k × σ of the previous 60 returns, in its direction | k 2.0/1.5/2.5; v volume ≥ 1.5× no/yes | 6 | 62 |
| `ma` MA crossover | fast SMA crosses slow | p 50/200, 20/100, 10/50; e flip/hold | 6 | 201 |
| `pull` pullback in trend | trend up over T candles and RSI(2) ≤ x → long (event) | x 10/5; t 200/100 | 4 | 202 |
| `vwm` volume-weighted momentum | sign of the volume-weighted sum of the last n returns | n 100/50/200; e hold/flip | 6 | 202 |
| `rand` luck baseline | a seeded coin flip on 1% or 3% of candles (hash of seed, time, close) | s 0/1/2; r 0.01/0.03 | 6 | 1 |

**Total 64 settings (58 strategies + 6 random).** Stop/target pairs are per timeframe (`BARRIERS_PCT`, stop/target
%, chosen to pay 2:1 after ~0.23% round trip): 15m (0.4,1.5) (0.4,2.0) (0.6,2.0) (0.6,2.5) (0.8,2.5) (1.0,3.0); 30m
(0.5,2.0) … (1.5,5.0); 1h (0.7,2.5) … (3.0,8.0); 4h (1.0,3.0) … (3.0,8.0); 1d (1.5,5) (2,6) (2.5,8) (3,10). No family
reads funding (the runner does not pass it).

**Results (CLAUDE.md "The Pro Trader research").** Whole market (1,045 of 1,049 coins, 1,227,441 combinations,
2,255 picks, each chosen on older days and judged on 120 unseen days): **−$51,811.98 over 220,977 unseen trades
(−$0.23 a trade), random entries −$0.22**; every family lost; 2 rows passed every check (#B8SNWZCU TQQQX 30m MA
10/50, #VDVM7YXQ AWE 15m squeeze) while 3 of 1,900 random picks passed the money checks — what luck produces.
Pages: pilot https://claude.ai/artifact/4j3qJsqWRnBqATYoenNksj, market
https://claude.ai/artifact/Ux8QUuwhhW5GcoF4W9yJVe.

**Status.** The 58 settings (never `pt_rand`) on every coin and timeframe were stored as group **"Oct 21"**
(`GROUPS["oct21"]`, partial indexes `rows_pt_*`): first run Oct 20-21, 2026, 1,061,323 rows into the pair files,
**792,271 listed** (the rest fail 2:1 on their own fees). `learned/oct21_report.json`: 5,225 coin+timeframe
lines, 44 "no setting traded". Not re-measured nightly; nothing switched on. Commands: `python -m
tradingagents.pro_search dispatch "<label>" [--coins A,B] [--store]`, `collect`, `redo`; `python -m
tradingagents.pro_store collect`.

**Guards.** `tests/test_pro_strategies.py` (every setting at exactly its declared lookback), `test_pro_indicators.py`,
`test_pro_checks.py`, `test_pro_report.py`, `test_pro_page.py`, `test_pro_shard.py`, `test_pro_store.py`.

---

## 9. Confluence research — group "Oct 22" (`cq_`)

**What it is (plain).** A search for each coin and timeframe for an entry made of one "trigger" (when to buy)
plus one or two "confirmations" from different families (only if …), aiming for at least 2:1 reward after fees.
The operator, Oct 21, 2026: *"I want you to reasearch confluence for each coins and each time frame, my goal is
2:1R"*. Prompts: `research/cq/prompts.md`; spec `docs/superpowers/specs/2026-10-21-confluence-research-design.md`.

**Where.** `tradingagents/signals_cq.py` (blocks, grammar, entry rules, `entries_for`, `random_entries`,
`neighbours`, `dirs_for`), search `cq_core.py` / `cq_search.py`, first check `cq_report.py`, store `cq_store.py`;
GitHub `.github/workflows/cq.yml` → `.github/scripts/cq_shard.py` (search) / `cq_store_shard.py` (store).

**Name grammar.** `cq_<trigger code>[-<confirm code>[-<confirm code>]]`, each code = 2 letters + one digit per
knob, confirmations sorted (one combination = one name). Example `cq_fl00-ev-vs1`: a flag, only while EMA9 >
EMA21 and price is on the trade's side of New York's VWAP.

**The blocks** (`BLOCKS`):

| code | role / family | rule | knobs (digit 0 first) |
|---|---|---|---|
| `fl` | trigger / structure | flag: a pole ≥ k×ATR14 within 8 candles, then a 3..F candle pause giving back ≤ half, bought on the close beyond the pause (event) | pole 3.0/2.0; flag 10/6 |
| `sb` | trigger / time | session break: after a session's first hour, a close beyond the session's high/low so far | session utc/london/ny; first-only yes/no (intraday only) |
| `ec` | trigger / trend | EMA cross (fixed-window EMAs) | 9/21, 20/50 |
| `pb` | trigger / structure | pullback: above SMA50, dip to the level (UTC VWAP or EMA21) or 0.25 ATR past it, close back above | level vwap/ema21; depth 0/0.25 |
| `sq` | trigger / volatility | squeeze release: Bollinger(20,2) inside Keltner(20,1.5 ATR20) for n candles, then a close outside the bands | n 3/6 |
| `ev` | confirm / trend | EMA9 on the trade's side of EMA21 | — |
| `vs` | confirm / volume | close on the trade's side of the session VWAP (20-candle rolling VWAP on 4h/1d) | utc/ny |
| `ht` | confirm / trend | close on the trade's side of the N-candle SMA | 240/120 |
| `vo` | confirm / volume | volume ≥ m × the previous 20 | 1.5/2.0 |
| `rs` | confirm / momentum | RSI(14) above x (short: below 100−x) | 50/55 |
| `kp` | confirm / structure | within d×ATR14 of a key price (yesterday's H/L/C, today's open, VWAP, a round number) | 0.5/1.0 |
| `tr` | confirm / volatility | 20-candle Kaufman efficiency ≥ e | 0.3/0.4 |
| `ex` | whole / existing | one of the 55 frozen confluence setups (`EXISTING`, `cq_ex00`…`cq_ex54`) | — |
| `rn` | whole / random | seeded coin flip on 1% or 3% of candles (`RANDOM_SEEDS = 560`) | seed 0-9999; rate |

**Two entry rules on every name** (inside the signal, so the runner skips the same candles): no entry from 30
minutes before to 30 minutes after a US CPI, FOMC or jobs release (`research/cq/us_news.json`, Oct 01, 2023 -
Dec 31, 2026; **outside that span, or with the file unreadable, no entry at all**), and no weekend (UTC) entry on
a candle with volume under its 20-candle average (`QUIET_RATIO = 1.0`).

**Space per coin+timeframe** (`entries_for`, counted Dec 14, 2026): crypto 15m/30m/1h **1,168** (1,116
combinations + 52 existing); stock tokens and indices intraday 738 (New York session only); 4h/1d **600** (no
session break, one VWAP). The 3 funding-reading setups (`cf_fundfade*`) are left out because the runner never
passes funding.

**Results.** Search (`cq_core`): seeded rounds of up to 500 candidates, scored by the Wilson low end of TUNING
win rate (20+ trades), picked on CHECK days, TEST days never read. All coins (Oct 22, 2026): 4,221 coin+timeframes
searched, 28,717,380 candidates + 3,156,820 random; **first check +0.033R a trade before fees vs random, 90% range
−0.079R to +0.146R over 67 coins → stop**; Prompt 2's check: search beat random on 23 of 226, random beat search on
24 → stop. Recorded in `docs/research/graveyard.md`. Pages: https://claude.ai/artifact/LjdTJfkfFUKk3Lxw3QT9Nk.

**Status.** Every pick of the all-coins page stored as Backtest v2 rows at its own stop/target, group **"Oct 22"**
(`GROUPS["oct22"]`, partial indexes `rows_cq_*`): run Oct 22, 2026 6:32pm, 12,090 rows of 12,861 picks, **11,934
listed** on 3,357 coin+timeframes of 856 coins; 771 picks with no row (400 all-refused by the runner's checks, 371
no signal). `learned/oct22_report.json`: 3,457 lines, 476 with `missing`. Not re-measured nightly; nothing
switched on. Commands: `python -m tradingagents.cq_search dispatch|redo|collect|progress`, `python -m
tradingagents.cq_report <state>…`, `python -m tradingagents.cq_store plan|collect`.

**Guards.** `tests/test_cq_signals.py` (incl. "cf_fundfade* would trade in the backtest and abstain live"),
`test_cq_core.py`, `test_cq_search.py`, `test_cq_shard.py`, `test_cq_report.py`, `test_cq_store.py`.

---

## 10. Crypto-Predictor switches (`cp_`)

**What it is (plain).** The operator's other app (github.com/jeremydevera/Crypto-Predictor-Web) has seven entry
rules, each with on/off switches. This family ports the seven rules from that app's live server code and tries
every combination of their main switches, closed by this app's stop/target grid. Oct 19, 2026: *"use the
strategy and switches and come up with best combination for all coins"*.

**Where.** `tradingagents/signals_cpw.py` (`NAMES`, `SWITCHES`, `variants`, `spec_for`, `dirs_for`, 4-frame cache),
`tradingagents/cpw_rules.py` (per strategy `raw_<s>` = facts no switch changes, `decide_<s>` = the decision for one
switch setting; `dedup_4h`; `Htf` bigger-timeframe candles), `tradingagents/cpw_indicators.py` (the app's
indicators), search `cpw_search.py`, report `cpw_report.py`; GitHub `.github/workflows/cpw.yml` →
`.github/scripts/cpw_shard.py`.

**Name grammar.** `cp_<strategy>_<letter><digit>…`; digit 0 = the app's own preset. `cp_ecb_s0v0o0f0h0r0` is Elite
Context Breakout exactly as the app ships it.

| code | strategy | switches (digit 0 = app preset) | variants | preset gates (from `cpw_rules` docstrings) |
|---|---|---|---|---|
| `ecb` | Elite Context Breakout | session on/off; vol medium/any/high; ob on/off; fvg off/on; htfema off/on; retest off/on | 96 | min quality 4 |
| `err` | Elite Retest Reversal | session; ob; agrade off/on; htfema50 off/on; stoch off/on; maxbars off/on | 64 | min quality 6, volatility medium |
| `br` | Breakout Retest | model retest_confirm/retest_hold/breakout_close; htf; adx; volume; retest | 48 | min quality 5, strong close 50%, ATR buffer 0.2, min ATR 0.4%, max range 3 ATR, ADX 25 |
| `cm` | Confirmation Model | sweep; fvg; cisdretest off/on; ob off/on; volume off/on; session off/on | 64 | newest passing setup in the last 24 bars (1h; 32 on 15m, 12 on 4h, 6 on 1d), min quality 4 |
| `fg` | FluxGate Dual Engine | session; adx; structure; momentum; volume; htf; minq 0/5 | 128 | engine 48/64, ADX 22, session 08-12 UTC, volume 1.5× and rising |
| `st` | Supertrend + RelVol | flip; relvol; htf; adx; impulse off/on; di off/on | 64 | ATR 10×3, relvol ≥ 1.5×, bigger EMA200, ADX ≥ 22, min confluence 2, min quality 5 |
| `bb` | BB Stoch S/D | zone; reject; stochx; revcandle; maxadx; htf200 off/on | 64 | Bollinger 20/2, Stoch 14/3/3 20/80, supply/demand zones over 80 bars, min quality 5 and ≥ 4 agreeing signals |

**Total 528 settings.** Kept from the app: every threshold, the quality score (average quality of agreeing signals +
count − 1, capped at 8), the chart pattern that adds its own signal (quality 4), "best of buy and sell by quality, buy on
a tie", and the 4-hour repeat block (one signal per coin/timeframe/strategy/side per 4 h). **Four named differences**:
bigger-timeframe candles are built from what had happened at each close (the app's browser backtest read a later
close — look-ahead); a bigger average lacking history counts as agreeing; indicators run over the whole frame (the
app used 199 bars, so its EMA200 could never be on); untouched settings stay at the app's per-strategy preset.

**Results (CLAUDE.md "The Crypto-Predictor switch search").** Search Oct 19, 2026 10:12pm, check run 11:29pm: 1,044 of
1,048 coins, 5,220 coin-timeframes, 56,282,436 combinations that traded, 163 winners checked trade by trade (175,930
trades). Best: BB Stoch S/D 1h #KWU8TKFD (only "close back inside the band" and "bigger chart's 200-average" on) TP 8%
/ SL 3%: +$944.34 over 3,995 trades on 306 coins, 32.2% won. Winners win rarely (30-45%; 63% Confirmation Model 1d);
FluxGate's minimum quality 5 instead of 0 added +$771 to +$2,362 on 15m-4h in 64 of 64 pairs; the app's own presets
lost on most rules (FluxGate 30m −$2,498.44). Page https://claude.ai/artifact/MPT37PzcrgjsF8fYpXXqLC.

**Status.** Research only — **never landed in Stored strategies** and never switched on. Commands: `python -m
tradingagents.cpw_search dispatch`, `cpw_search.collect()`, `cpw_report.choose()`, `dispatch(configs=...,
state_name="check.json")`.

**Guards.** `tests/test_cpw_strategies.py` (every per-bar reading on frames cut at 11 points equals the whole frame — a
planted peek was caught in 7 of 7 strategies), `test_cpw_search.py`, `test_cpw_check_run.py`, `test_cpw_report.py`.

---

## 11. `strategies.py` — the old SPX bot's exposure strategies

**What it is.** Not part of the grid or the runner. `tradingagents/strategies.py` is the registry of the early
single-instrument bot (`spx_bot.py`): seven LONG-ONLY strategies that differ in how much exposure they carry, written
after a 51,192-combination study on SPX500 found entry signals carried no information (shuffled signals p = 0.467).

| key | kind | rule | defaults |
|---|---|---|---|
| `barrier_harvest` | bracket | always long; limit-sell each +2% pop, rebuy next bar; stop −10% | TP 2%, SL 10% |
| `buy_hold` | position | enter once, never exit (the benchmark) | — |
| `trend_filter` | position | long while close > SMA(200), flat below | 200 |
| `trend50` | position | long while close > SMA(50), built for 4h | 50 |
| `session_long` | position | hold only 13:00-20:00 UTC | 13 / 20 |
| `ladder_dca` | position | scale in over 8 steps, 288 bars apart | 8 / 288 |
| `vol_target` | position | exposure = target vol / recent vol, capped at 100% | 288 bars, 0.05% |

`ORDER`, `positions_for`, `exposure_series`, `backtest` (uses `futures_backtest`), `compare` (vs buy & hold, same
leverage/fees), timeframe helpers (`TIMEFRAMES` Min1…Day1, `poll_seconds_for`, `timeframe_fit`, `strategies_for`,
`wants_long`, `gate_reason`). Used only by `spx_bot.py` and `tests/test_strategies.py`, `tests/test_spx_bot.py`.
**Status: legacy**, not in any room or store.

---

## 12. Other strategy families measured outside the grid (pointers)

These use different engines and are documented in the Backtest v3 / v4 chapters; listed here so the catalog is
complete.

| family | where | what | count | known result |
|---|---|---|---|---|
| Backtest v3 families | `v3_families.py`, `v3_filters.py` | `v3_trend` (n 20/50/100 days, 1d & 4h), `v3_breakout` (N 20/50, 1d), `v3_strength` (top K 3/5 by Monday rank, 1d), `v3_snap` (k 1.5/2.0, 1h & 4h); filters btc_mood, busy_hours, funding_side, funding_minutes; post-only limit entry, trailing stops | 63 combinations | cheap-coin trend: +$0.17-$0.24 a trade at $5 risk, 90% range touches zero (`docs/research/2026-11-17-best-strategy-from-v2-v3-v4.md`) |
| Skill strategies: backtesting-trading-strategies | `skill_bt.py`, `vendor/btstrat/strategies.py` | sma_crossover, ema_crossover, rsi_reversal, macd, bollinger_bands, breakout, mean_reversion, momentum × 3 settings × 2 stops (1.5%, 3%); chosen on older 70% (`SPLIT = 0.7`) | 48 measured a coin-timeframe, best 3 kept (15,933 pinned picks, `research/v4/bt_pinned.json`) | in Backtest v4; lost on unseen days (−$1.10 a trade, Nov 05, 2026) |
| Skill strategies: technical-analysis + backtesting-frameworks | `skill_ta.py` | ta_wyckoff_spring, ta_rsi_divergence, ta_structure_break, ta_vwap_reversion, ta_ma_filtered_cross, ta_ma_pullback, bf_momentum × 3 settings × 2 stops, target 2× stop (`TARGET_R`) | 42 a coin-timeframe | 226,380 strategies: −$1.21 a trade on unseen days (Nov 05, 2026) |
| Reviewed GitHub repos | `tradingagents/gh_strats/` (5 batches), `gh_results.py` | 48 names (47 repo strategies + `gh_random`, the luck bar), prefix `gh_`, run in the v4 skill engine; 49 repos named in `NOT_PORTED` | 48 | all 48 lose: 10,977,658 trades, −$9,088,185.96, −$0.83 a trade (`knowledge/github-repos/RESULTS.md`, Nov 18, 2026) |
| Skill rooms (practice, live) | `v4_follow.py`, `v4_picker.py` | the three rooms #D7EN8BNV, #RSS7CUKH, #7T3VJU82 follow Forecast v4 rule sets over Backtest v4 skill strategies | — | see Forecast v4 / skill rooms chapter |

---

## 13. How Stored strategies groups the families (`rows_index.GROUPS`)

`tradingagents/rows_index.py` (line ~3019). A group is a RANGE on the signal name (`[cf_, cf\`)`), never a LIKE, so
SQLite can use indexes; "Classic" is everything in NO named group.

| group key | label | prefixes | what it holds | re-measured nightly? |
|---|---|---|---|---|
| `classic` | Classic | (not any below) | the 75 rules: original 7 + `signals_ext` 15 + `signals_ext2` 53 | yes |
| `preset` | Preset Confluence | `cf_`, `cx_` | 45 confluence + 10 cascades | yes (partial index per order) |
| `sep25` | Sep 25 Strat | `lx_` | learned formulas | no |
| `sep27ml` | Sep 27 ML | `ml_` | decision-tree models | no |
| `oct21` | Oct 21 | `pt_` | Pro Trader settings (never `pt_rand`) | no |
| `oct22` | Oct 22 | `cq_` | confluence research picks (never `cq_rn…`) | no |

`cp_` has no group: none of its rows was ever landed. If any were, they would fall into "Classic" (section 17).
A family's rows never date a pair's "newest backtest" (RCA-2026-10-21-A): the list files only the nightly grid's rows
dated at the pair's watermark (`rows_index._from_newest`).

---

## 14. Who trades what today

Evidence read Dec 14, 2026:

* `~/.tradingagents/auto_trade.json` (the base folder, room `main` = #09439DC2, last written Oct 14, 2026): 285
  strategy keys in `strategies`, 72 of them with `strategy_books` `["paper"]` (62 classic, 5 `cf_`, 5 `ml_`), but
  **every `strategy_coins` list is empty, `coins` is `[]` and `enabled` is false** — nothing can open.
* `~/.tradingagents/profiles/*/auto_trade.json` (16 rooms): **0** slots with any book.
* `profiles.py`: the ten older rooms are `retired` (`OFF_NOV11`) and #09439DC2 too (`MAIN_OFF = True`), Nov 11, 2026.
* `auto_trader._COMMITTED_KEYS`: 534 keys (494 classic, 28 `cf_`, 7 `cx_`, 5 `ml_`; no `lx_`, `pt_`, `cq_`, `cp_`).
* The only rooms with tabs are the skill rooms, which trade Backtest v4 skill strategies through the v4 follower, in
  practice only, with no runner.

**Formerly deployed** (from `docs/STRATEGIES.md`, Sep 21, 2026, MEXC era, practice book): 120 rows, 16 formulas, 13
coins — stoch14 24, willr14 24, prank 19, bb20 10, zscore20 10, ibs 6, macddiv 6, vwaprev 5, cci20 4, keltner 4,
cf_soup1 2, fade15 2, cx_veto 1, killzone 1, ote 1, eqraid 1; FASTSTOCK carried 54. The room era (Sep 29 - Nov 11,
2026) switched nightly-grid rows on and off automatically through the watcher; to Oct 06, 2026 six rooms lost
$889.10 on 4,375 practice trades.

---

## 15. Results across all families, side by side

| family | measured | unseen / judged result | vs random | source |
|---|---|---|---|---|
| Nightly grid (v2) | 3.8M rows, Oct 20, 2026 walk-forward | about $0.00 a trade before fees, $0.23 fee; no "pick past winners" rule held forward | — | memory "fees are the whole loss"; `docs/research/2026-10-22-why-the-system-does-not-profit.md` |
| Nightly grid (v2), 8 ways of choosing | 12,527,659 rows, Nov 05, 2026 | every way lost on the newest 15 days; least bad: lowest cost/target (15m −$0.171 a trade vs average −$0.232) | — | CLAUDE.md "Strategies for every coin" |
| `lx_` Sep 25 Strat | 5,020 formulas | −$20,162.67 over 165,661 unseen trades (36.8% won), 1,928 profitable | — | `learned/sep25.json` |
| `ml_` Sep 27 ML | 474 models | −$229.49 over 15,566 unseen trades (42.3% won), 217 profitable | — | `learned/sep27_ml.json.gz` |
| `cp_` Crypto-Predictor | 56,282,436 combos | best #KWU8TKFD +$944.34 / 3,995 trades (picked, not a held-out test) | — | CLAUDE.md |
| `pt_` Pro Trader | 2,255 picks, 120 unseen days | −$0.23 a trade | random −$0.22 | CLAUDE.md |
| `cq_` confluence | 4,221 coin+tf | +0.033R before fees, range crosses zero | = random | `docs/research/graveyard.md` |
| `gh_` GitHub repos | 48 strategies | −$0.83 a trade | random −$0.65 | `knowledge/github-repos/RESULTS.md` |
| v3 cheap-coin trend | 24 months | +$0.17-$0.24 a trade, range touches zero | beats 98-100% of 200 random runs on 4h | `docs/research/2026-11-17-…` |

---

## 16. The guards (tests) that hold the catalog together

| test file | what it holds |
|---|---|
| `tests/test_signals_ext.py` | the 15 classics |
| `tests/test_signals_ext2.py` | shape, **no look-ahead**, actually fires, short series never raise, missing streams abstain, dispatcher routes every signal, `signal_for` reaches both registries, **no name collisions across registries**, report list carries all |
| `tests/test_signals_conf.py`, `test_signals_conf4.py` | the 15 setups × 3 levels; funding as a real input |
| `tests/test_signals_cascade.py` | the 10 cascades |
| `tests/test_auto_trader.py::test_backtest_dirs_match_the_live_signal` | backtest and live compute the same side |
| `tests/test_an_underscored_signal_keeps_its_id.py` | names read by their grammar (RCA-2026-09-24-G) |
| `tests/test_add_signals_without_remeasuring.py` | adding a signal measures only the new one |
| `tests/test_strategy_group_filter.py`, `test_signal_filter_index.py` | the groups and their indexes |
| `tests/test_strategy_keys_match_every_generated_block.py` | generated deploy keys |
| `tests/test_sep25_learned_formulas.py`, `test_sep27_ml.py` | learned families |
| `tests/test_pro_*.py`, `test_cq_*.py`, `test_cpw_*.py` | research families |
| `tests/test_strategies.py` | `strategies.py` |

---

## 17. Open questions / things that looked wrong

1. **`cf_fundfade` (and its `_l1`/`_l2`) cannot trade live.** The nightly shard passes the funding history to every
   rule (`sweep_shard.py` lines ~663 and ~938), but the runner calls `signal_for` without `funding`
   (`auto_trader.py` line ~6997), so these three rules trade in Stored strategies and abstain if switched on. The cq
   research and the ML clues already excluded funding for exactly this reason; the nightly grid did not.
2. **`stoch14` and `willr14` are one rule** (R = K − 100; 1,487 of 1,487 FASTSTOCK 1h bars agreed, Sep 21, 2026). Both
   are measured every night, doubling those rows in the store; 24 deployed pairs once staked $10 per idea.
3. **`bb20` and `bbbreak`** are exact opposites, as are `mom15`/`fade15` — fine as a design, but worth knowing when
   counting "independent" ideas: 130 names hold fewer distinct ideas.
4. **`cx_lvl`'s level-2 branch is dead code**: level 2 and level 1 both return the soup1 side whenever level 1
   agrees, so the rule is simply "soup1 when level 1 agrees or mom agrees"; `level2_hits` is computed for nothing.
5. **`cx_esc`'s docstring says "behind the 200-bar trend"**, but its gate is `_level1`, which also requires an
   engulfing candle in the last 3 — stricter than the words.
6. **The `signals_conf` module docstring** says "Each of the ten is registered three times" and the `_mom` docstring
   mentions the BTC study's 30-day gate — the file now has fifteen setups (it says so in its first line).
7. **`trend50` signals on every bar** (always long or short); with re-entry on, it is in a trade almost all the time —
   unlike the rest of the grid, which signals on events.
8. **`gapfade` almost never fires on perpetuals** (an open equals the previous close on 8,757 of 8,759 BTC 1h bars), so
   its rows are near-empty everywhere.
9. **`docs/STRATEGIES.md` is out of date**: written Sep 21, 2026 on MEXC (socket `wss://contract.mexc.com`, "a stop
   further than 3.6% is refused"), it lists 16 deployed formulas; today nothing is armed and the app trades on Gate.
10. **`cp_` rows would land in "Classic"** if they were ever stored: `GROUP_PREFIXES` has no entry for `cp_`.
11. **`signal_for`'s `mom15_`/`fade15_` branches read `STRATEGY_SPECS[key]["threshold"]`** with square brackets — a
    deployed key without a `threshold` would raise instead of abstaining (`mom6` uses `.get`).
12. **`sig_rsi14` (live, last bar) loops over the whole close list** each call while `_dirs_for_backtest` has its own
    every-bar copy — two implementations of one rule, held equal only by the cross-check test.
13. **The base settings file still lists 72 practice-armed keys** with empty coin lists in a room that is OFF; harmless
    today, but a future "switch #09439DC2 back on" would revive September's keys.
14. **The learned files are committed in the repo** (`tradingagents/learned/sep25.json` 6.3 MB, `sep27_ml.json.gz`
    1.2 MB) and re-read by mtime; a `git pull` that rewrites them changes live signals of any `lx_`/`ml_` key without a
    restart (by design, but worth knowing).
