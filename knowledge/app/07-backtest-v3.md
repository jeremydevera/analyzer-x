# Backtest v3 — waiting orders, risk sizing, four idea families, the proof test

Written Dec 14, 2026 from the code at commit 5ac57fe02d13 (the newest v3 code change is Nov 05, 2026,
`50035744069d`), the v3 store on disk (`~/.tradingagents/v3`, a junction onto G:), the specs and plans under
`docs/superpowers/`, `docs/RCA.md` and `CLAUDE.md`. Every number below was read from the code or the files on
disk; where CLAUDE.md and the code disagree it is said.

---

## In one minute

Backtest v3 is the app's third way of testing a trading idea. v1 and v2 buy at the market on the next candle
and close at a fixed target or stop. v3 was built (Oct 22 - Nov 05, 2026) because the research of Oct 20-22,
2026 showed the app's picks earn about $0.00 a trade before costs and lose about $0.23 to fees: so v3 tries to
**pay less** (a waiting "post-only" order at the signal candle's close, filled only if the price trades
through it, paying the cheaper maker fee), to **match the exit to the idea** (a trailing stop for trend ideas,
"snap back to the average" for mean reversion), to **size by risk** (every trade loses the same dollars when
its stop is hit — $1 on the tab, $5 in the research — at the highest leverage whose stop stays inside 80% of
liquidation, never above 20x), and to **prove** an idea: its settings fixed before any test, chosen on older
days, judged on 90 days it never saw, against 200 random-entry runs per coin, with a correction for the 63
combinations tried (z = 3.355).

Four idea families: **trend** (3 settings, 1d and 4h), **breakout** (2 settings, 1d), **strength** (weekly
top-K, 2 settings, 1d), **snap** (2 settings, 1h and 4h) — 14 family-setting-timeframes, times 5 filter choices
(none, btc_mood, busy_hours, funding_side, funding_minutes), less 7 (funding_minutes is not tried on 1d) = **63
combinations**, judged as **27 groups**.

Results: on the 228-coin "universe" (run twice, Oct 30 and Oct 31, 2026) **0 of 27 groups passed** — 23 lost
money after costs on the unseen days, 4 made a little but not more than random entries. Judged coin by coin on
**every** coin (Nov 04-05, 2026), 837 of 22,533 coin x idea rows were profitable in 2026 against 193 that luck
alone would give (632 vs 92 in 2025). The 148 rows (119 distinct trade lists, 67 coins, all 4h) that were
profitable in 2025 AND chosen again in 2026 make the **forward-tested list**, which the site walks forward
every hour since Nov 05, 2026 11:07am (no order is ever placed): at Dec 03, 2026 7:10pm it stood at **+$547.19
over 651 closed trades** (331 won, 320 lost) plus 108 open trades worth +$193.29.

Nothing in v3 trades, practice or real. The spec's later parts — re-testing the stored v2 rows the v3 way, the
"when to trade" map, the crash guard and v3 practice rooms — were **never built**.

---

## Table of contents

1. [Why v3 exists and what "proven" means](#1-why-v3-exists-and-what-proven-means)
2. [The v3 rules (`v3_rules`)](#2-the-v3-rules-v3_rules)
3. [The v3 engine (`v3_engine.walk`)](#3-the-v3-engine-v3_enginewalk)
4. [The universe and the plan files (`v3_universe`)](#4-the-universe-and-the-plan-files-v3_universe)
5. [The four idea families (`v3_families`)](#5-the-four-idea-families-v3_families)
6. [The filters (`v3_filters`)](#6-the-filters-v3_filters)
7. [One coin's measurement (`v3_measure`)](#7-one-coins-measurement-v3_measure)
8. [The luck bar — random entries (`v3_random`)](#8-the-luck-bar--random-entries-v3_random)
9. [The proof test (`v3_proof`)](#9-the-proof-test-v3_proof)
10. [Part 2a on this PC (`v3_research`)](#10-part-2a-on-this-pc-v3_research)
11. [Part 2b on GitHub (`v3_cloud`, `v3.yml`, `v3_shard.py`)](#11-part-2b-on-github-v3_cloud-v3yml-v3_shardpy)
12. [The pooled verdict store (`v3_verdicts`) and its results page (`v3_results_page`)](#12-the-pooled-verdict-store-v3_verdicts-and-its-results-page-v3_results_page)
13. [Per-coin verdicts (`v3_per_coin`, `v3_per_coin_page`)](#13-per-coin-verdicts-v3_per_coin-v3_per_coin_page)
14. [COVERAGE FIRST and the order-book backfill (`v3_coverage`)](#14-coverage-first-and-the-order-book-backfill-v3_coverage)
15. [The Backtest v3 tab (`v3_page`, `v3_smoke`, the web app)](#15-the-backtest-v3-tab-v3_page-v3_smoke-the-web-app)
16. [The forward test (`v3_forward`)](#16-the-forward-test-v3_forward)
17. [Every result recorded, in time order](#17-every-result-recorded-in-time-order)
18. [Where everything is stored](#18-where-everything-is-stored)
19. [Guards (tests) and the incidents behind them](#19-guards-tests-and-the-incidents-behind-them)
20. [What was planned and never built](#20-what-was-planned-and-never-built)
21. [Open questions / things that looked wrong](#21-open-questions--things-that-looked-wrong)

---

## 1. Why v3 exists and what "proven" means

**Plain words:** the app's earlier backtests kept finding strategies that looked good and then lost in
practice. A study on Oct 20-22, 2026 showed the picks were no better than random entries, and every cent of
the loss was trading cost. v3 is the redesign: cheaper orders, exits that fit the idea, the same dollar risk on
every trade, and a strict test against luck.

* Operator, Oct 22, 2026: *"i want to do backtest v3 where you will create the strategy for the research you
  made"*. Spec: `docs/superpowers/specs/2026-10-22-backtest-v3-design.md`; decisions inside it:
  `docs/superpowers/specs/2026-10-23-backtest-v3-part2-decisions.md`; plans:
  `docs/superpowers/plans/2026-10-22-backtest-v3-part1-engine.md`,
  `2026-10-23-backtest-v3-part2a-families-and-proof.md`, `2026-10-27-backtest-v3-part2b-github.md` (its end
  holds the build ledger of Oct 27-31, 2026, word for word).
* The research behind it: `docs/research/2026-10-22-why-the-system-does-not-profit.md` (Pro Trader: best of
  2,255 picks −$0.23 a trade, random −$0.22; median round trip 0.228%).
* The spec's definition of **proven** (spec "What success means"): (1) money after every cost on months it
  never saw; (2) beats random entries by more than luck, corrected for every idea and setting tried; (3) at
  least 300 unseen trades pooled; (4) a frozen practice room matching its prediction over 4+ weeks and 100+
  trades. Steps 1-3 are the code's proof test; step 4 was never built (section 20). A failed idea is listed
  with its numbers, never hidden.
* v1 and v2 are never written by v3 (`stores.V3`, ids hashed with `res="v3"`).

---

## 2. The v3 rules (`v3_rules`)

**Plain words:** the small set of rules every v3 trade obeys — when a waiting order counts as filled, when a
stop is hit, how big the trade is, how a trailing stop moves, and what funding costs. Written once so the
backtest and any future v3 practice room can never use two versions.

File: `tradingagents/v3_rules.py` (187 lines, all pure functions; times in epoch ms).

| name | value / rule |
|---|---|
| `RISK_USD` | 1.0 — dollars lost when a stop is hit; the tab's default |
| `RESEARCH_RISK_USD` | 5.0 — what the research measures at (operator's pick Oct 27, 2026: at $1, ETH's daily trend could not take one lot on 228 of 228 signal candles) |
| `ATR_N` | 20 — the average true range length |
| `TRAIL_ATR` | 3.0 — trailing stop = 3 x ATR(20) of the strategy's own timeframe |
| `LIQ_CEILING` | 0.8 — a stop must sit inside 80% of the liquidation distance (= `auto_trader.STOP_LIQ_CEILING`, held equal by a test) |
| `LEVERAGE_CAP` | 20 — never above the rooms' own 20x (= `auto_trader.LEVERAGE`); RCA-2026-10-23-C: the first tab run traded BTC at 64x |

Functions:

* `atr(high, low, close, n=20)`, `sma(close, n)` — plain rolling averages, `None` until `n` candles exist. The
  families' signals and the engine's exits read these same two, so a signal and its exit never disagree on an
  average.
* `limit_fill(side, limit, t, hi, lo, start, end)` — the first point (minute, or 5-minute bar where Gate's
  archive has a hole) whose price traded **through** a waiting order: a buy when the low is strictly below the
  limit, a sell when the high is strictly above. **A touch is not a fill** (the queue is not modelled; v3
  assumes the back of it).
* `marketable(side, limit, bid, ask)` — would the order match the book the moment it goes in (buy: ask <=
  limit; sell: bid >= limit). Gate fills that as a taker, so a post-only order is rejected instead. Measured
  Oct 23, 2026: 59,385 of 139,634 orders placed at the signal close on 63 coins (42.5%) were marketable.
* `stop_reached(side, stop, hi, lo)` — **a touch stops** (long: low <= stop; short: high >= stop). One rule
  for the trail, the stop in the fill minute, and the candle that proves a stop.
* `stop_fill` — a stop fills at the stop, or, when the whole point traded past it (a gap), at the best price
  that point actually traded.
* `safe_leverage(stop_frac, mmr, max_lev)` — the highest whole leverage where `stop_frac < 0.8 x (1/lev −
  maintenance rate)`; `None` if even 1x cannot keep the stop safe (`unsafe_stop`).
* `risk_size(risk_usd, entry, stop, contract_size, min_vol, mmr, max_lev)` — whole lots so the stop loses
  `risk_usd`: `contracts = int(risk / stop_frac / (contract_size x entry) + 1e-9)`; under one lot → `None`
  (`too_small`). Returns contracts, notional, leverage, margin (= notional / leverage), stop fraction.
* `trail_walk(...)` — each point is checked against the stop FIRST, then the stop moves `dist` behind that
  point's extreme, never loosened.
* `funding_paid(...)` — every settlement inside (entry, exit] at its own rate (a credit is negative). Any part
  of a hold outside the known history (more than one cycle before the first settlement or after the last)
  pays the **average known rate** per cycle and is flagged `estimated` (RCA-2026-10-23-B: a 41-hour hold had
  paid $0.00 as if measured). No history at all is never a measured zero.

Fees (from `auto_trader`): maker `MAKER_FEE_FLOORS["gate"] = 0.0002` (0.02%) via `maker_fee_floor()`, taker
`FEE_FLOORS["gate"] = 0.00075` (0.075%) via `fee_floor()`. The spec notes the account's real fees are unknown
until a Gate key is connected.

Status: **live** — used by every v3 walk (tab, research, forward test). Guards: `tests/test_v3_rules.py` (26),
`tests/test_v3_shared_rules_learn_the_waiting_order.py` (7: the shared v2 helpers `settle_in_minutes(
tp_through=True)`, `entry_refusal(entry="limit")` keep their old behaviour byte for byte by default).

---

## 3. The v3 engine (`v3_engine.walk`)

**Plain words:** takes one coin's candles and a list of "buy here / sell here" signals and plays every trade
the v3 way, minute by minute, paying every cost, and counts everything it could not measure.

File: `tradingagents/v3_engine.py` (631 lines). Entry point:

```
walk(bars, dirs, exit_spec, *, bar_s, contract, fees, flat_slip, fine=None, risk_usd=1.0,
     book=None, funding=None, start=0, closed=None, cost_check=True, forced=None) -> dict
```

`bars` = candles {t, o, h, l, c}; `dirs` = +1/−1/0 per candle; `fine` = (minute opens, highs, lows);
`contract` from `contract_of(fx.contract_spec(sym))`; `flat_slip` is **required** (no default — a market exit
with no recorded book pays the coin's own usual gap, never a free 0; CLAUDE.md rule 9); `book` = the recorded
per-minute order books (`cost_store.engine_book`).

### A trade, step by step

1. **Signal** on candle i (a closed candle). If it is the last candle → `no_next_bar`.
2. **Levels** (`_levels`) from the exit kind:
   * `trail`: stop = entry − side x 3 x ATR(20), no target, trail distance 3 x ATR;
   * `snap`: target = the 20-candle average at the signal (must be on the winning side, else `no_levels`),
     emergency stop 3 x ATR;
   * `fixed`: entry x (1 ∓ sl), target entry x (1 ± tp) — used by the tab for stored v2 signals.
3. **Size** (`_size`): `max_lev = min(contract max, 20)`; no safe leverage → `unsafe_stop`; under one lot →
   `too_small`.
4. **The runner's own cost check** (`_ask_runner` → `auto_trader.entry_refusal(entry="limit")`) at the minute
   the order goes in (the open of candle i+1), reading that minute's recorded book: maker fee in, taker fee +
   the far side's gap out, funding over `FUNDING_HOLD_BARS`; a refusal is `gate_blocked` / `chase_skip` /
   `closed_skip`. With `cost_check=False`, only the closed-market flag applies.
5. **Post-only placement** (`_placement`): the book of that minute (at most
   `auto_trader.CHASE_READING_MAX_AGE_S` = 59 s old by `book_history.book_age_s`) — if it already crosses the
   limit → `post_only_reject` (a missed trade); no fresh book → the order rests unchecked and is counted
   `placement_unmeasured`.
6. **Fill** (`_fill`): the limit is the signal candle's close; it may fill only inside the **next candle**. The
   minutes decide when they show a trade-through; the candle rule decides (counted `fill_by_candle`) when there
   are no minutes, or the minutes show none but the candle's own low (sell: high) is past the limit. Never
   filled → `missed`. Every missed order (rejected or not traded through) is kept with its **market twin**
   (`_market_twin`: what a market entry would have made), so a waiting fill always pays the maker fee by
   construction.
7. **The exit**, walked over the minutes of each later candle:
   * the point the order filled in can **stop** the trade but never win it or move its trail (its high may
     have come before the fill — "a fill may only see price the order was exposed to");
   * `trail`: `trail_walk`; with `ma_n`, also out at a candle close on the wrong side of the n-day average
     (`MA`);
   * `snap`: target resting as a waiting order (traded through, maker fee) → `TP`; emergency stop → `SL`;
     out at the close of the 24th candle → `TIME`;
   * `fixed`: target resting (maker), stop at the market (taker + gap);
   * `forced`: v3_strength's weekly rank exit at the close of a flagged candle, at the market → `RANK`; a stop
     or target reached first still comes first;
   * a trade still open when the walk ends → `END`, marked at the last close and paying a market exit.
8. **What the minutes cannot show** is settled by the candle rule and counted: a whole candle with no points
   (`no_points`, `settled_by_candle`), points that miss the candle's own high/low (`partial_points`), a stop
   the candle proves while no point shows it (RCA-2026-10-23-A: a hole in the minutes had turned a −$1.05
   stop-out into +$0.48). When the points show a target (or a later trail exit) but the candle proves the stop
   too, nothing orders them: the **stop** is booked and counted `unclear` (worst case).
9. **Costs**, all on the entry's notional: maker fee in; out, maker at a resting target, else taker + the exit
   minute's recorded gap (the coin's flat gap where none was recorded → `cost_unmeasured`); funding by
   settlement (`funding_estimated` when partly outside the history).

`COUNT_KEYS` (every walk returns all 17): missed, post_only_reject, placement_unmeasured, unsafe_stop,
too_small, no_levels, gate_blocked, chase_skip, closed_skip, cost_unmeasured, funding_estimated,
settled_by_candle, fill_by_candle, unclear, no_points, partial_points, no_next_bar.

A contract that cannot be measured is refused **by name** (`_check_contract` / `contract_of`): lot size or
maintenance rate missing or <= 0, max leverage < 1, min leverage < 1 → `ValueError` ("unknown is not zero" — a
missing maintenance rate read as 0 would give a 3% stop 20x where Gate's real 5% allows 11x).

Each trade record carries side, signal/entry bar, entry ms and price, contracts, notional, leverage, margin,
`stop_px` and `target_px` (the opening ones; added for Part 2b), exit, `why` (TP/SL/TRAIL/MA/TIME/END/RANK) and
pnl. After an exit, the walk resumes on the candle the trade closed in (it may signal again). One position at
a time per walk.

Status: **live**. Guards: `tests/test_v3_engine.py` (63), `tests/test_v3_smoke.py` (6).

---

## 4. The universe and the plan files (`v3_universe`)

**Plain words:** before any run, the PC decides, month by month, which coins each idea is allowed to trade,
using only data known at that time (no hindsight), and writes it to a "plan" file that every GitHub machine
reads. The plan also holds BTC's daily "mood" and the weekly strength rankings.

File: `tradingagents/v3_universe.py` (453 lines).

| constant | value |
|---|---|
| `WINDOW_DAYS` | 365 (the plan's window ends at a UTC midnight) |
| `LIQUID_TOP` | 50 — top crypto by 30-day traded value at each month start |
| `VALUE_DAYS` / `VOL_DAYS` | 30 / 60 |
| `STRENGTH_DAYS` | 14 — the strength rank's return |
| `MOOD_DAYS` | 50 — BTC's mood average |
| `CALM_KINDS` | metals, indices, forex |
| `VOL_INDICES` | BVOL, EVOL, GVZ, VOLX (never calm: they jump by design) |
| `STABLECOINS` | USDC, USDT, FDUSD, TUSD, DAI, USDE, PYUSD, USDD, BUSD, USD1, RLUSD, USDP, GUSD, USDS, USDG (never calm or liquid). FRAX was removed: RCA-2026-10-23-D (Gate's FRAX trades at $0.26) |

### Plan kind "universe" (`build`, default, file `research/v3/plan.json`)

* **Liquid** crypto: `venue.kind == "crypto"`, top 50 by 30-day traded value at each UTC month start. A day's
  value = volume (contracts) x **today's** contract size x close (said in the file).
* **Calm**: every metals/indices/forex contract every month, plus the calmest third (rounded up) of that month's
  liquid coins by 60-day realized volatility (std of daily log returns), only coins with their full 60 days.
* **BTC's mood** (`mood_of`): each daily close vs its 50-day average, known only once that day closed.
* **Strength ranks** (`_ranks`): each Monday 00:00 UTC, that month's liquid coins by 14-day return, best
  first; a coin missing a close is not ranked.
* `left_out` names each volatility index and stablecoin with why; `skipped` names every coin that could not be
  read.

### Plan kind "all" (`build_all`, file `research/v3/plan-all.json`, added Nov 03, 2026)

Operator, Nov 03, 2026: *"can you run backtest for v3 for all coins all time frame and all strategy"*. Every
contract Gate trades (less the left-out ones) is in **both** groups (liquid and calm) — so in every family's
universe, long and short where the family takes each side — in every month it has a daily candle that opened
in that month and closed by the plan's end. Monday ranks run over that whole membership; BTC's mood unchanged.
`kind: "all"` is inside the id; a plan with no `kind` key is the universe kind, its id unchanged.

### Identity

`plan_id(plan)` = 16 hex of blake2b over the JSON (keys sorted) without `built`, `built_s`, `id`. Two builds
of one UTC day share an end instant, so only the content tells them apart (RCA-2026-10-27-A). Every coin record
is stamped with it; records of two plan ids are never pooled. `find_plan(pid)` finds the plan file in
`research/v3/plan*.json` whose id matches (how a GitHub machine finds the plan it was sent).

### The plan files on disk (read Dec 14, 2026)

| file | kind | id | window (printed in New York time; ends at UTC midnight) | coins in a group | left out | skipped |
|---|---|---|---|---|---|---|
| `research/v3/plan.json` | universe | `9adb48e10e60a9ee` | Oct 29, 2025 8:00pm → Oct 29, 2026 8:00pm, 13 months; built Oct 30, 2026 2:15pm | 228 (liquid 50, calm 45 in the last month) | 6 | 0 |
| `research/v3/plan-all.json` | all | `a36077ee3f993e46` | Nov 02, 2025 7:00pm → Nov 02, 2026 7:00pm; built Nov 03, 2026 5:22am | 1,064 | 6 | 0 |
| `research/v3/plan-all-2025.json` | all | `a9ed77908e361b67` | Nov 01, 2024 8:00pm → Nov 01, 2025 8:00pm; built Nov 04, 2026 6:56pm | 456 | 6 | 0 |

Earlier plans (e.g. id `aa18553360e8b012`, end Oct 24, 2026, used by the 3-coin check) were overwritten in the
working tree and live only in git history.

CLI: `python -m tradingagents.v3_research plan [--kind universe|all] [--out FILE] [--end YYYY-MM-DD]`
(`--end` builds another year's window; added Nov 04, 2026 for the 2025 plan). Survivorship bias is said
beside every verdict (`SURVIVORSHIP`): only contracts traded today are candidates.

Guards: `tests/test_v3_universe.py` (23), `tests/test_v3_all_plan.py` (10), `tests/test_v3_plan_end_option.py`
(2).

---

## 5. The four idea families (`v3_families`)

**Plain words:** four classic trading ideas from the literature, each with two or three settings that were
written down **before** any test, so the test cannot be tuned to the data.

File: `tradingagents/v3_families.py` (268 lines). A signal holds on **every** candle its rule holds; the engine
places a waiting order on the first one and, after an exit, on the next candle that still signals.

| family | prefix / setting key | entry rule (long; short mirrors) | settings | timeframes | longs allowed in | shorts allowed in | exit |
|---|---|---|---|---|---|---|---|
| `v3_trend` | `n20`, `n50`, `n100` | close > its n-day SMA AND that SMA > its value 5 days ago (`TREND_LAG_DAYS`). Short: close < SMA < SMA 5 days ago | n = 20, 50, 100 days (on 4h: 6n candles) | 1d, 4h | liquid or calm | calm | trailing stop 3 x ATR(20), never loosened; no target; also out at a close past the n-day average (`MA`) |
| `v3_breakout` | `n20`, `n50` | close > highest high of the N candles before it (`pro_indicators.donchian`) AND the 100-day SMA (`BREAKOUT_MA_DAYS`) rising vs 5 days ago. Short: close < lowest low and SMA falling | N = 20, 50 days | 1d | liquid or calm | calm | trailing stop 3 x ATR(20), no target |
| `v3_strength` | `k3`, `k5` | on the daily candle that **closes** at a Monday 00:00 UTC, the coin's plan rank (14-day return among that month's liquid coins) is in the top K. Long only | K = 3, 5 | 1d | liquid | none | trailing stop 3 x ATR(20); forced out (`RANK`) at a later Monday 00:00 rank outside the top 2K (`STRENGTH_KEEP` = 2), or off that month's liquid list |
| `v3_snap` | `k1.5`, `k2` | close <= SMA(20) − k x ATR(20) → long; close >= SMA(20) + k x ATR(20) → short | k = 1.5, 2.0 | 1h, 4h | calm | calm | target = the 20-candle SMA at the signal, resting (maker); emergency stop 3 x ATR(20); out after 24 candles (`SNAP_MAX_BARS`) |

Details from the code:

* `LEAD_BARS = 300` lead-in, or the rule's own lookback when longer (`lead()`): trend n50 on 4h = 330, n100 on
  4h = 630; breakout = max(N+1, 105 days); snap/strength = 20.
* Strength forced-exit subtleties (RCA-2026-10-23-E, RCA-2026-10-27-B): a Monday the plan holds no ranking for
  (past its end) forces nothing, so a trade open at the plan's end is `END`, not `RANK`; a ranked Monday that
  left out a coin still in the month's liquid list (missing a close) forces nothing either. Only a candle
  closing AT Monday 00:00 is ever flagged. Strength's order goes in at the rank (the candle closing then, not
  opening then — corrected Oct 23, 2026).
* `entry_days()`: strength can only enter on Monday-closing candles (that is what its random entries draw
  from); the others every candle.
* `combos()` = every (family, setting, tf, filter) = **63**; `judged()` = every (family, tf, filter) = **27**:
  trend 1d (4 filters) + trend 4h (5) + breakout 1d (4) + strength 1d (4) + snap 1h (5) + snap 4h (5).
* `NOT_TRIED = {("funding_minutes", "1d")}`: every 1d order goes in at 00:00 UTC, a funding settlement on every
  cycle, so the filter would block them all (operator, Oct 27, 2026, before any full run). It replaced an
  earlier ruling that counted them (70 combinations, 30 groups, z 3.384).
* `verdict_id(family, tf, filter)` = `row_code("ALL", tf, family, 0,0,0, "flat", plan="judged|<filter>",
  res="v3")` — e.g. #MGG4HBX3 is trend 1d none, #TYB6WLRZ trend 4h none, #NK3VPRN5 snap 1h none.

Variant count: 3 + 2 + 2 + 2 = 9 settings; 14 family-setting-timeframes; 63 combinations with filters.

Status: research only (used by the research, the tab's family runs, and the forward test). Guards:
`tests/test_v3_families.py` (22).

---

## 6. The filters (`v3_filters`)

**Plain words:** extra "don't trade now" rules laid on top of every idea, to see whether they help. Each is
judged at the minute the order would go in, using only what was known by then.

File: `tradingagents/v3_filters.py` (126 lines). `masks(name, ...)` returns, per candle, (longs allowed,
shorts allowed, a count name) so the random entries can be drawn from the same allowed candles.

| filter | rule | counted where it cannot judge |
|---|---|---|
| `none` | no filter | — |
| `btc_mood` | a crypto alt-coin's **longs** only while BTC's last closed daily candle is above its 50-day average. BTC itself and non-crypto contracts pass | `mood_unknown` (passes) |
| `busy_hours` | stock tokens: orders only 9:30am-4:00pm New York on a weekday (`daytime_rule.in_market_hours`); every other contract: no order on a UTC Saturday or Sunday. (No universe holds stock tokens, so only the no-weekend half bites — said on the verdict) | — |
| `funding_side` | no long when the last settled rate (stamped strictly BEFORE the order) is in the top 10% (`SIDE_SHARE`) of the coin's settlements over [order − 30 days, order); no short in the bottom 10%; ties count against | `funding_unknown` (passes) when the history does not cover the 30 days |
| `funding_minutes` | no order within 5 minutes (`SETTLE_GAP_MS`) either side of a funding settlement. Orders go in on the hour, so it blocks every order on a settlement hour: every 4h order of a 4-hour-cycle coin, half the 4h orders of an 8-hour coin, 6 or 3 of 24 1h orders. Not tried on 1d | `settle_by_cycle` (outside the history it judges by the contract's cycle from 00:00 UTC) |

RCA-2026-10-23-F: Gate stamps a settlement on the hour in some months and 0-7 s past it in others; an "at or
before" rule flipped 55 of BTC's 776 daily side decisions, hence "stamped before the order".

The spec's filter #8 `crash_guard` (open interest + funding + rising volatility) is **not built**: no reader
serves open-interest history (`v3_research.CRASH_GUARD` says so). Filter #10 `when_map` is not built either.

Guards: `tests/test_v3_filters.py` (10).

---

## 7. One coin's measurement (`v3_measure`)

**Plain words:** for one coin, read everything once (candles, a year of minutes, order books, funding), then
run every idea, setting and filter twice — on the older 275 days and on the newest 90 unseen days — plus 200
random runs on the unseen days, and keep it all in a compact record.

File: `tradingagents/v3_measure.py` (461 lines). Entry: `measure_coin(sym, plan, *, runs=200, risk_usd=None,
fx=None, log=None)` (risk `None` → `RISK_USD` $1, so the research passes $5 explicitly).

* **Windows** (`windows(plan)`): start = plan end − 365 days; split = end − `UNSEEN_DAYS` (90) days; end = the
  plan's end — the plan's, never the clock, the same for every machine.
* **One read** (`prefetch` → `read_window`): each timeframe's candles with its longest lead-in; minutes via
  `backtest_report.fine_bars` (Gate's 1m archive, 5m bars over its holes); order books
  `cost_store.engine_book`; funding from 31 days (`FUNDING_PAD_DAYS`) before the start; the listing
  (`contract_of`); fees; the coin's **own flat gap** (`flat_gap`: median of its recorded minutes whose book did
  not run out, `cost_store.usual_slip`; else one live book reading; else the app's paper figure — each named).
* **The older walk**: candles from the start to the split; its minutes, books and funding are **cut at the
  split** (`_before`) so a setting can never be chosen on an unseen price. Its flat gap is the older days' own
  median (`older_gap`) once they have readings (after the Oct 30-31 backfill they do), else the whole window's,
  and `flat_slip_older_source` says which. A trade open at the split closes `END`.
* **The unseen walk**: the newest 90 days, the lead-in read by the indicators only.
* **A signal counts** only in months the coin is a member of the family's universe, on the sides that
  membership allows, where the filter lets the order through — a per-candle mask on the signal
  (`allowed`, `dirs_of`, `_signals`), never a filter on trades afterwards. A signal's month is the month its
  order goes in (the signal candle's close).
* **Random runs**: `RUNS` (200) per combination on the unseen walk (`_random_runs`), for **every** setting so
  the choice stays blind.
* **Record** (`VERSION = 2`): `coin, kind, plan_id, plan_end_ms, unseen_months, families, runs, risk_usd,
  windows{tf: start/split/end labels + ms + candle counts}, combos{"family|setting|tf|filter": {older, unseen,
  random, random_short, random_in_trade, random_refused}}, skipped{tf: why}, pre{coverage, flat gaps, ...}`.
  Trade rows are compact: `ROW_FIELDS = (signal_ms, entry_ms, exit_ms, side, pnl, why, stop, target)` (stop
  and target as fractions of the entry, added in version 2; version 1 had the first six and is refused when
  mixed — RCA-2026-10-28-A).
* A timeframe with fewer than 2 older or 2 unseen candles is skipped and named.
* Window labels are stored as instants and printed through this PC's clock (`window_when`; RCA-2026-10-30-E:
  GitHub printed UTC, this PC New York time, for one instant).

Guards: `tests/test_v3_measure.py` (36).

---

## 8. The luck bar — random entries (`v3_random`)

**Plain words:** to know whether an idea is better than luck, the same coin is traded 200 times with random
entry times — same months, same sides, same exit, same costs, same number of orders — and the idea must beat
them.

File: `tradingagents/v3_random.py` (76 lines). `RUNS = 200`.

* `entries_by_month(walked, t, bar_ms)` counts the real run's ORDERS (trades + missed orders) by (month of the
  order minute, side).
* `candidates(...)`: the candles each (month, side) may be drawn from — tradable signal candles where the side
  is allowed by universe and filter, and (strength) on Monday-closing candles only.
* `draw(n, wanted, cands, seed)`: a partial Fisher-Yates shuffle with `random.Random(seed)`; seed =
  `seed_of(coin, tf, family, filter, run)` (blake2b), so any machine reproduces it.
* The random run is walked by the same `v3_engine.walk`. An entry inside the run's own open trade is not taken,
  and a snap drawn on the far side of its average has no target (`no_levels`), so random runs usually trade
  **fewer** times than the real run. Ruled Oct 27, 2026: this is kept — it can fail a real edge at "random",
  never pass a false one. Every verdict prints the shortfall (`random_runs`: runs, traded, real trades, median
  trades, and why the other entries never traded: short / in_trade / engine counts).

Example from the published universe-2 verdict #MGG4HBX3 (trend 1d none): real 341 unseen trades, random runs'
median 235.5; not traded: 31,071 inside an open trade, 35,015 post-only rejects, 2,925 unsafe stop, 2,583
missed, 237 too small, 73 cost-check refusals.

Guards: `tests/test_v3_random.py` (6).

---

## 9. The proof test (`v3_proof`)

**Plain words:** for each idea + timeframe + filter, pick the best setting on the older days only, then judge
it on the 90 unseen days pooled over every coin. It passes only if it makes money, beats the random runs by a
wide, luck-corrected margin, still makes money when bad days are resampled, and has at least 300 trades.

File: `tradingagents/v3_proof.py` (381 lines). Pure.

| constant | value |
|---|---|
| `ALPHA` | 0.05 |
| `TRIED` | `len(combos())` = 63 |
| `Z` | Φ⁻¹(1 − 0.05/63/2) = **3.355** |
| `MIN_CHOOSE` | 30 pooled older trades for a setting to be eligible |
| `MIN_UNSEEN` | 300 unseen trades |
| `BOOT_DRAWS` | 2,000 |
| `CHECKS` | profit → random → bootstrap → trades (the first failing one names the verdict) |

1. **CHOOSE** (`choose`): best profit a trade after costs on the older walks, pooled over the coins, among
   settings with >= 30 older trades; a tie goes to the simplest (the family's first setting). None eligible →
   `failed: "choose"` with why (`_blocked_all`: "<filter> blocked all N signals"; `_refusal_words`: e.g. "228 of
   228 signals over the 3 settings ... were under one lot at $1.00 risk").
2. **JUDGE** the chosen setting on the pooled unseen walks:
   * `profit`: profit a trade > 0;
   * `random`: profit a trade > max(mean + z x sd of the 200 pooled random runs' profit a trade, the best run)
     (`random_bar`; 200 runs cannot show a 1 − α/2 tail by counting, so a normal curve is fitted, the best run a
     floor);
   * `bootstrap`: profit a trade − z x the day-clustered standard error (2,000 seeded draws of the unseen
     trading days, a trade's day = the UTC day it closed) > 0;
   * `trades`: >= 300 unseen trades.
3. Every verdict is kept with `summary` (trades, wins, losses, win rate, break-even win rate, profit, per trade,
   worst losing run and its length, open at end), `older` table, `random`, `random_runs`, `bootstrap`, the
   engine's counts (`tally`), leverage and notional ranges, notes (survivorship, filter notes).

`_refuse_mixed` refuses to pool a coin listed twice or coins with different `risk_usd`, `runs`, `plan_end_ms`,
`plan_id` or `version`. A pooled verdict's window is the plan's split and end, candle counts summed
(RCA-2026-10-23-G).

Note: the decisions doc still says "α = 0.05 / 70" in one place; the code (and the rest of the doc) use 63.

Guards: `tests/test_v3_proof.py` (39).

---

## 10. Part 2a on this PC (`v3_research`)

**Plain words:** a command to build the plan and measure a few coins on this PC — a check that the machinery
works, never the proof.

File: `tradingagents/v3_research.py` (534 lines).

```
.venv/Scripts/python -m tradingagents.v3_research plan [--kind universe|all] [--out FILE] [--end YYYY-MM-DD]
.venv/Scripts/python -m tradingagents.v3_research run BTC_USDT ETH_USDT XAU_USDT [--runs 200] [--risk 5] [--label local] [--plan FILE]
.venv/Scripts/python -m tradingagents.v3_research judge [--runs] [--risk] [--label] [--plan]
```

* Writes only the plan file and `stores.V3.home/research/<label>/` (`<COIN>.json.gz` per coin +
  `verdicts.json` with `plan_id, plan_end, risk_usd, runs, coins, judged_at, verdicts`).
* Prints COVERAGE FIRST (each coin's order-book coverage, older and unseen) before any verdict.
* A label is one plain folder name (`plain_label`: `[A-Za-z0-9_.-]+`, no Windows device names like CON/NUL/COM1,
  no trailing "."); a label that is a GitHub run name is refused (`v3_cloud.run_named`).
* A failed coin is named, its old record dropped, the others still measured, exit code 1.
* `split_records` / `differences` leave out (naming the field and both values) any record of another plan
  build, end, risk, run count or record version.
* `exit_words(family, key, tf)` turns a setting's exit into words from the code's own numbers (used by the tab,
  pages, forward test).

**Result recorded — the 3-coin check** (Oct 27, 2026 7:54am, label `local`, plan `aa18553360e8b012`, BTC, ETH,
XAU, $5 risk, 200 runs): **0 of 27 passed** — 10 failed at random (all 9 trend groups and snap 4h
funding_side), 9 at profit (the other snap groups), 8 at choose (all breakout and strength groups: too few
trades). Shown on the tab as "Check only — 3 coins, not the proof".

Guards: `tests/test_v3_research.py` (34).

---

## 11. Part 2b on GitHub (`v3_cloud`, `v3.yml`, `v3_shard.py`)

**Plain words:** the full measurement runs on GitHub's machines across all three accounts (60 machines). The PC
deals the coins, starts the runs, and later brings every coin's record home.

Files: `tradingagents/v3_cloud.py` (755 lines), `.github/workflows/v3.yml` (99), `.github/scripts/v3_shard.py`
(247).

```
python -m tradingagents.v3_cloud dispatch <name> [--coins A,B] [--plan FILE] [--force]
python -m tradingagents.v3_cloud redo <name> <owner/repo> [--force]
python -m tradingagents.v3_cloud collect <name>
python -m tradingagents.v3_cloud retry <name> [--abandon]
python -m tradingagents.v3_cloud progress
python -m tradingagents.v3_cloud parity <folder> <coin> <local-label>
```

**dispatch** (`dispatch`):
* refused between 12:45am and 5:00am without `--force` (`cq_search.quiet_hours`: the nightly jobs need the
  machines);
* the plan file must be the same git blob as on this checkout's local `origin/main` ref (`plan_on_main`; run
  `git fetch origin` first) — its id travels as v3.yml's `plan_id`;
* **a name is used once** (`_refuse_reuse`, RCA-2026-10-29-A): a second round needs a new name (hence
  `universe-2`); `<name>-redoN` is `retry`'s alone; a local `--label` of the same name is refused;
* coins dealt by `cloud_sweep.split_coins` over `forecast_v2_daily.fleets_now()`; each fork synced
  (`sync_fleet`) first; `SHARDS = 20` machines per account;
* the state (`cloud/<name>.json`) is saved BEFORE the first dispatch, and the plan as dispatched is copied to
  `cloud/<name>.plan.json` (the run is judged under that copy, never a rebuilt plan);
* an account that refuses is named, the others still run; `redo <name> <repo>` starts one share alone (adopts
  a run GitHub listed late).

**v3.yml**: 4 inputs (shards, coin_list, label, plan_id), `TA_VENUE: gate`, matrix of shards, `timeout-minutes:
350`, pandas 3.0.5 / numpy 2.5.2 pinned to the PC's versions, artifacts `v3-out-<shard>` (`out/v3/*.json.gz`,
`out/v3-report-*.json`) uploaded `if: always()`, kept 30 days.

**v3_shard.py** (one machine):
* refuses (exit 2, reason in its report) when the venue is not Gate, the plan cannot be read, no plan id was
  sent, the checkout's plan id differs, or its coin list is EMPTY (an empty list would mean the whole market to
  `sweep_shard` — RCA-2026-10-28-B);
* claims coins one at a time off the sweep-progress branch board (`sweep_shard.coin_stream`), measures each
  with `measure_coin` at $5 and 200 runs, writes `out/v3/<coin>.json.gz` stamped with `machine` (account, run,
  shard, commit) the moment it is done;
* a coin that raises is deleted and redone alone after the others, up to `COIN_RETRIES = 2`; no retry starts
  after `RETRY_CUTOFF_S` (4.8 h); one left is settled "not redone: out of time"; a claimed coin is named from
  the moment it is claimed (a killed machine leaves it `unfinished`).

**collect** (`collect` → `land`): downloads each account's artifacts to `cloud/run-<id>/`, lands into
`research/<name>/` only records whose plan id, end, risk, runs and record version match the run and whose coin
is on its board; first copy wins; a folder holding another plan's records is refused whole; every other coin
is named once in exactly one list (`failed`, `unmeasured`, `left_out`, `not_reached`, `refused_records`,
`landed_since`); a failed download is named and the others still land. `retry` redoes only failed /
unmeasured / unreached coins as `<name>-redoN` into the same folder (refused while a download failed unless
`--abandon`, or while the previous redo is uncollected). `parity` compares a GitHub record with a PC record
field by field (ignoring `seconds`, `machine`).

All five real runs (from `cloud/progress.json`): every one green, 3 runs each (one per account), 0 refused, 0
failed, 0 unreached.

| run | dispatched | coins | plan | GitHub runs | collected |
|---|---|---|---|---|---|
| pilot | Oct 30, 2026 2:16pm | 20 (the plan's named pilot coins) | 9adb48e10e60a9ee | 41105396544, 41105417234, 41105442053 | 2:20pm, 20/20, 1.8 MB |
| universe | Oct 30, 2026 9:27pm | 228 | 9adb48e10e60a9ee | 41155448531, 41155459022, 41155469916 | 9:37pm, 228/228, 5.6 MB, 52.5 s median a coin |
| universe-2 | Oct 31, 2026 4:45pm | 228 | 9adb48e10e60a9ee (same plan on purpose, Ruling P) | 41240344328, 41240356363, 41240368391 | 4:54pm, 228/228, 5.2 MB |
| all-coins | Nov 04, 2026 2:35pm | 1,064 | a36077ee3f993e46 (all) | 41898428067, 41898454715, 41898479718 | 3:21pm, 1,064/1,064, 79 MB |
| all-2025 | Nov 04, 2026 7:04pm | 456 | a9ed77908e361b67 (all, 2025) | 41938589731, 41938607884, 41938626225 | Nov 05, 2026 5:27am, 456/456, 52 MB |

Guards: `tests/test_v3_cloud.py` (40), `tests/test_v3_shard.py` (11), `tests/test_v3_all_coins_cloud.py` (6).

---

## 12. The pooled verdict store (`v3_verdicts`) and its results page (`v3_results_page`)

**Plain words:** judges a collected run with the proof test (all coins pooled) and saves every verdict; a
second command turns it into a web page with the full standard kit.

```
python -m tradingagents.v3_verdicts publish <name>       # never a -redoN name: the family's name
python -m tradingagents.v3_results_page <name>           # -> stores.V3.home/pages/<name>.html
```

* `v3_verdicts.build` judges the run **family** (the run and every `-redoN`) with `v3_research.report` →
  `v3_proof.verdicts`, under the run's kept plan copy (`load_family`); writes `~/.tradingagents/v3/verdicts.json`
  (store `VERSION = 3`, swapped whole, retried while the site reads it) and a kept copy
  `verdicts/<name>-<ms>.json` that nothing deletes (`keep_and_swap`).
* The file says what it was judged under: name, plan id / start / split / end, risk, runs, tried, z, judged_at,
  GitHub runs, coins judged out of the plan's coins, `dispatched`, unseen months, `lines` (the printout) and
  `not_judged` — every plan coin not judged named ONCE in one true bucket (`BUCKETS`: not_reached, failed,
  unmeasured, left_out, refused_records, downloads_failed, shares_refused, machines_refused, other_records,
  no_walk, not_dispatched) — RCA-2026-10-28-D.
* Each verdict also carries `levels` (its unseen trades' stop and target sizes: least, median, most) and
  `costs` (`v3_coverage.verdict_costs`: the share of entries and exits settled without their own minute's
  book, older and unseen).
* "Pilot ... not the proof" heads the tab and page only for a run SENT fewer coins than its plan holds
  (RCA-2026-10-30-H).
* The results page: one row per judged group, id first, every figure worked out in the page from the pooled
  unseen trades (`[coin, entry s, exit s, side, profit x 10,000, exit kind, stop x 100,000, target x 100,000 or
  −1]`); risk box rescales every dollar (measured at $5); "last N days" re-adds trades that CLOSED in the window
  (not a new walk — said); max TP % and max SL % are ceilings on every trade's own target/stop (a trailing stop
  has no target, so any max TP % hides it); find by ID; paged log with TOTAL PROFIT; typical-cost share column.
  **It refuses to build** when a row's trades or profit disagree with its verdict (RCA-2026-10-28-E).
* Published page: https://claude.ai/artifact/2VnrHXD23NsYgvnjcYcjgE (universe, then version 2 = universe-2).
  Local files: `pages/universe.html`, `pages/universe-2.html`.

### The verdicts recorded (all at $5 risk, 200 runs, z 3.355, 63 tried)

| publish | judged | coins | passed | failed at |
|---|---|---|---|---|
| pilot (Oct 30, 2026 4:52pm) | 20 of 228 (208 "not dispatched") | 20 | **0 of 27** | profit 19, random 4, choose 4 (strength) |
| universe (Oct 30, 2026 9:38pm) | 221 of 228 | 221 | **0 of 27** | profit 26, random 1 (#ZWEDE43R strength 1d btc_mood k5, +$10.00 over 15 trades) |
| universe-2 (Oct 31, 2026 4:54pm and 4:59pm; the live `verdicts.json`) | 221 of 228 | 221 | **0 of 27** | profit 23, random 4 |

The 7 coins with no measured timeframe (bucket `no_walk`): B200, H100, MARSCOIN, PONS, SLV, USDBRL, 牛来.

Window for universe / universe-2: older days to Jul 31, 2026 8:00pm, unseen Jul 31 → Oct 29, 2026 8:00pm (New
York time).

**universe-2, every group** (unseen days, pooled; "bar" = the random bar a trade had to beat):

| id | family | tf | filter | setting | trades | win % | $/trade | profit | random bar | failed |
|---|---|---|---|---|---|---|---|---|---|---|
| MGG4HBX3 | trend | 1d | none | n100 | 341 | 19.4 | −1.00 | −341.49 | −0.057 | profit |
| 569ENF58 | trend | 1d | btc_mood | n100 | 329 | 20.1 | −0.97 | −318.17 | −0.007 | profit |
| 3VRKGX8X | trend | 1d | busy_hours | n100 | 315 | 19.4 | −1.02 | −319.85 | 0.042 | profit |
| B6KPMDA3 | trend | 1d | funding_side | n100 | 334 | 19.8 | −1.01 | −337.34 | −0.089 | profit |
| TYB6WLRZ | trend | 4h | none | n100 | 1,334 | 23.5 | −1.13 | −1,506.45 | −0.546 | profit |
| MFVLGTK9 | trend | 4h | btc_mood | n100 | 1,267 | 24.2 | −1.10 | −1,398.93 | −0.465 | profit |
| 9US4SKW4 | trend | 4h | busy_hours | n100 | 1,266 | 23.1 | −1.24 | −1,565.78 | −0.551 | profit |
| BTMFWLVW | trend | 4h | funding_side | n100 | 1,317 | 23.8 | −1.12 | −1,478.30 | −0.517 | profit |
| 5ECGRK3J | trend | 4h | funding_minutes | n50 | 851 | 27.8 | −0.71 | −604.48 | −0.275 | profit |
| Z24WHVNM | breakout | 1d | none | n50 | 49 | 26.5 | −1.03 | −50.52 | 4.611 | profit |
| JRH44U3B | breakout | 1d | btc_mood | n50 | 48 | 27.1 | −0.96 | −45.85 | 4.336 | profit |
| FHZPWRDV | breakout | 1d | busy_hours | n20 | 52 | 26.9 | −1.03 | −53.69 | 3.407 | profit |
| 9XZ2WMNP | breakout | 1d | funding_side | n50 | 48 | 27.1 | −0.97 | −46.51 | 4.506 | profit |
| RDLZSA2T | strength | 1d | none | k5 | 17 | 47.1 | +1.29 | +21.87 | 8.522 | random |
| ZWEDE43R | strength | 1d | btc_mood | k5 | 15 | 40.0 | +0.67 | +10.00 | 5.929 | random |
| QN6MU9EC | strength | 1d | busy_hours | k5 | 17 | 47.1 | +1.29 | +21.87 | 6.413 | random |
| CPD9D2DN | strength | 1d | funding_side | k5 | 15 | 40.0 | +1.28 | +19.20 | 7.240 | random |
| NK3VPRN5 | snap | 1h | none | k1.5 | 3,018 | 50.3 | −0.78 | −2,342.26 | −0.159 | profit |
| EJVUTM79 | snap | 1h | btc_mood | k1.5 | 2,924 | 50.2 | −0.79 | −2,318.39 | −0.138 | profit |
| FEBDAVAF | snap | 1h | busy_hours | k1.5 | 2,508 | 48.1 | −0.96 | −2,411.08 | −0.177 | profit |
| LAVCUNPR | snap | 1h | funding_side | k1.5 | 2,898 | 50.7 | −0.74 | −2,152.67 | −0.061 | profit |
| RCV664MD | snap | 1h | funding_minutes | k1.5 | 2,847 | 50.4 | −0.75 | −2,122.77 | −0.129 | profit |
| 9K4T4TC4 | snap | 4h | none | k2 | 683 | 48.6 | −0.63 | −433.35 | 0.232 | profit |
| LJFFY38R | snap | 4h | btc_mood | k2 | 673 | 48.1 | −0.66 | −445.06 | 0.167 | profit |
| ALLKJBLC | snap | 4h | busy_hours | k2 | 623 | 47.4 | −0.74 | −458.40 | 0.175 | profit |
| LTQ2B95G | snap | 4h | funding_side | k2 | 663 | 49.0 | −0.64 | −421.51 | 0.231 | profit |
| NY2UM53K | snap | 4h | funding_minutes | k2 | 435 | 47.8 | −0.81 | −352.98 | 0.340 | profit |

What changed between universe and universe-2: only the older days' order-book costs (filled between the runs:
older legs paying a typical cost fell from ~85% to ~1-2%). 20 groups were identical trade for trade; 7 chose
another setting (strength k3 → k5 on 3 filters; breakout 1d none/btc_mood n20 → n50; trend 4h funding_minutes
n100 → n50); none passed.

Guards: `tests/test_v3_verdicts.py` (24), `tests/test_v3_results_page.py` (26), `tests/test_backtest_v3_store.py`
(4).

---

## 13. Per-coin verdicts (`v3_per_coin`, `v3_per_coin_page`)

**Plain words:** the operator asked which coin x idea combinations are profitable even with a low win rate. So
each coin is judged on its own: choose the setting on that coin's older days, call it PROFITABLE if it made
money after every fee with 20+ unseen trades, and show beside it what that coin's random runs made.

```
python -m tradingagents.v3_per_coin publish <name>        # -> stores.V3.home/verdicts-per-coin.json (+ kept copy)
python -m tradingagents.v3_per_coin_page <name>           # -> stores.V3.home/pages/<name>-per-coin.html
```

* `MIN_OLDER = 10` older trades; the chosen setting must have **made money** on the older days (older profit
  after fees > 0 — added Nov 03, 2026, commit c2bb7144: on universe-2's records the count went from 61 vs 20.4
  luck to 31 vs 6.3, after #7K7HF62W XAL snap 1h had been chosen at −$1.05 a trade on its older days); a tie to
  the simplest; none = "could not choose" (too few trades, or "no setting made money on the older days (best:
  ...)").
* `MIN_UNSEEN = 20` unseen trades and profit > 0 → PROFITABLE.
* Beside it: the coin's own 200 random runs of that setting — median profit, `luck_share` (share that made at
  least as much), `luck_profitable` (share that would be PROFITABLE by the same rule). Summed over rows that
  chose, `luck_profitable` = what luck alone would give.
* `row_id` hashed from coin + group + chosen setting with `res="v3"`. Every row carries every field (kit F).
* The page: rows as arrays aligned to one header, trades as `[entry minute after split, minutes held, side,
  exit kind, profit x 10,000, stop x 100,000 or −1, target x 100,000 or −1]`, gzipped + base64 in the page,
  inflated by `DecompressionStream`; refused when a row's trades disagree with its verdict.

### Results recorded

| publish | plan | unseen days | coins judged | rows | profitable | luck alone | could not choose | profitable rows by group |
|---|---|---|---|---|---|---|---|---|
| all-coins (Nov 04, 2026 3:22pm, published twice) | a36077ee3f993e46 | Aug 04 → Nov 02, 2026 | 840 of 1,064 (224 no timeframe) | 22,533 | **837** | **193.3** | 16,925 | trend 4h 470, snap 4h 235, snap 1h 132 |
| all-2025 (Nov 05, 2026 5:28am; the live `verdicts-per-coin.json`) | a9ed77908e361b67 | Aug 03 → Nov 01, 2025 | 390 of 456 (66 no timeframe) | 10,460 | **632** | **91.7** | 7,918 | trend 4h 515, snap 4h 106, snap 1h 11 |

Read with care: the 837 profitable rows together made +$12,438.66 over 26,520 trades, but ALL 5,608 chosen rows
of 2026 made **−$49,340.38** over 131,208 trades (2025's 2,542 chosen rows: +$3.06 over 51,094 trades). The 5
filter versions of one coin and idea share most of their trades, so the profitable count is not that many
separate finds (said in OPERATOR-ASKS, Nov 03, 2026).

Earlier, unpublished: on universe-2's records 4,207 rows on 221 coins, 31 profitable vs 6.3 luck, 3,723 could
not choose.

These two per-coin stores feed the "all coins x all timeframes" strategies page (`acs_page.v3_rows`, CLAUDE.md
"Strategies for every coin and every timeframe": 5,556 v3 2026 rows and 2,489 v3 2025 rows on
https://claude.ai/artifact/1CkQKpamRnvEqXQqp3vn4c) and the forward-tested list (section 16). CLAUDE.md there:
"122 coin x idea groups profitable in both 2025 and 2026 where luck alone gives about 4 (understated for 4h:
its random runs trade less)".

Guards: `tests/test_v3_per_coin.py` (17), `tests/test_v3_per_coin_page.py` (12).

---

## 14. COVERAGE FIRST and the order-book backfill (`v3_coverage`)

**Plain words:** before trusting a result, check how many of its trades paid a real per-minute cost versus a
"typical" estimate, and if the cost store is missing days, fill them on GitHub first.

File: `tradingagents/v3_coverage.py` (968 lines).

```
python -m tradingagents.v3_coverage report <name> [--speed-runs owner/repo:run,...]
python -m tradingagents.v3_coverage report --plan FILE
python -m tradingagents.v3_coverage backfill [<name> | --plan FILE] [--days-per-press N] [--part unseen|older] [--force]
python -m tradingagents.v3_coverage settle
```

* `report`: per coin the books' share of minutes (older / unseen); of the FILLED trades' entries and exits,
  those settled without their own minute's book — exits that paid the usual gap (`cost_unmeasured`), entries
  whose order went in with no book (`placement_unmeasured`, a range when some never filled) — with the
  denominator named; the coin-days the COST STORE lacks, read per coin and day from its coin-month files
  (`store_days`: a day held when all 24 hours hold a reading taken when practice looks); the time to fill at
  the costs job's own measured speed (`costs_speed`).
* `backfill` presses the existing `costs.yml` for the coins lacking the OLDEST missing days
  (`DAYS_PER_PRESS = 30`), dealt between every account, each share cut into `SLICES = 60` slices (Nov 04,
  2026); one press at a time; never past Gate's newest published hour (RCA-2026-10-30-A: Gate's archive ended
  Oct 22, 2026 04:00 UTC); never asks again for a coin-day a green press already asked for. `settle` ends a
  press and marks this PC's cached months stale.
* **Mutual exclusion with the daily costs job** (RCA-2026-10-28-F): two runs writing one coin-month keep only
  one run's days. `air_of` judges a press record by its runs' own status (`STALE_S` 12 h, `AIR_MAX_S` 36 h,
  `PRESSING_S` 30 min); the backfill refuses while the daily job has a run in the air; the daily job
  (`costs_daily.tick` → `daily_held_off`) waits only while a backfill writes a month it would write; an
  unreadable record holds at most 12 hours. Holds are written to `costs_daily.json` and an hourly
  `[costs-daily]` line in `.run/api.log`.
* State: `~/.tradingagents/v3/cloud/backfill.json` (10 presses recorded, no press in the air on Dec 14, 2026).

What was done (build ledger): before any fill, older days 0.0% of minutes covered and 85.0% of entries/exits on
a typical cost; unseen 87.9% / 6.4-11.1%. Unseen gap filled Oct 30, 2026 (two presses + re-reads); older days
filled Oct 30-31, 2026 in three presses (55,767 → 9,318 → 1,673 → 0 coin-days). The first older press held all
60 machines 9:53pm-4:15am and queued the nightly jobs ~5 h (lesson: never press multi-hour fills over the
night). Afterwards, universe-2's coins show ~98.4% older and 100% unseen minute coverage.

Status: tool, run by hand; its half of the exclusion is live in the site's costs-daily thread. Guards:
`tests/test_v3_coverage.py` (42).

---

## 15. The Backtest v3 tab (`v3_page`, `v3_smoke`, the web app)

**Plain words:** a screen in the app (menu "Backtest v3", `/backtest-v3`) where you pick a coin and an idea and
see how it would have traded the v3 way, plus the stored verdicts, the 3-coin check and the forward test.

Operator, Oct 23, 2026: *"i dont see it in ui where is it i said to create backtest v3 tab"*, then *"Tab now,
fill it later"*; Oct 27, 2026: "go" to "both" (the families on the tab).

* Page: `webapp/src/app/(admin)/backtest-v3/page.tsx` → `V3Runner.tsx` (564 lines: the boxes, the run, the
  trade table, then the tested-ideas section with `V3Check` for the stored verdicts and for the 3-coin check),
  `V3Check.tsx` (213), `V3Forward.tsx` (164). Sidebar entry: `layout/AppSidebar.tsx` line 82.
* API routes (`tradingagents/api.py`):

| route | what |
|---|---|
| `GET /api/v3/options` | `v3_page.options()`: coins, timeframes, every stored signal, the three exits, windows, risk box, the four families (settings, filters, exits in words), and `tested` (the verdict store + the 3-coin check) |
| `POST /api/v3/run` | `v3_page.run(body)`: one coin, one idea, one walk; 400 naming the bad box, 502 on an exchange error |
| `GET /api/v3/forward` | `v3_forward.read_state()` (section 16) |

* Two kinds of run:
  * a **stored signal** (any v1/v2 signal name, e.g. default `bb20` on BTC 1h) with one of three exits
    (`EXITS`): fixed (target 2% / stop 1% default), trail (3 x ATR, optional average), snap (stop 3 x ATR, 24
    candles) — through `v3_smoke.measure`, the same body as the command line;
  * a **v3 family** (`run_family`): the family's own rule, exit, universe (the committed plan; after its end the
    last month's membership stands in, and strength can make no entry — said) and one filter, one walk over the
    window, no split and no random runs — "a look, never the proof".
* Windows `DAYS = (30, 60, 90, 120, 180, 365)`, default 30; risk box default $1.00, min $0.10, max $100.
* Ids: stored-signal runs `row_code(..., res="v3")` with the exit rule in `plan`; family runs
  `row_code(coin, tf, family, 0,0,0, "flat", plan=combo_key(...), res="v3")`.
* `v3_smoke` CLI: `.venv/Scripts/python -m tradingagents.v3_smoke BTC_USDT 1h bb20 fixed:0.02:0.01` or
  `... BTC_USDT 1d trend50 trail:3:50 --days 365` (prints coverage first; reads only). `LEAD_BARS = 300`,
  `FLAT_SLIP = 0.0003` fallback.
* RCA-2026-10-27-C: a run with no trade had printed "leverage —x" (a dash dressed as a number); guard
  `tests/test_backtest_v3_tab_no_trade_words.py`.

Status: **live** tab, reads only. Guards: `tests/test_backtest_v3_tab.py` (11),
`tests/test_backtest_v3_tab_families.py` (14), `tests/test_backtest_v3_tab_no_trade_words.py` (1).

---

## 16. The forward test (`v3_forward`)

**Plain words:** the strategies that held up in both years are followed live, hour by hour, from the day they
were chosen, on prices nobody had seen when the list was made. No order is placed; it is a scoreboard.

Operator, Nov 05, 2026: *"go"* to following the forward-tested strategies.

* **The list** `research/v3/forward.json` (committed; `build_roster` → `picks`): every 2026 per-coin row
  (`all-coins`) whose 2025 row (`all-2025`) of the same coin x family x timeframe x filter was PROFITABLE on its
  unseen days **with the same setting** (`acs_page.v3_rows`, the page's `fwd` flag). Made Nov 05, 2026 11:07am
  (`since_ms` 1793894829000), $5 risk. **148 rows, 67 coins, all 4h**: trend 4h 116 (btc_mood 32, none 27,
  busy_hours 24, funding_side 24, funding_minutes 9) and snap 4h 32 (funding_side 11, none 10, busy_hours 8,
  btc_mood 2, funding_minutes 1). CLAUDE.md says 119 distinct trade lists (several filters changed nothing).
* **What made it the list** (CLAUDE.md, Nov 05, 2026): judged on 2026's unseen days these 119 lists made
  +$589.78 over 2,684 trades (+$0.22 a trade), 75 in profit, against +$171.98 for their random runs; per coin
  +$3.86 over random, 90% range +$1.21 to +$6.50, ahead on 46 of 67 — the confluence research's bar passed. Four
  other ways of picking were tried before it (picked on 2025 alone: −$0.165 a trade ≈ random), so it is one
  year's forward evidence.
* **How it is followed**: the site's supervisor starts a `v3-forward` thread (`api.py` ~line 300) calling
  `v3_forward.tick()` every 30 s tick; `due()` fires once an hour at 10 minutes past (`EVERY_S = 3600`,
  `AFTER_CLOSE_S = 600`; a 4h candle closes on the hour); a failed pass waits `RETRY_S = 600`. Under
  `forward.lock` (an exclusive file lock, never a pid), `run_pass` walks each strategy with
  `v3_page.run_family` (the research's own engine, its filter, the minute's own costs, $5) over the shortest tab
  window holding every day since the start plus 30 (`MIN_LOOK_DAYS`), and keeps only trades that OPENED at or
  after `since`. The plan is `plan-all.json` with BTC's mood recomputed from today's daily candles
  (`plan_now`), so `btc_mood` judges today. A trade still open is shown open (`END`), never as a result; a trade
  opened before the start and still open is "carried" (counted, not shown). A coin that fails is retried alone
  and named.
* **State**: `~/.tradingagents/v3/forward/state.json`; CLI `python -m tradingagents.v3_forward pass|status`.
  Shown on the tab as "Forward test" (`V3Forward.tsx`, 10 a page).

### Forward results recorded

| when | closed trades | won / lost | profit | open | other |
|---|---|---|---|---|---|
| Nov 17, 2026 12:10pm (docs/research/2026-11-17-best-strategy-from-v2-v3-v4.md) | 57 on cheap coins (+$58.10) | — | all +$293.15 incl. open (cheap coins +$172.51, mid-cost +$120.64) | 37 on cheap coins (+$114.41) | shorts +$422.58, longs −$129.43: the stretch was a down move |
| **Dec 03, 2026 7:10pm** (last pass on disk; took 856 s) | **651** | **331 / 320** | **+$547.19** | 108 open, +$193.29 | worst losing run −$78.18 over 17 trades; 85 of 148 rows in profit; 4 carried; 3 failed: EPIC_USDT, BNT_USDT, AGLD_USDT "is not a coin the exchange lists" (delisted) |

The site was down from about Dec 04, 2026 2:42am to Dec 14, 2026 9:26am (`.run/api.prev.log` ends then), so
the state was 11 days old when this was written; the next pass after the restart brings it up to date.

What the Nov 17, 2026 study added (`docs/research/2026-11-17-best-strategy-from-v2-v3-v4.md`): split by each
coin's usual one-side gap, v3_trend lines up monotonically (gap 0-0.03% +$0.143 a trade over 36,303 trades ...
over 0.40% −$0.821); the best candidate is **trend + trailing stop on coins with a gap of 5 bp or less**
(n20 4h btc_mood: 20,756 trades, +$0.203 a trade, 31% won, 17 of 25 months green, 90% range −0.019 to +0.429) —
but no combination passes the 63-way luck correction, part of the profit comes from the post-only entry and
trail exit alone (random entries on cheap coins with this exit were also positive), and **the practice runner
cannot trade it** (no post-only entry, trailing stop or risk sizing).

Guards: `tests/test_v3_forward.py` (10).

---

## 17. Every result recorded, in time order

| date | what | result |
|---|---|---|
| Oct 23, 2026 | marketable check on 63 coins' recorded books | 59,385 of 139,634 orders placed at the signal close (42.5%) would fill at once as a taker → post-only rule |
| Oct 23, 2026 | first tab run | BTC traded at 64x → `LEVERAGE_CAP` 20 (RCA-2026-10-23-C) |
| Oct 27, 2026 7:54am | 3-coin check (BTC, ETH, XAU), plan aa18553360e8b012 | 0 of 27 (random 10, profit 9, choose 8) |
| Oct 30, 2026 | pilot, 20 coins | 0 of 27 (profit 19, random 4, choose 4); XAU parity GitHub vs PC: all 55 combinations identical |
| Oct 30, 2026 9:38pm | universe, 221 of 228 coins | 0 of 27 (profit 26, random 1) |
| Oct 31, 2026 4:59pm | universe-2 (older costs filled) | 0 of 27 (profit 23, random 4); artifact 2VnrHXD23NsYgvnjcYcjgE |
| Nov 03, 2026 | per-coin on universe-2 records (unpublished) | 31 of 4,207 rows profitable vs 6.3 luck |
| Nov 04, 2026 3:22pm | per-coin all-coins (1,064 coins, 2026) | 837 of 22,533 rows profitable vs 193.3 luck; all chosen rows −$49,340.38 |
| Nov 05, 2026 5:28am | per-coin all-2025 (456 coins) | 632 of 10,460 profitable vs 91.7 luck; chosen rows +$3.06 |
| Nov 05, 2026 | forward-tested rule over both years | 119 lists / 67 coins: +$589.78 over 2,684 trades on 2026's unseen days, random +$171.98 |
| Nov 05, 2026 11:07am → | live forward walk | Nov 17: +$293.15 incl. open; Dec 03: +$547.19 closed over 651 trades, +$193.29 open |
| Nov 17, 2026 | cost-bucket study | trend on cheap coins (gap <= 5 bp) +$0.17-0.24 a trade, 90% range touches zero; not luck-proof |

---

## 18. Where everything is stored

All under `~/.tradingagents/v3` (= `C:\Users\Jeremy\.tradingagents\v3`, a junction onto G:; `stores.V3.home`):

| path | what |
|---|---|
| `research/<name>/<COIN>.json.gz` | one coin's record (version 2) per run folder: `local`, `pilot`, `universe`, `universe-2`, `all-coins`, `all-2025`, plus `parity`, `probe2025` |
| `research/local/verdicts.json` | the 3-coin check (shown on the tab) |
| `cloud/<name>.json`, `<name>.plan.json`, `<name>-collected.json` | each run's state, its plan as dispatched, its collect summary |
| `cloud/run-<id>/` | downloaded artifacts (swept after 7 days by `collect`, `RUN_TTL_S`) — 15 still on disk |
| `cloud/progress.json`, `cloud/backfill.json` | the dispatch/collect log; the backfill presses |
| `verdicts.json` + `verdicts/<name>-<ms>.json` | the pooled store (now universe-2) and every kept copy (pilot, universe, universe-2 x2) |
| `verdicts-per-coin.json` + `verdicts-per-coin/` | the per-coin store (now all-2025) and kept copies (all-coins x2, all-2025) |
| `pages/` | `universe.html`, `universe-2.html`, `all-coins-per-coin.html` |
| `forward/state.json`, `forward/forward.lock` | the forward test |

In the repo: `research/v3/plan.json`, `plan-all.json`, `plan-all-2025.json`, `forward.json`.
`stores.V3` also names `rows.db`, `candles/` and `parquet-v3`, which nothing writes yet: no job runs with
`V3.env_for()` (the fence in `stores.py` lists the 16 `endswith("_v2")` gates and the `fine_tf` readers that
would have to be checked first).

---

## 19. Guards (tests) and the incidents behind them

26 test files, about 520 test functions: `test_v3_rules` (26), `test_v3_engine` (63),
`test_v3_shared_rules_learn_the_waiting_order` (7), `test_v3_universe` (23), `test_v3_all_plan` (10),
`test_v3_plan_end_option` (2), `test_v3_families` (22), `test_v3_filters` (10), `test_v3_random` (6),
`test_v3_measure` (36), `test_v3_proof` (39), `test_v3_research` (34), `test_v3_shard` (11), `test_v3_cloud`
(40), `test_v3_all_coins_cloud` (6), `test_v3_verdicts` (24), `test_v3_results_page` (26), `test_v3_per_coin`
(17), `test_v3_per_coin_page` (12), `test_v3_coverage` (42), `test_v3_forward` (10), `test_v3_smoke` (6),
`test_backtest_v3_store` (4), `test_backtest_v3_tab` (11), `test_backtest_v3_tab_families` (14),
`test_backtest_v3_tab_no_trade_words` (1).

RCA entries (docs/RCA.md) bought in this area: 2026-10-23-A (a minute hole turned a stop into a win), -B
(funding after a saved list stopped), -C (64x), -D (FRAX not a stablecoin), -E (RANK on an untaken ranking),
-F (funding stamped 0-7 s past the hour), -G (pooled window = first coin's), -H (live reading 0 called a
reading); 2026-10-27-A (two plans "the same"), -B (missing candle forced RANK), -C (leverage —x);
2026-10-28-A..F (record version, empty coin list, repeated name / failed download, unnamed coins, page vs
verdict, backfill vs daily costs); 2026-10-29-A (a name used twice), -B (coverage keyed to a plan id);
2026-10-30-A..H (Gate's archive end, decimal contracts, cache finality, per-coin archive probe, window
instants, re-read old months, UTF-8 printing, "a few coins" on a full run). Most Part 2b ones are "NEVER
HAPPENED YET" (found by review before the first real run).

---

## 20. What was planned and never built

From the spec's build order (`docs/superpowers/specs/2026-10-22-backtest-v3-design.md`):

* **Part 4 / phase 3 — re-test the ~12.4 million stored v2 rows** the v3 way (waiting entry, resting target,
  $1 risk, a year, per-signal verdicts, market vs waiting comparison): not built.
* **Filter #10 `when_map`** (coin kind x volatility third x hour block x BTC mood x funding third, learned from
  that re-test): not built.
* **Filter #8 `crash_guard`**: not built (no open-interest history reader).
* **Part 5 — v3 practice rooms** (waiting orders in the runner, frozen room per passing family, Smart Watcher
  off, "proven" after 4 weeks and 100 trades): not built — and nothing passed, so nothing would have entered
  one. The forward test (section 16) is the stand-in: it walks the engine, it does not place practice orders.
* **The tab's planned sections** (Proven / In practice / re-tested signals / re-tested rows / the map): only the
  run box, the stored verdicts, the 3-coin check and the forward test exist.
* **A v3 rows store** (`stores.V3.rows_db`, `/api/v3/...` through `using_db`): not built.

---

## 21. Open questions / things that looked wrong

1. **Junk folders in the real research store.** `~/.tradingagents/v3/research/` holds `AUX`, `CON`, `CON.x`,
   `COM1`, `LPT1`, `PRN`, `com9`, `lpt9`, `nul.txt`, `x` and `run`, each with a 21,428-byte `verdicts.json`,
   all dated Oct 27, 2026 5:52am. They look like a test of `plain_label` (the Windows device-name refusal)
   that wrote into the operator's real store instead of `tmp_path` — the kind of leak CLAUDE.md's "a test writes
   only under its own tmp_path" rule forbids. Worth checking which test did it and deleting the folders.
2. **The per-coin store holds 2025, not 2026.** `verdicts-per-coin.json` is the all-2025 publish (Nov 05, 2026
   5:28am), which replaced all-coins'. Readers that take "the" per-coin store would see last year's verdicts;
   `acs_page` reads the kept copies by name, so it is unaffected, but the file's name does not say which year it
   holds.
3. **CLAUDE.md vs code on the forward list.** CLAUDE.md says the list holds 148 rows = 119 trade lists; the
   file holds 148 rows and does not record which rows share trades — the 119 is not checkable from the file.
4. **The forward walk re-walks from a moving start.** Each hour `run_family` walks the shortest tab window that
   holds the days since Nov 05 plus 30 (60, then 90, 120, 180, 365 days). Because a strategy holds one trade at a
   time, a different starting point can change which trades open after the start: when the window steps up (e.g.
   60 → 90 days) a trade already shown could in principle change or vanish. And once more than 335 days have
   passed (around Oct 2027) the 365-day cap would cut off the earliest forward trades.
5. **Three forward coins are delisted** (EPIC, BNT, AGLD fail every pass with "is not a coin the exchange
   lists"); their earlier trades are kept marked stale but they can never finish. The summary still counts 148
   strategies.
6. **The pooled proof fails trend at "profit", yet the per-coin and cost-bucket studies find trend 4h
   profitable on cheap coins.** Both are true: pooled over all coins trend loses (−$1.13 a trade on 4h n100), and
   the profit appears only on the cheapest coins and with per-coin choosing — which is a selection made after
   seeing the data (the 5 bp line was chosen after seeing the buckets). No combination passes the 63-way
   correction.
7. **The decisions doc says "α = 0.05 / 70"** in the proof-test section; the code uses 63 (the 7 funding_minutes
   x 1d combinations were removed Oct 27, 2026).
8. **Per-coin choosing is thin.** 10 older trades is enough to choose; on all-coins 16,925 of 22,533 rows could
   not choose at all, and the 5 filter versions of a coin x idea share most trades, so "837 profitable" is not 837
   independent finds (the luck count is clustered the same way).
9. **The pilot's verdicts list 208 coins as "not dispatched"** — correct (only 20 were sent), but a reader of the
   kept copy could take it for a failure.
10. **`stores.V3.rows_db` / `candles` / `parquet-v3` are named but unused**, and the `stores.py` fence still lists
    line numbers "as of Oct 23, 2026" that have certainly moved.
11. **The forward test uses the "all" plan's membership after its end** (Nov 02, 2026: every coin in both groups),
    so snap and trend shorts are allowed on every coin in the forward walk, as they were in the all-coins
    research that chose them — consistent, but different from the universe plan's liquid/calm rules.
12. **The tab's default risk is $1 while the research and forward test use $5**; at $1 many trades are under one
    lot (`too_small`), so a tab run of a forward-listed row at the default risk will not match the forward test's
    trades. The page says "risk box", but not this consequence.
