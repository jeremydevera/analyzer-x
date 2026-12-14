# 03 — The backtest engine (Backtest v1 and v2) and trading costs

Written Dec 14, 2026 from the code at commit `5ac57fe0` (read-only review). Every number below was
read from the code or measured on this PC's store that day unless it is marked as quoted from
CLAUDE.md, docs/ or a commit/RCA.

## In one minute

A **backtest** replays a trading rule over old candles and books every trade it would have made, with
what it would have cost. This app has one engine for that, `auto_trader.backtest_strategy`, and two
stores of results built with it:

* **Backtest v1** — each timeframe's own candles; when one candle touched both the "I won" price
  (TP) and the "I was wrong" price (SL), the rule books the loss. It was the MEXC-era store; since the
  move to Gate on Oct 10, 2026 3:56am its whole folder sits in
  `~/.tradingagents/archive-mexc-2026-10-10-0356/` and the live v1 store is empty (0 pair files,
  a 36 KB `rows.db`). **v1 is retired.**
* **Backtest v2** — the same rules on the same timeframes, but a candle that touched TP or SL is
  settled **minute by minute** (the first price touched wins). On Gate it also pays **the recorded
  order book of the trade's own minute** on the way in and out, refuses the trades practice would
  refuse (cost too high, price already ran away, a stock token's dead candle), buys at practice's
  price (the recorded best ask/bid) and re-enters the way practice does. It is measured every night
  on GitHub's 60 machines and stored in `~/.tradingagents/v2/` (5,262 pair files and a 7.8 GB
  `rows.db` on Dec 14, 2026). **v2 is live** — it feeds Stored strategies and the rooms.

The grid is **5 timeframes x 130 signals (136 with the three momentum rules' three thresholds each)
x 110 TP/SL pairs per timeframe x sizings** — 14,960 combinations per coin-timeframe per sizing.
v1 measured both sizings (flat and the 1-1-2-2-4-4-8 martingale ladder), v2 keeps flat only and
keeps only rows whose target beats the stop and pays **2:1 after fees**.

Every trade pays **three costs**: Gate's 0.075% taker fee each way, the buy-sell gap (spread plus the
walk down the book for $100) of its own entry and exit minute, and funding for the hours held. The
per-minute costs come from two recordings: Gate's published hourly order-book archive replayed by the
daily `costs.yml` GitHub job (`book_history` → `cost_store`, release assets per coin per month), and
the app's own live book recorded every minute on this PC (`app_books`, published to GitHub every hour
and every day), which wins wherever both exist. A minute with no reading pays the coin's usual flat
cost and is counted (`cost_unmeasured`).

A row's id is 8 characters of a blake2s hash of `coin|tf|signal|threshold|sl|tp|sizing` (+ `|plan` +
`|res=1m` for v2) — `backtest_report.row_code`.

## Contents

1. [The stores: V1, V2, V3, V4 and their folders](#1-the-stores-v1-v2-v3-v4-and-their-folders)
2. [The engine: `auto_trader.backtest_strategy`](#2-the-engine-auto_traderbacktest_strategy)
3. [Backtest v1 vs Backtest v2](#3-backtest-v1-vs-backtest-v2)
4. [Every cost the engine charges](#4-every-cost-the-engine-charges)
5. [Practice's refusals inside the backtest (gate_blocked, chase_skip, closed_skip)](#5-practices-refusals-inside-the-backtest)
6. [The grid: timeframes, signals, TP/SL pairs, sizings — with counts](#6-the-grid-timeframes-signals-tpsl-pairs-sizings)
7. [The signal registry (all 130)](#7-the-signal-registry-all-130)
8. [What a row holds, and what a store keeps (TP > SL, 2:1 after fees, flat only)](#8-what-a-row-holds-and-what-a-store-keeps)
9. [How a row id is made](#9-how-a-row-id-is-made)
10. [Where the measuring runs: GitHub shard, local sweep, UPDATE THIS BACKTEST](#10-where-the-measuring-runs)
11. [Reading rows back: trade lists and "last N days" windows](#11-reading-rows-back-trade-lists-and-last-n-days-windows)
12. [Per-minute costs: recorded, published, read](#12-per-minute-costs-recorded-published-read)
13. [Smaller modules: fast_grid, capacity, daily_grid, futures_backtest, funding_carry, strategy_report, report_template](#13-smaller-modules)
14. [Routes, commands, workflows and schedules](#14-routes-commands-workflows-and-schedules)
15. [Guard tests](#15-guard-tests)
16. [Open questions / things that looked wrong](#16-open-questions--things-that-looked-wrong)

---

## 1. The stores: V1, V2, V3, V4 and their folders

**What it is.** One file, `tradingagents/stores.py`, knows every folder a backtest store uses, so a job
for one store can never write another's.

`Store(name, home, candles, rows_db, parquet, fine_tf, download_kind, backtest_kind)`; `env_for()` gives
the environment a job process needs (`TRADINGAGENTS_SWEEP_HOME`, `TRADINGAGENTS_CANDLES`, `TA_ROWS_DB`,
`TRADINGAGENTS_PARQUET`, `TRADINGAGENTS_FINE_TF`). `for_kind(kind)` maps a job kind ending `_v2` to V2,
`_v3` to V3, anything else to V1. `~/.tradingagents` is a junction to `G:\tradingagents-home`.

| store | home | rows index | `fine_tf` (= the row's `res`) | what it is | status Dec 14, 2026 |
|---|---|---|---|---|---|
| V1 | `~/.tradingagents/backtest` | `backtest/rows.db` | `""` | candle-rule exits, year-deep, both sizings | **empty** — moved to `archive-mexc-2026-10-10-0356/` at the Gate cutover |
| V2 | `~/.tradingagents/v2` | `v2/rows.db` (7.8 GB) | `"1m"` | minute-exact exits, recorded-book costs, 30-day window | **live**, 5,262 pair files; last measured Dec 03, 2026 10:00am (BTC-1h), nightly run dispatched Dec 14, 2026 9:34am |
| V3 | `~/.tradingagents/v3` | `v3/rows.db` | `"v3"` | waiting-order research engine (another doc) | research; no job runs with `V3.env_for()` (fence comment in `stores.py`) |
| V4 | `~/.tradingagents/v4` | `v4/rows.db` | `"skill"` | the Claude-skills strategies, a built file (another doc) | live, read-only file |

`tfs` property: what a DOWNLOAD fetches in the store — `("1m",)` for v2, the five frames otherwise.

Inside a sweep home (`market_sweep.py` header): `candles/<SYM>-<tf>.json` (cached bars), `state/<COIN>-<tf>.json`
(per-combination resume state + `__last_ms__` watermark + `__version__` e.g. `signals130-th3`),
`rows/<COIN>-<tf>.json` (the pair file: every row of that coin-timeframe), `costs/<SYM>.json` (fee,
liquidation distance, funding list, charged slippage and its readings — what a trade-list click reads so
it never calls the exchange), `progress.json`, `sweep.pid`, `workers/`, `manifest.json`.

Leftovers seen in `v2/`: `rows.before-rebuild.db` (7.6 GB, Dec 02, 2026), `rows.rebuild.db.BAD-oct21`
(343 MB), `backup-before-2to1/` (the pair files as they were before Oct 27, 2026's 2:1 cut).

---

## 2. The engine: `auto_trader.backtest_strategy`

**In plain words.** You give it a strategy's per-candle signals (long / short / nothing), the candles,
the TP and SL, the stake, and the costs. It walks forward: on a signal candle it buys at the next
candle's open (or at practice's recorded price), then looks at each later candle for the first one that
reaches TP, SL or liquidation, books the trade with its costs, and carries on.

**Where.** `tradingagents/auto_trader.py:backtest_strategy` (line ~4306), helpers in the same file:
`settle_in_minutes` (~4241), `entry_refusal` (~3509), `minute_verdict` (~3442), `cost_verdict` (~3394),
`closed_market` (~3484), `book_fill_price` (~3553), `chase_ok` (~2870), `taker_fee` (~2885),
`fee_floor` / `maker_fee_floor` (~2698), `ladder_margin` (~5895), `_dirs_for_backtest` (~4070, the
per-bar signal), `funding_day_at`.

**Signature (defaults matter):**

```
backtest_strategy(key, df, base_margin=10.0, fee=0.0002, slippage=0.0003, sizing="martingale",
                  dirs=None, tp=None, sl=None, leverage=None, liq_move_pct=None, funding=None,
                  keep_log=True, resume=None, start_at=0, slices=None, sig_idx=None,
                  fine=None, recent_from_ms=None, recent_windows=None, reenter=False,
                  book=None, book_hold_s=None, keep=None, closed_skip=False)
```

Every measuring caller passes `fee=taker_fee(sym)`, `slippage=<the coin's charged slippage>`,
`sizing=` explicitly, `funding=fx.funding_history(sym)` and `liq_move_pct=fx.liquidation_move_pct(sym, 20)`.

**Step by step (single exit):**

1. Signals: `dirs` (one of +1 / -1 / 0 per candle) from `_dirs_for_backtest(key, ...)`, unless passed in.
   Only signal candles are visited (`numpy.flatnonzero`), never every candle.
2. Entry on signal candle `i`: if `book` is given (v2 on Gate) the runner's checks are asked at the
   entry minute (`entry_refusal`, section 5) — a refusal skips the signal and is counted. Otherwise,
   or when let in: stake = `base_margin` (flat) or `base_margin x LADDER[step]` (martingale, ladder
   `(1, 1, 2, 2, 4, 4, 8)`, step resets on a win). Entry price = next candle's open — or, with a
   fresh recorded book (≤ 59 s old), **the best ask for a long / best bid for a short**
   (`book_fill_price`). Notional = margin x `LEVERAGE` (20).
3. Barriers: `tp_px = entry x (1 + side x tp)`, `sl_px = entry x (1 - side x sl)`, `liq_px =
   entry x (1 - side x liq)` only when the exchange's liquidation distance is known (never guessed).
4. Walk candles from the entry candle on. A candle that touches none: next. One that touches:
   * **v2 (`fine` given):** `settle_in_minutes` walks that candle's minutes in order; the first minute
     touching TP / SL / liquidation decides, its time becomes the exit time; both TP and SL in one
     minute = SL, counted in `unclear`. A candle with no minutes under it, or whose minutes touch
     nothing ("NONE"), falls back to the candle rule.
   * **Candle rule (v1 and fallback):** liquidation first only when it is nearer than the stop; else SL
     before TP ("worst case inside one bar"). TP / SL fill exactly at the barrier.
   * A trade still open at the last candle is marked to market (`why = END`) — or, with `resume`,
     carried to the next refresh.
5. Money: without a book `pnl = (out - 2 x (fee + slippage)) x notional`; with a book
   `pnl = (out - 2 x taker - cost_in - cost_out) x notional` where `cost_in` is the entry minute's walk
   (0 when the entry price already was the best ask/bid) and `cost_out` the **exit minute's** other side
   (sell side for a long). Plus funding (section 4). A liquidation books exactly `-margin`.
6. Bookkeeping per trade: wins (pnl > 0), profit, worst trade, equity/peak/max drawdown, month map
   (by exit candle), liquidation count, funding total, **worst losing run** (sum and length), the
   `recent` (15-day) and `recents` (1-4 day) counts by exit time, and `rt_sum` (what it really paid).
7. Next search starts at the exit candle + 1 (v1), or **at the exit candle itself** when `reenter=True`
   (v2: a trade that closed inside a candle frees that candle's signal, as the runner does).

**Returns:** `trades, wins, losses, profit, worst_trade, max_dd, monthly, months_green, months_total,
worst_month, liqs, funding_total, unclear, worst_streak, worst_streak_len, bars, days, log, state`
plus `recent` / `recents` when asked, plus `gate_blocked, cost_unmeasured, chase_skip, rt_paid
(% of position), closed_skip` when a book was given. `state` is the resume point (rung, totals, month
map, an open position) for continuing a measurement over new bars only.

**Slices** (`slices=[(weight, tp, sl), ...]`, `backtest_report.SLICE_PLANS`: "half 1x/3x", "70/30 1x/3x",
"thirds 1x/2x/4x"): one position, several exits, shared liquidation. Refused together with `fine=` or
`resume=`. Only the old v1 page path (`run_grid(plans=...)`) uses it.

**Guards:** `tests/test_minute_exact_exits.py` (200-hour parity, `fine=None` byte-identical),
`test_backtest_pays_the_minute.py`, `test_cost_verdict_is_the_runners.py`,
`test_the_backtest_reenters_like_practice.py`, `test_backtest_skips_a_closed_stock_market.py`,
`test_fast_grid.py` (the fused walk equal to the engine to the cent), `test_engine_window_costs.py`.

---

## 3. Backtest v1 vs Backtest v2

| | Backtest v1 | Backtest v2 |
|---|---|---|
| plain words | "If one candle touched both my win and my loss price, call it a loss." | "Look inside that candle minute by minute; whichever price came first decides." |
| store | `~/.tradingagents/backtest` (archived Oct 10, 2026) | `~/.tradingagents/v2` |
| candles traded | each timeframe's own candles | **the same** timeframe candles (never rebuilt from minutes on the GitHub shard — see below) |
| exit settlement | candle rule, SL first | `settle_in_minutes` over minutes (Gate: archive minutes, 5-minute bars over the current month's hole, REST minutes for the last week) |
| window | a year (old default), later 30-180 days | **30 days** + 300 lead-in candles the rules read but never trade |
| sizings | flat AND martingale | **flat only** (`SIZINGS_BY_RES = {"1m": ("flat",)}`, Sep 24, 2026) |
| re-entry | resumes a candle after an exit | re-reads the candle a trade closed in (`REENTER_BY_RES = {"1m": True}`, Oct 13, 2026) |
| costs | fee + one slippage figure, funding | fee + **each trade's own entry/exit minute book**, funding |
| refusals | coin-wide cost gate only (skip a TP whose cost ≥ 50% of it) | the runner's cost check, chase check and closed-market check at every entry minute |
| entry price | next candle's open | the recorded best ask/bid of the entry minute when fresh, else the open |
| kept rows | every row above a trade floor | only TP > SL **and** 2:1 after fees (`store_keeps`) |
| where measured | the PC (local sweeps switched off Sep 05, 2026: `capacity.LOCAL_SWEEPS = False`) and GitHub (`fast_grid` fused walk) | GitHub `sweep.yml` with `RES=1m` (the engine itself, `fine=`) |
| row id | `row_code(...)` | `row_code(..., res="1m")` — never equals the v1 id |

**Why v2 exists** (quoted from CLAUDE.md, Sep 17, 2026): `#LG9NSU4B` (XPIN 1h `ote`, TP 1% / SL 3%)
stopped out in practice at Sep 16, 2026 7:28am while the hour backtest said 7:00am. Measured on ARKM 1h
mom6 th0.2 sl0.3 tp0.4 flat, same 359 trades: 113W/246L −$78.83 by the candle rule against 158W/201L
−$47.33 minute-exact — 45 trades flip.

**Two ways v2 gets its bars** (`market_sweep.run_pair` and `trades_for`):

* **On Gate (now):** `market_sweep.gate_v2_bars(sym, tf)` → the timeframe's own closed candles
  (`fx.klines`) plus `backtest_report.fine_bars(sym, start)` → `fx.minutes` (monthly 1-minute archive,
  REST 5-minute bars over the current month's hole, REST 1-minute for the last ~7 days). Cached 5 minutes
  per coin (`V2_FINE_TTL_S = 300`, 40 days back `V2_FINE_DAYS`).
* **MEXC path (pre-Gate, still in code):** `bars_from_1m(df_1m, tf)` rebuilds the frame from a 1-minute
  cache (proved 666 of 666 XPIN hours identical to MEXC's Min60). Refuses any frame with a missing minute.
  `1m` is a DOWNLOAD frame only (`TFS["1m"] = ("Min1", 60, 44000)`), never in `BARRIERS`, `THRESHOLDS`,
  `MIN_BARS` or `capacity.ALL_TFS`; `pairs_for("1m")` raises by name.

The GitHub shard never rebuilds bars from minutes: the first cut did, capped every frame to ~30 days of
minutes and silently deleted the whole 1d timeframe for five days (RCA-2026-09-22-A).

---

## 4. Every cost the engine charges

The operator's rule 9: every backtest charges entry, exit **and holding**. The engine charges, per trade:

| cost | what it is in plain words | where the number comes from | numbers |
|---|---|---|---|
| **Fee** | what the exchange takes on each buy and each sell | `auto_trader.taker_fee(sym)` = max(the contract's `takerFeeRate`, `fee_floor()`) | Gate floor **0.075%** a side (`FEE_FLOORS = {"mexc": 0.0008, "gate": 0.00075}`); maker 0.02% (`MAKER_FEE_FLOORS`, v3 only) |
| **Buy-sell gap (slippage)** | buying $100 costs a bit above the middle price, selling gets a bit below | v2 on Gate: the recorded book of the entry minute and of the exit minute (`book["buy"]`/`["sell"]`, the $100 walk from the middle); a minute with no reading ≤ 1 h old pays the flat figure | flat figure = `market_sweep.charge_cost` / `backtest_report.charged_slippage` (the coin's usual reading, spikes left out); fallback `PAPER_SLIPPAGE = 0.0003` |
| **Funding** | the payment longs and shorts swap every 1, 4 or 8 hours | `fx.funding_history(sym)` → every settlement between entry and exit at its real rate: `fund = -side x (cum_rate[exit] - cum_rate[entry]) x notional` | exits settled by the minute pay up to the minute (a stop at :28 skips the :30 settlement) |
| **Liquidation** | the exchange closes you before your stop | `fx.liquidation_move_pct(sym, 20)` from the contract's maintenance rate; booked as the whole margin | stops at or past liquidation are not measured at all (`sl*100 >= liq` skipped) |

**What a round trip costs, in words a row prints:**

* `rt` (percent) = `backtest_report.round_trip_cost(fee, {"slippage": slip}) x 100` = `2 x (fee + slip)`
  — ONE definition for the PC and the shards. It never adds spread/2 on top (that double-charged APEX
  0.3558% vs 0.2179%, Aug 25, 2026).
* `cost_of_tp` = `rt / tp` in percent; `gate` label: `warn` from 20%, `ok` below (the shard never writes
  `block`).
* `rt_paid` (percent) = the average of what the row's trades **really** paid (2 x taker + cost_in +
  cost_out). Since Oct 16, 2026 the 2:1 rule judges on this, not the estimate (CTK 15m mom15: estimate
  0.549%, paid ~0.28%).

**How the flat slippage figure is chosen** (`backtest_report.charged_slippage`, `market_sweep.charge_cost`):
the readings of the last `COST_WINDOW_S` = 14 days (PC) or the last `COST_READINGS` = 10 runs (GitHub,
kept as `__slips__` in the saved state); a reading more than `SPIKE_X` = 3x the cheapest and at least
`SPIKE_ABS` = 0.05% above it is a quiet-hour spike and is never charged; the lower middle of the rest is.
Bought by #9GNPMXFF (KKRSTOCK 15m macddiv): one 1.22% reading turned the row from 94% to 0 wins (Sep 25,
2026). `cost_note()` prints a sentence when the fresh reading was not charged.

**Break-even** (CLAUDE.md rule 11, `docs/WHY-LOSING-IS-HEAVIER-THAN-WINNING.md`): the cost is subtracted
from every win and added to every loss, so on equal TP/SL a row needs ~62% wins to break even, never 50%.

**Coverage disclosure.** A trade whose minute had no reading is counted `cost_unmeasured` on the row (BTC
1h mom6 on Dec 03, 2026: 19 of 258). The CLAUDE.md rule "COVERAGE FIRST" asks that a backtest over a
window the costs do not cover says so; `cost_store.coverage(packed, start, end)` gives that share.

---

## 5. Practice's refusals inside the backtest

**In plain words.** Practice (the runner) refuses some signals: when trading would cost too much against
the target, when the price already ran past the signal, or when a stock token's market is shut. Since
Oct 10-18, 2026 the v2 backtest asks the same questions, with the same functions, at the recorded book of
the same minute, and skips those trades too. One function, `auto_trader.entry_refusal`, serves the engine
and the GitHub replay (`replay_shard`).

Order of the checks (`entry_refusal(reading, side, signal_close, tp, sl, fee, hold_s, liq, fund_day,
flat_slip, closed, entry="market")`):

1. **`closed_skip`** — `closed=True` from `closed_market(reading, stock=True, signal_volume)`: a stock
   token (Gate `contract_type` "stocks", `market_sweep.closed_rule`) whose signal candle printed zero
   volume, unless the entry minute holds the app's own book (source "app") at most 59 s old.
   XIECHUANG: Gate's record stood at 36.04 / 36.07 for 514 minutes on Sep 28, 2026 while 46 of 49 15m
   candles traded nothing; the backtest bought there 27 times. Took agreement with practice on four
   stock tokens from 79.9% to 97.7% (RCA-2026-10-18-B). Row stamps `closed_skip: true`,
   `closed_skipped: N`.
2. **`gate_blocked`** — `minute_verdict` → `cost_verdict`: round trip `2 x (slippage + fee) + funding
   for the hold` against TP. Block when the ratio ≥ `COST_RATIO_BLOCK` = 50% (warn from
   `COST_RATIO_WARN` = 20%), the book ran out (`exhausted`), the spread ≥ the stop (`stop_dead`), a day of
   funding ≥ 50% of TP (`funding_eats`), funding unknown for a hold ≥ 1 h (`funding_blind`), or the stop
   ≥ 80% of the liquidation distance (`STOP_LIQ_CEILING = 0.8`). A credit from funding never pays for a
   spread (`funding_day_at` floors at 0). The hold assumed is one bar (`FUNDING_HOLD_BARS = 1`). No reading:
   the book-free checks still run on the flat cost.
3. **`chase_skip`** — only with a book ≤ `CHASE_READING_MAX_AGE_S` = 59 s old: `chase_ok` — has the
   tradable price (ask for a long, bid for a short) moved against the signal close by more than
   `MAX_CHASE_FRACTION_OF_STOP` = 10% of the stop? A snapshot-only hour stamps its hour-start book on
   all 60 minutes; `book_history.book_age_s` adds that age so those minutes never judge the price
   (RCA-2026-10-11-E: that had refused 385 of 1,500 BTC 15m closes).

`keep(signal_open_ms)` (Backtest a room) lets a room's actually-taken candle through every model.

**Coin-wide skip without a book.** `backtest_report.skips_by_coin_cost(rt, tp, book)`: only when there is
**no** per-minute book does the grid skip a TP whose coin-wide round trip is ≥ `GATE_BLOCK` = 50% of it.
With a book each entry is judged at its own minute instead (RCA-2026-10-15-A: QNTX 15m unmeasured since
Oct 11, 2026 while practice traded it). A **deployed** combination is never skipped
(`market_sweep.deployed_combos`, bought when 28 of 35 deployed strategies had no row, Sep 10-11, 2026).

---

## 6. The grid: timeframes, signals, TP/SL pairs, sizings

All in `tradingagents/backtest_report.py`. One combination = coin + timeframe + signal (+ threshold) +
SL + TP + sizing.

**Timeframes** (`TFS`: Gate/MEXC interval name, seconds, the most candles asked for):

| tf | interval | bar seconds | cap | trade floor (local sweep `MIN_TRADES_BY_TF`, scaled by days, ≥ 10) |
|---|---|---|---|---|
| 15m | Min15 | 900 | 36,000 | 100 / year |
| 30m | Min30 | 1,800 | 20,000 | 100 / year |
| 1h | Min60 | 3,600 | 10,000 | 100 / year |
| 4h | Hour4 | 14,400 | 14,000 | 40 / year |
| 1d | Day1 | 86,400 | 2,400 | 10 / year |
| 1m | Min1 | 60 | 44,000 | download frame only |

`MIN_BARS` = 2 on every timeframe (operator, Sep 09, 2026: "use what's available").

**TP/SL pairs** (`BARRIERS`, fractions; 10 stops x 11 targets = **110 pairs on every timeframe**):

| tf | stops (%) | targets (%) | pairs with TP > SL | pairs with TP ≥ 2 x SL |
|---|---|---|---|---|
| 15m | 0.1 0.2 0.3 0.4 0.5 0.6 0.8 1.0 1.2 1.5 | 0.2 0.3 0.4 0.6 0.8 1.0 1.2 1.5 2.0 2.5 3.0 | 71 | 55 |
| 30m | 0.2 0.3 0.4 0.5 0.6 0.8 1.0 1.2 1.5 2.0 | 0.3 0.5 0.8 1.0 1.2 1.5 2.0 2.5 3.0 4.0 5.0 | 79 | 62 |
| 1h | 0.3 0.5 0.7 1.0 1.2 1.5 2.0 2.5 3.0 4.0 | 0.4 0.6 1.0 1.5 2.0 2.5 3.0 4.0 5.0 6.0 8.0 | 71 | 55 |
| 4h | same as 1h (on purpose: the `analyze1hr4hr` skill's rows must exist here) | same as 1h | 71 | 55 |
| 1d | 1 1.5 2 2.5 3 4 5 6 7 8 | 2 3 4 5 6 8 10 12 15 18 20 | 83 | 65 |

`pairs_for(tf, deployed)` adds every deployed pair to its timeframe's grid (rule 21).

**Thresholds** (`THRESHOLDS`, only for `THRESH_SIGNALS = {"mom6", "mom15", "fade15"}`): 15m 0.1/0.2/0.3%,
30m 0.2/0.3/0.4%, 1h 0.2/0.3/0.5%, 4h 0.4/0.6/0.8%, 1d 0.8/1.0/1.5%. Every other signal has threshold 0.
`threshold_grid()` = `[0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.5]` (in the percent rows carry).

**Sizings** (`SIZINGS = ("flat", "martingale")`; `sizings_for(res)`: v2 flat only). The ladder lives
only in the engine; the runner stakes flat always (Sep 11, 2026, `staked_margin`).

**Counts.** 130 signals, 3 of them x 3 thresholds → **136 signal variants per timeframe x 110 pairs =
14,960 combinations per coin-timeframe per sizing** (v1 x2 = 29,920). Pairs whose stop is past
liquidation are skipped. On Gate (~1,050 contracts x 5 timeframes) a full v2 grid is ~78 million
combinations a night before the 2:1 cut; the stored list keeps TP > SL and 2:1 only. BTC-1h's v2 pair
file held 5,940 rows on Dec 14, 2026 (of which 348 were `pt_` group rows and 1,628 `cf_`).

Learned families (`LEARNED_FAMILIES = ("lx_", "ml_")`) and research groups (`pt_` "Oct 21", `cq_`
"Oct 22") are measured by their own GitHub jobs into the same pair files with their own rules; they are
not in `SIGNALS` and other docs cover them.

---

## 7. The signal registry (all 130)

`backtest_report.SIGNALS`. Every rule reads closed candles only; a rule's lookback must fit inside the
300-candle lead-in (`CONTEXT_BARS` / `WARMUP_BARS`). Implementations: the seven originals inline in
`auto_trader._dirs_for_backtest`; `signals_ext.EXTRA_SIGNALS`; `signals_ext2.EXTRA_SIGNALS2`;
`signals_conf.CONF_SIGNALS` (confluence + cascades, defined in `signals_conf.py` / `signals_cascade.py`).
Entry: on the signal candle's close, enter the next candle (long on +1, short on -1). Exit: always the
grid's TP / SL (and liquidation) — no signal has its own exit in this engine.

**The original seven (core):**

| signal | rule |
|---|---|
| mom6 | 6-bar return > +threshold → long, < −threshold → short |
| mom15 | 15-bar return past ±threshold, with the move |
| fade15 | 15-bar return past ±threshold, against the move |
| trend50 | close above its 50-bar average (current bar included) → long, else short — every bar |
| rsi14 | Wilder RSI(14) < 30 long, > 70 short |
| sweep30 | wick below the 30-bar low that closes back above → long (mirror for highs) |
| fvg | 3-bar fair-value gap; price retraces to its middle within 60 bars → trade with the gap |

**signals_ext (15, added Aug 19, 2026):** fib618 / fib382 (61.8% / 38.2% retracement), sr_bounce (fade
support/resistance touch), sr_break (with a close beyond the level), donchian20 (close outside prior
20-bar channel), pivot (classic floor pivots from the previous bar), bb20 (fade a close outside the
2-sigma band), bbbreak (same event, with it), keltner (fade a close outside EMA ± ATR), atrbreak (a bar
that travels > k x ATR, with it), macd (12/26/9 cross), emacross (EMA 9/21), stoch14 (<20 long, >80
short), cci20 (±100), engulf (engulfing bar, with its close).

**signals_ext2 (53):**

| group | signals |
|---|---|
| trend systems | supertrend (flip bar), psar (reversal bar), ichimoku (tenkan/kijun cross on the right side of the cloud), adx14 (DI cross while ADX says trend), aroon25, vortex14, hull20 (slope flip), kama10 (price crosses KAMA), trix15 (zero cross), gmma (all fast EMAs above all slow), heikin (colour flip), lrslope (20-bar slope sign flip) |
| oscillators | willr14, stochrsi, ultosc (<30 / >70), ao (zero cross), fisher, crsi (Connors RSI extremes), tsi (signal cross), rsidiv (RSI divergence), macddiv (MACD-histogram divergence), elder (impulse) |
| mean reversion | zscore20 (k-sigma stretch snaps back), rsi2 (<5 / >95), ibs (close pinned to the bar's extreme), prank (close in the extreme tail of its last 100), vwaprev (stretch from day-anchored VWAP), gapfade |
| breakouts | orb (UTC-day opening range, first ~6 h), nr7, squeeze (TTM release), fractal5, nhigh50 (beyond 50-bar extreme, with it), insidebrk |
| ICT / SMC | orderblock (retest), bos (break of structure), choch (first break against the trend), eqraid (equal highs/lows swept and rejected), turtle (failed 20-bar breakout), ote (62-79% retrace), killzone (momentum only 12:00-16:00 UTC) |
| candles | hammer / shooting star, doji (after a run), soldiers (three soldiers / crows), pinbar, dbltop (double top/bottom on neckline break) |
| volume | obv20, cmf20, mfi14, force13, volspike, volclimax, relvolbrk |

**Confluence setups (45 = 15 setups x 3 levels, `signals_conf.py`, Aug 25-27, 2026):** `cf_x` = the setup
alone; `cf_x_l1` = also price on the right side of its 200-bar average AND an engulfing candle (continuous
form: opposite colour, close beyond the previous open, body at least as big) within 3 bars; `cf_x_l2` =
level 1 AND at least two of six things within 0.3 x ATR(14) of the entry (swing high/low, 50/200 MA,
0.5/0.618 Fibonacci of the last 50-bar swing, Bollinger edge, previous day's pivot, the 200-bar
highest-volume price).

| setup | rule |
|---|---|
| cf_mom | 48-bar move past 3% in the SMA200's direction |
| cf_donch | trend gate + 20-bar Donchian breakout + volume or money flow |
| cf_maobv | 5/50 MA cross that OBV agrees with |
| cf_triple | 20 > 50 > 200 alignment, on the flip into it |
| cf_chan | a quiet 50-bar channel broken and held a second bar |
| cf_soup | ICT Turtle Soup: swing swept, close back inside, turn leaving an FVG within 5 bars |
| cf_emarsi | EMA stack + RSI pullback re-crossing 50 + money flow |
| cf_ttm | TTM squeeze ≥ 3 bars then release, with the direction |
| cf_soup1 | Connors-Raschke Turtle Soup +1 (new 20-bar low whose previous one is ≥ 4 bars old, rejected) |
| cf_eqhl | equal highs/lows swept, then a gap the other way |
| cf_bosfvg | 4h BOS then retrace into its gap |
| cf_fundfade | fade a funding extreme once price stops confirming (needs funding; see section 16) |
| cf_obretest | BOS then retest of the order block |
| cf_diadx | +DI/−DI cross, ADX > 25, on the EMA200's side |
| cf_stflip | Supertrend(10,3) flip with RSI in the trend half and ADX > 25 |

**Cascades (10, Sep 11, 2026, "make sure the formula is not linear"):** cx_first (soup1 → mom → soup →
donch, first to fire), cx_firstr (reverse priority), cx_any2 (two of four agree), cx_maj3 (three of
five), cx_esc (two with the 200-bar trend, three without), cx_veto (soup1 unless mom disagrees), cx_lvl
(soup1 level 2, else 1, else only if mom agrees), cx_4h (bosfvg → obretest → stflip → diadx), cx_fast
(soup → ttm → soup1), cx_both (soup1 AND mom).

**Known results** (quoted, not re-measured here): Oct 20, 2026 walk-forward over ~3.8 M v2 rows —
~$0.00 a trade before fees, ~$0.23 of fees a trade; no "pick past winners" rule held forward
(memory "Fees are the whole loss"). Six rooms lost $889.10 on 4,375 practice trades, average win +$0.80
vs loss −$1.04 on $100 (CLAUDE.md, Oct 06, 2026). Nov 05, 2026: choosing v2 rows on their older 15 days
lost on the newer 15 in every one of 8 ways tried; least bad was "lowest cost against the target"
(15m −$0.171 a trade vs −$0.232 for an average row). Per-signal descriptions of the operator's deployed
rows: `docs/STRATEGIES.md`.

---

## 8. What a row holds, and what a store keeps

**A v2 row** (real example, `v2/rows/BTC-1h.json`, measured to Dec 03, 2026 10:00am):

```
coin BTC, tf 1h, signal mom6, th 0.2, sl 0.3, tp 1.5, rr 5.0, sizing flat, lev 20, base 5.0, notional 100.0,
trades 258, wins 49, losses 209, winrate 18.99, profit -27.96, funding 0.01, h1 -27.51, h2 -0.44,
green 0, months 2, worst -0.47, dd 35.12, streak -9.01, streak_len 20, liqs 0, stop_reachable true,
unclear 0, res "1m", reenter true, gate_blocked 0, cost_unmeasured 19, chase_skip 30, book_to <s>,
days 29, last_ms <ms>, bars 719, monthly {...}, cost_of_tp 10.0, rt 0.1502, gate "ok", venue "gate",
rt_paid 0.1503, t15 145, w15 25, p15 -20.27, t1..p4 (last 1-4 days)
```

`h1`/`h2` = profit of the first / second half of the months (v2 splits by month). `t15/w15/p15` and
`t1..t4/w1..w4/p1..p4` are counted by the engine on the exit clock (`RECENT_DAYS = 15`,
`SHORT_DAYS = (1, 2, 3, 4)`, `recent_fields`) — the rooms switch on by them. `book_to` = the last second
of order book the row was measured against, so a rebuild on the PC reads no further
(`cost_store.row_book_end`, RCA-2026-10-10-H). `pair_done` marker lines (one per pair, `rows`, `bars`,
`fine5` = 5-minute bars used) tell the collector a pair was measured even with zero rows.

**What a store keeps** (`backtest_report.store_keeps`, applied by EVERY write of a pair file —
`market_sweep.save_pair_rows`, `rewrite_pair_rows`, and so the GitHub collect and the live door):

* sizing must be one the store measures (`sizings_for(res)`): v2 flat only (RCA-2026-09-25-C);
* v1: everything else kept;
* v2: `target_over_stop` (TP − SL > 1e-9; TP 5% / SL 5% is not kept, Oct 06, 2026) **and**
  `pays_two_to_one`: with c = `rt_paid` (else `cost_of_tp`/100 x TP; an unread cost never passes),
  win = TP − c, loss = SL + c, keep when win > 0 and win + 0.005 ≥ 2 x loss (`PAY_RATIO = 2.0`, operator
  Oct 16, 2026: *"when i say 2:1 this means in 2 lose all fees are already included there"*).

`index_keeps` (what Stored strategies lists) = `store_keeps` since Oct 27, 2026, when the operator asked
the files to hold the same as the list (*"then update it now"*); the files as they were are in
`v2/backup-before-2to1/`. Example of a row that fails: #5RKPYVQ7 GPS 15m tsi TP 1% / SL 0.8% (practice
paid +$0.79 a win, −$1.09 a loss).

**The local sweep's trade floor** (`market_sweep.min_trades(tf, days)`: per-timeframe floor scaled to the
days measured, never under `MIN_TRADES_ABS` = 10) drops thin rows and counts them (`thin`). The GitHub
shard keeps every row with at least one trade.

**A failed pair** is deleted and redone alone (`market_sweep.discard_pair`, `PAIR_RETRIES = 2`, both in
`run_market` and the shard; CLAUDE.md "A failed coin is redone alone"). Candles are kept.

---

## 9. How a row id is made

`backtest_report.row_code(coin, tf, signal, th, sl, tp, sizing, plan=None, res=None)` →
`_code(_seed(...))`:

1. Seed text: `coin|tf|signal|<th:.3f>|<sl:.3f>|<tp:.3f>|sizing` — `th` forced to 0.000 for any signal
   not in `THRESH_SIGNALS`; `sl`/`tp` in PERCENT (3.0 = 3%); coin without `_USDT`.
2. Append `|<plan>` only when a slice plan is set; append `|res=<res>` only when a resolution is set
   (`1m` = v2, `v3`, `skill` = v4). Old ids therefore hash to themselves.
3. The exchange is **not** in the seed (operator, Oct 13, 2026: one strategy, one id on both exchanges).
4. `blake2s(seed, digest_size=5)` → 40 bits → 8 characters from `23456789ABCDEFGHJKLMNPQRSTUVWXYZ`
   (no 0/O/1/I). Eight not six: at six, PROVE's page had a collision (`Y4KXP3`, Aug 19, 2026).

Fixed points held by tests: `row_code("XPIN","1h","ote",0.0,3.0,1.0,"flat") == "LG9NSU4B"` (v1),
and `row_code("BTC","1h","trend50",0,0.3,0.4,"flat",res="1m") == "4EVLXP67"` (v2). `run_grid` raises on a
collision inside one page. Guards: `tests/test_v2_store_is_its_own_folder.py`,
`test_gate_ids_and_landing.py`, `test_ids_without_exchange.py`, `test_trade_ids.py`.

---

## 10. Where the measuring runs

### 10a. The GitHub shard — where v2 is really measured

`.github/workflows/sweep.yml` → `.github/scripts/sweep_shard.py`, env `TA_VENUE: gate`. Inputs (GitHub
allows 10): shards, coins (per-machine cap, 0 = keep claiming), timeframes, res (`1m` for v2), days
(default 30), base (5.0), mode (`full` / `update`), state_runs, coin_list … Each machine claims ONE coin
at a time from a claim board on the `sweep-progress` branch (`progress.ClaimBoard`) until the board is
empty; stops claiming at `CLAIM_CUTOFF_S` = 4.8 h. Dispatched across every account (3 accounts, 60
machines) by `cloud_sweep.dispatch_across`.

Per pair (`run_pair`): fee, liquidation, funding since `DAYS + 2` days, a fresh `book_cost`, the charged
slippage from the last 10 readings, the frame's own closed candles cut to the last `DAYS` days plus up to
300 warm-up candles (`window`), then for v2 `fine_bars(sym)` and `cost_book(sym)` =
`cost_store.with_app_books(sym, cost_store.book_for(sym, lo, now), lo, now)`. Every signal x threshold x
pair x sizing runs:

* v1 (`RES=""`): `fast_grid.combo_six` (one fused walk, fee + slip);
* v2 (`RES="1m"`): `backtest_strategy(..., fine=fine, book=book, book_hold_s=bar, reenter=True,
  closed_skip=<stock token>, recent_from_ms=last − 15 d, recent_windows={1..4 d}, start_at=warm)`.

Rows are buffered and written only when the pair completes (`out/rows-<shard>.jsonl`), plus a
`pair_done` marker and the saved positions (`out/state/`); each finished pair is also POSTed signed to
this PC's live door (`INGEST_URL`, HMAC). `update` mode continues a saved position over new bars only
(`continue_pair`, `resume_state`), but on Gate a v2 pair is measured in full.

The collect lands rows through `cloud_sweep.land_rows` (refuses a row of another `res` or `venue`) and
`save_pair_rows` (applies `store_keeps`), then `rows_index` files them into `v2/rows.db`.

### 10b. The nightly update — UPDATE ALL BACKTESTS presses itself

`tradingagents/daily_update.py` (supervisor tick): every `EVERY_S` = 24 h since the last real dispatch it
starts `db_jobs.start("btupdate_v2", ...)` with `DAILY_TFS = ("15m", "30m", "1h", "4h")`, 30 days, $5;
retries every 30 min when busy. State `~/.tradingagents/daily_update.json` (Dec 14, 2026: last run went to
GitHub at 9:34am, run 49309673120 on `jeremydvera/analyzer-x`). Switch: `POST /api/v2/daily-update`.
**Note: 1d is not in the nightly set** (section 16).

### 10c. The local sweep (PC) — `market_sweep.run_pair` / `run_market`

The same measurement on this PC (fused walk for v1, engine for v2). Whole-market local sweeps are off
(`capacity.LOCAL_SWEEPS = False`, Sep 05, 2026); `run_pair` is still what the row's **UPDATE THIS
BACKTEST** button runs (`POST /api/strategies/{row_id}/update?store=v2` → job `pairbt_v2`), resuming from
the watermark or measuring in full on Gate, with the shard's window (`test_update_this_backtest_measures_
the_shards_window.py`). Process pool `run_market(..., workers=cpu-1)`, progress in `progress.json`,
checkpoints every 200 combinations / 30 s, hand-off to GitHub via `db_backtest.HANDOFF`.

### 10d. `grid_from_store` and the page (`backtest_report.render` / `write_report`)

`grid_from_store` builds a `run_grid`-shaped payload by running `market_sweep.run_pair` per pair (store
first), streaming rows (`DEFAULT_ROW_CAP` = 250,000 kept for the page; the snapshot keeps all), with a
memory-aware window (`next_window`, `wants_rebuild`, `IDLE_WORKER_GB` = 0.086). Used by `db_jobs`,
`sweep_orchestrator`, `strategy_report`. The HTML is `report_template.TEMPLATE` (kit items A-H: ids,
trade log from embedded candles, base-margin box, filters, months, worst streak).

---

## 11. Reading rows back: trade lists and "last N days" windows

* **`market_sweep.trades_for(coin, tf, signal, th, sl, tp, sizing, store=, skip=, whole=, took=,
  reenter=)`** — the stored row keeps totals only; a click rebuilds the trades deterministically from
  **disk only** (never downloads, operator Sep 02, 2026). On Gate v2 it reads `gate_v2_bars`, the signal
  over the row's own candles and 300 before them (`shard_history_start`), the row's own cost from its
  `rt` (`row_slippage`), the book up to the row's `book_to`, and the row's own `reenter` /
  `closed_skip` stamps — so the list adds up to the row (RCA-2026-10-18-A: flat stock tokens 10 of 18
  rows matched before, 17 of 18 after). Routes `POST /api/v2/strategies/trades`,
  `GET /api/v2/strategies/trades-by-id`, `trades_for_id`.
* **`market_sweep.window_rows(rows, days, base_margin, store=)`** — "last N days" re-measures each row over
  the last N days **ending at the row's own `last_ms`**, signal computed over the whole history then cut,
  all three costs from `load_costs`; writes `w_trades, w_wins, w_losses, w_winrate, w_profit, w_dd,
  w_streak, w_streak_len, w_days`. Refuses more than `WINDOW_GROUP_MAX` = 25 coin/tf/signal groups a
  request (`WindowTooWide`). A trade opened up to `WINDOW_LEAD_DAYS` = 7 days before the window is kept.

---

## 12. Per-minute costs: recorded, published, read

### 12a. Gate's archive replayed — `book_history.py`

**In plain words.** Gate publishes, for every coin and every hour, a file of every change to its order
book. Replaying those changes rebuilds the book at any second, so we can read what $100 would have cost
to buy or sell at every past minute.

* Source: `https://download.gatedata.org/futures_usdt/orderbooks/` (`ARCHIVE`, `hour_url`), one gzip CSV
  per coin per hour (`timestamp, action, price, size, begin_id, merged`), ~2 h after the hour ends.
  `make` ADDS size, `take` SUBTRACTS, `set` is a snapshot (BTC Oct 09, 2026: 41,387 of 41,387 levels match
  the next snapshot).
* `replay_hour(raw, hour_start, contract_size, notional_usd)` → 60 readings, each the book
  **`READ_AT_S` = 3 s into its minute** (when practice looks; RCA-2026-10-15-G), stamped with the
  minute's start. `_sample` walks $100 down each side: `buy` = avg ask / mid − 1, `sell` = mid / avg bid
  − 1, plus `bid, ask, mid, spread`, `exhausted` (book ran out), `source` (1 full replay, 2 snapshot-only
  hour, 3 app). Crossed or empty book → no reading.
* Float dust: a level under `_DUST` = 1e-6 contracts is empty (ETH crumbs, RCA-2026-10-30-B);
  `REPLAY_VERSION = 1`, `DECIMAL_CONTRACTS` (15 coins) re-read when older (RCA-2026-10-30-F).
* `pack()` → arrays `t, bid, ask, spread, buy, sell, exhausted, source, at, rv`.
* `reading_at(packed, ts, max_age_s=3600)` — newest reading ≤ 1 h old; `book_age_s` adds a snapshot
  hour's real age.
* `newest_published_hour()` probes BTC with HEADs; `day_published()`.

### 12b. Where they live — `cost_store.py`

* **GitHub release assets**, one file per coin per month (`BTC_USDT-202610.npz`, non-ASCII names hex-
  encoded), in releases `costs-<YYYYMM>-a` (0-9, A-M) and `-b` (N-Z) on **each** account in `REPOS`
  (`jeremydevera`, `jeremydvera`, `jeremydevera0903-gif` /analyzer-x). `load_month` merges every account's copy.
* PC cache `~/.tradingagents/cost_cache` (8,726 files on Dec 14, 2026): a month is FINAL after
  `FINAL_AFTER_S` = 62 days; a current month is re-checked after `CURRENT_TTL_S` = 6 h and re-read only
  when an account's file is newer (RCA-2026-10-30-C).
* `merge(a, b)` — one reading per minute; ranking **app book > read at 3 s > dust-cut replay > later
  file**.
* `book_for(sym, start, end)` (with `LEAD_S` = 1 h before), `engine_book` (PC rebuilds; None off Gate;
  unreadable = empty, never free), `with_app_books` (lays the app's readings over Gate's — ONE function
  for the PC and the shards), `coverage(...)`, `usual_slip(packed)` (median of a coin's own non-exhausted
  minutes — the flat cost for v3 and the skill backtests).

### 12c. The daily costs job — `costs_daily.py` + `costs.yml` + `costs_shard.py`

* Supervisor thread `costs-daily` (`api.py` ~line 289), never under pytest.
* From `READY_HOUR_UTC` = 3 each UTC day (and once at `TODAY_HOUR_UTC` = 7 for today so far) it deals
  Gate's coins across every account (`split_coins`) and dispatches `costs.yml` for the newest
  `MAX_DAYS_PER_PRESS` = 7 undone days of the last `BACKFILL_DAYS` = 61, newest first, 20 shards per
  account, job timeout 350 min. No cron in the workflow — the PC presses it.
* A day is DONE only when every account's share finished green AND Gate's archive held its last hour
  when pressed (RCA-2026-10-30-A: Gate published nothing after Oct 22, 2026 04:00 UTC for eight days).
  Red presses back off up to `MAX_WAIT_S` = 8 h; `STALE_S` = 8 h; held by a running v3 backfill
  (RCA-2026-10-28-F, `v3_coverage.air_of`).
* Each machine (`costs_shard.py`, `NOTIONAL` = $100) replays the hours, merges into the coin-month file
  and uploads it to its own account's release (7 tries). Skips hours a month already holds
  (`held_hours`), names 404 hours, and treats a coin lagging ≤ `LAG_S` = 6 h as owed, not final.
* State `~/.tradingagents/costs_daily.json`. **On Dec 14, 2026 9:29am:** 66 days done (Sep 28 – Dec 02,
  2026), Gate's archive ends Dec 14, 2026 7:00am (it publishes again), a press in the air for Dec 07-14
  on three runs (346 / 345 / 345 coins), Dec 03-06 still to come.

### 12d. The app's own order book — `app_books.py`

**In plain words.** Gate's archive includes special offers (RPI) that only humans clicking on the site can
take, never an app. So this PC records the normal book the app can actually trade, every minute, for
every coin, and backtests prefer it.

* Why (RCA-2026-10-16-A): QNTX matched the archive 0 of 45 times (archive 36.94 / 36.96, the app's
  36.91 / 37.12) on Oct 15, 2026; BTC 42 of 45.
* Recorder process (supervised, no window; `spawn_recorder`, run lock): every minute, 0.5 s early, asks
  Gate's websocket `wss://fx-ws.gateio.ws/v4/ws/usdt` for a `futures.obu` 50-level snapshot of every
  contract (4 connections, 100 streams per subscribe, ~0.5 s for 1,039 coins), turns each into a reading
  with `book_history._sample` (source "app", `at` = the second it arrived), appends 39-byte records every
  `FLUSH_S` = 300 s to `~/.tradingagents/app_books/<SYMBOL>/<YYYYMMDD>.bin` (~58 MB a day).
  Status in `app_books/status.json` (Dec 14, 2026 9:47am: 1,036 of 1,036 coins read).
* Publishing (`publish_tick`, thread `app-books-publish`): **every hour** at `PARTIAL_AFTER_S` = :10 the
  day so far as ONE bundle `partial-<day>-<HH>.npz` in release `appbook-index` (kept 12 h), and the
  finished day coin by coin at 00:20 UTC to releases `appbook-<day>-a/b` on `jeremydevera/analyzer-x`;
  the list `days.json` in `appbook-index` names what is published (`INDEX_TTL_S` = 30 min re-read).
* Readers (`book_for(..., published_only=True)`) read a day only once it is published (today up to its
  last cut), on the PC and on GitHub alike — one strategy, one result wherever it is measured.
  `IN_BACKTEST = True` is the off switch. Guard: `tests/test_app_books_go_up_every_hour.py`.
* Gap seen: BTC's day files jump from `20261204.bin` to `20261214.bin` — Dec 05-13, 2026 were not
  recorded (the PC was apparently off); those minutes fall back to Gate's archive.

---

## 13. Smaller modules

| module | what it is | status |
|---|---|---|
| `fast_grid.py` | v1's fused walk: `walk` (sizing-free trade list), `trade_pnl` (one formula also used by `watcher_replay`), `derive` (flat or ladder from one list), `end_state` (resume state), `combo_six` (full + two halves x two sizings in two walks). `walk` also takes `refuse`, `entry_px`, `reenter`, `settle` for the room replay. Pinned to the engine by `test_fast_grid.py`. | live (v1 path of the shard, room/watcher replays) |
| `capacity.py` | where work may run: `CLOUD_RUNNERS = 20`, `BARS_PER_YEAR`, `ALL_TFS`, `LOCAL_SWEEPS = False`, `plan()` / `split()` by timeframe; `GET /api/backtest/capacity` | live, local half switched off |
| `daily_grid.py` | detached runner for the old "Backtest 2 daily grid" page (`~/.tradingagents/backtest/daily.json`) | **dead** — nothing calls it (only its test) |
| `futures_backtest.py` | the original SPX500 bracket backtester (`run`, `sweep`, `run_positions`, `funding_pnl`, fee 0.02%) | **dead** — imported only by `tradingagents/strategies.py`, which nothing imports |
| `funding_carry.py` | research: buy spot + short perp, earn funding (`carry_open`, `scan`, `walk_forward`; fees taker 0.2%+0.075%, maker 0.2%+0.02%; Gate serves ~210 days of funding); writes `~/.tradingagents/carry/` | research only, CLI `python -m tradingagents.funding_carry` (plan 2026-11-04) |
| `strategy_report.py` | builds the full-grid page for ONE deployed strategy (`build`, cached by `signature`, keeps 12 pages in `static/bt/`), `TF_NAME` map used by `/api/backtest/deployed` | live helper |
| `report_template.py` | the HTML/JS of the grid page | live (v1 pages, archive_backtest) |
| `.github/scripts/archive_backtest.py` | runs `run_grid` on a GitHub runner off the candle archive | legacy |

---

## 14. Routes, commands, workflows and schedules

**Screens:** Backtest v2 → Stored strategies (list, filters, find by id, trade log, UPDATE THIS
BACKTEST, CSV, the daily-update switch); Candles v2; Jobs panel. v1 tabs read the empty v1 store.

**API (tradingagents/api.py):** `GET /api/v2/strategies`, `/api/v2/strategies.csv`,
`/api/v2/strategies/count`, `/facets`, `POST /api/v2/strategies/trades`, `GET /api/v2/strategies/
trades-by-id`, `POST /api/strategies/{row_id}/update?store=v2`, `GET|POST /api/v2/daily-update`,
`GET /api/v2/backtest/storage`, `/api/v2/candles/*`, `GET /api/backtest/capacity`, `/api/backtest/plan`
(grid size: signals x 110 pairs x sizings), `/api/backtest/deployed`, `/api/jobs/{kind}/start|stop|
handoff`, and the v1 twins without `/v2`.

**Commands:** `python -m tradingagents.market_sweep ...` (local sweep `main`), `python -m
tradingagents.funding_carry scan ...`; jobs go through `db_jobs` kinds `backtest_v2`, `btupdate_v2`,
`pairbt_v2`, `collect_v2`, `download_v2`.

**Workflows:** `sweep.yml` (the grid, v1/v2 by `res`), `costs.yml` (per-minute costs), `replay.yml`
(`replay_shard`, rooms/forecast replays using the same `entry_refusal`), `archive-backtest.yml`.
All set `TA_VENUE: gate`.

**By itself (API supervisor, 30 s tick):** nightly UPDATE ALL BACKTESTS (`daily_update`, every 24 h);
costs press (`costs_daily.tick`, from 03:00 UTC + 07:00 UTC); app-book recorder kept alive and published
hourly/daily (`app_books`).

---

## 15. Guard tests

Engine and v2: `test_minute_exact_exits.py`, `test_bars_from_minutes.py`, `test_fast_grid.py`,
`test_v2_measures_on_github.py`, `test_v2_store_is_its_own_folder.py`, `test_backtest_v2_keeps_flat_only.py`,
`test_backtest_v2_keeps_target_over_stop.py`, `test_two_to_one_after_fees.py`,
`test_the_backtest_reenters_like_practice.py`, `test_backtest_skips_a_closed_stock_market.py`,
`test_backtest_v2_measures_what_practice_trades.py`, `test_update_this_backtest_measures_the_shards_window.py`,
`test_both_sizings_come_from_one_registry.py`, `test_rooms_judge_on_15_days.py`,
`test_rooms_judge_on_short_windows.py`, `test_a_deployed_row_is_always_measured.py`, `test_pair_retry.py`,
`test_the_sweep_window_is_thirty_days.py`, `test_days_window.py`, `test_the_window_reads_the_minutes_book.py`.
Costs: `test_backtest_pays_the_minute.py`, `test_cost_verdict_is_the_runners.py`, `test_engine_window_costs.py`,
`test_book_history.py`, `test_cost_store.py`, `test_costs_daily.py`, `test_costs_shard_resumes.py`,
`test_app_books_go_up_every_hour.py`, `test_funding_fetch_is_complete.py`, `test_funding_carry.py`.
Ids: `test_gate_ids_and_landing.py`, `test_ids_without_exchange.py`, `test_trade_ids.py`.

---

## 16. Open questions / things that looked wrong

1. **1d is not re-measured nightly.** `daily_update.DAILY_TFS = ("15m", "30m", "1h", "4h")`. BTC-1d's v2
   rows were last measured Oct 19, 2026 8:00pm while BTC-1h's reached Dec 03, 2026. Stored strategies
   therefore mixes 1d rows ~6 weeks older than the rest, and CLAUDE.md's "five timeframes" reads as if
   all five were current.
2. **The v2 store has not been refreshed since Dec 03, 2026 10:00am** (BTC-1h) — the PC appears to have
   been off Dec 05-13 (no app-book files for those days, costs done only to Dec 02). The nightly run was
   dispatched again Dec 14, 2026 9:34am. App-book minutes for Dec 05-13 are lost for good.
3. **Thin rows differ by where they were measured.** The GitHub shard keeps any row with ≥ 1 trade; the
   local `run_pair` (UPDATE THIS BACKTEST) drops rows under `min_trades(tf, days)` and merges, so a thin
   GitHub row survives an UPDATE with its old numbers next to a freshly measured pair.
4. **Engine defaults are MEXC-era and risky:** `backtest_strategy(fee=0.0002, sizing="martingale",
   base_margin=10.0)`. Every measuring caller passes them explicitly today, but a new caller that forgets
   `sizing` measures the ladder and one that forgets `fee` charges 0.02% instead of Gate's 0.075%.
5. **`cf_fundfade` (3 rules) needs funding**, and the confluence research noted the runner never passes
   funding to signals — so that family can trade in the backtest while practice's signal abstains
   (CLAUDE.md, the confluence section left "the 3 that read funding" out for this reason). Not verified
   further here.
6. **`gate` label never says "block" on v2 rows** — the shard writes `warn` from 20% upward; with a book
   the coin-wide 50% skip is off, so a row can carry `cost_of_tp` ≥ 50% and read only "warn".
7. **Dead code:** `daily_grid.py`, `futures_backtest.py` (+ `strategies.py`), `run_grid`'s slice plans,
   the MEXC `bars_from_1m` branch of `run_pair`/`trades_for` (only reachable off Gate).
8. **Disk leftovers in `v2/`:** `rows.before-rebuild.db` (7.6 GB, a near-duplicate of `rows.db`),
   `rows.rebuild.db.BAD-oct21` (343 MB) and the `.HELD-oct21` marker — ~8 GB on G: that nothing reads.
9. **`stores.V1` is an empty shell** on Gate while v1 routes and tabs still exist; any v1 screen answers
   from an empty store.
10. **Funding at the exchange's edge:** in v1/v2 a trade outside the funding history simply pays none
    (only v3 charges the average known rate for that case, RCA-2026-10-23-B). Gate serves ~30 days a
    page; the shard asks from `DAYS + 2` days back, so the 300 lead-in candles never trade and are safe,
    but a local `window_rows` over a longer window relies on the saved `costs/<SYM>.json` list.
