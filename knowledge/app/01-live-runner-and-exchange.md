# The live / practice runner and the exchange connection

Written Dec 14, 2026 from the code on `main` (head `5ac57fe0`), read-only. Every number below was
read from the code or measured on this PC that day; where CLAUDE.md says something different, the
difference is named.

## In one minute

The **runner** is the program that actually trades. One copy runs per trading room
(`python -m tradingagents.auto_trader run`, started by the site). Each time a candle closes it
looks at every strategy that is switched on, asks "did this strategy's rule fire on the candle that
just CLOSED?", and if yes it runs a line of checks (is the candle too old, is the coin already
busy, has the price already run away, do the costs eat the target, can the wallet afford it, will
the exchange take that size). If everything passes it opens a trade — on the **practice** account
(a simulation that writes the same records) or on **real money** — with a target ("close it, I
won") and a stop ("close it, I was wrong") at fixed percentages. Real trades have their stop and
target resting on the exchange's own servers; practice trades are closed by the runner itself,
minute by minute, from live prices. Every decision is written as one line in the room's trade
record (`auto_trade_ledger.jsonl`).

All exchange calls go through **one door** (`tradingagents/dataflows/exchange.py`), which hands each
call to **Gate** (since Oct 10, 2026 3:56am) or MEXC (archived). **Real money on Gate is built but
shut**: there is no Gate key on this PC (`~/.tradingagents/gate_credentials.json` does not exist,
no `gate_preflight.json`), and Gate refuses every real opening order until a key passes the
connection test. On Dec 14, 2026 every runner on this PC is up and **idle** ("nothing is switched
on in this room") — Main and the ten old rooms were retired Nov 11, 2026, and the three skill rooms
are followed by Backtest v4's engine (`v4_follow`), not by this runner.

## Table of contents

1. [The files and where they live](#1-the-files-and-where-they-live)
2. [The settings file (`auto_trade.json`)](#2-the-settings-file-auto_tradejson)
3. [The state file (`auto_trade_state.json`) and slots](#3-the-state-file-and-slots)
4. [The strategy catalog (`STRATEGY_SPECS`) and signals](#4-the-strategy-catalog-strategy_specs-and-signals)
5. [The life of a trade, step by step](#5-the-life-of-a-trade-step-by-step)
6. [The entry checks in detail](#6-the-entry-checks-in-detail)
7. [Opening the order (practice and real)](#7-opening-the-order-practice-and-real)
8. [Exits: practice and real](#8-exits-practice-and-real)
9. [Every ledger action, and what writes it](#9-every-ledger-action-and-what-writes-it)
10. [Staking: flat, and the Martingale mode boxes](#10-staking-flat-and-the-martingale-mode-boxes)
11. [Safety switches: kill file, panic, close one, loss caps, reset](#11-safety-switches)
12. [Orphans, reconciling, and one real position per coin across rooms](#12-orphans-reconciling-and-one-real-position-per-coin)
13. [The runner process: start, stop, lock, wake-up, supervisor](#13-the-runner-process)
14. [The live price feed (`live_price.py`)](#14-the-live-price-feed)
15. [One price board for every room (`shared_market.py`)](#15-one-price-board-for-every-room)
16. [The exchange door and the adapters](#16-the-exchange-door-and-the-adapters)
17. [Which exchange: `venue.py`, `venue_switch.py`, `venues.py`](#17-which-exchange)
18. [Real money on Gate — status](#18-real-money-on-gate--status)
19. [`backtest_strategy` — its role here](#19-backtest_strategy--its-role-here)
20. [Helpers: runtime specs, strategy keys, deploy presets](#20-helpers-runtime-specs-strategy-keys-deploy-presets)
21. [Small support modules](#21-small-support-modules)
22. [Legacy / side programs: `spx_bot.py`, `autotrade.py`, MEXC spot](#22-legacy--side-programs)
23. [API routes that drive the runner](#23-api-routes-that-drive-the-runner)
24. [Tests that hold this area](#24-tests-that-hold-this-area)
25. [Open questions / things that looked wrong](#25-open-questions--things-that-looked-wrong)

---

## 1. The files and where they live

| file | lines | role |
|---|---|---|
| `tradingagents/auto_trader.py` | 8,688 | the runner, every entry check, practice fills, the backtest engine |
| `tradingagents/dataflows/exchange.py` | 71 | the one door to the exchange |
| `tradingagents/dataflows/gate_futures.py` | 1,529 | Gate adapter (public + private) |
| `tradingagents/dataflows/mexc_futures.py` | 1,573 | MEXC adapter (archived venue, still importable) |
| `tradingagents/dataflows/exchange_common.py` | 115 | arithmetic both adapters share (book walk, chase, funding summary) |
| `tradingagents/dataflows/exchange_errors.py` | 53 | neutral error classes |
| `tradingagents/dataflows/mexc_credentials.py` | 189 | the key store for whichever exchange is current |
| `tradingagents/dataflows/mexc_trade.py`, `mexc.py` | 185, 119 | MEXC SPOT client + host finder (legacy) |
| `tradingagents/dataflows/market_db.py` | 733 | old Neon Postgres archive (best-effort, legacy) |
| `tradingagents/venue.py`, `venue_switch.py`, `venues.py` | 149, 310, 132 | which exchange; the cutover; MEXC-vs-OKX coin lists |
| `tradingagents/live_price.py` | 924 | websocket price/candle feed |
| `tradingagents/shared_market.py` | 445 | one price board and one candle cache for all rooms |
| `tradingagents/runtime_specs.py`, `strategy_keys.py`, `deploy_preset.py` | 45, 42, 295 | how strategy keys reach the runner |
| `tradingagents/portable.py`, `positions_view.py`, `notifications.py`, `staleness.py`, `supervisor.py`, `reap_orphans.py`, `sysmon.py`, `room_restart.py`, `resume_state.py` | | support |
| `tradingagents/autotrade.py` | 212 | new-listing spot rules (dead code, see §22) |
| `spx_bot.py` (repo root) | 1,111 | stand-alone SPX500 bot (legacy, MEXC only) |

**Files on disk, per room.** Room `main` uses `~/.tradingagents/` itself; every other room uses
`~/.tradingagents/profiles/<ID>/`. Every runner path goes through `auto_trader._pp(path)` →
`profiles.path()`, with the room taken from `TA_PROFILE` (the runner) or the `X-TA-Profile` header
(the API). `~/.tradingagents` is a junction onto `G:\tradingagents-home` on this PC.

| file | what |
|---|---|
| `auto_trade.json` | settings (§2) |
| `auto_trade_state.json` (+ `auto_trade_state.lock`) | open positions, steps, last seen candles (§3) |
| `auto_trade_ledger.jsonl` | the trade record, one JSON per line (§9) |
| `auto_trade.log` | the Runner feed (dates via `positions_view.WhenFormatter`) |
| `auto_trade.pid`, `auto_trade.lock` | which process; the exclusive run lock (its real identity) |
| `auto_trade.WANT` | "the operator wants it up" — the supervisor restarts while it exists |
| `auto_trade.KILL` | entries halted (`halted()`) |
| `market_closed.json` | daytime-rule skip counter (§6) |

Machine-wide (never per room): `~/.tradingagents/runtime_specs.json` (extra strategy keys),
`book_readings.jsonl` (every fresh order-book reading the cost check took), `real_claims/`
(cross-room claims on a real coin, `committed.jsonl`), `shared/` (price board, candle files,
`public_pause_gate.json`, `gate_contracts.json`), `live_price.json` (feed status), `venue.json`,
`notifications.db`, `gate_preflight.json`, `gate_credentials.json` / `mexc_credentials.json`.

---

## 2. The settings file (`auto_trade.json`)

What the operator switched on. Written only through `auto_trader.save_settings(payload)` (atomic
temp + `portable.replace_retry`, 3 s budget) which also writes a line per change to the deploy
history (`local_history.record_deployment` → `deployments.jsonl`). Read through
`load_settings()`, which first merges `runtime_specs.json` into the catalog (mtime-cached). A new
room's file is seeded from Main's, with every row-level key emptied (`_seed_profile_settings`,
`_ROW_KEYS`).

| key | shape | meaning |
|---|---|---|
| `strategies` | list of keys | the catalog keys listed on the room |
| `strategy_coins` | `{key: [COIN_USDT, ...]}` | coins each key trades. A MISSING key falls back to global `coins`; an EMPTY list means none (`coins_for`, bug of Aug 19, 2026) |
| `coins` | list | legacy global coin list |
| `strategy_books` | `{key or "key\|COIN": ["paper"], ["real"], ["paper","real"]}` | which account(s) a row trades. Per-coin entry wins over the bare key (`books_for`, Sep 16, 2026: *"DONT GROUP THEM AS ONE"*) |
| `strategy_margins` | `{key: 5}` | base margin $ per key, else `margin` |
| `margin` | number | global base margin (default 10.0 in code; 5 in Main's file) |
| `strategy_sizing`, `sizing` | | still written, **never read for the stake** (`sizing_for` always returns "flat") |
| `martingale_demo`, `martingale_live` | bool, default False | the two "Martingale mode" boxes (§10) |
| `enabled`, `dry_run` | bool | legacy global switches, used only when `strategy_books` is empty. `AUTO_TRADE_DRY=yes` adds the practice book |
| `strategy_loss_limits` | `{key: $}` | per-strategy daily loss pause |
| `loss_limit`, `loss_cap_baseline` | $, `{day,total}` | the account loss cap (§11) |
| `partial_tp_live`, `partial_tp_demo`, `partial_max_slices` | | several strategies holding slices of one coin (default demo on, live off, 4 slices). **Forced off for real money on Gate** (`partial_on`) |
| `strategy_res` | `{"key\|COIN": "1m"}` | the row was deployed from Backtest v2 (prints its v2 id) |
| `watcher_slots` | | which rows the room's watcher switched on |
| `strategy_labels` | | human names, override `STRATEGY_LABELS` |
| `max_exposure_fraction` | 0-1 | capital ceiling, default 0.5 |
| `daytime_rule` | `{"since": ts}` | stock tokens only in New York hours |

Main's file on Dec 14, 2026: 285 keys listed, every `strategy_coins` list empty, 72 book entries,
`enabled: false`, `dry_run: true`, `partial_tp_live: true` (ignored on Gate). State: 1,140 slots,
0 open positions.

---

## 3. The state file and slots

`auto_trade_state.json` is the runner's memory: `{slot_key: {"step", "last_ts": {interval: ts},
"position": {...} | None, "gate_pending": {...}, "busy_said": ts}, "_rev": {slot: n},
"_tripped_logged": {...}}`.

**Slot keys** (`state_key`, `is_paper_slot`, `is_slice_slot`, `coin_of_slot`, `strategy_of_slot`):

| key | book | why |
|---|---|---|
| `BTC_USDT` | real, one netted position | the exchange nets every order on a contract into one position |
| `BTC_USDT#live#<key>` | real slice (partial TP/SL only) | one strategy's share of a netted position — never on Gate |
| `BTC_USDT#paper#<key>` | practice, one per strategy | since Aug 27, 2026: two demo strategies sharing one slot shared a ladder rung (stoch14 raised pivot's stake to $20) |
| `BTC_USDT#paper` | legacy | migrated by `migrate_paper_slots` |

**A position** carries: `side` (1/-1), `vol` (contracts), `entry`, `tp`, `sl` (PRICES), `margin`,
`rt_cost` (the cost check's round trip), `book_slippage`, `exit_slippage`, `strategy`, `entry_ts`
(the signal candle's open), `opened_at` (wall clock when the order went out), `position_id`
(exchange), `dry`, `trade_id`, `bracket` (stop verified resting).

**Two clocks** (RCA-2026-09-12-A): exposure starts at `opened_at`, never at `entry_ts`
(`_order_live_from`, `_exposed`: a bar counts when `t + bar_seconds > opened_at`). On a 1h strategy
they are an hour apart; reaching back cost 8 of 39 demo trades +$12.81 that never happened.

**Saving without clobbering** (`save_state(state, keys)`): takes `auto_trade_state.lock`, re-reads
the file, writes only the slots this cycle visited, and if another writer bumped a slot's `_rev`
since this copy was read, KEEPS THEIRS. Bought Aug 18, 2026: a runner cycle overwrote the app's
close of a real XAUT short and "stopped out" the phantom 28 more times, −$30.72 that never happened.

**Trade ids** (`trade_code`): 8 chars from `23456789ABCDEFGHJKLMNPQRSTUVWXYZ`, blake2s of
`symbol|strategy|entry floored to the strategy's bar|L/S`. The `dry` flag is ignored on purpose
(Sep 10, 2026: *"the trade id in demo and live should be the same"*). `backfill_ledger_ids` and
`restamp_open_trade_ids` repair older rows.

---

## 4. The strategy catalog (`STRATEGY_SPECS`) and signals

**What it is.** A key → recipe dictionary: `{"interval": "Min15"|"Min30"|"Min60"|"Hour4"|"Day1"|
"Min1", "bar_seconds", "tp", "sl", "threshold"?}` (tp/sl as fractions: 0.012 = 1.2%). One name means
one recipe on every screen. A key like `stoch14_30m_sl2tp2` = signal family `stoch14`, 30m candles,
stop 2%, target 2% (`strategy_keys.key_for`: a percent ≥10 is written `12p0`; threshold signals
carry `_t08_`).

**Counts on Dec 14, 2026** (measured with a one-liner):

* 534 keys committed in code (`STRATEGY_ORDER` also 534), in blocks: the hand-written originals
  (~95), `_OPERATORS_127` (82, Sep 15, 2026), `_OPERATORS_V2_SEP24` (309), `_OPERATORS_V2_SEP25`
  (38), `_OPERATORS_V2_SEP27` (2), `_OPERATORS_V2_SEP29_ML` (5). By timeframe: 30m 142, 1h 130,
  15m 121, 1d 76, 4h 63, 1m 2.
* + 1,145 keys merged at run time from `~/.tradingagents/runtime_specs.json` (written by the
  watcher), total **1,679**.
* 51 signal families among the committed keys; most common: stoch14 54, willr14 53, prank 46, ibs
  38, keltner 32, zscore20 30, cf 28, bb20 27, macddiv 25, vwaprev 23, rsidiv 23, mom6 16, fvg 15,
  cci20 13, mom15 12, trend50 10, fade15 8, cx 7.
* `INVERTED_BRACKETS`: 101 entries — keys whose target is INSIDE the stop (e.g. SL 4% / TP 0.4%),
  each with `{coin: (break-even %, measured %, avg win $, avg loss $, row id)}`. Documentation only;
  nothing in the runner reads it.

**How a key becomes a signal** (`signal_for(key, high, low, close, opens, volume, ts, funding)`),
always on the CLOSED candles only, returning +1 long, −1 short, 0 nothing:

| prefix / name | goes to | rule |
|---|---|---|
| `lx_` | `signals_learned` | learned formulas (Sep 25 Strat) |
| `cp_` | `signals_cpw` | Crypto-Predictor switch search (Oct 19, 2026) |
| `pt_` | `signals_pro` | Pro Trader research (Oct 20, 2026) |
| `cq_` | `signals_cq` | confluence research (Oct 22, 2026) |
| `ml_` | `signals_ml` | ML signals (Sep 29, 2026) |
| any name in `CONF_SIGNALS` (55) | `signals_conf` | confluence `cf_`/`cx_` setups, longest name first |
| `EXTRA_SIGNALS2` (53) | `signals_ext2` | |
| `EXTRA_SIGNALS` (15) | `signals_ext` | |
| `fvg_*`, `ict_fvg` | `sig_ict_fvg` | fair value gap, enter on a 50% fill, 60-bar expiry |
| `rsi14*` | `sig_rsi14` | Wilder RSI(14): long < 30, short > 70 |
| `trend50*` | `sig_trend50` | close above the 50-bar average = long, else short (always in) |
| `sweep30*`, `sweep_1h`, `sweep_rt` | `sig_sweep(n=30)` | bar pierces the prior 30-bar low/high and closes back inside → fade it |
| `mom6*` | `sig_mom6` | 6-bar return > threshold long, < −threshold short (default 0.6%) |
| `mom15*` | `sig_mom15` | 15-bar return vs threshold |
| `fade15_*` | `-sig_mom15` | the opposite of mom15 |

The families' own maths belong to the signals helper; the runner only needs `signal_for(...)[-1]`.
The `v4_` keys of the skill rooms are NOT here: those rooms have no runner (§13).

---

## 5. The life of a trade, step by step

```
run_forever (one process per room)
  └─ every wake: load_settings → reads_once_per_cycle → run_cycle()
       ├─ clear per-cycle caches (prices, gate verdicts, unreadable-book tally, committed margin)
       ├─ active_modes(settings): which books any armed row wants ([False]=real, [True]=practice)
       ├─ adopt_orphans (real book only)         → §12
       ├─ reconcile_unconfigured                 → §12
       ├─ tripped_strategies → `strategy_paused` row once a day
       ├─ coins = every armed coin + every coin a real position sits on
       │        + (practice pass) every coin a practice position sits on
       ├─ if a REAL position is open but nothing is armed live → visit the real book anyway (exits only)
       ├─ for each book, each coin: process_symbol(...)
       │     real book: one slot per coin (or per-strategy slices when partial is on)
       │     practice: one _process_slot per strategy
       │     then one "scan SYMBOL[paper|real]: ..." line in the feed
       ├─ errors per coin → `rate_limited` or `error` row; other coins continue
       ├─ _flush_stale_refusals (late gate_blocked rows)
       ├─ save_state(keys=touched)
       └─ _feed_follow: tell the websocket which coins/candles/barriers to watch
```

Inside `_process_slot(symbol, ..., dry, only=key)`:

1. **Pick the strategies** armed on this coin and this book (`books_for`, per-coin first). If none
   but a position is open, the position's own strategy is kept for its EXIT only ("tracking its EXIT
   only ... no entries").
2. **Read candles**: 300 bars per interval through `shared_market.klines`, the forming bar dropped
   by `_closed_bars` (bought Aug 11, 2026: a pandas dtype bug kept the forming bar and live orders
   went in 21 minutes before their 1h bar closed). Cached per bar in `_BAR_CACHE`.
3. **If a position is open: check its exit** (§8). On an exit, write the `exit` row, ring the bell
   unless the reason is TP or SL (`QUIET_CLOSES`, Oct 14, 2026), and move the step (win → 0, loss → +1).
4. **Entries** (skipped while the slot holds a position or the KILL file exists; a busy coin says
   so once per bar, `coin_busy`). For each armed strategy not paused today, in this exact order:
   1. daytime rule → `market_closed` (count) and next strategy;
   2. **cost check, screening copy** (cached 5 min, `_edge_gate_cached`) → `gate_blocked`
      (hourly row carrying every refused candle);
   3. "this candle already considered" → next;
   4. **stale signal**: closed more than half a bar ago → `stale_skip`;
   5. **signal**: `signal_for(...)`; 0 → mark seen, next;
   6. **one position per coin** (and, real only, **no other room holding it**) → `coin_busy`;
   7. stake = `staked_margin(...)`, notional = stake × 20;
   8. **chase guard** on the live ask (long) / bid (short) → `chase_skip` (or `no_price_skip`);
      entry price becomes that live price;
   9. **cost check, fresh at the signal** (`_entry_gate`) → `gate_blocked` with `at_entry: true`;
   10. **capital check** (real only) → `capital_blocked`;
   11. **size**: `fx.contracts_for(notional, price)` → `size_failed` (candle left unseen, retried) /
       `skip` (under one contract);
   12. **size cap**: venue `maxVol` → `size_capped` (scaled down, not refused);
   13. **send** `fx.submit(..., dry_run=dry)` → `order_failed` on refusal (candle left unseen);
   14. real only: find the new position (10 tries, 1 s apart), read the real fill → `fill_slippage`;
       move the target and stop to the real fill; snap to price precision;
   15. write the position and the `enter` row; real only: rest the bracket (§7); bell `trade_open`.
   One entry per slot per cycle (`return` after an entry).

---

## 6. The entry checks in detail

### Daytime rule (market closed)
`_daytime_closed(settings, symbol)`: only when the room has `daytime_rule` and the coin is a stock/US
fund token (`daytime_rule.us_hours`) outside 9:30am-4pm New York Mon-Fri. Counted per candle in
`market_closed.json`; one `market_closed` row at the first skip then at most hourly
(`MARKET_CLOSED_EVERY_S = 3600`) with every candle counted since ("the line is rate-limited, the
count never is", RCA-2026-10-02-C). Trial room #4FC03172 (Oct 07, 2026, now retired).

### Cost check (`edge_check` → `cost_verdict`) — the "liquidity gate"
Plain words: before buying, read the live order book at the size that will trade and ask whether
the costs leave the target worth chasing.

* Size tested: `margin_for(key) × LEVERAGE` (base margin × 20).
* Book: `fx.book_cost(symbol, notional)` (`exchange_common.book_cost_from` walks the book level by
  level, both sides from one read). Screening reuses one read per coin per cycle
  (`reads_once_per_cycle`, `BOOK_FAILS_PER_ROUND = 2`); the fresh read at a signal never does.
* Fee: `taker_fee(symbol)` = max(contract spec's taker rate, `fee_floor()`); `FEE_FLOORS =
  {"mexc": 0.0008, "gate": 0.00075}` (MEXC's spec said 0.04% where the account was charged 0.08%,
  Sep 23, 2026). Maker floor Gate 0.0002 (`maker_fee_floor`, used by Backtest v3).
* Funding: `funding_read` → `fx.funding_now` (one call, cached `FUNDING_TTL_S` = 6 h), hold = one
  bar (`FUNDING_HOLD_BARS = 1`); a credit is charged 0, never negative.
* Liquidation distance: `1/20 − maintenanceMarginRate` (`liquidation_distance`).
* `cost_verdict(...)` (a pure function, shared with the backtest's per-minute replay through
  `minute_verdict` / `entry_refusal`):
  * `round_trip = 2 × (slippage + fee) + funding`; `ratio = round_trip / tp`;
  * **ok** under 20% of the target, **warn** 20-50% (`COST_RATIO_WARN`, trades), **block** ≥ 50%
    (`COST_RATIO_BLOCK`);
  * also **block** when: the book cannot fill the size on either side (`exhausted`); the buy-sell
    gap is wider than the stop (`stop_dead`); funding per day ≥ 50% of the target (`funding_eats`);
    funding unknown and the hold ≥ 1 h (`funding_blind`, `FUNDING_UNKNOWN_HOLD_S = 3600`); the stop
    sits ≥ 80% of the way to liquidation (`stop_past_liq`, `STOP_LIQ_CEILING = 0.8`; at 20x with a
    0.5% maintenance rate that wall is 4.50%, so a 4% stop is refused).
* Screening with no side asks both and keeps the better (`side=0`). An unreadable book is
  `unknown`, which REFUSES (`gate_refuses`: only ok and warn trade; rule 12, PSXSTOCK Sep 05, 2026:
  three live shorts went out on unread books, −1.80, −1.78, −1.78).
* Every fresh reading is appended to `book_readings.jsonl` (`_record_book_reading`, at most once a
  second per coin, long and short round trips).
* Refusals are counted per candle in the slot's `gate_pending` (`_count_refused_candle`), written as
  one `gate_blocked` row per strategy per hour (`_GATE_LOG_EVERY = 3600`) carrying `candles` and
  `bars`; refusals still waiting 2 hours after the last are written as a `late: true` row
  (`_flush_stale_refusals`); a coin's unreadable-book refusals without their own line get one
  warning "the order book could not be read ... refused N strategies" (the Errors tab files by those
  words). A candle refused only for an unreadable book is NOT marked seen, so the next cycle retries.
* `blocked_pairs(settings)` lists every armed pair currently blocked (API `/api/trade/edge`).

### Stale signal
`age = now − (candle open + bar_seconds)`; refused when `age > bar_seconds × 0.5`
(`MAX_SIGNAL_AGE_FRACTION`), e.g. 30 min on 1h. Writes `stale_skip` with `age_min`. Because a quiet
candle (signal 0) is now marked seen, this only fires when the runner first sees a candle late
(after downtime or a long outage).

### One position per coin
`open_slices(state, symbol, dry)` lists every open slot of the coin on this book. Cap 1 (or
`max_slices`, default 4, when partial is on); with slices, a signal the other way is refused too
(netting would cancel). Written as `coin_busy` with `holders`. Also `_busy_refusal` writes one
`coin_busy` per closed bar naming the waiting strategies. Replaces the old `timeframe_locks` arming
rule (Sep 04, 2026: 548 identical `blocked` rows, 9 hours with no trade); `timeframe_locks()` now
always returns `{}`, and `timeframe_conflicts()` only logs once an hour.

### Chase guard
`tradable_price(symbol, side)`: the best ask to buy, best bid to sell, read ONCE per cycle and shared
by both books (`_CYCLE_PRICES`, 120 s; PSXSTOCK Sep 05, 2026: the two books read 253.50 and 257.35 in
the same second). `chase_ok`: drift = (live/signal close − 1) × side; refused when drift > 10% of the
stop (`MAX_CHASE_FRACTION_OF_STOP = 0.10`). A 2% stop allows 0.2% of adverse drift. NOTE: a chase
skip `return`s from the slot (see §25).

### Capital check (real money only)
`capital_check(margin)` reads `fx.assets()` (cached 20 s, `CAPITAL_TTL_S`): refuses when the wallet
cannot be read (`unknown`), when the margin exceeds what the exchange says is free, or when position
margin + this one would pass `equity × max_exposure_fraction` (default 0.5). Margin committed
earlier in the same cycle (`_CYCLE_COMMITTED`) and by OTHER rooms in the last 180 s
(`cross_commit` / `others_committed`, `real_claims/committed.jsonl`) count too.

### Size cap and fill audit
`size_capped` when `vol > contract_spec.maxVol`: everything scaled to the cap. After a real fill,
`slippage_paid(sized_at, filled, side)`; any positive slippage writes `fill_slippage`, flagged
`worse_than_modelled` when ≥ 2× the gate's modelled slippage (`SLIPPAGE_ALERT_FRACTION`).

### Liquidation warning on open positions
Every cycle for an open real position, `liquidation_warning(symbol, pos, venue_position)`: if the
stop sits past the exchange's `liquidatePrice`, a CRITICAL line and one `liquidation_risk` row an
hour.

### Same checks inside the backtest
`entry_refusal(reading, ...)` asks, for one recorded minute of the order book: closed stock market
(`closed_market`: a stock token's zero-volume candle without the app's own fresh book →
`closed_skip`), then `minute_verdict` (→ `gate_blocked`), then the chase guard on that minute's best
price (→ `chase_skip`), the book judged only when ≤ 59 s old (`CHASE_READING_MAX_AGE_S`).
`book_fill_price` gives practice's entry price (best ask / bid). These are one function shared with
`backtest_strategy(book=)` and the GitHub replay (`tests/test_cost_verdict_is_the_runners.py`,
`test_backtest_skips_like_practice.py`, `test_backtest_buys_at_practices_price.py`,
`test_backtest_skips_a_closed_stock_market.py`). The closed-market check is NOT applied by the live
runner itself (practice simply reads the frozen book and is refused by the cost check).

---

## 7. Opening the order (practice and real)

* **Leverage** 20x everywhere (`LEVERAGE = 20`).
* **Practice** (`dry=True`): `fx.submit(..., dry_run=True)` only logs the payload; the position is
  written at the live ask/bid with `bracket: True` and the gate's `rt_cost`, `book_slippage`,
  `exit_slippage` stored for the exit.
* **Real** (`dry=False`): margin committed (this cycle + cross-room), market order sent; on Gate
  `submit` first sets leverage on the contract, sends `{"size": ±vol, "price": "0", "tif": "ioc"}`,
  and refuses any opening order unless `preflight_passed()` for this key. Then the runner finds the
  new position by side, takes `holdAvgPrice` as the entry, recomputes TP/SL from the real fill and
  snaps them to `priceScale` (MEXC code 2015).
* **The bracket** (`_rest_bracket`): `fx.place_position_stop(symbol, position_id, vol,
  stop_loss_price, take_profit_price, vol_type)` then `verify_position_stop(...).protected`. Not
  resting → `bracket_unverified`; rejected → `bracket_failed` (retried every cycle while
  `bracket: False`); stop already breached (MEXC 5003) → close at market at once → `forced_close` (or
  `close_failed`). On Gate both stop and target are price-triggered market closes of the whole
  position on the last price (`price_orders`, rule 2/1); a part-position stop is refused.
* `_force_close`: market close, and if the exchange refuses near liquidation (MEXC 2078) a resting
  limit close one tick inside the liquidation price.

---

## 8. Exits: practice and real

### Practice exit (the order of looking)
1. The open candles of the finest armed interval since `opened_at` (`_bars_exposed_to`), walked by
   `_dry_fill`: stop first when one bar holds both. A bar holding BOTH is settled by its one-minute
   candles (`_settle_on_minutes`) — Backtest v2's rule: first price touched wins, both in one minute
   = stop; if any exposed minute is unreadable, the stop.
2. Else the one-minute candles since `opened_at` (`_practice_minutes`: the feed's own minutes when it
   holds every closed minute, else the shared REST read of `PAPER_MINUTES = 300`).
3. Else the live ticks recorded since `opened_at` (`live_price.FEED.ticks_since`).
4. Else one last-price read from the shared board.
* Price booked: the barrier price itself (TP or SL).
* Cost: `paper_round_trip(pos)` = the stored round trip, less the entry side already inside the ask/bid
  fill, plus the CLOSING side read from the live book when the exit is found within 120 s of
  happening (`exit_book_slippage`, `EXIT_BOOK_FRESH_S`); old positions with no stored round trip pay
  fee + 0.03% a side (`PAPER_SLIPPAGE`). Before Sep 23, 2026 the fee was charged twice ($25.92 of the
  book's −$52.76, RCA-2026-09-23-E).
* `pnl = (move − cost) × margin × 20`, `pnl_source: "simulated"`.

### Real exit
* Rule 14: the exchange is the source of truth. Each cycle `fx.open_positions(symbol)`; if the
  position is gone (`live_gone`) the exit is booked from `fx.position_history` (`realised`,
  `closeAvgPrice`), labelled TP/SL when the fill is within 0.3% of a barrier
  (`_exchange_exit_label`, `EXIT_LABEL_TOLERANCE`), else `MANUAL/EXCHANGE`.
* If the candles show a barrier crossed while the exchange still holds the position (rule 15), the
  runner closes it at market itself; a failed close → `close_failed`; a position still open after the
  close → `close_unconfirmed`; the book is NOT cleared in either case.
* `pnl_source`: `exchange` when the realised figure was found, else `estimate` (move − 2 × taker fee).

### Exit reasons in `why`
`TP`, `SL`, `CLOSED` (gone, unexplained), `MANUAL/EXCHANGE`, `MANUAL_UI` (close button),
`PANIC_CLOSE`, `RECONCILED` (coin no longer configured), `VENUE_SWITCH` (the Oct 10, 2026 cutover),
plus the skill rooms' own reasons written by `v4_follow`.

---

## 9. Every ledger action, and what writes it

The ledger is `auto_trade_ledger.jsonl` (append-only, `{"ts": epoch s, ...}`), written by
`append_ledger` — all in `auto_trader.py` unless named.

| action | written when | key fields |
|---|---|---|
| `enter` | a trade opened (either book) | strategy, trade_id, entry_ts, opened_at, side, vol, entry, tp, sl, margin, leverage, step, dry_run |
| `exit` | a trade closed (process_slot, panic_stop, close_one, reconcile_unconfigured, `venue_switch`, `v4_follow`) | why, pnl_est, pnl_source, exit, held_s, exit_slippage, exit_cost_from, step_next |
| `gate_blocked` | cost check refused (hourly per strategy, `at_entry: true` when refused at the signal, `late: true` for a catch-up row) | why, candles, bars, unreadable_book, unreadable_candles |
| `stale_skip` | candle older than half a bar | age_min |
| `chase_skip` | price ran too far past the signal | drift, limit |
| `no_price_skip` | live price unreadable, chase guard cannot run | why |
| `coin_busy` | coin held (one per coin, slices cap, other side, another room holds it real) | why, holders / waiting |
| `capital_blocked` | wallet refused (real) | why, verdict, equity, position_margin, ceiling |
| `size_failed` | sizing raised (candle retried) | why, retry |
| `skip` | notional below one contract | why |
| `size_capped` | venue max volume | wanted/sent vol, notional, margin |
| `order_failed` | exchange refused the order (candle retried) | why, vol |
| `fill_slippage` | real fill worse than sized | sized_at, filled_at, paid, modelled, worse_than_modelled |
| `bracket_failed` / `bracket_unverified` | stop/target not resting | why |
| `forced_close` | stop unplaceable (5003), closed at market | why |
| `close_failed` | a close order failed | why |
| `close_unconfirmed` | exchange still shows the position after a close | why |
| `liquidation_risk` | stop past liquidation price on an open real position | stop, liquidation, pcts |
| `orphan_adopted` | real position found with no book entry | strategy, vol, entry |
| `paper_cleared` | practice position whose strategy no longer exists | strategy, trade_id |
| `market_closed` | daytime rule skip (hourly) | candles, coins |
| `strategy_paused` | per-strategy daily loss limit hit | pnl_today, limit |
| `live_disarmed` | account loss cap took real money off rows | why, strategies |
| `loss_limit_stop` | same, from `run_forever` | counted, limit, disarmed |
| `loss_cap_reset` | RESET CAP button | forgave |
| `panic_stop` | PANIC button | closed, failed |
| `record_reset` | reset W/L record button | books, removed, backup |
| `rate_limited` / `error` | a coin's pass raised | why |
| `runner_start` / `runner_stop` / `runner_crash` | process life | books, why, error |
| feedcheck `MARKER` | `feedcheck.py` writes a marker row | |

Note: CLAUDE.md's live-entry table names `blocked` — that action is no longer written by any code
(it was the old `timeframe_locks` refusal); `coin_busy` replaced it. Readers of history still see it
in old rows.

---

## 10. Staking: flat, and the Martingale mode boxes

* `sizing_for(...)` always returns `"flat"` (Sep 11, 2026: *"just flat only ... do not double the
  margin"*); a deployed row's id is its FLAT twin's.
* `staked_margin(key, settings, step, dry)`: the base margin — UNLESS that book's Martingale box
  is ticked (`martingale_demo` / `martingale_live`, both default False, added Sep 17, 2026: *"if
  the past trade lose, double the margin, if it won then return to original set margin"*), when it
  is `base × 2^step` (5 → 10 → 20 → 40 → 80), uncapped; the capital check is the only limit.
* `step` per slot: +1 on a losing exit, 0 on a win, unchanged on exactly 0.00.
* `LADDER = (1,1,2,2,4,4,8)` and `ladder_margin` are the BACKTEST's ladder only
  (`backtest_strategy(sizing="martingale")`).
* Guards: `tests/test_runner_stakes_flat.py`, `tests/test_martingale_mode.py`.
* CLAUDE.md says "THE RUNNER STAKES FLAT — ALWAYS"; the code also has the Sep 17 boxes. Both are
  true while the boxes are off (Main's file: `martingale_demo: false`, no `martingale_live`).

---

## 11. Safety switches

| switch | function | what it does |
|---|---|---|
| KILL file | `halted()` | entries stop; exits continue. `POST /api/trade/halt` |
| PANIC | `panic_stop(close_positions=True)` | writes KILL, stops the runner, closes every REAL position this room owns (Main also true orphans; another room's coin is left, `left_to_other_profiles`), books `PANIC_CLOSE` exits from the exchange's realised PnL, keeps unconfirmed ones tracked |
| close one | `close_one(symbol)` | closes one real position at market, re-reads the exchange, books `MANUAL_UI` only when the size is really gone |
| per-strategy loss limit | `tripped_strategies` | a strategy past `strategy_loss_limits[key]` today is paused for new entries until midnight |
| account loss cap | `loss_limit_hit` → `disarm_live` | when today's real PnL (past the RESET baseline) ≤ −`loss_limit`, every row loses its "real" book; practice keeps trading, the runner keeps running (Sep 04, 2026: *"NO NEED TO STOP RUNNER"*) |
| RESET CAP | `reset_loss_cap` | writes today's baseline; nothing deleted |
| reset W/L record | `reset_record(books)` | stops the runner, backs up the ledger to `.before-reset-<stamp>`, removes `enter`/`exit` rows of the chosen books, clears practice positions (never real), restarts |
| delisted coin | `disarm_coins(symbols, why)` | takes every row off a contract that left the exchange (ROLSTOCK Sep 23, 2026: 13 rows, 4,177 gate rows of noise) |
| disk space | `run_forever` | refuses to start under 500 MB free (`MIN_FREE_MB`, the Aug 22, 2026 crash) |

---

## 12. Orphans, reconciling, and one real position per coin

* **`adopt_orphans`** (real book only, every cycle): for every armed coin with no tracked real
  position, any exchange position found is adopted under the first armed strategy naming that coin,
  margin computed from the real size, bracketed at once → `orphan_adopted` (the BDX long of Aug 12,
  2026 sat unprotected). Skips a coin another room holds.
* **`reconcile_unconfigured`**: a real position on a coin no longer armed — bracketed if the
  exchange still holds it unprotected, else closed in the book from the exchange's realised PnL
  (`exit` `RECONCILED`); a practice position whose strategy no longer exists → `paper_cleared`.
* **One real position per coin across ALL rooms** (`other_profile_holding`): under a machine-wide
  lock (`real_claims/claims.lock`) checks every other room's state, then a claim file
  `real_claims/<COIN>.json` valid 15 min (`CLAIM_S`). A real entry claims the coin first.

---

## 13. The runner process

* **Start**: `start_runner()` writes WANT, spawns `python -m tradingagents.auto_trader run` with
  `portable.DETACHED` (no window, own process group, Oct 14, 2026), `TA_PROFILE=<room>`,
  `PYTHONUTF8=1`, output appended to the room's log (`_append_std_streams_to`, RCA-2026-10-07-E).
  Refuses a room that `profiles.follows()` (a skill room — followed by `v4_follow`, no runner).
* **Identity**: the exclusive run lock (`auto_trade.lock`), never a pid alone (`runner_pid` needs
  both; Sep 11, 2026 pid 9364 came back as NVIDIA Overlay, RCA-2026-09-12-B). A second copy exits.
* **Stop**: `stop_runner()` removes WANT first, then SIGTERM by pid. The loop finishes its cycle
  (`runner_stop` `why: signal`). When no coin is armed the loop keeps running and writes one `idle`
  line a cycle (`_idle_beat`, Oct 01, 2026), so the heartbeat stays fresh. When `active_modes` is
  empty it exits instead (`runner_stop` `why: disabled`) — see §25 item 7.
* **Supervisor**: on Windows the API's 30-second supervisor thread restarts every room whose WANT
  exists and whose runner is down (`api.py` ~line 460, skipping skill rooms). `supervisor.py` is
  the macOS launchd LaunchAgent version (`com.tradingagents.runner`, KeepAlive on the WANT path),
  inert here. `room_restart.restart_rooms()` (called by `python start.py api`) ends each wanted
  room's old runner by pid and starts it on the new code, never touching WANT.
* **Waking** (Sep 14, 2026: *"there should be no refresh"*): `_wait_for_something(timeout)` waits
  on `live_price.FEED.wake` (a closed candle, a practice barrier crossed, a private account push);
  the timer is a backstop: `next_sleep_seconds()` = until the finest armed bar's close + 3 s
  (`ENTRY_LAG_SECONDS`), capped at 60 s with an open practice trade (`DRY_EXIT_POLL_SECONDS`) else
  300 s (`POLL_SECONDS`). Minimum 2 s between cycles (`MIN_CYCLE_GAP_S`); 20+ feed wakes a minute
  warns (`WAKE_WARN_PER_MIN`). Entries still read the CLOSED candle.
* `python -m tradingagents.auto_trader once` runs a single cycle (debug).
* Status today (Dec 14, 2026): WANT files in Main and 13 profile folders; Main's log and e.g.
  #4FC03172, #BBE0A361 print "idle: nothing is switched on in this room" every few minutes. Those
  rooms are retired (Nov 11, 2026) — their runners stayed up to finish open practice trades; none
  remain open in Main's state.

---

## 14. The live price feed

`tradingagents/live_price.py`, one `PriceFeed` per process (`FEED`), a background asyncio thread.

* **Protocols** (`protocol_for_venue`): `GateProtocol` (`wss://fx-ws.gateio.ws/v4/ws/usdt`:
  `futures.tickers`, `futures.trades` (skips `is_internal`), `futures.candlesticks`, ping
  `futures.ping`; private login not built — sends nothing) and `MexcProtocol`
  (`wss://contract.mexc.com/edge`, `push.ticker`/`push.deal`/`push.kline`/`push.personal.*`).
* **What the runner asks** (`_feed_follow`, end of every cycle): `track(coins)` — prices of every
  coin with a position or an armed row; `track_klines(pairs)` — each armed (coin, interval), whose
  close wakes the cycle; `arm(slot, coin, side, tp, sl, opened_at)` per open PRACTICE position, a
  print through a barrier wakes the cycle; `track_minutes(...)` — one-minute bars for coins holding a
  practice trade first, then armed ones, up to `MINUTE_COINS_MAX = 120`; `use_credentials` when a
  real book is armed (MEXC only today).
* **Numbers**: ping every 15 s, `KEEP_S = 900` s of ticks per coin, `MAX_TICKS = 20,000`,
  `STALE_S = 90` s of silence = untrusted, backoff 1/2/5/10/30 s, `MINUTE_KEEP = 320`, `MINUTE_GAP_S
  = 30` s silence forgets every minute; status written to `~/.tradingagents/live_price.json` every
  2 s (the screen's live prices).
* **Rules**: a recorder, never a decision maker (the barrier rule is `_dry_fill`); never the real book;
  never a tick from before the order (`ticks_since` floor); never raises; opens no socket under
  pytest; a timestamp it cannot believe is dropped. Guards: `tests/test_the_runner_waits_on_the_venue.py`,
  `tests/test_demo_exits_on_the_live_tick.py`, `tests/test_gate_live_feed.py`.

---

## 15. One price board for every room

`tradingagents/shared_market.py` (Oct 02, 2026, after 64 MEXC rate-limit refusals in 24 h across six
rooms). Switched on only by `run_forever` (`enable()`); off, every call is the plain `fx` call.

* **Price board**: `prices(fx)` / `last_price(fx, sym)` — every contract's last price from ONE
  `fx.last_prices()` call, in `~/.tradingagents/shared/prices.json`, trusted ≤ 3 s
  (`BOARD_MAX_AGE_S`).
* **Candles**: `klines(fx, sym, interval, limit)` — one file per (coin, interval, count), valid until
  the next bar of that size closes after the fetch; a fetch in the first second after a close is
  trusted only that second (`SETTLE_S = 1`). Limit ≤ 2,000 (`MAX_SHARED_LIMIT`), files older than 2
  days swept.
* **Lock per key** (`LOCK_STALE_S = 8` s breaks a dead room's lock). Never shared: the order book the
  cost check reads, anything signed, the backtest's reads. A missing/corrupt/locked file = a direct
  read.
* **One pause**: a 429 on a keyless Gate call writes `shared/public_pause_gate.json` (2 s); every
  process's `_get_public` waits for it (at most 3 s + jitter). Gate's limit: 200 keyless asks per
  10 s per endpoint.
* Guard: `tests/test_every_room_shares_one_board.py` (real processes, a real local HTTP server).

---

## 16. The exchange door and the adapters

**The door** (`dataflows/exchange.py`): `from tradingagents.dataflows import exchange as fx`; every
attribute is fetched from `gate_futures` or `mexc_futures` AT CALL TIME by `venue.current()`.
Defines nothing itself; a write through the door lands on the adapter (`_Door`, so monkeypatching
in tests cannot pin an adapter). Guard: `tests/test_one_door_to_the_exchange.py`.

**Shared**: `exchange_common.book_cost_from` (walk asks for a buy, bids for a sell; returns
`slippage`, `slippage_buy`, `slippage_sell`, `spread`, `book_exhausted`, `book_exhausted_any`),
`chase_guard`, `funding_summary_from`; `exchange_errors`: `VenueError`, `VenueThrottled`,
`VenueAuthFailed`, `VenueEdgeBlocked`, `VenueForbidden`.

**What the runner calls on `fx`** (both adapters answer in MEXC's shapes): `klines`,
`last_price(s)`, `order_book`, `book_cost`, `contract_spec` (`contractSize`, `minVol`, `maxVol`,
`priceScale`, `maintenanceMarginRate`, `takerFeeRate`), `contracts_for`, `funding_now`,
`funding_history`, `assets`, `open_positions` (`positionId`, `holdVol`, `holdAvgPrice`,
`positionType` 1 long / 2 short, `liquidatePrice`), `position_history` (`realised`,
`closeAvgPrice`), `submit`, `place_position_stop`, `verify_position_stop`, `credentials`, side codes
`SIDE_OPEN_LONG=1, SIDE_CLOSE_SHORT=2, SIDE_OPEN_SHORT=3, SIDE_CLOSE_LONG=4`, `TYPE_LIMIT=1`,
`TYPE_MARKET=5`.

**Gate adapter** (`gate_futures.py`): REST `https://api.gateio.ws/api/v4/futures/usdt`. Public
calls retry a cut wire, 5xx and 429 up to 3 times within 30 s (1 s, 2 s backoff); a 4xx answer raises
at once with Gate's label; a 429 always reads `TOO_MANY_REQUESTS` (RCA-2026-10-10-G). Contract list
cached an hour and on disk (`shared/gate_contracts.json`); `contract_type` gives the coin's kind
(`venue.kind`). `funding_now` = one call to the contract (`funding_rate`, `funding_interval`), cycle
8/4/1 h. Candles: REST (10,000 recent points per size), the monthly archive
(`download.gatedata.org`) and a disk cache; a closed candle is asked by its LAST second (Gate answers
the candle opening at `to` as an empty placeholder, RCA-2026-10-19-C). Private: HMAC-SHA512 signing,
headers KEY/Timestamp/SIGN, nothing signed is ever retried; positions named by `open_time` (Gate's
one-way mode has no position id); `preflight` checks clock skew ≤ 5 s, balance and position reads,
order write permission (cancel of an impossible id), stop permission, and **single (one-way)
position mode** — dual mode refuses.

**MEXC adapter** (`mexc_futures.py`): `contract.mexc.com`, the archived venue, kept so `TA_VENUE=mexc`
and the MEXC-era tests still work; same retry shape plus MEXC body codes 510/1002/1004; part-position
stops (`volType=1`).

---

## 17. Which exchange

* **`venue.py`**: `current()` = `TA_VENUE` env → `~/.tradingagents/venue.json` → `mexc` (a broken
  file is an error, never a guess). This PC: `{"venue": "gate", "since": 1791619184}` (Oct 10, 2026
  3:59am). `name()` → "Gate"/"MEXC" (no screen or message may hard-code either,
  `tests/test_the_backend_names_the_exchange.py`, `test_the_screen_names_the_exchange.py`).
  `kind(sym)` reads Gate's contract type (crypto, stocks, indices, metals, forex, commodities,
  unlisted); `is_stock_like`, `coins_of_kind`, `stock_symbols`. `since()` dates the switch.
* **`venue_switch.py`** (`python -m tradingagents.venue_switch gate [--dry-run]`): refuses while the
  API, a runner, the indexer or a disk job holds the store, or any room holds real money; reads every
  open practice trade's last price (one failure refuses all), closes them (`exit` `VENUE_SWITCH`),
  switches practice rows off in every room, renames the old exchange's data
  (`EXCHANGE_DIRS`/`FILES`/`GLOBS`) into `~/.tradingagents/archive-<from>-<when>/`, writes
  `venue.json` LAST. Ran Oct 10, 2026 3:56am (79 items moved, 91 practice trades closed). Guard:
  `tests/test_venue_switch.py`.
* **`venues.py`**: MEXC-only vs OKX lists for the "Show MEXC coin only" filter (Oct 09, 2026), read
  at most daily into `venues.json`; `SAME_LETTERS_CRYPTO = {DASH, QNT, WEN}`. A MEXC-era feature.

---

## 18. Real money on Gate — status

**Shut, by construction, on this PC.**

* No key: `~/.tradingagents/gate_credentials.json` absent; `GATE_API_KEY` not in the environment.
  `gate_futures._signed` raises "GATE_API_KEY / GATE_API_SECRET are not set — real-money trading on
  Gate needs a key; the practice account trades without one".
* Even with a key, `submit` refuses any OPENING real order until `preflight()` has passed for that
  key's fingerprint (`gate_preflight.json`, written by TEST CONNECT, `POST
  /api/trade/credentials/test`). Closing orders are not gated (so a position can always be closed).
* Partial slices are forced off on Gate (`partial_on`), and `place_position_stop` refuses
  `VOL_PARTIAL`.
* The private websocket login is not built for Gate (`GateProtocol.login` returns nothing), so real
  fills on Gate would be learned by the per-cycle REST checks only.
* The code says "NOT YET MET THE REAL EXCHANGE": every private path is tested against a fake Gate
  (`tests/test_gate_futures_private.py`).
* Keys are stored by `mexc_credentials.py` (it picks Gate's file and env names when the venue is
  Gate; secrets never returned, only `fingerprint`), loaded into the environment by
  `run_forever` (`cred.load_into_env()`).

---

## 19. `backtest_strategy` — its role here

`auto_trader.backtest_strategy(key, df, base_margin=10, fee=0.0002, slippage=0.0003,
sizing="martingale", ...)` (line 4306, ~750 lines) is the one engine that measures a key's EXACT
live rules: signal at bar close, enter next bar open (or at the recorded book's ask/bid with
`book=`), stop before target inside one bar, 20x, fee and slippage both sides, `funding=` settlements
inside each trade, liquidation, both sizings. Options: `fine=` minutes settle the exit (Backtest v2),
`book=` per-minute order books with the runner's own `entry_refusal`, `reenter=` (re-read the candle
a trade closed in, like practice), `closed_skip=`, `recent_from_ms` / `recent_windows` (t15, t1..t4),
`slices=`, `resume=`. It lives in this file so the backtest and the runner share
`STRATEGY_SPECS`, `signal_for`, `_dry_fill`, `cost_verdict`, `settle_in_minutes`, `chase_ok`. The
backtest helper documents it in depth.

---

## 20. Helpers: runtime specs, strategy keys, deploy presets

* **`strategy_keys.py`**: a Backtest v2 row → key and spec (`key_for`, `spec_for`, `pct_code`,
  `TF_SPEC`, `THRESHOLD_SIGNALS = (mom6, mom15, fade15)`). Guard:
  `tests/test_strategy_keys_match_every_generated_block.py`.
* **`runtime_specs.py`**: `register(key, spec)` writes `~/.tradingagents/runtime_specs.json`; refuses
  a key that already means something else ("one name means one recipe"); `auto_trader.merge_runtime_specs`
  adds new keys on every `load_settings`. 1,145 keys on Dec 14, 2026. Guard:
  `tests/test_a_watcher_key_reaches_the_runner.py`.
* **`hold_spec` / `temp_spec`**: register a spec for one thread (Backtest a room / replays), always
  given back.
* **`deploy_preset.py`** (`python -m tradingagents.deploy_preset presets/<file>.json [--apply]
  [--replace]`): arms a measured set from a JSON in `presets/` (live-35, this-month-15, v2-sep24,
  v2-sep25, v2-sep27, v2-sep29-ml, win30-flat-23). Merges, never writes from scratch; refuses an
  unknown key, a coin another strategy trades with real money, or a book the preset did not ask
  for; going live is a per-row click. Guard: `tests/test_deploy_preset.py`.

---

## 21. Small support modules

| module | what | key facts |
|---|---|---|
| `portable.py` | everything Windows/macOS differs on | `lock_exclusive`/`unlock` (msvcrt/fcntl), `replace_retry`, `pid_alive` (never `os.kill(pid,0)` on Windows — it would KILL), `pid_started`, `kill_tree`, `DETACHED` = `CREATE_NO_WINDOW \| CREATE_NEW_PROCESS_GROUP` (never `DETACHED_PROCESS`), `disk_free_mb`, `ram_gb`, `cpu_busy_percent`. `tests/test_portable.py` bans fcntl/msvcrt/statvfs/SIGKILL elsewhere; `tests/test_detached_spawns.py` |
| `positions_view.py` | the Positions table and THE date format | `fmt_when(ts)` → `Aug 03, 2026 8:03pm`; `WhenFormatter` for every log; `fmt_age`; `progress`; `barrier_value`; `build_rows(state, exchange_positions, stats)` |
| `notifications.py` | the bell, `~/.tradingagents/notifications.db` (SQLite `events`) | kinds download, backtest, trade_open, trade_close, error, forecast (+ risk); every call swallows its own errors; `record`, `recent`, `unread_count`, `mark_read`, `prune(keep=2000)`; `/api/notifications` |
| `staleness.py` | which long process runs OLD code | compares process start times to `git log`; three states stale/current/unknown; kinds backtest, download, btupdate, runner, api; cached 30 s |
| `supervisor.py` | macOS launchd auto-restart | `install`/`uninstall`/`status`, refuses under 500 MB free; not used on Windows (`/api/trade/supervisor`) |
| `reap_orphans.py` | kill orphaned multiprocessing workers | only this venv's python, a multiprocessing worker argv, parent pid 1; never `auto_trader`, `uvicorn`, `rows_index`, `market_sweep`... Unix-oriented (ppid 1) |
| `sysmon.py` | CPU load for the job bars | uses macOS `top`; temperature deliberately absent; `/api/system` |
| `room_restart.py` | restart wanted rooms on new code | `WAIT_FOR_OLD_S = 15` |
| `resume_state.py` | continue a GitHub-measured pair over new bars only | gzip JSON per pair, `fold_streak`, `continue_combo` (calls `backtest_strategy(resume=)`) — a backtest helper, not the runner |

---

## 22. Legacy / side programs

* **`spx_bot.py`** (repo root): a stand-alone always-long SPX500_USDT bot (TP +2% limit, SL −10%,
  3x, re-enter after each exit; measured on 188 days of 5-minute bars: +47.6% on margin, 15 trades,
  87% won — "WHAT THIS IS NOT: an edge"). Three gates: `--live`, `SPX_BOT_ARMED=yes`, no kill file.
  Commands `preflight | run | status | flat | watchdog | reset-losses`. Files under
  `~/.tradingagents/spx_bot/` — absent on this PC, so it has never run here. Imports
  `mexc_futures` DIRECTLY (not the door), so it can only ever talk to MEXC. Status: retired / MEXC-era.
* **`tradingagents/autotrade.py`**: pure rules for auto-buying NEW MEXC SPOT listings (`should_buy`:
  every listing / volume floor $50,000 / agent verdict BUY; `can_spend`: $3 a trade, $15 a day, 3
  positions; `should_sell`: TP 50%, SL 30%, optional 6 h time stop). Default unarmed. Nothing in
  `tradingagents/` imports it (only `tests/test_autotrade.py`); the New Crypto screen it served was
  removed Oct 02, 2026. Dead code.
* **`dataflows/mexc_trade.py`** (signed MEXC SPOT client, `MIN_QUOTE_USD = 1.0`) and
  **`dataflows/mexc.py`** (finds a reachable MEXC spot host: api.mexc.com, .fm, .co): left for
  `autotrade`/tests only.
* **`dataflows/market_db.py`**: Neon Postgres archive of candles and rows (`TRADINGAGENTS_DB_URL` or
  `~/.tradingagents/neon_db.json`), best-effort; the API still imports `tf_label` from it. Superseded
  by the local stores.

---

## 23. API routes that drive the runner

All in `tradingagents/api.py`; `/api/trade/*` and `/api/ledger` read the room from `X-TA-Profile`.

| route | does |
|---|---|
| `GET/POST /api/trade/settings` | read / `save_settings` |
| `POST /api/trade/runner/start`, `/stop` | `start_runner` / `stop_runner` |
| `POST /api/trade/halt` | KILL file on/off |
| `POST /api/trade/panic` | `panic_stop` |
| `POST /api/trade/positions/close` | `close_one` |
| `GET /api/trade/positions`, `/summary`, `/equity`, `/pnl/daily`, `/pnl/by-coin` | the book, tiles, calendar |
| `GET /api/trade/strategies`, `POST /api/trade/strategies/backtest` | the catalog with gate verdicts; a one-off backtest |
| `GET /api/trade/edge` | `blocked_pairs` |
| `GET /api/trade/feed`, `/log` | the Runner feed (log tail) |
| `GET /api/ledger` | the trade record, filtered by `actions` on the server, `matched` beside `total` |
| `GET /api/trade/history`, `/history/rooms` | closed trades, one room or every room (Main tab) |
| `POST /api/trade/losscap/reset`, `/record/reset` | `reset_loss_cap`, `reset_record` |
| `GET/POST /api/trade/credentials`, `/credentials/forget`, `/credentials/test` | key store, preflight |
| `GET/POST /api/trade/supervisor` | heartbeat (log age, stale > 360 s) / launchd on-off |
| `GET /api/venue` | the exchange's name for the screen (`useVenueName`) |
| `GET /api/notifications`, `POST /api/notifications/read` | the bell |
| `GET /api/trade/profiles`, `/watcher`, `/v4-follow` | rooms, watcher, skill-room follower (other helpers) |

---

## 24. Tests that hold this area

Entry checks and costs: `test_what_it_checks_before_it_spends.py` (28), `test_cost_verdict_is_the_runners.py`,
`test_every_refusal_is_counted.py`, `test_gate_runner_costs.py`, `test_gate_last_look.py`,
`test_shared_cycle_price.py`, `test_one_read_per_coin_per_cycle.py`, `test_the_winrate_refusal_tells_the_truth.py`.
Practice fills: `test_demo_cannot_fill_before_it_opened.py`, `test_demo_exits_on_the_live_tick.py`,
`test_demo_settles_a_both_prices_bar_on_its_minutes.py`, `test_practice_exit_pays_the_exit_book.py`,
`test_paper_slots_are_isolated.py`, `test_paper_positions_survive_the_cycle.py`,
`test_a_switched_off_practice_trade_is_finished.py`, `test_demo_matches_live.py`.
Real-money safety: `test_close_one.py`, `test_open_trade_not_reported_as_closed.py`,
`test_loss_cap_switches_live_off.py`, `test_loss_cap_reset_button.py`,
`test_runner_survives_a_busy_state_file.py`, `test_every_profile_is_its_own_room.py`.
Process: `test_a_recycled_pid_is_not_the_runner.py`, `test_the_runner_waits_on_the_venue.py`,
`test_an_idle_room_still_has_a_heartbeat.py`, `test_room_restart.py`, `test_detached_spawns.py`,
`test_runner_feed_survives_bad_bytes.py`, `test_the_scan_line_names_only_live_bars.py`,
`test_stale_process_is_named.py`, `test_tp_sl_closes_ring_no_bell.py`, `test_trade_ids.py`,
`test_trade_id_pairs_the_books.py`.
Staking: `test_runner_stakes_flat.py`, `test_martingale_mode.py`.
Exchange: `test_one_door_to_the_exchange.py`, `test_gate_futures_public.py`, `test_gate_futures_private.py`,
`test_gate_futures_candles.py`, `test_gate_candles_are_whole_at_every_page_break.py`, `test_gate_venue.py`,
`test_gate_coin_kinds.py`, `test_gate_errors_and_common.py`, `test_gate_keys_store.py`,
`test_gate_live_feed.py`, `test_venue_switch.py`, `test_every_room_shares_one_board.py`,
`test_the_backend_names_the_exchange.py`, `test_the_screen_names_the_exchange.py`,
`test_every_workflow_names_the_exchange.py`, `test_mexc_credentials.py`, `test_portable.py`.
Keys/presets: `test_a_watcher_key_reaches_the_runner.py`, `test_strategy_keys_match_every_generated_block.py`,
`test_deploy_preset.py`. Legacy: `test_spx_bot.py`, `test_autotrade.py`, `test_mexc_trade.py`.
Also `test_nothing_is_defined_after_the_runner_entry_point` (the `if __name__` block is last).

---

## 25. Open questions / things that looked wrong

1. **The order of checks differs from CLAUDE.md's table.** CLAUDE.md lists stale → chase → one per
   coin → cost gate → capital → size cap → fill audit. The code runs the cost check (cached screening
   copy) FIRST, before the stale test and before the signal, then one-per-coin, then the chase guard,
   then the cost check again fresh, then capital. Result is the same set of refusals, but a
   `gate_blocked` row can appear for a candle that had no signal at all (it counts "candles the
   strategy could have traded", by design).
2. **`chase_skip` uses `return`, not `continue`** (`_process_slot`, ~line 7146). On the real base
   slot (several strategies on one coin, partial off) a chase skip on the first strategy ends the
   slot's pass for this cycle; the other strategies' candles are not marked seen, so they are tried
   next cycle — unless that is more than half a bar later (then `stale_skip`). Harmless on practice
   (one strategy per slot). Same for `size_failed`, `skip`, `order_failed`.
3. **The cost check measures the BASE margin, not the staked one.** `_entry_gate(key, symbol,
   margin_for(key, settings))` — with a Martingale box ticked, an $80 rung trades $1,600 of coin but
   the book was walked at $100. CLAUDE.md says "The gate measures the size that will ACTUALLY trade".
   True while the boxes are off (the default).
4. **CLAUDE.md "THE RUNNER STAKES FLAT — ALWAYS" vs the Sep 17, 2026 Martingale boxes**: the code
   doubles per loss when `martingale_demo`/`martingale_live` is ticked. The CLAUDE.md Backtest v2
   section does mention "the runner stakes by the book's Martingale mode box", so the rule text is
   only half-updated.
5. **`blocked` ledger action** in CLAUDE.md's entry table is no longer written by any code.
6. **CLAUDE.md rule 23's `stale_skip` description** (every quiet hour emits one at HH:30) is
   historical: a no-signal candle is now marked seen, so `stale_skip` fires only for a candle first
   seen late.
7. **`runner_stop why: disabled`**: `run_forever` breaks out of the loop when `active_modes` is empty,
   but the WANT file stays, so the API supervisor restarts it within 30 s; yet Dec 14, 2026 logs show
   long-running "idle" runners (pid 17440, 22188, 18468) rather than restart churn. Reading:
   `active_modes` loops `coins_for(key) or [None]`, so a key whose coin list is EMPTY but which still
   has a `["paper"]` book entry (Main has 72 such entries) still counts as "the practice book is
   wanted" — the room stays "up and idle" only because of leftover book entries on rows with no
   coins. Worth confirming before relying on either behaviour.
8. **Thirteen retired rooms still run a runner each** (WANT files in 13 profile folders) only to
   finish practice trades; Main's state holds 0 open positions, and those rooms are idle. They cost
   13 processes and a log line each every few minutes.
9. **Gate's REST order book** (`order_book`, limit 50) is what the live cost check walks. CLAUDE.md
   records that Gate's archived books hold RPI offers no API order can take; whether the REST book
   used live includes them was not checked here.
10. **Gate private websocket login is not built**, so the "LIVE position changed" wake
    (`push.personal.*`) exists only for MEXC; on Gate real-money exits would be noticed by the
    per-cycle REST checks only (seconds to minutes late, the bracket itself still fires on time).
11. **`spx_bot.py` imports `mexc_futures` directly**, breaking the one-door rule (the guard test
    evidently covers `tradingagents/` only). It cannot trade on Gate.
12. **Dead code kept**: `autotrade.py`, `mexc_trade.py`, `mexc.py`, `market_db.py` (except `tf_label`),
    `_unused_timeframe_locks`, `INVERTED_BRACKETS` (documentation only), `supervisor.py`,
    `sysmon.py` (macOS `top`) and `reap_orphans.py` (Unix ppid 1) on a Windows PC.
13. **`STRATEGY_SPECS` docstring at the top of `auto_trader.py`** still describes a 4-hour MEXC
    runner with TP +4.5% / SL −1.5% and the DEEP ladder — long out of date.
14. **`close_one` reads `state.get(symbol)`** (the bare real slot) to fill the exit row; with
    partial slices on (MEXC only) a slice's strategy and trade id would be missing from that row.
