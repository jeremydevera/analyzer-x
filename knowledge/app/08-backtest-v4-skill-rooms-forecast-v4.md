# Backtest v4, the skill rooms, Forecast v4 and the picker

Written Dec 14, 2026 from the code at commit `5ac57fe02d13` (Nov 18, 2026), the files on disk under
`~/.tradingagents/v4/` (a junction onto `G:`), the running site's own answers, `CLAUDE.md`, the specs in
`docs/superpowers/specs/` and `docs/research/`. Where the code and `CLAUDE.md` disagree, it is said.

## In one minute

In plain words: the app owns a few "Claude skills" (instruction packs) about trading. Three of them -
**backtesting-trading-strategies**, **technical-analysis** and **backtesting-frameworks** - describe
trading strategies. On Nov 05, 2026 the app turned those descriptions into code and tested every one of
them on every coin and every timeframe (15m, 30m, 1h, 4h, 1d) on GitHub's machines. **Backtest v4** is
the database that keeps every one of those strategies with every trade it made, so you can filter them
like Backtest v2 (win rate, last N days, max TP, ...).

On Nov 10, 2026 three practice rooms were made from it - the **skill rooms** #D7EN8BNV, #RSS7CUKH and
#7T3VJU82. Each night GitHub measures the strategies again (the **daily chain**), a rule ("switch on every
strategy that won 90% of 20+ trades in its last 30 days", for example) picks which strategies each room
may trade that day, and a **follower** walks every closed candle with the very same code the backtest
uses and writes practice trades. No order is ever placed; there is no real-money path.

**Forecast v4** answers "which of those rules would have made money": it walks every day of the last ~3-4
months, asks 24,480 rule sets what they would have switched on each morning, and adds up what those
strategies then made. The **daily picker** (Nov 12, 2026) reads Forecast v4 each night and swaps a room's
rule when it stops working, or switches the room off. The **picker lab** tests twenty different ways of
picking, walked forward, and feeds the "Rooms" section of the Forecast v4 page.

Since Nov 13, 2026 every buy and sell is priced from the order book this PC recorded in that exact
minute (where one exists), because the older "last price plus usual gap" pricing flattered the leading
rules: 707 trades went from +$131 to -$1,125 at the real book.

**What the numbers say:** nothing here holds up. On the unseen days the skill strategies lose about $1 a
trade after costs; no way of choosing rule sets carried forward; by Nov 14-17, 2026 the picker had
switched all three rooms off ("a whole month lost money ... no other rule set passes"), and the 52
practice trades the rooms closed between Nov 10 and Nov 18, 2026 added up to -$20.75.

**State on Dec 14, 2026 (measured today):** the daily chain is STOPPED - its state file
`~/.tradingagents/v4/daily_state.json` and all three rooms' follower files (`v4_follow.json`) were found
filled with zero bytes, all stamped Nov 19, 2026 5:00pm (the signature of a power cut mid-write). The site
reports `phase: unreadable` and, by design, never overwrites them. The newest day list is 2026-11-19, the
newest store was built Nov 18, 2026 9:37pm, and all three picker slots are off.

## Table of contents

1. [The three skills and the status snapshot](#1-the-three-skills-and-the-status-snapshot)
2. [The skill engine (`skill_bt.py`)](#2-the-skill-engine-skill_btpy)
3. [Every skill strategy, with rules and grids](#3-every-skill-strategy-with-rules-and-grids)
4. [The candle frames (`skill_frames.py`)](#4-the-candle-frames-skill_framespy)
5. [The GitHub runs (`skillbt.yml`, `skill_shard.py`)](#5-the-github-runs-skillbtyml-skill_shardpy)
6. [Backtest v4 - the store and the tab (`v4_store.py`)](#6-backtest-v4---the-store-and-the-tab-v4_storepy)
7. [The daily chain (`v4_daily.py`)](#7-the-daily-chain-v4_dailypy)
8. [The skill rooms and the follower (`v4_follow.py`, `v4_rooms.py`, `v4_pin.py`)](#8-the-skill-rooms-and-the-follower)
9. [Forecast v4 (`forecast_v4.py`)](#9-forecast-v4-forecast_v4py)
10. [The daily picker (`v4_picker.py`)](#10-the-daily-picker-v4_pickerpy)
11. [The picker lab and the Rooms section](#11-the-picker-lab-and-the-rooms-section)
12. [Prices: the usual gap and the recorded order book](#12-prices-the-usual-gap-and-the-recorded-order-book)
13. [The Claude skills tab (`claude_skills.py`)](#13-the-claude-skills-tab-claude_skillspy)
14. [Recorded results, in date order](#14-recorded-results-in-date-order)
15. [Files on disk](#15-files-on-disk)
16. [Routes, commands and threads](#16-routes-commands-and-threads)
17. [Guards (tests) and incidents](#17-guards-tests-and-incidents)
18. [Open questions / things that looked wrong](#18-open-questions--things-that-looked-wrong)

---

## 1. The three skills and the status snapshot

| skill | what it gave the app | code |
|---|---|---|
| backtesting-trading-strategies (Jeremy Longshore, MIT) | 8 ready-made strategies with a bar loop and trade statistics | copied verbatim into `tradingagents/vendor/btstrat/` (`strategies.py`, `metrics.py`, `LICENSE`) |
| technical-analysis | 6 written setups from its `references/patterns.md` (Wyckoff spring, RSI divergence, structure break, VWAP fade, filtered MA cross, MA pullback); "every trade has a stop", "2:1+ R:R" | `tradingagents/skill_ta.py` |
| backtesting-frameworks | walk-forward (choose on old candles, judge on new), plus its `momentum_signal` | `skill_bt.pair` (70/30 split) and `skill_ta.BfMomentum` |

A fourth family reuses the same engine but is NOT a Claude skill: the reviewed GitHub repos' strategies
(`tradingagents/gh_strats/`, prefix `gh_`, `SKILL_SET=gh`, Nov 18, 2026). It is documented elsewhere
(`knowledge/github-repos/RESULTS.md`); here only the engine path it shares (`skill_bt.gh_line`) is
described.

Status snapshot, Dec 14, 2026 (read from disk and from the site on 127.0.0.1:8787):

| piece | state | evidence |
|---|---|---|
| Backtest v4 store | built Nov 18, 2026 9:37pm, last candle Nov 18, 2026 8:15pm, 230,140 strategies, 7,274,672 trades, 1,024 coins priced by minutes | `picker-lab/lab.json` copy of the store meta |
| Daily chain | **stopped, `phase: unreadable`** | `daily_state.json` is 10,246 zero bytes, mtime Nov 19, 2026 5:00pm; `GET /api/v4/daily` says "the daily refresh is stopped: the record cannot be read" |
| Followers (3 rooms) | **stopped** - each room's `v4_follow.json` is zero bytes, mtime Nov 19, 2026 5:00pm | `GET /api/trade/v4-follow` (room D7EN8BNV): "this room's follower record cannot be read ... never overwritten" |
| Picker | enabled, last pass Nov 17, 2026 8:52pm, all three slots OFF | `picker.json`; `GET /api/v4/picker` |
| Newest day list | `rooms/2026-11-19.json`, 0 strategies switched on in every room | file |
| Forecast v4 | built Nov 18, 2026 9:43pm in 215 s, 24,480 rule sets (+4,896 twins), 95,315 streaks | `forecast.json`, `daily.log` |
| Picker lab | last run on the Nov 18, 2026 store, ok, 21 rows (20 rules + "no picker") | `picker-lab/status.json` |
| Backtest v4 tab list | `GET /api/v4/strategies?limit=1` did not answer within 100 s today | curl, Dec 14, 2026 |

---

## 2. The skill engine (`skill_bt.py`)

**What it is.** One set of trading rules that every skill strategy goes through - in the GitHub backtest,
in the daily re-measure and in the practice rooms. Because the rooms call the same `step()` function, a
practice trade and its backtest trade cannot drift apart.

**Where.** `tradingagents/skill_bt.py` (754 lines): `signals`, `signal_at`, `window`, `step`, `run`,
`walk`, `close_position`, `stats`, `pair`, `measure`, `daily_combos`, `daily_line`, `gh_line`, `label`,
classes `Funding`, `Fine`, `Book`, `BookNotYet`, readers `read_fine`, `read_book`, `usual_gap`.

### 2.1 The trade rules (`step`, one candle at a time)

Constants: `NOTIONAL = 100.0` (a trade is $100 of coin = the app's $5 margin x 20x), `SPLIT = 0.70`,
`MIN_OLDER = 10`, `STOPS = (0.015, 0.03)` (1.5% and 3%), `PER_PAIR = 3`, `MINUTE_DAYS = 120`,
`GAP_DAYS = 30`, `REAL_FROM_S = 1_792_195_200` (Oct 17, 2026 00:00 UTC), `MAX_WALK = 0.25`.

For each closed candle, in this order:

1. **Warm-up:** a `None` signal (fewer candles than the strategy's `lookback`) changes nothing.
2. **Minute settlement (when `fine` is given and covers the whole candle):** for an open trade, the
   candle's minutes are walked in order with `auto_trader.settle_in_minutes` (Backtest v2's own rule).
   The first minute that touches the stop (`entry x (1 - side x stop)`) or target ends the trade at that
   barrier; both in one minute = the stop, counted `unclear`. A candle the minutes do not cover is counted
   `candle` and falls through to the candle rule.
3. **Candle rule:** `ret = (close - entry)/entry x side`; stop if `ret <= -stop`, target if
   `ret >= target`, or the strategy's own exit signal (`sig.exit`, limited to `exit_dir` when the signal
   names a side). The trade closes at this candle's close less the gap (`close x (1 - slip)` for a long
   selling, `x (1 + slip)` for a short buying back). Reasons: `SL`, `TP`, `SIGNAL`.
4. **Entry:** if the signal says `entry` and nothing is held, open at the close plus the gap
   (`close x (1 + slip)` long / `x (1 - slip)` short). The position remembers `fill_ms = candle open +
   candle length`. Exit is checked before entry, so one signal can close a long and open a short.
5. **Money (`close_position`):** `pnl = 100 x move - 100 x fee - 100 x (exit/entry) x fee`, with
   `fee` = the coin's taker fee (Gate 0.075% each way). With `funding`, `fund = -side x
   Funding.paid(fill, end) x 100` is added (longs pay a positive rate). `pnl` is rounded to 4 decimals.
6. **End of data:** `walk()` closes a still-open trade at the last close less the gap, `why = "END"`.
   END trades are never counted as finished trades by the store's readers, Forecast v4 or the rooms.

Losses are **not capped at the margin**: no liquidation is modelled, so a stop the price jumped past can
lose more than $5 on the $100 (see Open questions).

### 2.2 Walk-forward choice (`pair`)

Used by the Nov 05, 2026 runs (`bt`, `ta`, `ta_all`). For each strategy x setting x stop, trades are
split by the candle they OPENED in at the 70% point of the frame (`split_ms`). A combination qualifies
when its older 70% had >= 10 trades AND made money; qualifying ones are ranked by older expectancy (the
skill's `calculate_trade_stats`). `k=3` keeps the best 3 (filled with the next best older expectancy,
flagged `older_lost`); `k=None` keeps every one (qualifying first). `bar` = average newer-30% trade of
every combination (the luck bar).

### 2.3 The daily set (`measure`, `daily_combos`, `daily_line`)

`daily_combos(pinned)` = all 42 technical-analysis / backtesting-frameworks combinations of a
coin-timeframe, then ONLY the backtesting skill's picks pinned for that pair in
`research/v4/bt_pinned.json` (each keeps its Nov 05, 2026 `split_ms`). `measure` computes each
(strategy, params) signal list once and walks it at every stop. With a `book`, each trade is a 7-item
list `[entry_ms, exit_ms, side, why, pnl, minute-it-ended-in or None, real-mark 0/1/2]`. The line
carries `exits` (minute / candle / unclear counts) and `book` (readings handed, `too_wide`).

### 2.4 Signals (`signals`, `signal_at`, `window`)

The vendor strategies' `generate_signals` re-read the whole history each candle in the original skill
(O(n^2), ~30 min a coin-timeframe); here they get only the trailing `window(params) = max(300, 3 x
longest period + 5)` candles. Rolling averages are identical; the two EWM strategies differ by under
0.3% of a weight (tested). `skill_ta` strategies work out every candle at once (`signals_all`).
`signal_at` gives the last candle's signal exactly as the backtest computes it (used by the follower).

### 2.5 `gh_line` (the GitHub-repos set)

Every strategy x setting x stop of `gh_strats`, walked like the daily set (funding, minutes, book);
END trades left out and counted (`open_at_end`); a strategy that raises is named in `errors`; only the
newest 30%'s trades ride in the line (all trades of every combo would be ~5 GB). `closed_skip`
(stock tokens) refuses an entry on a zero-volume candle - bought by RCA-2026-11-18-A (MDT placeholder
candles at 0.01287 before listing at 86.40 booked +$719,692 on one $100 trade).

---

## 3. Every skill strategy, with rules and grids

Every strategy runs at both stops, 1.5% and 3%. A strategy with `TARGETS[name] = 2.0` also gets a target
at 2x its stop (3% and 6%); one with `None` has no target and leaves on its own signal (or the stop).
Timeframes: 15m, 30m, 1h, 4h, 1d, on every coin the shard finds eligible.

### 3.1 backtesting-trading-strategies - 8 strategies (vendor, unchanged)

No targets (`TARGETS` absent). 8 x 3 settings x 2 stops = **48 combinations a coin-timeframe**.

| name | lookback | entry | exit (besides the stop) | sides | settings grid (skill default first) |
|---|---|---|---|---|---|
| `sma_crossover` | 200 | fast SMA crosses above slow SMA (golden cross) -> long | death cross | long only | (20,50), (10,30), (50,200) |
| `ema_crossover` | 200 | fast EMA crosses above slow EMA -> long | opposite cross | long only | (12,26), (8,21), (20,50) |
| `rsi_reversal` | 14 | RSI crosses back above oversold -> long; back below overbought -> short (each also exits the other side) | the opposite reversal | long + short | (14, 70/30), (7, 80/20), (21, 65/35) |
| `macd` | 35 | MACD crosses above its signal line -> long; below -> short | the opposite cross | long + short | (12,26,9), (8,21,5), (19,39,9) |
| `bollinger_bands` | 20 | close crosses below the lower band -> long; above the upper -> short | a cross of the middle band, or the opposite entry | long + short | (20, 2.0), (20, 2.5), (50, 2.0) |
| `breakout` | 20 | close above the prior N-candle high x (1 + threshold%) -> long | close under the prior N-candle low x (1 - threshold%) | long only | (20, 0), (50, 0), (20, 0.5%) |
| `mean_reversion` | 20 | z-score of close vs SMA(N) drops below -z -> long; rises above +z -> short | z crosses zero | long + short | (20, 2.0), (50, 2.0), (20, 2.5) |
| `momentum` | 14 | rate of change over N candles rises through threshold% -> long | ROC turns negative | long only | (14, 5%), (7, 3%), (28, 10%) |

The pinned universe (`research/v4/bt_pinned.json`, made by `python -m tradingagents.v4_pin build` from
`skill.json`, `made_s` Nov 10, 2026): **15,933 picks on 5,385 coin-timeframes** - bollinger_bands 3,852,
mean_reversion 2,517, sma_crossover 1,865, breakout 1,723, momentum 1,718, rsi_reversal 1,495,
macd 1,428, ema_crossover 1,335 (counted today from the file). These are the Nov 05, 2026 "best 3 on the
older 70%" choices, frozen so ids never move.

### 3.2 technical-analysis (6) and backtesting-frameworks (1) - `skill_ta.py`

`TARGET_R = 2.0`, `SWING_K = 3` (candles each side of a swing point), `DIV_WINDOW = 50`.
7 x 3 settings x 2 stops = **42 combinations a coin-timeframe**. Every signal at candle i reads candles
0..i only (tested by cutting the frame at many points).

| name | skill | entry | exit | target | settings grid |
|---|---|---|---|---|---|
| `ta_wyckoff_spring` | technical-analysis | low under the prior N-candle low but close back above it, volume under its 20-candle average -> long; mirror (upthrust over the prior N high, close back under) -> short | stop / target | 2x stop | lookback 50, 20, 100 |
| `ta_rsi_divergence` | technical-analysis | two swing lows within 50 candles, the second lower in price but higher in RSI, and the close breaks the highest high between them -> long; mirror on swing highs -> short | stop / target | 2x stop | RSI period 14, 7, 21 |
| `ta_structure_break` | technical-analysis | higher highs and higher lows, then a close under the last higher low -> short; lower highs/lows, then a close over the last lower high -> long | stop / target | 2x stop | swing 20, 5, 10 |
| `ta_vwap_reversion` | technical-analysis | close crosses outside rolling VWAP -/+ 2 std (volume-weighted over N candles; not a daily session VWAP) -> fade it | close back at VWAP (side-specific exit) | none (VWAP is the target) | (50, 2.0), (20, 2.0), (100, 2.0) |
| `ta_ma_filtered_cross` | technical-analysis | SMA fast crosses SMA slow AND ADX(14) > 25 AND volume above its 20-candle average -> that side | the opposite cross | 2x stop | (50,200), (10,30), (20,50) |
| `ta_ma_pullback` | technical-analysis | close above the trend SMA, the candle's low touches the fast SMA and closes above it -> long; mirror -> short | stop / target | 2x stop | (20,200), (10,100), (50,200) |
| `bf_momentum` | backtesting-frameworks | close crosses above SMA(N) -> long (long only) | close falls back under the SMA | none | lookback 20, 50, 100 |

Left out on purpose (named in the module): Fibonacci confluence zones and the volume-profile value area
(no stated entry rule). `SKILL_OF` labels `bf_*` as backtesting-frameworks, the rest technical-analysis.

### 3.3 Variant counts

| set | combinations a coin-timeframe | coin-timeframes | total |
|---|---|---|---|
| `bt` (Nov 05, 2026) | 48 measured, best 3 kept | 5,385 | 15,933 kept |
| `ta` (Nov 05, 2026) | 42 measured, best 3 kept | 5,390 | 15,857 on page v6 |
| `ta_all` (Nov 05, 2026) | all 42 kept | 5,390 | 226,380 |
| `daily` (from Nov 10, 2026) | 42 + up to 3 pinned | ~5,400 | 230,140 on the Nov 18, 2026 store |

---

## 4. The candle frames (`skill_frames.py`)

One function, `frame(sym, tf, bars=None, end_ms=None)`, used by the GitHub shard, the backtest and the
follower so a room sees the candles its backtest saw. It reads `fx.klines`, keeps closed bars
(`auto_trader._closed_bars`) and, with `end_ms`, only candles that OPENED before it (the follower's
midnight warm-up).

| tf | `BARS` | history |
|---|---|---|
| 15m | 2,880 | 30 days |
| 30m | 2,880 | 60 days |
| 1h | 2,160 | 90 days |
| 4h | 1,080 | 180 days |
| 1d | 730 | 2 years |

The 70/30 split therefore puts the "unseen" part at the newest 9 days (15m), 18 days (30m), 27 days (1h),
54 days (4h) and ~219 days (1d).

---

## 5. The GitHub runs (`skillbt.yml`, `skill_shard.py`)

**What it is.** The workflow "All coins strategies - backtesting skill" that measures the skill
strategies on every coin, on every account's machines.

- Workflow: `.github/workflows/skillbt.yml`, `workflow_dispatch` inputs `shards` (default 20),
  `coin_list`, `label`, `set` (bt / ta / ta_all / daily / gh). `env TA_VENUE: gate`, `DAYS: 30`,
  `BASE_MARGIN: 5`, Python 3.12, `timeout-minutes: 350`, `fail-fast: false`; artifacts
  `skill-lines-<shard>` (`out/<prefix>-*.jsonl`, `out/<prefix>-report-*.json`), kept 30 days, uploaded
  with `if: always()`.
- Script: `.github/scripts/skill_shard.py`. `SKILL_SET` -> output prefix `skill`, `skillta`,
  `skilltaall`, `skilldaily`, `skillgh`. Coins come from `sweep_shard.eligible()` / `coin_stream`
  (the claim board). `COIN_RETRIES = 2`: a coin that raises is re-queued alone after the others, then
  named in the report.
- Per coin: `costs(sym)` -> fee (`at.taker_fee`), the usual gap (`sb.usual_gap` over the 30 days before
  today's UTC midnight; see section 12) and a `gap` note `{"from": "minutes"|"one reading", ...}` kept on
  every line; only a coin with no recorded minute pays one live reading (`fx.book_cost` at $5 x 20x,
  `br.charged_slippage`, default 0.0003).
- `daily` and `gh` ("WALKED"): the 1d frame is read first, funding is read ONCE a coin back to its first
  1d candle (`funding_of`, a failed read fails the coin), minutes ONCE a coin from
  `fine_from_ms(today)` (120 days), and the recorded books ONCE a coin over the same stretch with
  `strict=True` (a published day that cannot be downloaded fails the coin). `bt`/`ta`/`ta_all` charge no
  funding and use the close-only rule.
- Dispatch and collection go through `tradingagents/acs.py`: `python -m tradingagents.acs dispatch
  --skill [--set ta|ta_all|gh]`, `python -m tradingagents.acs collect --skill [--set ...]` ->
  `<store>/acs/skill.json`, `skillta.json`, `skilltaall.json` (`collect_skill`), and for the daily chain
  `collect_skill("daily")` / `collect_redo("daily")` -> `skilldaily.json`. `acs.home()` =
  `market_sweep.HOME / "acs"`.

---

## 6. Backtest v4 - the store and the tab (`v4_store.py`)

**What it is.** The operator, Nov 10, 2026: *"can you do backtest v4 i want the strategies stored
there / then follow the format like backtest v2 where i can see winrate and filter by day etc"*. A
SQLite database of every skill strategy and every trade, with a screen that filters in the database.

**Where.** `tradingagents/v4_store.py`; `stores.V4` (`home = ~/.tradingagents/v4`, `rows_db =
.../v4/rows.db`, `fine_tf = "skill"`, no job kinds). Screen: Backtest v4 tab, `/backtest-v4`,
`webapp/src/components/backtest-v4/V4Strategies.tsx`.

### 6.1 Tables

- `strat` (38 columns): `sid`, `id` (the row id), `coin`, `tf`, `strategy`, `label`, `skill`, `params`
  (JSON), `tp`/`sl` (percent; `tp` NULL = no target), whole-history `trades`, `wins`, `losses`,
  `win_rate`, `profit`, `worst_run`, `worst_run_n`, `dip`, `green`, `months_n`, `months` (JSON by
  month of CLOSE), `older_*` and `newer_*` (trades/wins/profit before / after the split, by the candle
  OPENED), `older_lost`, `start_s`, `split_s`, `end_s`, `days`, `bars`, `fee`, `slip`, and since Nov 13,
  2026 `real_trades`, `real_wins`, `real_profit` (trades whose two fills both paid a recorded book).
- `trade` (WITHOUT ROWID, key `sid, ex, en`): `ex` exit second (candle), `en` entry second, `side`,
  `why` (0 SL, 1 TP, 2 SIGNAL, 3 END, 4 OTHER), `pnl`, `at` (the exit minute, Nov 11, 2026), `real`
  (0 estimated / 1 part / 2 real, Nov 13, 2026).
- `meta`: `built_s`, `strategies`, `duplicates_left_out`, `sources`, `data_end_s`, `trades`,
  `measured_margin` 5, `leverage` 20, `gaps` (coins priced by minutes vs one reading), `exits`
  (minute/candle/unclear), `real` (`trades`, `real`, `part`, the same over the last 30 days, and
  `implausible` = real-priced trades below -$150).
- Indexes: `trade_ex (ex, sid, pnl)`, `trade_en (en, sid, pnl)`, `strat_id`, `strat_cov (coin, tf)`,
  `strat_profit`, `strat_winrate`.

### 6.2 Building (`build`)

`build(folder=None, target=None, sources=SOURCES)` reads collected run files (default
`stores.V1.home / "acs"`), writes `rows.db.building` with journal off, files every strategy (a row id
seen twice keeps the first, `duplicates_left_out`), builds indexes, writes meta, runs `PRAGMA
integrity_check`, then swaps it in whole with `portable.replace_retry(tmp, out, SWAP_BUDGET_S = 120)`
(RCA-2026-11-18-B: on Nov 18, 2026 one Windows refusal - the site had `rows.db` open for a 5-6 s window
read - threw away a whole build). An empty build refuses to swap.

- `SOURCES` (the Nov 10, 2026 static store): `skilltaall.json` (technical-analysis /
  backtesting-frameworks, every one of 42) then `skill.json` (backtesting-trading-strategies, best 3).
- `DAILY_SOURCES`: `skilldaily.json` (the pinned re-measure).
- `keep_first_copy()` copies the Nov 10, 2026 store once to `rows-2026-11-10.db` (725.8 MB, on disk) and
  `keep_first_forecast()` its forecast once to `forecast-days/forecast-2026-11-10-static.json.gz`.

Row id: `row_id(coin, tf, c) = backtest_report.row_code(coin, tf, strategy, 0, stop x 100, target x 100,
"flat", plan=label, res="skill")` - the same id the Nov 05 all-coins page printed, no exchange in it.

### 6.3 Reading (`query`, `trade_log`, `facets`, `meta`)

`query(q)` - every filter runs in SQL (CLAUDE.md kit item G, "filter where the data is"):

| filter | meaning |
|---|---|
| `coin`, `tf`, `strategy`, `skill` | exact matches (coin/tf take comma lists) |
| `older_ok` | only rows whose older 70% made money over 10+ trades |
| `min_trades`, `min_winrate` (percent), `min_profit` (dollars at the base margin), `profitable` | applied to the window's own figures |
| `min_green` (a count of months), `max_dip` (dollars) | read each row's WHOLE history (said on the page) |
| `max_tp`, `max_sl` | CEILINGS, inclusive, percent; a row with no target is left out by `max_tp` and the page says how many |
| `tp_over_sl` | TP strictly wider than SL |
| `days` / `months` (x 30.4375 days) | EVERY row re-added over the trades that CLOSED in `(end - N days, end]` |
| `unseen` | only trades that OPENED at or after each row's split (RCA-2026-11-05-F) |
| `row_id` | overrides every other filter |
| `base_margin` | every dollar scaled by `base / 5` (the filters too) |
| `sort`, `desc`, `limit` (max 200), `offset` | server-side sort and paging |

`trade_log(id, base_margin, days, unseen)` - every trade of one strategy in closing order with a running
total, the TOTAL PROFIT of exactly the trades listed, its months, worst run and dip, and per trade whether
the exit was settled by the minute and whether its fills were `real` / `part` / `estimated`.

Screen filters (V4Strategies.tsx): Find by ID, Base margin $, Coin, Timeframe, Strategy, Skill, Min win
rate %, Min trades, Min profit $, Min months green (count), Max worst dip $, Max TP %, Max SL %, Last N
days, Last N months, plus tick boxes; sortable columns; click a row -> trade log.

CLI: `python -m tradingagents.v4_store build` (static sources, then `forecast_v4.build()`),
`python -m tradingagents.v4_store build --daily` (keep the first copies, file `skilldaily.json`, rebuild
the forecast; non-zero exit with its reason on failure), `python -m tradingagents.v4_store status`.

Status: **live** (rebuilt nightly by the chain until Nov 19, 2026; stopped since, see section 1).

---

## 7. The daily chain (`v4_daily.py`)

**What it is.** Every night it measures Backtest v4 again on GitHub, rebuilds the store and Forecast v4,
lets the picker choose, writes each room's list of switched-on strategies for the new UTC day, and checks
yesterday's practice trades against the re-measured backtest.

**Where.** `tradingagents/v4_daily.py` (1,325 lines), ticked by the API supervisor's `v4-daily` thread
(`tick()`), state in `~/.tradingagents/v4/daily_state.json`, log `daily.log` (rotated at 10 MB).

Constants: `WF = "skillbt.yml"`, `SET = "daily"`, `SHARDS = 20` machines per ACCOUNT (dealt across every
account with `cloud_sweep.split_coins`, 3 accounts = 60 machines), `DUE_AFTER_S = 300` (00:05 UTC =
7:05pm on this PC), `GIVE_UP_AT_S = 6 h` (06:00 UTC), `POLL_S = 120`, `RETRY_S = 1800`, `RETRIES = 1`,
`BUILD_TIMEOUT_S = 3 h`, `CHILD_TIMEOUT_S = 2 h`, `SHORT_LIST = 0.10`, `CATCH_UP_DAYS = 31`,
`BOOKS_WAIT_S = 1800`.

Phases (one per tick, `_PHASES`):

| phase | what it does |
|---|---|
| (books) `_books_ready` | before the dispatch, wait until yesterday's recorded order books are published to GitHub (`app_books`, from 00:20 UTC), at most 30 min past that hour (00:50 UTC); then go on and say yesterday was not published. No wait if this PC records nothing. |
| `dispatch` | `skillbt.yml set=daily` on EVERY account, the pinned coins dealt between them: the coins already in the store plus every coin pinned since (`daily_coins.json`: 1,080 coins, market 1,033 at its last write) that the exchange still trades. Delisted pinned coins are named; new listings are NOT added (`not_added`). The deal and each attempt are saved BEFORE dispatching, so a run GitHub listed late is adopted. Never 12:45am-5:00am (`cq_search.quiet_hours`). An account refusing twice gives the day up. |
| `running` | poll each run |
| `collect` | `acs.collect_skill("daily")` in its own process (~0.5 GB of JSON). A failed or unreached coin is redone ALONE once (label `... redo`), collected with `acs.collect_redo("daily")`; still missing, it keeps yesterday's line (`skilldaily-prev.json`) marked `"stale": true`, or is absent - named either way. A green run that measured no coin is red: retried once, then the day is given up. |
| `build` | `python -m tradingagents.v4_store build --daily` in its own process, output appended to `daily.log`. |
| `lists` | `_pick` (the picker, section 10) runs FIRST, then each follower room's `forecast_v4.switched_on(profiles.v4_rule(pid), day_s)` is written to `rooms/<YYYY-MM-DD>.json` in ONE swap, ONCE (a day's list is never rewritten). A slot the picker switched off gets an empty list. |
| `agree` | `agreement(pid, day)` for yesterday (and missed days, up to 31), saved to `rooms/agree-<YYYY-MM-DD>.json`. |

Every UTC day gets exactly one list: missed days get a FALLBACK list (a copy of the newest earlier one,
`fallback_from` naming it), and a day not landed by 06:00 UTC is given up with yesterday's list - unless a
store was built for it, which may still write its real lists up to the later of its deadline and the next
midnight (RCA-2026-11-11-D/L). Every step holds `daily.lock` (a file lock, tried once), so a command-line
`start_now()` and the API thread never both run (RCA-2026-11-11-N). An unreadable state is NAMED and never
overwritten (RCA-2026-11-11-F) - that is today's state.

**Agreement check.** By the day a trade CLOSED: practice exit rows (strategy `v4_*`, keyed by their
`v4_candle`) against the store's trades whose exit candle closed that day, kept only when the strategy was
on the day list of its own entry day. "Same" = strategy id, side, entry candle, exit candle and reason;
`dollars_apart` sums the cent differences. Recorded (files on disk): Nov 11 - Nov 18, 2026, **49 of 52
trades the same** (D7EN8BNV 32 of 33, RSS7CUKH 10 of 11, 7T3VJU82 7 of 8); the largest daily gap
$1.22 (D7EN8BNV, Nov 13, 2026, 22 of 23). The day before yesterday is checked again
(`rechecked_s`) because fills at 00:00 UTC are real-priced one night late.

Screens: every room panel and Backtest v4 print `words()`; `GET /api/v4/daily` returns `status()`.
CLI: `python -m tradingagents.v4_daily status`; `start_now()` (Python) starts a day by hand and refuses a
day whose list exists.

Status: **stopped since Nov 19, 2026** (unreadable state file). The fix the code expects is to repair or
move `daily_state.json` aside; nothing restarts it by itself.

---

## 8. The skill rooms and the follower

### 8.1 The rooms (`profiles.BUILTIN`)

The operator, Nov 10, 2026: *"can you deploy this 3 and remove the existing strategy in my auto trade"*.
Three practice rooms, `follows: "v4"`, `rules: None` (no watcher, no runner, no real money; the arming
routes answer 409):

| room | BUILTIN rule (`v4_rule`) | words |
|---|---|---|
| #D7EN8BNV | window 30, win rate 90, min trades 20, any TP, any stop, any tf, any skill | won 90%+ of 20+ trades in its last 30 days |
| #RSS7CUKH | window 30, win rate 80, min trades 20, stop cap 1.5 | won 80%+ of 20+, stop 1.5% or tighter |
| #7T3VJU82 | window 30, win rate 80, min trades 20, tf 1h | 1h only, won 80%+ of 20+ |

`forecast_v4.rule_id(**v4_rule)` equals the room id. Since Nov 12, 2026 the ids are SLOTS: the picker
may give a room another rule set (`profiles.v4_rule(pid)` reads `picker.json` first), and the tab then
prints that rule's id (`profiles.rule_name`). `profiles.picker_off(pid)` makes a room `retired` (no tab).

`v4_rooms.retire_others()` (`python -m tradingagents.v4_rooms retire_others`, Nov 10, 2026) switched the
watchers of the ten older rooms off (#55D32617, #4FC03172, #B2404C0B, #6B08FF64, #CC94D9FB, #99E79CBA,
#C7396286, #1D4274C1, #8F0C7926, #BBE0A361) with a reason line in each deploy log; on Nov 11, 2026 they
were made `retired` (no tab, `profiles.OFF_NOV11`), and #09439DC2 (`main`) too (`MAIN_OFF`).

### 8.2 The follower (`v4_follow.py`)

**What it is.** The program that "plays" each switched-on strategy through every closed candle with the
backtest's own `skill_bt.step`, and writes practice trades in the runner's shapes so every Auto Trade
panel reads them unchanged. It places no order (every row `dry_run: true`, no order import).

Timing: `EVERY_S = 900` - a pass 20 s (`AFTER_CLOSE_S`) after every 15-minute close; `STALE_S = 1800`
(heartbeat older = "not following"); `START_BACK_DAYS = 7`; `FINE_WAIT_S = 600`; `BOOK_WAIT_S = 600`;
`RETRY_AFTER_S = 360` (an extra pass when a fill waited, the recorder writes every 300 s);
`WRITTEN_KEEP = 5000` (trade-id + action pairs remembered to avoid duplicates).

Rules (all in the module docstring, each guarded by `tests/test_v4_follow.py`):

1. A candle belongs to the UTC day it OPENED on and is processed only once that day's list
   (`~/.tradingagents/v4/rooms/<YYYY-MM-DD>.json`) exists; until then the room HOLDS at midnight, and
   when the list lands every candle since is replayed at its real candle time (`filled_in`).
2. A NEW trade only when the strategy is on that candle's day list; a trade it holds is always finished
   by its own rules.
3. Switched on, a strategy is first WARMED UP with `skill_bt.run` over the newest `BARS[tf]` candles before
   that midnight; a trade the warm-up leaves open is CARRIED (followed to its exit, never written -
   Forecast v4 did not count it either). Switched off and holding nothing it goes cold.
4. Exits settled by the minute (`read_fine`, one read a coin a pass); a candle whose last minute is not
   final yet is waited for up to 10 minutes, then decided by its close. The exit row is stamped at the
   touch minute (`ts`) with its candle (`v4_candle`).
5. Fees and gap from the list it was switched on by (kept with the trade); funding settled inside the
   hold, read during the pass (`fx.funding_history(max_age_s=)`), back to the shard's 1d frame start.
6. Every fill is priced from THIS PC's recording (`app_books.book_for(published_only=False)`); a reading
   not on disk yet raises `BookNotYet` (no row, no state moved); after 10 minutes, or at once when nothing
   is on its way, the usual gap is paid and the row says `real: false`; the room counts `fills`.
7. A trade is closed `DELISTED` only when the exchange's own contract list, read successfully, no longer
   has the coin; failed candle reads never close a trade (RCA-2026-11-11-A/K).
8. `pass_once` holds `follow.lock`; a second pass writes nothing (RCA-2026-11-11-I). A room whose
   `v4_follow.json` cannot be read is named and left untouched - today's state for all three rooms.

Rows written: `enter` (`strategy: "v4_<id>"`, `vol` in contracts - RCA-2026-11-11-B, `margin` 5,
`leverage` 20, `fee`, `slip`, `v4_id`, `real`) and `exit` (`why`, `v4_candle`, `real` 0/1/2) into the
room's `auto_trade_ledger.jsonl`; open positions via `at.save_state(keys=[slot])`.

Screen: `webapp/src/components/trade/V4FollowPanel.tsx` (in place of the watcher and keys panels) over
`GET /api/trade/v4-follow` (with `X-TA-Profile`): the rule in words, today's switched-on list (10 a
page), the daily refresh's words, the picker's words, and yesterday's agreement. Its fixed caption
(`COST_LINE`): "Every buy and sell is priced from the order book this PC recorded in that same minute;
one with no recording pays the coin's usual gap · no trade is refused by the runner's cost check · no
order is placed". The rooms' Positions badge says what the follower does instead of "websocket down"
(RCA-2026-11-11-P).

Recorded practice (from the three rooms' ledgers, read today): **52 closed trades, Nov 10 - Nov 18, 2026,
26 wins, -$20.75** - D7EN8BNV 33 trades -$20.02 (11 fully real-priced, 7 part, 15 before the mark), RSS7CUKH
11 trades -$0.28, 7T3VJU82 8 trades -$0.45. First closed trade per CLAUDE.md: WLFI 30m #Q75PGNXQ, bought at
the Nov 10, 2026 9:00pm close, closed on its opposite signal at 11:30pm, +0.8555, identical to the backtest.

Status: **stopped since Nov 19, 2026 5:00pm** (zero-byte follower files), and all slots are off anyway.

---

## 9. Forecast v4 (`forecast_v4.py`)

**What it is.** The operator, Nov 10, 2026: *"in auto trade can you create forecast v4 but this time use
my backtest v4 data"*. It asks, for thousands of "switch-on rules", what they would have made if you had
followed them every day, without ever looking ahead.

**Where.** `tradingagents/forecast_v4.py` (1,307 lines), output `~/.tradingagents/v4/forecast.json`
(60 MB on Nov 18, 2026), a gzipped copy per store day in `forecast-days/forecast-YYYY-MM-DD.json.gz`
(never deleted), and the calendar folder `walk-<built_s>/` (270 MB, 6,380,436 walked trades on Nov 18).
Screen: Auto Trade -> Forecast v4, `/forecast-v4`, `webapp/src/components/forecast/ForecastV4.tsx`
(sections: header with base margin box, **Rooms**, **Best switch-on rules this month**).

### 9.1 The walk

- Start: 12:00am UTC on the 1st of the month `WALK_MONTHS = 3` months before the last candle's month
  (Aug 01, 2026 UTC for the Nov 18 store: 111 days). Each day, a rule set switches on every strategy of its
  kind whose trades that CLOSED in the W days before that midnight pass it; every trade a switched-on
  strategy OPENED that day counts, at its stored dollars. A month's figure = trades OPENED in it.
- Left out: the backtesting-trading-strategies rows' trades opened before their split (they were chosen
  on them; 292,240 on Nov 18) and END trades (51,545). Used: 6,930,907 of 7,274,672.
- Several strategies on one coin all count (a room holds them all - the follower has no one-per-coin rule).
- Months: `predicted` = average of the whole, covered months (low / high), `thin` when fewer than 3;
  `rank` = the worst whole month (the default sort, "best worst month first").
- **Luck bar** (`could_be_luck`): "random picks" = the same number of trades on the same days, each worth
  the average trade every strategy of the same kind opened that day. "Could be luck" when it traded on
  fewer than 10 days, or did not beat random on more than `days/2 + 1.645 x sqrt(days)/2` days (one-sided
  95%), or did not beat random over the whole walk.
- Twins: kinds that switch on exactly the same strategies are walked once; the others are listed in
  `same_as` and finding a twin's id opens the kept one.
- Money arithmetic in whole ten-thousandths of a dollar so the walk and `switched_on`'s SQL agree exactly.

### 9.2 The rule-set grid

| dimension | values | constant |
|---|---|---|
| days judged (W) | 7, 15, 30 | `WINDOWS` |
| min trades in those days (N) | 3, 5, 10, 20 | `MIN_TRADES` |
| win rate floor (X) | 0 (any; only with a money rule), 50, 60, 70, 80, 90 | `WIN_RATES` |
| money rule | none, `made` (those trades made money after every fee), `pf15` (wins paid at least $1.50 for every $1 lost, and something was won) | `MONEY_RULES` |
| TP rule | any (or none) / TP wider than SL | `TP_RULES` |
| stop ceiling | none / 1.5% or tighter | `SL_CAPS` |
| coin cost ceiling | none / $0.25 or less per $100 round trip (`100 x (2 x fee + 2 x slip)`; unknown = never cheap) | `COST_CAPS` |
| timeframe | any, 15m, 30m, 1h, 4h, 1d | `TFS` |
| skill | any, technical-analysis, backtesting-frameworks, backtesting-trading-strategies | `SKILLS` |

Per kind: 3 W x 4 N x 17 (5 win rates alone + 6 x `made` + 6 x `pf15`) = 204 rule sets. The Nov 18, 2026
build walked 120 kinds = **24,480 rule sets**, plus 4,896 twins (12,240 before the cost switch of Nov 13,
2026). Ids: `rule_id(...)` hashes `forecast_v4|w=|wr=|n=|tp=|sl=|tf=|skill=` and appends `|money=` /
`|cost=` only when set, so the three room ids never changed. `rule_words` renders the sentence.

**Money rules** (Nov 11, 2026: *"dont based on winrate, you can use multiple criteria"*, then *"Just
start"*): measured that night - a money rule alone did not work (best with 3 whole months: +$6.83 over
213 trades, a -$22.18 month); added to a win rate it changed almost nothing (#CKVS7G7Z +$377.37 over
1,207 trades vs its twin without it #YNSJM39T +$389.33).

**Cheap coins** (Nov 13, 2026, spec `2026-11-13-cheap-coins-switch-design.md`): on the Nov 12 store the
unseen trades made +$0.08 a trade before costs and -$1.06 after ($1.14 of costs a trade); coins at $0.25 or
less -$0.22. First measure: the cheap twin earned more a trade in 91% of 6,232 rule sets with 100+ trades
both ways (median -$0.31 -> -$0.17), made money in 9% against 2%, a better worst month in 99% of 3,565 -
but the rule sets the rooms followed made their money on EXPENSIVE coins (#KK9SRY28 +$58.16, its cheap twin
#PYK4FDVQ +$4.13; #CKVS7G7Z +$175.74 vs +$6.26). The walk prices every past day with the coin's cost as the
nightly run measured it (named simplification).

**At real prices** (Nov 13, 2026): each rule set carries `real_trades`, `real_wins`, `real_profit`,
`real_per_trade` (None when it has none), sortable and filterable (`real_made`). The default sort and the
picker still read mixed dollars.

### 9.3 Streaks (still computed, no longer on the page)

`_streaks`: every strategy's current run of wins or losses of `STREAK_MIN = 3`+ (95,315 on Nov 18), and
"what happened after a run of k" (k up to `FOLLOW_CAP = 15`; "not enough" under `FOLLOW_ENOUGH = 30`
cases): next-trade win rate and the next 10 trades' dollars. The page's Streaks section was replaced by
Rooms on Nov 12, 2026; `GET /api/forecast-v4/streaks` still serves them.

### 9.4 The calendar (Nov 13, 2026)

*"when i click and id in Best switch-on rules this month currently you are showing months only i want a
calendar, when i click a day in calendar, show me the trades it made in that day"*. `_file_walk` writes
`walk-<built_s>/`: `days_trades/wins/profit.bin` (one row per rule, one column per walked day) and every
walked trade sorted by the day it opened, with the walk's own judged numbers (`n7..w30`, money flags as
bits) and each strategy's kind and cost (`WALK_FORMAT = 2`). `rule_days(id)` serves the boxes;
`rule_day(id, day)` lists that UTC day's trades ten a page with the whole day's TOTAL PROFIT, picked by
`_takes` (the walk's own test on the filed numbers; the reply says `agrees`). The detail opens as a
pop-up (operator, Nov 13, 2026: *"just use a modal"*). Two `walk-*` folders are kept (the newest and the
one the previous forecast named).

### 9.5 `switched_on(rule, at_s)`

The SQL twin of the walk for one midnight, used by the daily chain to write the rooms' lists: trades
that CLOSED in `[at_s - W days, at_s)`, no END, the chosen skill's pre-split trades excluded, the kind
filters, `k_n >= N`, `k_wins x 100 >= X x k_n`, and the money rule in ten-thousandths. Returns sid, id,
coin, tf, strategy, label, skill, params, stop and target (fractions), fee, slip, n, wins.

### 9.6 The list (`rules_page`) and routes

`GET /api/forecast-v4/rules`: `window`, `tf`, `skill`, `tp_rule`, `money` (none/made/pf15), `cost`,
`max_tp`, `max_sl` (ceilings on the widest target/stop the rule set can switch on), `min_winrate`,
`min_trades`, `min_profit` (at the base margin), `profitable`, `not_luck`, `traded` (default on),
`real_made`, `q` (an id, overrides everything, resolves twins), `base_margin`, `sort` (`rank`,
`predicted`, `profit`, `per_trade`, `beat`, `winrate`, `trades`, `worst_run`, `real_profit`,
`real_per_trade`), `desc`, `page` (10 a page). Also `GET /api/forecast-v4` (summary),
`/rules/{id}/days`, `/rules/{id}/day?day=YYYY-MM-DD`, `/streaks`, `/rooms`, `/rooms/{id}`.

CLI: `python -m tradingagents.forecast_v4 build | status` (~2-5 min; 215 s on Nov 18, 2026).

Status: **live** as a page, last rebuilt Nov 18, 2026 9:43pm.

---

## 10. The daily picker (`v4_picker.py`)

**What it is.** The operator, Nov 12, 2026: *"can i have a logic to run the best switch-on for this month?
... the goal for this is that i will not manually search for best switch on and deploy and undeploy what
is not working"*. They chose **fixed rooms, rule swapped** and **worst month green + beats random**.

**Where.** `tradingagents/v4_picker.py`; record `~/.tradingagents/v4/picker.json` (via
`profiles._picker_file`; tests never read the real one); called by `v4_daily._pick` once a day, after the
store and Forecast v4 are rebuilt and BEFORE the day's list.

`judge(rec)` - a rule set is good when (in order): `trades >= MIN_TRADES = 100`; not `luck`; not `thin`
(3+ whole months); `rank` (worst whole month) > 0; total profit > 0; and the month so far is not losing
once it holds `MONTH_MIN_TRADES = 20` trades.

`practice(pid, since, now)` - the room's own closed practice trades since the rule was given (last
`PRACTICE_DAYS = 30` days): with `PRACTICE_MIN = 10`+ trades and a negative total, the rule fails.

`pick()`: each slot keeps its rule while it passes judge AND practice (no churn: never swapped for a
slightly better one); a failing slot takes the best passing rule set (worst month desc, then profit, then
fewest filters, then id) that no other slot follows - twins with identical trades/wins/profit are one bet
- never its own back; with none left the slot goes OFF (no tab, empty list; a held trade is finished by
the follower). An off slot comes back the day a rule passes. A bell per decision
(`notifications.record("picker", ...)`), `LOG_KEEP = 60` decisions kept. The file is rewritten only when
something changed. `POST /api/v4/picker {"enabled": false}` stops the daily pass (rooms keep their rule);
`GET /api/v4/picker` shows each room and the last 20 decisions. `python -m tradingagents.v4_picker
[--dry]` runs a pass by hand.

**Recorded decisions** (`picker.json` log, times on this PC):

| when | decision |
|---|---|
| Nov 12, 2026 8:16pm | #D7EN8BNV replaced by #KK9SRY28 (the month so far -10.59 over 37 trades); #RSS7CUKH off (a whole month lost, worst -7.81); #7T3VJU82 off (worst -25.82) |
| Nov 13, 2026 8:53pm | #KK9SRY28 -> #4RMQMDC8 (worst month -48.14); RSS7CUKH slot -> #4BFCK9N8; 7T3VJU82 slot -> #AAA4XJWU |
| Nov 14, 2026 8:47pm | #4RMQMDC8 off (did not beat random by more than luck); #4BFCK9N8 and #AAA4XJWU off (worst month -5.15) |
| Nov 16, 2026 8:46pm | D7EN8BNV slot -> #6TWL7JGZ |
| Nov 17, 2026 8:52pm | #6TWL7JGZ off (worst month -0.09); **all three slots off** since |

Status: **enabled, every slot off**; no pass since Nov 17, 2026 (the chain stopped on Nov 19).

---

## 11. The picker lab and the Rooms section

### 11.1 The lab (`v4_picker_lab.py`, `v4_picker_lab_page.py`)

**What it is.** The operator, Nov 12, 2026: *"Could you give me 20 picker rule then do a backtest to see
which of them is most profitable and highest winrate / Because low winrate does not mean its not
profitable"*. Twenty ways to choose rule sets, each walked forward day by day over the store.

Constants: `SLOTS = 3`, `LEAD_DAYS = 31` (rule-set history before the first pick), `RANDOM_RUNS = 200`,
`RANDOM_HOLD = 7`, `RANDOM_SEED = 20261112`, `SHELVES` (`any`: n30 >= 30; `in_profit`: n30 >= 30 and
p30 > 0), `START_EVERY = 7`, `START_MIN_DAYS = 14`, `VERSION = 2`, `RETRY_S = 3600`.

A pick for a day is made at its 12:00am UTC from trades that CLOSED before it; the rooms then make every
trade their rule sets' strategies OPENED that day - read through `forecast_v4._walk(visit=)`, never a
second copy of the rules. The live picker's test is CALLED (`v4_picker.judge`). Every rule is also
restarted every 7 days ("starts"). The lab reads a private copy of the store
(`picker-lab/cache/rows-copy.db`) and refuses to copy while the daily refresh is collecting or building.

The twenty rules (`RULES`; gate = who may be picked, rank = order, keep = when a room drops it; figures
are over trades that closed in the last N days):

| # | key | name | gate | rank | keep |
|---|---|---|---|---|---|
| 1 | `live` | Today's picker | `v4_picker.judge` with 3 whole months | worst whole month | same test |
| 2 | `live_early` | ... without the 3-month wait | judge with 1 whole month | worst month | same |
| 3 | `money30` | Most money, last 30 days | n30 >= 30 & p30 > 0 | p30 | p30 > 0 |
| 4 | `money14` | Most money, last 14 days | n14 >= 20 & p14 > 0 | p14 | p14 > 0 |
| 5 | `money7` | Most money, last 7 days | n7 >= 10 & p7 > 0 | p7 | p7 > 0 |
| 6 | `money_all` | Most money since the start | nA >= 100 & pA > 0 | pA | pA > 0 |
| 7 | `per_trade30` | Most money a trade | n30 >= 50 & p30 > 0 | $ a trade | p30 > 0 |
| 8 | `pf30` | Wins biggest against losses | n30 >= 50 & p30 > 0 | $ won per $1 lost | pf30 >= 1 |
| 9 | `pf15_money` | Wins $1.50 for every $1 lost, then most money | n30 >= 50 & pf30 >= 1.5 | p30 | pf30 >= 1.2 |
| 10 | `big_wins` | Big wins: average win 2x the average loss | n30 >= 30 & p30 > 0 & pay30 >= 2 | p30 | p30 > 0 |
| 11 | `low_wr` | Wins under half its trades, still makes money | n30 >= 30 & p30 > 0 & wr30 < 50 | p30 | p30 > 0 |
| 12 | `top_wr` | Highest win rate | n30 >= 50 & p30 > 0 | wr30 | p30 > 0 |
| 13 | `wr70_money` | Wins 70%+ and makes money | n30 >= 30 & p30 > 0 & wr30 >= 70 | p30 | p30 > 0 & wr30 >= 60 |
| 14 | `green_days` | Most days in profit | traded30 >= 15 & p30 > 0 | share of green days | p30 > 0 |
| 15 | `smooth` | Smoothest: money against its worst dip | n30 >= 30 & p30 > 0 | p30 / max(dip, $1) | p30 > 0 |
| 16 | `four_weeks` | Four winning weeks in a row | worst of last 4 weeks > 0 & n28 >= 30 | worst week | p28 > 0 |
| 17 | `beats_kind` | Beats its own kind by the most | n30 >= 50 & p30 > 0 & edge30 > 0 | edge30 | p30 > 0 & edge30 > 0 |
| 18 | `quick_exit` | Hot now, dropped fast | n30 >= 30 & p30 > 0 & p7 > 0 | p30 | (p7 >= 0 or n7 < 5) & p30 > 0 |
| 19 | `top3_daily` | The top 3 every day, no holding | n30 >= 30 & p30 > 0 | p30 | none (`hold=False`) |
| 20 | `spread` | One room on each of three timeframes | n30 >= 30 & p30 > 0 & a single tf | p30 | p30 > 0 (`spread=True`) |
| base | `no_picker` | No picker: the rooms keep the rules they started with | - | - | never dropped |

Ids: `rule_id(spec)` hashes `picker_lab|key|gate|rank|keep|hold|spread|slots=3|lead=31`.

Luck bars printed beside every row: random strategies (Forecast v4's bar) and 200 random pickers per shelf,
redrawn every 7 days.

**Nightly by itself** (`tick`, the site's `picker-lab` thread): `due()` when the live store is newer than
the newest run, the daily chain is idle (`IDLE`), and the last try on this store did not fail within the
hour; `start_run()` launches `python -m tradingagents.v4_picker_lab nightly` with no window, output in
`picker-lab/run.log`, one run at a time by `run.lock`; `status.json` records start, end and failure. One
kept run per store day in `picker-lab/runs/lab-YYYY-MM-DD.json` (Nov 12 - Nov 19, 2026 on disk). The page
(`v4_picker_lab_page`, `page/index.html`, standard kit, payload gzipped, the night before printed beside)
refuses to build when a row's trades are not the ones measured.

CLI: `python -m tradingagents.v4_picker_lab run | page | show | nightly`.

### 11.2 The Rooms section (`v4_picker_rooms.py`)

Operator, Nov 12, 2026: *"in v4 just remove the streak section, then create a section 'room' where you
will list all the room that is earning this month ... if i adjust the date filter ... the winrate should
adjust asw well / if i click the room, i want to see what switch-on has been deployed and undeployed per
day"*. Each tested picker rule is one "room". Read from the lab's newest `lab.json` + `trades.pkl`
(`NEED_VERSION = 2`). `rooms_page(q)`: window = `days` or `date_from`/`date_to` (default this month, UTC
days), figures = trades OPENED in the window, floors `min_winrate`, `min_trades`, `min_profit`, `earning`,
sort (`profit`, `win_rate`, `trades`, `per_trade`, `per_day`, `worst_run`, `deployed`, `undeployed`,
`name`, `id`), 10 a page, find by id keeps the days. `room_log(id)`: day by day, switch-ons DEPLOYED,
UNDEPLOYED, kept, and the day's dollars (`every` shows quiet days too). Routes `GET
/api/forecast-v4/rooms`, `/api/forecast-v4/rooms/{id}`.

---

## 12. Prices: the usual gap and the recorded order book

### 12.1 The usual gap (`skill_bt.usual_gap`, Nov 12, 2026)

Until Nov 12, 2026 each coin's whole past was priced with ONE reading of its book taken as the machine
ran (~7:10pm): CATL read 0.21% a side on Nov 11 and 0.86% on Nov 12, so its Sep 01, 2026 10:00pm trade
was +$1.30 one night and -$0.01 the next; #CKVS7G7Z's September went from +$148.62 to -$55.56; 283 of
1,078 coins moved by more than $0.25 a trade between two nights; the picker switched two rooms off that
night (RCA-2026-11-12-B). Now: the median of the coin's own recorded minutes (exchange record +
`cost_store.with_app_books`, `cost_store.usual_slip`) over the 30 days before the run's UTC midnight.
CATL 0.6508% / 0.6558% and SLV 0.0749% / 0.0745% on the two nights that had disagreed. A record month
that cannot be read raises (the coin is redone alone). Guard: `tests/test_skill_usual_gap.py`.

### 12.2 Fills at the recorded book (`skill_bt.Book`, Nov 13, 2026)

Why: the five room rule sets' 707 trades of Oct 17 - Nov 12, 2026 that had a recorded book at their own
minute read **+$131 as measured and -$1,125 at that book** (#KK9SRY28: 305 trades, +$92 vs -$488); the
rooms' 20 closed practice trades with a book, -$4.99 in practice and -$12.20 at the book. A reversion
strategy buys when the last print was a seller hitting the bid; that price cannot be bought. Spec
`2026-11-13-real-prices-for-skill-trades-design.md`, plan of the same name.

How:

- Only the app's OWN reading (`app_books`, taken 3 s into every minute, `source == app`), not
  `exhausted`, a real bid under a real ask, and a $100 walk of at most `MAX_WALK = 25%` of the middle on
  both sides (RCA-2026-11-17-A: 4,811 readings on thin stock tokens - TWUMC, NANYA, YAGEO - on Nov 05-08,
  2026 had walks of 25% to 4,444,000,000%; one TWUMC short booked -$675,994,617 on a $100 trade and
  corrupted the random bar of 3,770 rule sets for four nights). Rejected readings are counted `too_wide`.
- Only the reading stamped at the fill's OWN minute; nothing before Oct 17, 2026 (`REAL_FROM_S`).
- `fill(minute, buying)`: a buy pays `mid x (1 + buy walk)`, a sell gets `mid / (1 + sell walk)`. An entry
  and a close-priced exit take that whole price at the candle's close minute; a stop or target settled by
  the minute keeps its barrier and pays only that minute's walk; a stop the price jumped past fills from
  the middle (never a barrier it could not get).
- No reading: the old estimate, and the trade's mark says so (`real` 2 / 1 / 0).
- Nightly: `read_book(published_only=True, strict=True)` - only days that went up to GitHub; a published
  day that cannot be downloaded FAILS the coin (RCA-2026-11-13-A). Follower: this PC's recording as it
  stands, waits up to 10 minutes (section 8.2).
- The store warns on `meta.real.implausible` (real-priced trades below `IMPLAUSIBLE = -$150`); 0 on the
  Nov 18, 2026 store.

Coverage on the Nov 18, 2026 store: of 7,223,127 finished trades, 3,197,038 fully real-priced and 298,056
part; over the last 30 days 3,045,616 real and 274,133 part of 3,849,412 (79% real). Checked before
shipping (CLAUDE.md, Nov 13, 2026): CATL 1h, 42 settings, since Oct 17: 618 trades (499 real, 45 part,
74 estimated), 1,043 fills re-priced by a separate lookup with 0 differences; -$933.65 at the usual gap,
-$1,076.49 at the book.

---

## 13. The Claude skills tab (`claude_skills.py`)

The operator, Oct 15, 2026: *"can you create a tab called 'Claude skills' then categorize them for their
function and what do they do"*. `tradingagents/claude_skills.py` reads every `.claude/skills/*/SKILL.md`
at request time; it adds only a GROUP (`GROUPS`: Coding, Checking the screen, Finding strategies, Trading
checks, Automation, How I talk to you, Design, Animation) and a plain description (`SKILLS`). An unsorted
skill shows under "Not sorted yet" with its own first sentence. "Runs by itself" is READ (the skill's own
"ALWAYS ON" or CLAUDE.md's `ALWAYS ON — \`name\``). Clicking a tile (`skill_doc`, Oct 17, 2026) shows
the whole SKILL.md and every other `.md` in the folder (each up to `DOC_MAX = 120,000` bytes, all up to
`DOCS_MAX = 600,000`; skipped ones named), matched by name, never joined into a path. Routes `GET
/api/claude-skills`, `GET /api/claude-skills/{name}`; page `/claude-skills`
(`components/skills/ClaudeSkills.tsx`, `SkillDoc.tsx`, `inlineMarks.ts`). Guard
`tests/test_the_claude_skills_tab.py` (fails until a new skill is sorted).

---

## 14. Recorded results, in date order

| date | result | source |
|---|---|---|
| Nov 05, 2026 | bt run: 15,933 strategies (best 3 of 48) on 5,385 coin-timeframes; unseen 30%: -$1.10 a trade (an average setting -$1.37) | CLAUDE.md "Strategies for every coin..." |
| Nov 05, 2026 7:00pm | ta run (best 3 of 42): -$125,994.81 over 115,383 unseen trades (-$1.09; average setting -$1.32), 4,571 of 14,254 in profit; pullback least bad (-$0.55), filtered cross worst (-$1.79) | same |
| Nov 05, 2026 | ta_all: all 226,380, 6.4M trades; unseen -$2,463,746.13 over 2,039,703 trades (-$1.21 a trade), 53,329 of 188,683 that traded made money; https://claude.ai/artifact/8egaYi4Abxb9BgXDFZcQ8w | same |
| Nov 10, 2026 | first Backtest v4 store: 242,313 strategies, 7,145,966 trades; 977 of 226,380 made money on both halves with 20+ trades each | CLAUDE.md "Backtest v4" |
| Nov 10, 2026 | first Forecast v4 (data to Nov 06, 2026 1:45am UTC): 3,600 rule sets (+720 merged), 98 days, 6,076,588 trades; 2,787 traded, 390 made money, 151 beat random; best worst month #7T3VJU82 +$498.16 over 1,043 trades, 70.4%, every month green (Aug +101.86, Sep +132.42, Oct +218.96, Nov +44.92), random -$1,279.79, beat random 74 of 80 days | CLAUDE.md "Forecast v4" |
| Nov 11, 2026 6:22am | first daily refresh (started by hand 5:56am): 5,395 coin-timeframes of 1,079 coins, 242,508 strategies, 7,199,434 trades; lists #D7EN8BNV 1, #RSS7CUKH 7, #7T3VJU82 8 | CLAUDE.md "Skill rooms" |
| Nov 11, 2026 | money rules: 12,240 rule sets; #CKVS7G7Z +$377.37 over 1,207 trades, 66.1% won, worst run -$29.99 over 12, beat random 75 of 80 days | CLAUDE.md |
| Nov 11, 2026 | minute exits on WLFI, 45 strategies: 30m stops 385 -> 505, total -$612.20 -> -$624.70; 1h 478 -> 680, -$768.90 -> -$834.50 | CLAUDE.md |
| Nov 11-12, 2026 | picker lab, two nights, two answers: 12 of 20 rules made money on the Nov 11 store, 1 on the Nov 12 store (#64MVRAVZ +$195.07); rules chasing recent money lost both nights (#AC44FNMN -29,149.20 / -37,917.10); artifact https://claude.ai/artifact/9BwVguAn9WL8dkMaqcdMiW | CLAUDE.md "picker lab" |
| Nov 12, 2026 | usual-gap fix (RCA-2026-11-12-B) | section 12.1 |
| Nov 13, 2026 | real prices: 707 room-rule trades +$131 -> -$1,125; no choosing method carried forward (best in profit 2 of 5 held-out months, rank correlation about +0.04) | CLAUDE.md, memory |
| Nov 17, 2026 | v4 pooled by strategy group: average trade -$0.65 (older) / -$0.91 (newer); 2 of 534 cells positive on both sides; "a v4 leader is luck" | `docs/research/2026-11-17-best-strategy-from-v2-v3-v4.md` |
| Nov 10-18, 2026 | the three rooms: 52 practice trades, -$20.75; agreement 49 of 52 the same | ledgers, `agree-*.json` |
| Nov 18, 2026 | Forecast v4: 24,480 rule sets, 18,547 traded, 2,038 made money, 376 made money and beat random by more than luck; 2,040 made money at real prices. The top 6 by worst month are all "could be luck" (e.g. #QRN7PJF4 1d backtesting-trading-strategies, worst month +21.28, +$180.95 over 113 trades, 23.0% won, real-priced 14 trades +$2.16) | `forecast.json` |
| Nov 18, 2026 | picker lab (80 days from Aug 31, 2026 8:00pm): "Today's picker" #TAYFPUJA picked nothing - 0 trades; "no picker" #8K5QXFHY -$19.75 over 606 trades (60.4%); best #BKL8Y74D "Most money, last 30 days" +$2,642.99 over 14,280 trades (24.4% won) but its weekly restarts made money in only 5 of 10 (one start -$31,878.06); #AC44FNMN "last 7 days" -$39,222.94; random pickers on the "any" shelf: median -$16,742.16, 0 of 200 in profit | `picker-lab/lab.json` |

---

## 15. Files on disk

All under `~/.tradingagents/v4/` (= `G:\tradingagents-home\v4`) unless said.

| path | what | writer |
|---|---|---|
| `rows.db` | the Backtest v4 store (772.5 MB on Nov 18, 2026) | `v4_store.build` |
| `rows-2026-11-10.db` | the Nov 10, 2026 store, kept once | `keep_first_copy` |
| `forecast.json` | Forecast v4 (60 MB) | `forecast_v4.build` |
| `forecast-days/forecast-YYYY-MM-DD.json.gz`, `forecast-2026-11-10-static.json.gz` | one per store day, never deleted | `keep_dated_copy`, `keep_first_forecast` |
| `walk-<built_s>/` | the calendar's raw arrays (270 MB) | `_file_walk` |
| `daily_state.json`, `daily.lock`, `daily.log`, `daily_coins.json`, `daily/` | the daily chain | `v4_daily` |
| `rooms/<YYYY-MM-DD>.json`, `rooms/agree-<YYYY-MM-DD>.json` | the day lists (written once) and agreement checks | `v4_daily` |
| `follow.lock` | one follower pass at a time | `v4_follow` |
| `picker.json` | the picker's slots and log | `v4_picker` |
| `picker-lab/` (`lab.json`, `trades.pkl`, `runs/`, `page/`, `cache/rows-copy.db`, `status.json`, `run.log`, `run.lock`) | the lab | `v4_picker_lab` |
| `~/.tradingagents/profiles/<ROOM>/v4_follow.json` | each room's follower state | `v4_follow` |
| `~/.tradingagents/profiles/<ROOM>/auto_trade_ledger.jsonl` | the room's practice trades | `v4_follow` |
| `~/.tradingagents/acs/skill*.json`, `skill*-state.json`, `skilldaily-prev.json` | collected GitHub runs | `acs` |
| `research/v4/bt_pinned.json` (repo) | the 15,933 pinned picks | `v4_pin build` |

---

## 16. Routes, commands and threads

| kind | name |
|---|---|
| route | `GET /api/v4/strategies`, `GET /api/v4/strategies/trades`, `GET /api/v4/facets`, `GET /api/v4/daily` |
| route | `GET /api/forecast-v4`, `/rules`, `/rules/{id}/days`, `/rules/{id}/day`, `/streaks`, `/rooms`, `/rooms/{id}` |
| route | `GET /api/trade/v4-follow` (per room), `GET /api/v4/picker`, `POST /api/v4/picker` |
| route | `GET /api/claude-skills`, `GET /api/claude-skills/{name}` |
| page | `/backtest-v4`, `/forecast-v4`, `/claude-skills`, the skill rooms' tabs in Auto Trade |
| CLI | `python -m tradingagents.v4_store build [--daily] | status` |
| CLI | `python -m tradingagents.forecast_v4 build | status` |
| CLI | `python -m tradingagents.v4_daily status` (and the internal `collect|finish <spec.json>`) |
| CLI | `python -m tradingagents.v4_picker [--dry]` |
| CLI | `python -m tradingagents.v4_picker_lab run | page | show | nightly` |
| CLI | `python -m tradingagents.v4_pin build [--src --out]` |
| CLI | `python -m tradingagents.v4_rooms retire_others` (one-time, done Nov 10, 2026) |
| CLI | `python -m tradingagents.acs dispatch --skill [--set ta|ta_all|gh]`, `... collect --skill [--set ...]` |
| workflow | `.github/workflows/skillbt.yml` (`set` = bt / ta / ta_all / daily / gh) |
| threads (API supervisor) | `v4-daily` (`v4_daily.tick`), `v4-follow` (`v4_follow.tick`), `picker-lab` (`v4_picker_lab.tick`) |

---

## 17. Guards (tests) and incidents

| test file | tests | holds |
|---|---|---|
| `tests/test_skill_bt.py` | 5 | the vendor loop, window signals equal to whole-history |
| `tests/test_skill_ta.py` | 9 | the 7 setups, no peeking (cut-frame test), `detect_spring` / `momentum_signal` equality |
| `tests/test_skill_engine_steps.py` | 10 | `step` = `walk`, one rule set for backtest and rooms |
| `tests/test_skill_exits_by_the_minute.py` | 16 | minute settlement, unclear, candle fallback |
| `tests/test_skill_real_prices.py` | 32 | `Book` rules, 25% cap, marks, strict reads |
| `tests/test_skill_usual_gap.py` | 9 | the 30-day median gap |
| `tests/test_backtest_v4_store.py` | 24 | schema, build, swap, filters, windows, real counts |
| `tests/test_backtest_v4_tab.py` | 10 | tab, menu, every filter/column, no client-side filter, date format |
| `tests/test_v4_store_daily.py` | 9 | the daily build |
| `tests/test_v4_daily.py` | 57 | the chain: phases, locks, fallbacks, give-up, books wait, agreement |
| `tests/test_v4_daily_shard.py` | 11 | the shard's daily set |
| `tests/test_v4_follow.py` | 44 | the follower; room and engine write the same trade to the cent |
| `tests/test_skill_rooms_exist.py`, `test_skill_rooms_screen.py`, `test_skill_room_cover_waits_only_on_its_panels.py`, `test_v4_rooms.py` | 14, 22, 3, 5 | the rooms, their screen, the hand-over |
| `tests/test_forecast_v4.py` | 40 | the walk on one timeline, luck bar, money rules, `switched_on` = walk |
| `tests/test_forecast_v4_calendar.py` | 12 | every box of every rule set = `_takes` |
| `tests/test_forecast_v4_cheap_coins.py` | 11 | the cost switch |
| `tests/test_v4_picker.py` | 22 | judge, twins, keep/replace/off/back on, no churn, practice |
| `tests/test_v4_picker_lab.py` | 41 | the 20 rules, no look-ahead, sums equal to Forecast v4's, page script under node |
| `tests/test_v4_picker_rooms.py` | 24 | windows, server-side floors, room log |
| `tests/test_the_claude_skills_tab.py` | 15 | the skills tab |
| `tests/test_skills_are_consistent.py` | 10 | skill folders |

Incidents (all in `docs/RCA.md`): RCA-2026-11-11-A..P (sixteen faults found in the skill-room build's
reviews, all but P "NEVER HAPPENED YET"), RCA-2026-11-12-A (room tabs stayed blurred), RCA-2026-11-12-B
(one-reading gap), RCA-2026-11-13-A (strict book reads), RCA-2026-11-13-B (three pages' cost captions),
RCA-2026-11-17-A (the $676 million trade from a bad book), RCA-2026-11-18-A (placeholder stock candles,
gh run), RCA-2026-11-18-B (a reader blocked the store swap).

---

## 18. Open questions / things that looked wrong

1. **The daily chain and all three followers are stopped, and have been since Nov 19, 2026 5:00pm.**
   `daily_state.json` (10,246 bytes) and each room's `v4_follow.json` (1,430 / 659 / 554 bytes) are all
   zero bytes with the same timestamp - a write interrupted by a power cut or hard stop. The code correctly
   refuses to overwrite them, so nothing will resume until someone repairs or moves them aside. 25 days
   have passed with no store, forecast, list or picker pass. The writes go through `forecast_v2.publish`
   (temp + swap), and `publish` writes the temp with `write_text` and swaps it with `replace_retry`
   WITHOUT an fsync first (checked in `forecast_v2.py`): after a power cut NTFS can keep the renamed file's
   size with its contents never written, which is exactly the zero-filled state found.
2. **`GET /api/v4/strategies?limit=1` did not answer within 100 s on Dec 14, 2026** (CLAUDE.md says
   0.01-0.1 s unwindowed). A direct read-only SQLite query also hung over 120 s. The cause was not
   investigated (disk, a lock, or the API worker).
3. **All three picker slots are off** (since Nov 13-17, 2026), and the lab's copy of the live test
   ("Today's picker") picked nothing on any of the 80 walked days of the Nov 18 store. Even with the chain
   repaired, the rooms open nothing until some rule set has 3 whole green months, 100+ trades and beats
   luck.
4. **Stale words.** `forecast_v4.py`'s docstring says Backtest v4 "is filed once ... never updated by
   itself" and "NOT A ROOM. No runner can trade a skill strategy ... no practice account has traded
   these"; the Forecast v4 page header says the same ("no room can run a skill strategy, and no practice
   account has traded one, so there is no reality check"). Both have been false since Nov 10-11, 2026
   (the daily refresh and the skill rooms). A label that disagrees with the data.
5. **CLAUDE.md's Backtest v4 section is dated**: it says a stop and target are "checked on the CANDLE'S
   CLOSE (not minute-exact like Backtest v2)" and gives 242,313 strategies / 7,145,966 trades. Since Nov 11
   the daily store settles by the minute (for the last 120 days) and the Nov 18 store holds 230,140 /
   7,274,672.
6. **Short timeframes cannot fill Forecast v4's months.** The daily store's frames are 30 days of 15m and
   60 days of 30m, while the walk covers ~111 days and the picker requires 3 whole green months; 15m and
   30m rule sets can never pass `judge` on the current store. Older months of those timeframes survive only
   in the dated forecast copies.
7. **Mixed resolution inside one history.** Minutes are read 120 days back (`MINUTE_DAYS`), real prices
   only from Oct 17, 2026, while 4h frames reach 180 days and 1d frames 2 years: the same strategy's older
   trades are settled on the close and priced by the usual gap, its newer ones by the minute at the real
   book. The picker and the default sort still rank on these mixed dollars; the "decide after a week of
   real numbers (around Nov 20, 2026)" question in CLAUDE.md was never answered in code.
8. **No liquidation in the skill engine.** `close_position` books any loss; a stop the price jumped past
   can lose more than the $5 margin, which Gate would have liquidated near -$5. RESULTS.md counted 193,009
   such trades (1.8%) in the gh run on the same engine; the skill strategies are exposed the same way
   (smaller, since their stops are 1.5% and 3%).
9. **The Nov 05 sets (`bt`, `ta`, `ta_all`) and the daily set are measured differently** (no funding,
   close-only exits, one-reading costs vs funding, minutes, median gap and real books), yet the static
   store and its numbers (e.g. -$1.21 a trade) are quoted beside the daily ones. `rows-2026-11-10.db` is
   the static store.
10. **`v4_picker.slots()`'s docstring** says "every room that follows Backtest v4, retired or not by
    BUILTIN", while the code excludes rooms retired in BUILTIN. Harmless today (none are), but the words and
    the filter disagree.
11. **Streaks are still computed** (95,315 rows in the 60 MB `forecast.json`) and served by
    `/api/forecast-v4/streaks`, though the page dropped the section on Nov 12, 2026.
12. **`skill_shard.costs` falls back to `0.0003`** (3 bp) when a live book read returns no slippage for a
    coin with no recorded minute - a made-up gap, though the line does say "one reading".
13. **The picker never sees how much money a rule loses before switching off** beyond the month floor:
    `judge` reads `rank > 0`, so a rule set whose worst month is +$0.01 passes while one at -$0.09 (#6TWL7JGZ
    on Nov 17, 2026) switches a room off - a sharp edge on a noisy number.
