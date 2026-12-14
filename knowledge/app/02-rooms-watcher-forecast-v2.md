# Trading rooms, the Smart Watcher, room analytics and Forecast v2

*Written Dec 14, 2026 from the code on `main` (last commit 5ac57fe02d13), the
files on this PC under `~/.tradingagents` (a junction to `G:\tradingagents-home`),
CLAUDE.md, docs/TRADING-ROOMS.md, docs/FORECAST-V2.md and docs/FORECAST-PROMPTS.md.
Where the code and the documents disagree, this file says so. Read-only: nothing
was changed or run on GitHub to write it.*

---

## In one minute

A **room** is a separate practice trading account with its own rules, its own
trades, its own calendar and its own robot (the **Smart Watcher**) that switches
strategies on and off by itself. Rooms were built on Sep 29, 2026 so several rule
sets could run side by side on the same market and be compared.

The **watcher** works on Backtest v2 rows. Once a day it searches the Backtest v2
list for strategies that pass the room's rules (for example "won 70% or more of at
least 50 trades in the last 30 days, target wider than stop, stop 2% or tighter,
one win pays two losses after fees") and switches them on in the practice account.
Every hour it re-checks what it switched on against the **DEMO 30 DAYS** figure
(the backtest's trades up to its last candle, then the real practice trades after
it) and switches off whatever has fallen under the line.

Fourteen rule-based rooms were configured between Sep 29 and Oct 17, 2026. **Today
every one of them is OFF** (no tab, watcher off, 0 strategies switched on): the
first three on Sep 30, 2026, ten more and the room `main` (#09439DC2) on Nov 11,
2026, replaced by three "skill rooms" that follow Forecast v4 instead of a
watcher. The daily picker has since switched those three off too (last pass
Nov 17, 2026 8:52pm: "no other rule set passes"), so `profiles.shown()` returns an
empty list and the Auto Trade screen has no room tabs at all.

**Forecast v2** predicts which room rule set would make the most money this month.
Every day, after the nightly Backtest v2 update lands, it runs a replay of every
strategy on GitHub (all three accounts, 60 machines), replays 576 base rule sets
plus 21 options on the 20 best, walks each one forward day by day without looking
ahead, corrects the result by how practice really did ("the reality check"), tests
it against 100 random picks, and ranks by the worst past month. It only predicts;
it never switches anything. Its last finished day was Dec 03, 2026 (data to
Dec 03, 2026 7:00am): only 190 strategies were left to replay, and the best rule
set beat random picks only 41 times in 100 ("could be luck").

**Room strategies** (prompt 4) is a never-delete store of 1,008 winning rule sets,
re-measured every day on GitHub. In the latest re-test (data to Dec 02, 2026) only
23 of the 1,008 made any trade in the last 90 days, and the best made +$1.88.

---

## Table of contents

1. [Words used here](#1-words-used-here)
2. [Rooms (profiles)](#2-rooms-profiles)
3. [The Smart Watcher](#3-the-smart-watcher)
4. [The target, stop and fee rules in one place](#4-the-target-stop-and-fee-rules-in-one-place)
5. [The DEMO 30 DAYS figure (rolling30)](#5-the-demo-30-days-figure-rolling30)
6. [The daytime rule](#6-the-daytime-rule)
7. [Room analytics](#7-room-analytics)
8. [The research behind the rooms (watcher replay and watcher research)](#8-the-research-behind-the-rooms)
9. [Forecast v2](#9-forecast-v2)
10. [Room strategies (prompt 4) and its daily re-test](#10-room-strategies-prompt-4-and-its-daily-re-test)
11. [The forecast prompts](#11-the-forecast-prompts)
12. [Commands](#12-commands)
13. [Tests that hold this area](#13-tests-that-hold-this-area)
14. [Open questions / things that looked wrong](#14-open-questions--things-that-looked-wrong)

---

## 1. Words used here

| word | plain meaning | in the code |
|---|---|---|
| room / profile | one practice account with its own rules and files | `tradingagents/profiles.py`, `BUILTIN` |
| row / strategy | one Backtest v2 combination: coin + timeframe + signal + threshold + TP + SL, flat sizing, with an id like `#QHB5UVQP` | `backtest_report.row_code(..., res="1m")` |
| slot | one strategy running on one coin in a room: `strategy_key|COIN_USDT` | `auto_trader.book_slot` |
| switch on / off | add or remove a slot from the room's settings, practice book only | `strategy_watcher._arm` / `_disarm` |
| TP / SL | the "close it, I won" and "close it, I was wrong" distances, in percent of the entry price | row fields `tp`, `sl` |
| window | how many recent days a room judges a row on: 30 (the store's own), 15, or 1/2/3/4 | `window_days`, row fields `t15/w15/p15`, `t1..p4` |
| raw | the operator's "criteria only, no limits" mode: no daily, total or per-coin caps, no waits, no profit floor, no stored-cost floor | `cfg["raw"]` |
| rule set | one combination of watcher rules (window, win-rate line, trade floor, TP shape, stop cap...) | `forecast_rules.cfg_of`, `watcher_research.CURRENT` |
| rule set id | an 8-character hash of a rule set's values (`#4FC03172`), never a page position | `watcher_research.rule_id` or `forecast_rules.rule_id` (two different hashes, see section 14) |
| DEMO 30 DAYS | a row's last 30 days: backtest trades to its last candle, then its practice trades since | `rolling30.figure` |
| reality check | how much of the backtest practice really took (`took`) and how much worse each trade did (`gap`) | `forecast_v2.reality`, `corrected` |

---

## 2. Rooms (profiles)

### 2.1 What it is

A room is a separate practice account: own settings, own open positions, own trade
record, own runner process, own watcher, own calendar and tiles. The operator asked
for it on Sep 29, 2026: *"when i switch to B52662ED i should see its own tiles, own
live trade, own demo trade, own calendar pnl, in short it has its own room/
profile"*. Plan: `docs/superpowers/plans/2026-09-29-trading-profiles.md`.

### 2.2 Where it lives

| file / function | role |
|---|---|
| `tradingagents/profiles.py:BUILTIN` | every room ever configured: id, printed name, seed rules, `retired`, `follows`, `v4_rule` |
| `profiles.current()` / `using(pid)` / `set_current` | which room a piece of code works for: a `ContextVar` defaulting to env `TA_PROFILE`, so one API serves every room and a runner started for a room is that room for life |
| `profiles.dir_for(pid)` / `path(global_path, pid)` | the room's folder: `main` is `~/.tradingagents` itself; any other room is `~/.tradingagents/profiles/<ID>/` |
| `profiles.shown()` | rooms that get a TAB (not retired, not switched off by the picker) |
| `profiles.history_rooms()` | rooms whose closed trades the Main tab lists: every tab plus a skill slot the picker switched off |
| `profiles.retired(pid)` | `retired` in BUILTIN, or a skill slot the picker switched off |
| `profiles.name_of(pid)` | how a room is PRINTED: `#09439DC2` for `main`, `#<id>` otherwise |
| `profiles.follows(pid)`, `picked`, `v4_rule`, `picker_off`, `rule_name` | the three skill rooms that follow Backtest v4 (see 2.8) |
| `auto_trader._pp(PATH)` | every runner file goes through it, so each room reads and writes its own copy |
| `auto_trader._seed_profile_settings` | a new room's settings start as a copy of main's minus the strategy rows (`_ROW_KEYS`) |
| `auto_trader.start_runner()` | starts one runner per room with `TA_PROFILE=<id>` |
| `api._ProfileMiddleware` | reads `X-TA-Profile` (or `?profile=`) on `/api/trade/*` and `/api/ledger`; an unknown id is 404, never served as main |
| `webapp/src/lib/api.ts:PROFILES`, `roomName()` | the tab list in the browser (held equal to the server by a test) |

### 2.3 Every room ever configured (as the code holds it today)

All rule-based rooms trade **practice money only, $5 margin x 20x = $100 of coin
per trade**, flat sizing, `raw` (no limits: `NO_LIMIT = max_new_per_day 0,
max_slots 0, max_per_coin 0, raw True`), the runner's own 4 open trades per coin
(`auto_trader.max_slices`), and every one also inherits `watcher_policy.DEFAULTS`
for anything not set (most importantly `min_pay 2.0`: one win after fees must pay
two losses after fees). "On/off line" is the win rate a row needs to be switched on,
and under which it is switched off (always the same number).

| room (tab name) | id in code | created | switch-on window | switch-off window | on/off line | min trades | TP rule | max SL | min TP | other | status today |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **#09439DC2** (was "Main" until Oct 14, 2026) | `main` | Sep 28-29, 2026 (the first watcher) | 30 days | 30 days | 90% | 20 | TP > SL | 2% | - | NOT raw: `watcher_policy.DEFAULTS` exactly (max 20 new a day, 100 slots, 3 per coin, 7-day cooldown, profit > $0, stored cost check "ok", file fresher than 36 h); switch-on at or after noon | **OFF** since Nov 11, 2026 (`MAIN_OFF = True`; operator: *"remove 09439DC2"*). Folder stays `~/.tradingagents`, the base every call outside a room reads |
| #DC57174E | `DC57174E` | Sep 29, 2026 (100-scenario research, artifact A5FE8PZcbLsHHafhCUuBsZ) | 30 | 30 | 80% | 50 | TP > SL | 2% | - | raw | **retired** Sep 30, 2026 (223 rows switched off) |
| #CC8DC54C | `CC8DC54C` | Sep 29, 2026 | 30 | 30 | 80% | 40 | TP > SL | 2% | - | raw | **retired** Sep 30, 2026 (289 rows) |
| #B52662ED | `B52662ED` | Sep 29, 2026 | 30 | 30 | 70% | 50 | TP > SL | 2% | - | raw | **retired** Sep 30, 2026 (2,433 rows) |
| #55D32617 | `55D32617` | Sep 30, 2026 (round-five table, artifact UUNAie322TPyjJU8MaZtQo) | 15 days | 15 | 70% | 50 | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 (`OFF_NOV11`); watcher off Nov 10, 2026 |
| #4FC03172 | `4FC03172` | Sep 30, 2026 | 30 | 30 | 70% | 50 | TP > SL | 2% | - | raw; **daytime rule** on since Oct 07, 2026 5:14am (trial room) | **OFF** Nov 11, 2026 |
| #B2404C0B | `B2404C0B` | Sep 30, 2026 | 15 | 15 | 75% | 50 | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #6B08FF64 | `6B08FF64` | Sep 30, 2026 | 15 | 15 | 80% | 30 | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #CC94D9FB | `CC94D9FB` | Sep 30, 2026 | 30 | 30 | 80% | 30 | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #99E79CBA | `99E79CBA` | Oct 07, 2026 (short-window rooms) | last 1 day (`t1/w1`) | DEMO 30 days (`judge_days 30`) | 80% | 30 inside the 1 day | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #C7396286 | `C7396286` | Oct 07, 2026 | last 2 days | 30 | 80% | 30 inside the 2 days | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #1D4274C1 | `1D4274C1` | Oct 07, 2026 | last 3 days | 30 | 80% | 30 inside the 3 days | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #8F0C7926 | `8F0C7926` | Oct 07, 2026 | last 4 days | 30 | 80% | 30 inside the 4 days | TP > SL | 2% | - | raw | **OFF** Nov 11, 2026 |
| #BBE0A361 | `BBE0A361` | Oct 17, 2026 (prompt 4's 2:1-after-fees winner, found on BANANA 30m cx_veto 2.5%/1%) | 30 | 30 | 65% | 30 | any | **1%** | **2%** | raw | **OFF** Nov 11, 2026 |
| #D7EN8BNV | `D7EN8BNV` | Nov 10, 2026 (skill room) | follows Forecast v4 rule (30 days, 90%, 20 trades, any TP, any stop) | - | - | - | - | - | - | no runner, no watcher; daily picker slot | **off by the picker** since Nov 17, 2026 8:52pm ("#6TWL7JGZ switched off: a whole month lost money (worst -0.09); no other rule set passes") |
| #RSS7CUKH | `RSS7CUKH` | Nov 10, 2026 | Forecast v4 rule (30 days, 80%, 20 trades, stop 1.5% or tighter) | - | - | - | - | - | - | as above | **off by the picker** since Nov 14, 2026 8:47pm |
| #7T3VJU82 | `7T3VJU82` | Nov 10, 2026 | Forecast v4 rule (30 days, 80%, 20 trades, 1h only) | - | - | - | - | - | - | as above | **off by the picker** since Nov 14, 2026 8:47pm |

Evidence for "today" (read Dec 14, 2026): `profiles.shown()` returns `[]`;
`profiles.history_rooms()` returns the three skill rooms; every rule-based room's
`strategy_watcher.json` holds `mode "off"`, 0 `watcher_slots` and 0 rows in
`strategy_coins`; their last switch-off passes ran Nov 11, 2026 1:31-1:34am (main's
7:56am). `~/.tradingagents/v4/picker.json` has all three slots `off: true`; its last
pass is Nov 17, 2026 8:52pm (no pass since then is recorded).

**How the ids were made** (checked by running both hash functions over each room's
rules): #55D32617, #4FC03172, #B2404C0B, #6B08FF64 and #CC94D9FB are
`watcher_research.rule_id` (the research page's hash). #09439DC2, #99E79CBA,
#C7396286, #1D4274C1, #8F0C7926 and #BBE0A361 are `forecast_rules.rule_id`
(Forecast v2's hash, which includes `judge_days` and `min_tp`). The three retired
Sep 29 rooms match neither today (they came from an earlier research page). Note
#B52662ED's rules are identical to #4FC03172's, which is why its
`watcher_research.rule_id` comes out as `4FC03172`.

Research numbers each round-five room was picked on (picked on Jul-Aug, graded on
Sep 01-30, 2026; docs/TRADING-ROOMS.md):

| room | September profit | won / lost | win rate | trades | most open at once | worst losing run |
|---|---|---|---|---|---|---|
| #55D32617 | +$4,888.85 | 10,675 / 5,551 | 65.8% | 16,226 | 97 | -$34.45 over 24 |
| #4FC03172 | +$4,967.43 | 10,305 / 5,040 | 67.2% | 15,345 | 106 | -$30.07 over 23 |
| #B2404C0B | +$3,597.61 | 6,087 / 2,582 | 70.2% | 8,669 | 64 | -$24.80 over 17 |
| #6B08FF64 | +$2,687.62 | 3,839 / 1,592 | 70.7% | 5,431 | 51 | -$23.41 over 17 |
| #CC94D9FB | +$2,317.48 | 3,382 / 1,241 | 73.2% | 4,623 | 47 | -$15.46 over 12 |
| main's rules | +$444.36 | 468 / 156 | 75.0% | 624 | 15 | -$21.47 over 15 |

What really happened in practice: on Oct 01, 2026 the reality check measured practice
taking 803 of 4,463 backtest trades (18.0%) and making $0.22 less on each, which turns
the research's +$4,967.43 for #4FC03172 into about +$279; the room itself was at
-$172.73 by then (docs/FORECAST-V2.md). #4FC03172 had won 9 of 40 practice trades on
the night of Oct 06, 2026, which led to the daytime rule (section 6).

### 2.4 A room's folder

```
~/.tradingagents/profiles/<ID>/          (main: ~/.tradingagents itself)
  auto_trade.json            settings: strategy_coins, strategy_books, strategy_margins,
                             strategy_sizing, strategy_res, watcher_slots, daytime_rule ...
  auto_trade_state.json      open positions
  auto_trade_ledger.jsonl    the trade record (enter, exit, refusals, runner_start ...)
  auto_trade.log / .pid / .lock / .WANT / .KILL
  deployments.jsonl          when each row was switched on and off (local_history)
  strategy_watcher.json      the watcher's state: mode, cfg, live, pass stamps, cooling ...
  strategy_watcher.jsonl     every watcher decision, one JSON line each
```

All 16 non-main folders still exist on disk (the 13 rule rooms and the 3 skill rooms).

### 2.5 How the screen and API see rooms

* **Tabs**: `GET /api/trade/profiles` lists every SHOWN room with its live rules read
  from its own watcher state (`sw.cfg_of`), mode, live flag, running slots, row count
  and `deployed_at` (the first `runner_start` in its trade record). A skill room
  answers with its picker words and the Forecast v4 rule it follows. The small "i"
  beside a tab opens these rules.
* **The Main tab is not a room** (Oct 14, 2026): it shows "Past trades - all room
  strategies", `GET /api/trade/history/rooms?dry=&per_page=&page=&q=` - every
  `history_rooms()` room's closed trades merged oldest first, searched and paged on
  the server, one running total per book. Spec:
  `docs/superpowers/specs/2026-10-14-main-tab-all-rooms-past-trades-design.md`.
* **Every trade route** reads the room from `X-TA-Profile`, so tiles, positions,
  history, calendar and the deploy grid are that room's only. Caches that answer trade
  routes are keyed by room (`_PORTFOLIO_CACHE`).
* **Supervisor** (`api.py`, the 30-second `_watch` thread): for every room in
  `profiles.ids()` that is not a follower, restarts its runner when the room's WANT
  file exists and no runner pid is alive.
* **Watcher thread** (`api.py:_watcher_loop`, every 60 s): for every non-follower room,
  `with profiles.using(pid): strategy_watcher.tick()`. A retired room's `mode_of` is
  always "off", so its tick does nothing.

### 2.6 Safety between rooms (real money)

Real money is shut on Gate today (no key passes `preflight()`), but the guards exist:

| guard | where | what |
|---|---|---|
| one real position per coin across all rooms | `auto_trader.other_profile_holding()` | claims the coin under a machine-wide lock for `CLAIM_S` = 15 min before a real entry (the exchange nets a coin into one position) |
| shared wallet | `cross_commit()` / `others_committed()` | margin another room committed in the last `COMMIT_WINDOW_S` = 180 s counts against this room's capital gate |
| orphan sweep | runner | never adopts another room's coin |
| PANIC | runner / API | closes only the room's own positions (main also true orphans) |
| screens | `api._own_exchange_positions` | a room lists only its own real positions |
| live switch | `strategy_watcher.set_live()` | "Watcher trades real money" box: arms `["paper","real"]` and marks `meta["real"]`; unticking removes only the real it armed, keeps the practice half |

### 2.7 Turning a room off, and adding one

**Off** (the operator's word means "no tab at all", Oct 01, 2026):
`with profiles.using(ID): strategy_watcher.retire_room()` switches the watcher to
"off" and disarms every practice-only row (a row holding real money is never touched;
it is listed in `real_kept`); then mark the room `retired` in `profiles.BUILTIN` and
remove it from `PROFILES` in `webapp/src/lib/api.ts`. Open practice trades finish at
their own TP or SL; the folder is kept. On Nov 10, 2026 the ten watchers were switched
off by `python -m tradingagents.v4_rooms retire_others`, and on Nov 11 their tabs went
(`OFF_NOV11`).

**Add** (docs/TRADING-ROOMS.md): add `{"id": RULE_ID, "name": "#RULE_ID", "rules":
_rule(window, line, trades[, judge])}` to `BUILTIN`, add it to `PROFILES` in
`api.ts` and to the test table, commit, push, restart the API, then once
`with profiles.using(RULE_ID): at.start_runner()`; the supervisor keeps it up after.
`_seed()` writes the room's watcher state (`mode "act"`, its rules, `live False`) the
first time the watcher reads a missing file.

**Standing setup** (CLAUDE.md, never re-ask): "deploy the table" = one room per rule
set named by its id, practice only, watcher on, raw; real money only through the
room's own box; "undeploy my current" = every room except #09439DC2 switched off;
"off" = no tab.

### 2.8 Skill rooms (pointer)

#D7EN8BNV, #RSS7CUKH and #7T3VJU82 (Nov 10, 2026) have `follows: "v4"`: no runner, no
watcher (`mode_of` returns "off"), the arming routes answer 409
(`api._refuse_follower_room`), and their trades are written by `v4_follow.py` from
Backtest v4's engine. A daily picker (`v4_picker.py`, Nov 12, 2026) gives each slot the
best Forecast v4 rule set and switches a slot off when none passes. Those modules
belong to the Backtest v4 / Forecast v4 area; here they matter only because they are
the only rooms left in `history_rooms()`.

### 2.9 Status

Infrastructure live (the API threads run every room in `profiles.ids()`); **every room
is switched off today**. The code and folders are kept.

---

## 3. The Smart Watcher

### 3.1 What it is

A robot per room that switches PRACTICE rows on and off by itself. The operator,
Sep 28-29, 2026: *"add it deployed if the trade is 90% above / Then undeploy if 90%
below for past 30 days / I want tp is greater than sl / Then minimum trade for past 30
days should be 20"*, and *"i need watcher that will undeploy a strategy if its not
working anymore and will deploy new ones"*. Plan:
`docs/superpowers/plans/2026-09-28-strategy-watcher.md`.

"Smart Watcher" on the screen is the room's mode: ticked = `act`, unticked = `off`
(switches nothing). There is also `preview` (decides and logs, changes nothing). It
is separate from the daily UPDATE ALL BACKTESTS (`daily_update`), which runs either way.

### 3.2 Where it lives

| file | key pieces |
|---|---|
| `tradingagents/strategy_watcher.py` | `tick`, `consider`, `_on_pass`, `_off_pass`, `_try_picks`, `_arm`, `_disarm`, `_judged`, `_fresh_row`, `_as_the_off_check_sees`, `_off_at_once`, `_delisted`, `retire_room`, `set_mode`, `set_live`, `set_cfg`, `status`, `decisions_page`, `restore_backtest_notes` |
| `tradingagents/watcher_policy.py` | `DEFAULTS`, `TP_RULES`, `passes_on`, `judge`, `pick`, `tp_fails`, `pay_fails`, `warn`, `window_words`, `judge_days` - pure, shared with the replay and research |
| `tradingagents/watcher_candidates.py` | `fresh_candidates`, `raw_candidates`, `_raw_recent`, `_short_rows`, `recent_measured`, `recent_filed`, `matched_rows`, `_fresh`, `window_of`, `judge_of` |
| `tradingagents/watcher_results.py` | `practice(slots, now)`: each slot's practice record since its switch-on (at most 30 days) |
| `tradingagents/rolling30.py` | the DEMO 30 DAYS figure the switch-off reads (section 5) |
| `tradingagents/daytime_rule.py` | the optional daytime screen (section 6) |
| `tradingagents/strategy_keys.py` | `key_for(row)` / `spec_for(row)`: a v2 row becomes a runtime recipe (`runtime_specs.json`) the runner merges every round |
| `webapp/src/components/trade/WatcherPanel.tsx`, `SmartWatcherBox.tsx` | the panel, the rule text, the boxes, paging |

### 3.3 The rules and their defaults (`watcher_policy.DEFAULTS`)

| rule | default | meaning | live-editable (`LIVE_RULES`) |
|---|---|---|---|
| `on_winrate` | 90.0 | switch on at or above this win rate (percent) over the window | yes |
| `off_winrate` | 90.0 | switch off under this | yes |
| `min_trades` | 20 | fewest trades inside the switch-on window | yes |
| `tp_rule` | ">" | target vs stop: `>`, `>=`, `=`, `<`, `any` (`TP_RULES`) | yes |
| `max_sl` | 2.0 | widest stop in percent (0 = no cap). Bought Sep 29, 2026: of 457 practice trades since Sep 15, the 93 with a stop wider than 2% won 31% and lost $139.66 (the whole -$138.02) | yes |
| `min_tp` | 0.0 | smallest target in percent (0 = none; Oct 01, 2026) | yes |
| `min_pay` | 2.0 | one win after fees must pay this many losses after fees (Oct 16, 2026) | **no** - not in `LIVE_RULES`, so every room uses 2.0 |
| `window_days` | 30 | the switch-on window; allowed 1, 2, 3, 4, 15 or the store's 30 (`cloud_sweep.SWEEP_DAYS`) | yes |
| `judge_days` | 0 | the switch-off window when different (0 = same as switch-on) | yes |
| `raw` | False | criteria only: no caps, no waits, no profit floor, no stored cost check | yes |
| `profit_floor` | 0.0 | (not raw) the window's profit must be above this | yes |
| `max_slots` | 100 | (not raw) most rows switched on at once; 0 = no limit | yes |
| `max_per_coin` | 3 | (not raw) most rows on one coin; 0 = no limit | yes |
| `max_new_per_day` | 20 | (not raw) most switch-ons a day; 0 = no limit | yes |
| `cooldown_days` | 7 | (not raw) a row switched off waits this long before it can come back | yes |
| `fresh_hours` | 36 | a pair file whose last candle is older is skipped (and a 1-4 day row on an older backtest) | yes |
| `rank` | "winrate" | which candidates go first when places are short: winrate, profit or trades | yes |
| `judge_after`, `off_streak`, `off_streak_live` | 10, 4, 0 | practice-record warnings only; `off_streak_live` is a research dial the live watcher forces to 0 | no |

`set_cfg` refuses an unknown key, a key outside `LIVE_RULES`, a wrong type, a
`tp_rule` outside `TP_RULES` and a window no v2 row is measured over ("must be one
of"). `cfg_of` merges the room's state over `DEFAULTS`, snaps `window_days` to a
measured window, and drops `judge_days` when it equals `window_days`.

### 3.4 The switch-on pass (`_on_pass`), step by step

Runs once per local day: for a non-raw room at or after `ON_HOUR` = 12 (noon) local,
for a raw room at any hour (so just after midnight). A pass that cannot read its
list returns "not ready" and is retried every `RETRY_S` = 30 min; it is never counted
as the day's pass. A pass that ran before the move to Gate (`venue.since()`) does not
count (RCA-2026-10-10-P).

1. **Candidates** (`_candidates` -> `watcher_candidates`):
   * raw room or a window other than 30: `raw_candidates(cfg)`. On 30 days it pages
     the whole Backtest v2 index (`rows_index.query`, 5,000 a page, 15-minute budget)
     at the line itself, flat rows, TP >= SL asked of the index when the rule is `>`,
     `>=` or `=`, plus `max_sl` and `min_tp`. On 15 days `rows_index.recent_rows`
     over `t15/w15`; on 1-4 days ONE shared pass `rows_index.recent_rows_any` over
     `t1..t4` (one pass measured 283 s; reused while the table file and journal are
     unchanged).
   * before a short window is searched: `recent_measured()` (do the 5 newest v2 pair
     files carry `"t15"`/`"tN"` in their last 512 bytes?) and `recent_filed()` (does
     the table have the column, are those 5 files filed at their current mtime and
     size, and is the count non-NULL for one of them?). Either "no" = not ready
     (RCA-2026-10-01-A: the table is rebuilt after the files land).
   * non-raw 30-day room (main): `fresh_candidates`: the index nominates rows at
     `on_winrate - NOMINATE_BELOW` (10 points under the line, because the index can be
     days behind the files), then each is replaced by its pair file's current row; a
     pair file older than `fresh_hours` is skipped and counted. With no daily or slot
     limit the nomination is not capped (RCA: "rows ranked below it were not examined").
2. **Judged on what the switch-off will read** (`_as_the_off_check_sees`,
   RCA-2026-10-01-B: #FR34HHN4 went on at 71.13% from the list and off 33 minutes
   later at 69.06% from its file): each candidate is re-read from its pair file
   (`matched_rows`, one parse per pair), and for a one-window room passed through
   `_judged` (the DEMO figure). A two-window room keeps the row's own measured last N
   days for the switch-on and carries the DEMO 30-day figure as `off_row`.
3. **Stale short-window rows** skipped and counted: a 1-4 day row whose own last bar
   is older than `fresh_hours` (36 h).
4. **The room's rules**: `watcher_policy.passes_on(row, cfg)`, in this order: TP rule
   (`tp_fails`), 2:1 after fees (`pay_fails`; an unread fee FAILS a switch-on),
   `min_tp`, `max_sl`, `on_winrate`, `min_trades`; then for non-raw only
   `profit > profit_floor` and the row's stored `gate == "ok"`.
5. **Would be dropped at once** (two-window rooms): `_off_at_once` runs `judge` on the
   `off_row`; such rows are never switched on and the count is said.
6. **Delisted coins** (`_delisted`): a coin missing from the exchange's live list is
   never switched on. A list shorter than `MIN_LIVE_LIST` = 500 or unreadable means
   "could not look", never "gone" (RCA-2026-10-07-D, RCA-2026-10-05-A: SUPRA).
7. **Daytime rule** (only when the room's settings carry `daytime_rule`): waits while
   a disk job runs, brings the rows' coins' minutes up to now, builds their trade lists
   (`room_replay.build_lists`, 2 workers), screens them (section 6), and switches OFF a
   running row that is a candidate and fails (an unreadable list keeps it).
8. **Pick** (`watcher_policy.pick`): ranked by win rate (or profit / trades), skipping
   rows already held, rows cooling (non-raw), and coins at `max_per_coin`; up to
   `max_new_per_day` / free slots (unlimited when raw).
9. **Try each pick** (`_try_picks`): the row must make a strategy key that reads back
   as its own signal; a slot the operator already runs by hand is left alone; a key
   whose stake is set to anything but `MARGIN` = $5 is refused; the recipe is
   registered (`runtime_specs.json`; preview keeps it in memory only); then **every
   room, raw too, asks the live cost check** `auto_trader.edge_check(key, coin, $5)`:
   `ok` or `warn` may trade (`EDGE_OK`), `block` or `unknown` never (rule 12; since
   Oct 17, 2026 after #BBE0A361 switched on 63 strategies on four thin coins whose 189
   signals practice refused - YONGDING round trip 2.451% against a 3% target). A
   refused pick does not use up a place: up to 5 rounds over what is still untried.
   It waits 0.5 s between live book reads.
10. **Write** (act only): one `_write_settings` applies every `_arm` (and every daytime
    switch-off) to the settings file AS IT IS NOW, retrying up to 3 times if it changes
    meanwhile; `save_settings` also writes the deploy log. `_arm` adds the key to
    `strategies` and the coin to `strategy_coins[key]`, sets `strategy_books[slot] =
    ["paper"]` (`["paper","real"]` when the live switch is on), `strategy_margins[key]`
    $5 if unset, `strategy_sizing[key]` "flat" if unset, `strategy_res[slot] = "1m"`
    (so the trades print the v2 id) and `watcher_slots[slot] = meta` (`id, coin, tf,
    signal, th, sl, tp, on_at, real`). If the mode changed meanwhile or the write kept
    failing, every "on" line is rewritten as `refused ... NOT DONE`.
11. **Status line** (`last_candidates`): "N pass every rule on their own result file
    (M fail one, most often <reason>)", plus the at-once, stale, delisted, unreadable
    and daytime counts, each its own number (RCA-2026-09-30-C, RCA-2026-10-19-D).

### 3.5 The switch-off pass (`_off_pass`), step by step

Runs every `OFF_EVERY_S` = 3,600 s (1 hour), round the clock; stamped first so a pass
that raises is retried next hour, never every minute.

For every **watcher slot** (`settings["watcher_slots"]`):
1. Not in `strategy_coins` any more = the operator (or the delisted cleanup) switched
   it off: reported once a day, forgotten.
2. A real book the watcher did not arm: never touched.
3. Coin delisted: switched off at once whatever its numbers.
4. `_fresh_row`: pair file missing = the row is gone (switched off); present but empty
   or broken = kept and reported, checked next hour.
5. `_judged(slot, fresh, now, judge_days)`: the DEMO figure over the switch-off window
   (`rolling30.figure(window_ms=)`); falls back to the backtest's own window while the
   figure is not built. A row with no count for that window (`unmeasured`) is KEPT.
6. `watcher_policy.judge`: switches off when (a) the store no longer holds the row,
   (b) its TP/SL breaks the room's TP rule (`tp_fails`; since Oct 06, 2026), (c) it no
   longer pays 2:1 after fees on the fee the file holds now (an unread fee keeps it),
   or (d) its win rate over the judge window is under `off_winrate`. **Not re-checked
   on switch-off: `min_trades`, `max_sl`, `min_tp`** (see section 14).

For every **practice-only row the operator armed by hand** (`_hand_slots`; operator,
Sep 29, 2026, about #LLC76MPD at 89%: *"as i said it should be switched off, you
should follow my criteria"*): delisted = off; the room's TP rule fails = off (Oct 06,
2026: main ran 16 hand-picked rows whose stop equalled their target, e.g.
keltner_30m_sl2tp2 on GPNSTOCK); otherwise only rows armed from Backtest v2
(`strategy_res == "1m"`) are judged the same way as watcher slots. In preview each is
reported once a day.

Write: one `_write_settings` of every `_disarm` (the slot's coin removed from
`strategy_coins[key]` leaving `[]` never a missing key; `strategy_books` and
`watcher_slots` popped; `strategy_res` KEPT so later screens still print the v2 id,
RCA-2026-10-14-M). A switch-off that really happened starts the row's cooldown. **No
position is closed**: an open practice trade finishes by the runner's own TP/SL rule
(commit 7897c110).

Also every hour: `st["practice"] = _practice_now()` - each running slot's practice
record (`watcher_results.practice`: trades, wins, losses, pnl, losing streak, average
win and loss since the later of its switch-on and 30 days ago) plus a warning sentence
(`watcher_policy.warn`: a losing streak of `off_streak` = 4+, or after `judge_after` =
10 trades a loss or a win rate under its own break-even). **Shown, never obeyed.**

### 3.6 After each tick

`consider()` writes the decisions to `strategy_watcher.jsonl`, rings one bell
("Watcher <room>: N switched on, M switched off") when anything switched, prunes
cooling entries older than `cooldown_days` and "reported" marks not from today, and
writes back ONLY its own fields (`PASS_FIELDS`) onto the state file as it is now, so a
mode or rule changed during a pass survives. If a pass raised after deciding and the
settings are unchanged, its decisions are logged as `refused` ("nothing was written",
RCA-2026-10-05-H).

### 3.7 API and screen

| route | does |
|---|---|
| `GET /api/trade/watcher?page=&per=` (header `X-TA-Profile`) | `status()`: mode, live, live rules, window, why, last/next passes, running slots with practice record, cooling count, one page of decisions newest first (paged from the end of the log, `PER_PAGE` = 10, at most 100) |
| `POST /api/trade/watcher {"mode": "off"|"preview"|"act"}` | Smart Watcher box |
| `POST /api/trade/watcher {"live": true|false}` | "Watcher trades real money" box |
| `POST /api/trade/watcher {"cfg": {...}}` | change live rules (422 with the reason when refused); 409 for a skill room |

### 3.8 Data it reads and writes

Reads: the Backtest v2 index `~/.tradingagents/v2/rows.db` (`stores.V2.rows_db`), the
v2 pair files `~/.tradingagents/v2/rows/<COIN>-<tf>.json` (~6 MB each; only the rows
asked for are cached, `_MATCH_CACHE`), the rolling30 cache, the room's settings and
trade record, the exchange's contract list, the live order book. Writes: the room's
`auto_trade.json` (through `save_settings`, which also appends `deployments.jsonl`),
`runtime_specs.json`, `strategy_watcher.json/.jsonl`, notifications.

### 3.9 Guards and incidents

Tests: `test_the_strategy_watcher.py`, `test_watcher_candidates_are_fresh.py`,
`test_watcher_reads_practice_since_switch_on.py`, `test_a_watcher_key_reaches_the_runner.py`,
`test_strategy_keys_match_every_generated_block.py`, `test_the_watcher_panel_says_what_it_did.py`,
`test_the_watchers_decisions.py`, `test_watcher_pages_and_demo_all_time.py`,
`test_rooms_judge_on_15_days.py`, `test_rooms_judge_on_short_windows.py`,
`test_rooms_run_only_target_over_stop.py`, `test_two_to_one_after_fees.py`,
`test_delisted_coins_leave_every_room.py`, `test_every_profile_is_its_own_room.py`.
Incidents named in the code: RCA-2026-09-30-C (1,511 "meet the criteria" over 539
switched on), RCA-2026-10-01-A (not-ready wait), RCA-2026-10-01-B (judge on the
switch-off's number), RCA-2026-10-02-H (window words), RCA-2026-10-05-A and
RCA-2026-10-07-D (delisted SUPRA: 1,924 failures in 21 hours, 110 errors in two rooms),
RCA-2026-10-05-H (logged switch-offs never written), RCA-2026-10-08-A (log counter race
between rooms), RCA-2026-10-10-A (stale counted as unreadable), RCA-2026-10-10-P
(pre-Gate pass counted as today's), RCA-2026-10-14-M (lost v2 notes),
RCA-2026-10-19-D (status line counts).

### 3.10 Status

Code live and ticking every 60 s for every non-follower room, but **every such room is
retired**, so `consider()` returns "switched off" for all of them. Last real switch-on
passes: Nov 10-11, 2026; last switch-off passes Nov 11, 2026.

---

## 4. The target, stop and fee rules in one place

| rule | what it says | where it is enforced | since |
|---|---|---|---|
| **TP > SL (Backtest v2 list)** | a row is listed only when its target is strictly bigger than its stop (TP 5% / SL 5% is not; difference under 1e-9 is equal) | `backtest_report.target_over_stop`, inside `index_keeps` (the list, CSV, id lookup, rooms' search) | Oct 06, 2026 (operator: *"the goal is to have higher tp than sl"*); spec `2026-10-06-backtest-v2-target-over-stop-design.md` |
| **2:1 after fees (list)** | with the row's own round trip c: a win is TP - c, a loss SL + c, and the win must be at least 2 losses (`PAY_RATIO` = 2.0, slack 0.005). c = `rt_paid` (what its trades really paid, each at its own minute's book), else `cost_of_tp` (percent of the target), never a fee that cannot be read | `backtest_report.win_and_loss`, `pays_two_to_one`, inside `index_keeps` | Oct 16, 2026 (*"when i say 2:1 this means in 2 lose all fees are already included there"*) |
| **The pair files hold the same** | every write of a v2 pair file keeps only TP > SL AND 2:1 (flat only) | `backtest_report.store_keeps` in `market_sweep.save_pair_rows` | Oct 27, 2026 (*"then update it now"*); backup in `~/.tradingagents/v2/backup-before-2to1/` |
| **Room TP rule** | `tp_rule` one of `>`, `>=`, `=`, `<`, `any`; checked on switch-on AND switch-off, for watcher rows and the operator's own practice rows | `watcher_policy.tp_fails` in `passes_on` and `judge` | switch-off half Oct 06, 2026 (*"update it then"*) |
| **Room 2:1** | `min_pay` (2.0): switch-on fails an unread fee; switch-off leaves an unread fee alone | `watcher_policy.pay_fails` | Oct 16, 2026 |
| **Max SL** | no stop wider than `max_sl` (2% in every room but #BBE0A361 at 1%); also sent into the index query | `passes_on`, `_index_page(max_sl=)` | Sep 29, 2026 (*"okay do it"*) |
| **Min TP** | no target under `min_tp` (#BBE0A361: 2%) | `passes_on`, index query | Oct 01, 2026 |
| **Daytime fee check** | `(TP - fee) >= (SL + fee)` (1:1 after fees, weaker than 2:1) | `daytime_rule.pays_a_loss` | Oct 07, 2026 |
| **Forecast shapes** | `1.5x` (TP >= 1.5 x SL) and `2x` exist only in the research and Forecast v2; a room cannot run them | `forecast_rules.tp_ok`, `deployable` | Oct 01, 2026 |

Why 2:1 matters (CLAUDE.md rule 11): the cost is charged win or lose, so an equal
1.2% / 1.2% pair at $5 x 20x pays +$0.98 a win and -$1.62 a loss; break-even is
1.62 / 2.60 = 62.3%, never 50%. Six rooms lost $889.10 over 4,375 practice trades
(average win +$0.80, average loss -$1.04) before the 2:1 rule.

Guards: `tests/test_backtest_v2_keeps_target_over_stop.py`,
`tests/test_two_to_one_after_fees.py`, `tests/test_rooms_run_only_target_over_stop.py`.

---

## 5. The DEMO 30 DAYS figure (rolling30)

**What it is.** Each switched-on row's win rate over the last 30 days "up to the
minute" (operator, Sep 29, 2026: *"backtest last 30 days then include the websocket
trade ... i need the live winrate for past 30 days"*). It is the number printed in the
deployed grid's DEMO column and the number the switch-off judges.

**Where.** `tradingagents/rolling30.py`: `rebuild`, `refresh`, `figure`, `status`;
cache `~/.tradingagents/rolling30/<slot>.json` (`at.STATE_DIR / "rolling30"`).

**How it works.**
* Two sources joined at one moment, never overlapping: `[now - 30 days ... the
  backtest's last candle]` = the row's own backtest trades rebuilt by the engine that
  measured it (`backtest_strategy`, minute-exact for a v2 id) on candles cut at the
  row's last candle; `[last candle ... now]` = every practice exit of that slot from the
  room's trade record (read incrementally, `_PracticeExits`, last 31 days).
  Proved on #E2J3AJ6Z APHSTOCK 30m cf_obretest: 25 trades, 22 won, +$4.56, exactly the
  stored row, rebuilt in 3.5 s. A rebuild that differs from its stored row says
  `match: false`.
* `figure(slot, window_ms=)` returns wins, losses, trades, pnl, winrate (None with no
  trade), `from_backtest`, `from_practice`, `backtest_through_ms`. A 15-day or 1-4 day
  room asks a shorter window.
* `refresh()` (API thread `rolling30`, every 600 s): walks every slot of every
  non-follower room pair by pair, rebuilding only slots whose pair watermark moved
  (read from the file's tail, never a full parse: a full-parse version held 72% of the
  API's time after a restart), 0.3 s between rebuilds. Then up to `ORPHANS_PER_PASS` =
  20 figures of switched-OFF rows (used by Forecast's reality check) not written for
  more than `ORPHAN_DAYS` = 7 days are skipped; a figure is "settled" once it reaches
  back to the last time its strategy was switched on (RCA-2026-10-14-B).
* Never under pytest.

Guards: `tests/test_the_demo_column_reads_the_last_30_days.py`,
`tests/test_a_deployed_row_is_always_measured.py`.

Status: live code; with no slots switched on anywhere it only maintains orphans.

---

## 6. The daytime rule

**What it is.** A trial room rule (Oct 07, 2026, on #4FC03172): only switch on what
kept winning in hours the room can actually trade, and never open a stock or US-ETF
token outside New York market hours. The operator: *"so what do you think is the
correct, because its seems like i cannot rely on winrate for past 30 days"*, then
*"yes"*. Measured before building over 20,604 saved Backtest v2 trade lists (picks on
16 days, Sep 17 - Oct 02, 2026, each followed 3 days): today's rule 14,010 bets, 53.4%
won, -$672.37; the daytime rule 1,655 bets, 60.1% won, +$394.82, green 16 of 16 days.
Spec `docs/superpowers/specs/2026-10-07-daytime-rule-design.md`.

**Where.** `tradingagents/daytime_rule.py` (`enabled`, `screen`, `list_checks`,
`pays_a_loss`, `us_hours`, `in_market_hours`); used by `strategy_watcher._on_pass`, the
runner's `auto_trader._daytime_closed`, and Backtest a room (`room_replay._daytime_masks`).

**The rule** (on top of the room's own line, flag `daytime_rule: {"since": epoch}` in
the room's settings):
1. `(TP - fee) >= (SL + fee)`, fee = the row's `rt`, else `cost_of_tp x TP / 100`;
   unknown fee fails.
2. For a stock or US-ETF token (`us_hours`: the exchange's own list, else the
   `US_ETFS` fallback of 24 tickers; NAS100, SPX500, US30 are NOT here), its trades
   ENTERED Mon-Fri 9:30am-4:00pm New York over the list's 30 days must number >=
   `MIN_DAYTIME_TRADES` = 20 and win >= the line.
3. Over the last `RECENT_DAYS` = 7 days of its list (daytime-only for a stock), >=
   `MIN_RECENT_TRADES` = 5 trades and win >= the line.
A row with no list, or a list ending more than a day before its own last bar, is
"unread": never switched on, never switched off by this rule. The runner refuses a
stock/ETF entry outside market hours and writes an hourly `market_closed` row.
No holiday calendar.

Guard: `tests/test_daytime_rule.py`. Status: flag still in #4FC03172's settings (since
Oct 07, 2026 5:14am) but the room is off; no live room uses it.

---

## 7. Room analytics

### 7.1 Room numbers and Forecast v1 (`room_stats.py`, `room_forecasts.py`)

**What.** The first Forecast page (Oct 01, 2026, *"Build ALL 15 Forecast features"*):
every room's practice numbers worked out in ONE read-only module, and saved forecasts
of "which room is most likely to make money in the next 30 days". The page
`/forecast` is off the menu; its parts now live under the merged Forecast page
(`/forecast-v2`, `RoomForecasts.tsx`).

**room_stats definitions** (`tradingagents/room_stats.py`): a practice trade = an exit
row with `dry_run`; a win = `pnl_est > 0`; break-even = average loss / (average win +
average loss), only with >= `BREAKEVEN_MIN` = 20 wins and 20 losses; worst losing run =
the biggest sum of losses in a row in exit order; cost per trade = (price move x size) -
pnl_est (size = margin x leverage from the matching enter row); market hours = each
stock coin's OWN market (`MARKETS`, `LISTED_IN`: New York, Tokyo, etc.); "too early" =
under `TOO_EARLY_TRADES` = 100 closed trades or `TOO_EARLY_DAYS` = 7 days. Badges
(notes, never switches): `ready` for real money needs 200 trades (`READY_TRADES`), 14
days, a win rate above break-even and a losing run no worse than research; `turn_off`
after `OFF_TRADES` = 200 trades still under break-even; `alarms` for a losing run worse
than research, more open than research ever had, or under half the research's profit
a trade after 30 trades. `verdict()`: the best profit a trade among rooms past "too
early" that beat their own break-even, else "too early" or "none proven". Trade
records are read incrementally (17 MB files).

**room_forecasts** (`tradingagents/room_forecasts.py`): one append-only file
`~/.tradingagents/room_forecasts.jsonl` (45 lines on Dec 14, 2026, last Dec 03, 2026);
`add()` refuses NaN, unknown rooms and wrong shapes; `make()` builds one from
room_stats; `daily_tick()` (API supervisor) makes an automatic one once a day after the
daily GitHub update is collected (`auto_due`, retry 30 min); the button
`POST /api/forecasts/new`; `GET /api/forecasts?page=` lists them ten a page with what
each pick really did since (`room_stats.check`). CLI: `python -m
tradingagents.room_forecasts add <file.json>`. Prompts read from
`docs/FORECAST-PROMPTS.md` (`prompts()`), so tab and document never differ.
`GET /api/forecasts/live` serves every room's numbers from a background copy.

Guard: `tests/test_room_forecast_features.py`.

### 7.2 Backtest a room

Two implementations; both refuse a room not in `profiles.shown()` - so **both refuse
every room today**.

**(a) The compare (`room_backtest.py`, Oct 02, 2026)** - *"i want ability to backtest
room in forecast v1, i want option to filter date range"*. For every strategy switched
on in the room NOW: its rolling30-rebuilt backtest trades vs the room's practice trades
that closed in the range, matched by entry bar (practice records the signal candle,
the backtest the bar after). Each unmatched backtest trade gets a reason from the
practice record (`REASONS`: gate_blocked "fees too high for the target", coin_busy "the
coin already had its 4 trades open", chase_skip, stale_skip, capital_blocked, blocked,
plus `gate_blocked_quiet` for a cost refusal in the hour before - the check writes once
an hour). Sorts `gap|practice|backtest|different`. Route `GET
/api/forecasts/room-backtest?room=&from_s=&to_s=&sort=&page=` (10 a page). Guard
`tests/test_backtest_a_room.py`.

**(b) The replay (`room_replay.py`, Oct 02-05, 2026)** - *"backtest room should like
backtest for the room strategy example / what strategies did switched on and off for
Sept 3, 4, 5"*. Spec `docs/superpowers/specs/2026-10-02-room-replay-design.md`.
1. Candidates: every v2 row that could EVER pass the room's line in the span
   (`candidate_sql`: TP vs SL by the room's rule, stop cap, cost under the live block
   line of 50% of the target, flat, minute-exact, enough trades and wins; floor
   `auto_floor` = the room's line less `FLOOR_BELOW` = 10), plus every strategy the
   room's own watcher switched on (`room_picks`); estimated first from 60 random pairs
   (`estimate`), refused above `MAX_LISTS` = 250,000 lists.
2. Trade lists: each candidate's own Backtest v2 list (`market_sweep.trades_for(...,
   store=V2)`, the list the operator sees when clicking that id), cached per id under
   `~/.tradingagents/v2/room_replay/` and rebuilt only when its inputs or engine files
   change; built per coin in worker processes sized to free memory (500 MB each, 1.5 GB
   headroom, at most 8); minutes brought up to the range end first (`refresh_prices`).
3. Replay: `watcher_replay.simulate` with the room's own rules (`rules_for` ->
   `strategy_watcher.cfg_of`) on the LIVE timing (`live_schedule`: switch-off every
   hour, switch-on when `_on_due` says).
4. From the room's first switch-on, its own switches (`room_follow`, Oct 05, 2026), its
   runner's downtime (`room_down`, gaps over 10 min), its refusals (`_room_refusals`),
   the daytime masks, the one-direction coin rule (`same_side=True`) and never letting
   a model refuse a candle the room really entered (`trades_for(took=)`).
5. Practice: every practice trade the room closed in the range, reconciled trade by
   trade (`_reconcile`, reasons `not_candidate`, `replay_off`, `no_backtest_trade`,
   `closed_outside`, ...).
6. Saved per range under `~/.tradingagents/v2/room_replay/<room>/`; one replay at a time
   by a run LOCK (`lock_held`), waiting up to 45 min for the v2 table and for disk jobs.

No look-ahead: a trade is known at the end of the minute it closed. The page's first
note is the hindsight warning (Oct 03, 2026, #6B08FF64 Sep 01 - Oct 02: replay
+$6,947.20, the room's real practice -$13.24). Route `GET /api/rooms/replay?room=&
from_day=&to_day=&view=days|events|slots|trades|practice|reconcile&page=&day=&id=`.
An id of a kept Room strategy (not a room) is answered from its daily re-test instead
(`test_backtest_a_room_takes_a_rule_set_id.py`). Guards:
`test_backtest_a_room_replays_its_rules.py`, `test_room_replay_settles_by_the_minute.py`.

### 7.3 Room errors (`room_errors.py`)

Auto Trade -> Errors -> Deployed Tabs (Oct 01, 2026). Reads each SHOWN room's
`auto_trade.log` once (at most the last `FIRST_READ_BYTES` = 64 MB) then only appended
bytes; `runner_start` rows after the first count as restarts; a gap over `QUIET_S` = 10
min between two scans is "went quiet". Errors: rate_limit ("too many requests", code
510 / HTTP 429), book_unreadable, no_price, cycle_failed, exception, venue_error,
other_error, restart, quiet, watcher. Safety refusals counted beside them, never listed:
cost_gate, chase, stale, two_timeframes (#4FC03172 wrote 26,613 cost refusals in its
first 14 hours beside three real rate-limit errors). Grouped by room + kind + message
without numbers, paged 25 on the server. Route `GET /api/errors/rooms?room=&kind=&
hours=&page=`; screen `webapp/src/components/errors/DeployedTabsErrors.tsx`. Guard
`tests/test_the_errors_tab_shows_each_rooms_errors.py`. Today it has no shown room to
read.

### 7.4 Deploy history (`local_history.py`)

Append-only `deployments.jsonl` per room (`_deploy_log`: main
`~/.tradingagents/deployments.jsonl`, rooms in their folder), written by
`auto_trader.save_settings`. Fields: changed_at, strategy_key, symbol, action,
timeframe, signal, threshold, tp, sl, sizing, books, base_margin, ladder_step,
row_code, prev_json, note; identical re-saves collapse by hash. `armed_since`,
`deployed_at` (falls back to settings backups) feed the DEPLOYED column, Backtest a
room and the reality check; `_sig_of(key)` is THE way to read a signal name out of a
strategy key. Guard `tests/test_the_deployed_date_is_filled_in.py`.

### 7.5 Pending ledger (`pending_ledger.py`)

Not a room feature, but listed in this area: "PENDING = what BROKE". Files
`~/.tradingagents/pending_<kind>.json` for kinds candles, backtest, candles_v2. A pair
goes on the books when a run TRIED it and FAILED (`record`) and comes off only when it
succeeds (`clear`); RESOLVE retries exactly those. Written by db_jobs, cloud_sweep,
backtest_report, backtest_logs. Guards `test_pending_ledger.py`,
`test_pending_count_reflects_the_run.py`, `test_resolve_pending_*.py`.

### 7.6 Portfolio replay (`portfolio_replay.py`)

Sep 23, 2026 (*"i want forecast to be 10/10"*, after 80 rows read 97.3% in Backtest v2,
72.0% demo, 57.1% live). Replays EVERY deployed row of the current room together as ONE
account through the runner's gates: the cost gate on the ledger's own book readings at
each signal (else the saved reading; 50%+ of the target refuses), one coin / N slices,
opposite side refused, entry at the next bar's open, minute-by-minute exits (both prices
in a minute = the loss, `unclear`), funding, the book's own sizing plus a flat twin -
beside what the practice book actually did (`demo_actual`). Names what it does not model
(stale and chase guards, fill slippage, capital ceiling, manual closes). Route
`GET /api/v2/portfolio?book=demo|live&fresh=` (cached 120 s per room). Measured on the
operator's own Sep 04-23, 2026 record: the runner refused 18,450 signals and took 169
(17,657 for cost). Read-only.

---

## 8. The research behind the rooms

### 8.1 Watcher replay (`watcher_replay.py`)

Sep 28, 2026 (*"Lets say i deployed this on sept 1 / What is my pnl overall"*). A pure
day-by-day simulation of the watcher using the SAME `watcher_policy.pick` and `judge`.
No look-ahead: at check D a combination's figures are the trades that CLOSED in
[D - 30 days, D). A switched-on row earns the trades its walk ENTERED while on; one open
at switch-off finishes normally; profit is booked on the close day. Days are local
calendar days. `cap_per_coin(slots, n, same_side=)` applies the runner's 4 open trades
per coin, first come first served. `live_schedule` reproduces the live timing.
GitHub: `.github/workflows/replay.yml` -> `.github/scripts/replay_shard.py` (per claimed
coin and timeframe: the frame's candles from 30 days before the first check plus 300
warm-up bars, the same costs, signals and fused walk as the market grid, every exit
settled by the minute since Oct 21, 2026; only combinations that could ever pass the
`write_rule` are written). Guard `tests/test_the_watcher_replay.py`.

### 8.2 Watcher research (`watcher_research.py`)

Sep 28, 2026 (*"maybe my criteria is not optimized can you research whats the best
criteria for promotion and demotion"*). Every rule set replayed twice: TRAIN (checks
Jul 01 - Aug 31, 2026, trades closed after Aug 31 cut away) and TEST (from Sep 01, 2026,
starting flat); ranked on TRAIN, "best on TEST" printed but labelled hindsight. One
implementation (`simulate`), plus the fast raw path `raw_fast` (numpy over checks x
books, held equal to simulate by a test; applies TP shape, stop cap, target floor and
`_pay_ok` 2:1 before the walk). GitHub: `research.yml` -> `research_shard.py`.

| grid | size | dials |
|---|---|---|
| `grid()` | 4,608 | on 80/85/90/95, off gap 0/5/10, trades 15/20/30, TP `>`/`>=`, window 14/30, rank winrate/profit, per coin 1/3, new a day 5/20, cooldown 0/7, live streak 0/3, stop 2% |
| `scenarios()` (the 100) | 100 | on 60/70/80/90/95 x trades 10/20/30/40/50 x shape (TP > SL or any, 2% cap or none) - Sep 29, 2026 |
| `scenarios2()` | 120 | on 70-95, trades 20-50, TP `<`/`>`/any, cap 2/none |
| `scenarios3()` (raw) | 144 | on 70-95, trades 20-50, TP `>`/`<`/any, cap 2/none |
| `scenarios4()` (raw) | 84 | window 15/30, on 50-90, trades 10/20/30, cap 2/none |
| `scenarios5()` (raw, round five) | 144 | window 15/30 x on 50..90 (9) x trades 10/20/30/50 x cap 2/none - the table the Sep 30 rooms came from (4,585,414 strategies, ~734M trades) |
| `scenarios6()` (raw, every shape) | 8,064 | window 7/15/30 x on 40..90 (6) x trades 1/3/5/10/20/30/50 x TP any/`>`/`=`/`<` x cap none/1/2/3 x min TP none/1/2/3; needs replay `wr=40,trades=1,tp=any,windows=7|15|30` (`SCENARIOS6_WRITE`) |

`CURRENT` is main's rules (90/90/20/`>`/30 days/3 per coin/20 a day/7-day cooldown/100
slots/2% cap); `RAW` adds raw, no limits, `coin_slices` 4. Rule: a replay must be
written no stricter than the loosest rule set measured on it (RCA-2026-09-29-F).
CLI: `python -m tradingagents.watcher_research <result-name> <folder> [<folder> ...]`,
output `~/.tradingagents/replay/`. Guard `tests/test_watcher_research.py`. Status:
research only.

---

## 9. Forecast v2

### 9.1 What it is and what it predicts

The operator, Oct 01, 2026: *"when i say forecast, i mean you should be predicting
what's the best combination of criteria to be using for deployed rooms, based on
overall backtest results"*, *"you are seeing a coin is winning 9 streak then inform me
that specific coin"*, then *"okay run that prompt and create Forecast v2"*. Full
account, build prompt and first results: `docs/FORECAST-V2.md`.

It answers three things, all as NOTES (nothing switches a room, a watcher rule or real
money):
1. **Best room rules this month**: for every rule set (576 base + options), what it
   made in each past complete month in a day-by-day no-look-ahead walk, the typical
   (median) month as "this month", the range, the same after the reality check, how
   often it beat random picks, the money it needs (most trades open at once x $5), and
   whether a room can run it today.
2. **Streaks**: which coins (practice, per room and coin) and which stored strategies
   (backtest) are on a run of wins (default 9) or losses (default 5) right now, and what
   followed past runs that long (next trade won how often, next 10 trades made what).
3. **Bells**: a practice streak first reaching 9 wins or 5 losses (at most one bell an
   hour, 12 named), a room under its predicted worst case by today (once a room a
   month), and one daily summary.

The page (`/forecast-v2`, "Forecast" in the menu; `ForecastV2.tsx` +
`RoomForecasts.tsx`) reads top to bottom: Backtest a room, Room strategies, Streaks,
Best room rules this month, Prompts. Removed: Coins to avoid and the banner/on-off box
(Oct 07, 2026), Where the money goes, What-if and This month so far (Oct 08, 2026). Every
list pages TEN at a time on the server (`forecast_v2_api.PER_PAGE`), one pager
component (`components/common/PageButtons`).

### 9.2 The rule sets (`forecast_rules.py`)

**Base grid** (`BASE`, `base_grid()`, asserted 576): window 15/30 days x on/off line
70/75/80/85/90/95% x trades 20/30/40/50 x TP rule `>` / `1.5x` / `2x` / `any` x stop
cap 1/1.5/2%. Every set is raw, switch-off line = switch-on line, `coin_slices` 4, and
the watcher's `DEFAULTS` for the rest (so `min_pay` 2.0).

**Options** (`OPTIONS`, 21), tested ONE AT A TIME on the 20 best base sets
(`TOP_FOR_OPTIONS`) and the rooms' own rules - never combined:

| option | words |
|---|---|
| `skip_jp` | Japanese stocks skipped |
| `own_market` | stocks only while their own market is open |
| `max_cost` 5 / 10 / 15 | cost at most 5, 10, 15% of the target (the replay already holds every strategy under 20%) |
| `only_tf` 15m / 30m / 1h / 4h / 1d | one timeframe only |
| `skip_families` | the 5 worst signal families (from practice) skipped |
| `kind` crypto / stocks | crypto only / stocks only |
| `no_ny_morning` | no new trades 9am to noon New York |
| `day_loss` 10 / 20 / 40 | no new trades that day after losing that much (realized) |
| `stop_vs_move` | no stop smaller than the coin's median 15-minute high-low over 30 days |
| `coin_slices` 1 / 2 / 3 | at most 1, 2, 3 trades per coin |

`skip_coins` is retired (Oct 07, 2026) but kept as a label and id key so old sets keep
their ids. `rule_id(cfg)` hashes `ID_KEYS` (window, on, off, trades, TP rule, stop cap,
coin_slices, every option key, min_tp, judge_days only when it differs from the window,
min_pay only when not 2.0). `encode`/`decode` turn a set into `30:90:90:40:>:2[:j30]`
for a workflow input; `encode_rooms` makes `ID=...;ID=...`. `deployable(cfg)`: a room
can run it only with no option, a TP rule a room knows (not `1.5x`/`2x`), a measured
window, `min_pay` >= 2 and 4 trades per coin.

### 9.3 The daily chain (`forecast_v2_daily.py`)

One step per supervisor tick (the API's 30-second loop starts `forecast_v2_daily.tick`
in its own thread `forecast-v2-chain`, and `forecast_v2_api.live_refresh` in
`forecast-v2-live`). State in `~/.tradingagents/forecast_v2/state.json`. **Always on**
(`is_on()` returns True; operator Oct 07, 2026). Never under pytest.

| phase | what happens |
|---|---|
| idle / done | `due()`: one chain STARTED per local day; due once the day's GitHub backtest update (`room_forecasts._update`) went out, is newer than the last one used, and every one of its runs is collected on this PC |
| start | `_dispatch_replays`: every usable GitHub account (`cloud_sweep.usable_fleets`, origin first) gets its pile of the market's coins (`split_coins`, round robin); the deal is saved BEFORE the first dispatch; each fork synced (`sync_fleet`); `replay.yml` with `shards=20, timeframes=15m,30m,1h,4h,1d, start=<1st of the month 3 months back> (MONTHS_BACK = 3), base=5, groups=all, write_rule="wr=70,trades=20,tp=any,windows=15|30"` (`WRITE_RULE`: the loosest base set, every shape). An account refusing twice is left out and its coins named; all refusing = the day given up |
| replay | polled at most every `POLL_S` = 120 s. A run red on EVERY machine (or green but measured 0 coins, RCA-2026-10-10-R) is started again once (`STAGE_RETRIES` = 1), then that account is dropped and named. Some red machines = used, named as missing. Then the common end from every account's `replay-report-*` artifacts; dispatch base |
| base | `forecast.yml stage=base` on each account over ITS OWN replay run (`source_run`, a run reads only its own repo's artifacts), with `end_ms`, `start`, `rooms` (every non-retired, non-follower room's rules, `room_rules()`), `families` (the 5 worst signal families in practice, `skip_families`). Then download, `run_merge(base, keep=False)`, take the 20 best base sets plus the rooms' rules as `bases`, dispatch options |
| options | `forecast.yml stage=options bases=...`; download, `run_merge(base, options, keep=True)` over the machines the two stages share; phase `done`; one bell (`bell`) |

A failure is named in the state and on the page (*"the base step failed at ... - tried
again after 30 minutes"*, `RETRY_S` = 1,800 s); a step that then succeeds clears it. A
dispatch's attempt is saved before the dispatch and a retry adopts a run GitHub listed
late (found by its `run-name` title, `find_run`/`same_title`), so the same run is never
started twice. Downloads are kept for the last `KEEP_RUNS` = 3 runs in
`~/.tradingagents/forecast_v2/runs/<id>/`.

GitHub workflows (all set `TA_VENUE: gate`):

| workflow | inputs | machine job | timeout |
|---|---|---|---|
| `replay.yml` | shards, timeframes, coin_list, start, base, groups, write_rule | `.github/scripts/replay_shard.py`; uploads `replay-<N>` and `replay-report-<N>` | 350 min |
| `forecast.yml` | source_run, shards, end_ms, start, stage (base/options/custom), bases, rooms, families, custom (the 10-input maximum) | `.github/scripts/forecast_shard.py`; uploads `forecast-<N>.npz/.json` | 300 min |
| `research.yml` | source_run, shards (or a list), end_ms, scenarios (5, 6 or `file:research/p4/<name>.json`), chunks, output (full/daily), source_repo | `.github/scripts/research_shard.py` | 350 min |

### 9.4 What each GitHub machine does (`forecast_shard.py`)

A replay shard holds WHOLE coins, and a raw rule set links strategies only through the
per-coin limit, so each machine replays its own coins for every rule set and hands back
its CLOSED TRADES. Per rule set: `forecast_rules.row_mask` (shape and row options),
`watcher_research.raw_fast` (the one walk), the trade options (`trade_keep`), the runner's
open trades per coin (`watcher_replay.cap_per_coin`) and the daily loss limit
(`forecast_rules.day_loss`), in that order. Plus:
* `beat_random`: `DRAWS` = 100 draws in which each switched-on strategy is swapped for a
  random strategy of the same shape trading at the same check, over the same on/off
  stretch;
* base stage: every strategy's streak at the data's end (runs of 5+, `STREAK_FLOOR`),
  what followed past runs of 1..30 (`FOLLOW_K`), and the rooms' rules split by
  timeframe, family, kind, hour, stop speed over the last 30 days.
Output arrays: entry/exit as int32 minutes from Jan 01, 2026 UTC, profit float32.

### 9.5 The merge and the numbers (`forecast_v2_merge.py`, `forecast_v2.py`)

`python -m tradingagents.forecast_v2_merge <base dir> [<options dir>] [--runs JSON]
[--keep]`, run by the chain as its OWN PROCESS (adding up streaks peaks over 1 GB).
Account i's machine k is numbered i*100 + k (`ACCOUNT_STEP`). Every figure is worked
out from the SUM of the machines' trades, never added from per-machine figures.

* **Months**: profit by the local month each trade closed; "complete" once the data
  reaches its last day. **Prediction** = median of the complete months, low/high,
  median trades; "thin" under `THIN_MONTHS` = 3.
* **Reality check** (`forecast_v2.reality`, from the practice half): for every stretch a
  row was switched on in a room, up to the end of its rolling30-rebuilt backtest, the
  backtest's trades that OPENED in it (capped by the runner's 4-a-coin rule) against the
  practice trades that opened in it. `took` = practice trades / backtest trades; `gap` =
  backtest profit a trade - practice profit a trade. A prediction P over T trades becomes
  `took x (P - gap x T)` (`corrected`), exact on the window measured. Oct 01, 2026:
  took 0.18, gap 0.22.
* **Beat random**: compared PER TRADE (random picks are not held to the per-coin or loss
  limits, so totals mislead); under `LUCK_LINE` = 80 in 100 the page says "could be luck".
* **Break-even** = average loss / (average win + average loss) of the set's own trades.
* **Rank** (`rank_key`): the WORST complete month after the reality check first, then the
  typical month - never the best.
* **by_day** (for the rooms' own sets): the running profit at the end of each day of every
  past complete month, so "by today" is measured, never a month divided by its days
  (RCA-2026-10-01-J).
* **Streak arrays** `streaks.npz`: every strategy on a run of 5+, coded columns (689,474
  rows were 287 MB as text).
* Writes `latest.json` and `streaks.npz` (each swapped whole, `forecast_v2.publish` /
  `replace_retry`, retried 3 s while the page reads), and with `--keep` the month's FIRST
  prediction to `predictions.jsonl` (never overwritten; only the final merge keeps,
  RCA-2026-10-01-K).

**Practice half** (`forecast_v2.live`, refreshed every 30 s in a background thread,
`forecast_v2_api.live_refresh`, `LIVE_FRESH_S` = 30): for every room in `profiles.ids()`,
its trade record, open trades, `watcher_slots`, deploy log and rolling30 figures ->
streaks per room and coin (`WIN_N` 9, `LOSS_M` 5, `THIN` 30), signal families, the
reality check, each room's month so far.

### 9.6 API

| route | answers |
|---|---|
| `GET /api/forecast-v2` | `summary()`: everything but the lists (503 with a sentence when not ready) |
| `GET /api/forecast-v2/streaks?source=practice|backtest&kind=win|loss&min=&page=` | one streak list, longest first, 10 a page, with what followed |
| `GET /api/forecast-v2/rules?sort=&page=&base=&deployable=&min_beat=&tp_rule=&window=&max_sl=&q=` | the rule sets, sorted (`SORTS`, default rank), filtered and paged on the server |
| `GET /api/forecasts/room-strategies`, `/room-strategies/trades`, `/room-backtest`, `/api/rooms/replay`, `/api/forecasts`, `/live`, `POST /new` | the sections it shares with the first Forecast (sections 7 and 10) |

### 9.7 Files

`~/.tradingagents/forecast_v2/`: `latest.json` (1.3 MB on Dec 03, 2026), `streaks.npz`,
`predictions.jsonl`, `state.json`, `alarms.json`, `streak_bells.json`, `merge.log`,
`runs/<id>/`. (Several stray `*.tmp` files from interrupted swaps sit beside them.)

### 9.8 Results

* **First research data (Oct 01, 2026)**: replay 36763426504, 4,585,414 strategies, 731,552,633
  trades, Jul 01 - Sep 30, 2026; best of 1,148 #A8CD8C72 (70% wins, 50+ trades in 30
  days, TP at least 1.5x SL, stop 1% or tighter, no stop smaller than the normal
  15-minute move) about +$92.17 a month after the reality check; not runnable by a room.
* **First automatic day (Oct 01, 2026, 7:25-8:54pm)**: 695,845 strategies, 162,910,671
  trades; best runnable #CFABDC2A (90% wins, 30+ trades in 30 days, any TP, stop 1.5% or
  tighter) about +$105.84 a month.
* **Latest finished day: made Dec 03, 2026 2:28pm**, data Sep 01 - Dec 03, 2026 7:00am, 60
  of 60 machines on three accounts, **190 strategies and 30,572 trades** in the replay,
  996 rule sets (576 base + 420 options), reality check took 0.8451 / gap -0.0797, no
  room rules (every room off). Rank 1 #1A61DF6E "70% wins, 20+ trades in 15 days, TP
  wider than SL, stop 1.5% or tighter, stocks only while their own market is open":
  typical month +$2.14 (+$1.71 to +$30.75), +$6.59 after the reality check, 266 trades
  +$32.68 in all, **beat random only 41 of 100** (could be luck), not runnable by a room.
  Best runnable: #A45C11D9 (70%, 20+ trades in 15 days, any TP, stop 1.5% or tighter),
  rank 24, typical +$0.46 (-$1.74 to +$28.66). Streaks: 33 strategies on a run of 5+, all
  losing.
* **Today (Dec 14, 2026)**: a new chain started 9:29am, replay runs 49309372970,
  49309405776 and 49309436674 waiting in GitHub's queue. No chain finished between
  Dec 03 and Dec 14.

Guards: `tests/test_forecast_v2.py` (one timeline; the three-account chain),
`tests/test_forecast_pages_like_auto_trade.py`, `tests/test_the_forecast_pages_ten_rows.py`,
`tests/test_ci_scripts_use_names_that_exist.py`. Incidents: RCA-2026-10-01-J (divided
month), -K (base-only merge kept a prediction), -L (publish swap / dispatch saved first),
RCA-2026-10-10-R (replay measured 0 coins).

Status: **live, runs by itself every day**; predicts for rule sets only, since no room is
on.

---

## 10. Room strategies (prompt 4) and its daily re-test

### 10.1 Prompt 4: finding winners (`room_strategies.py`)

The operator, Oct 02, 2026: *"when i run the prompt #4 its up to you what kind of
combination you want ... look for all kinds of combination then add it in room
strategy"*. Steps (docs/FORECAST-PROMPTS.md, prompt 4):
1. Data: a replay written at `SCENARIOS6_WRITE` (`wr=40,trades=1,tp=any,windows=7|15|30`).
2. Round 1 (`round1`): grid 6, Forecast v2's base grid, the rooms' rules and every kept
   winner (8,568 rule sets on the first run), as `research/p4/<name>.json`, measured by
   `research.yml scenarios=file:...` on every account (`dispatch`, shards dealt by size,
   slices raised until each account has 20 jobs, `MACHINES_PER_ACCOUNT`).
3. New rounds (`neighbours`): one step on every dial (`DIALS` = window 7/15/30, line
   40..95 by 5, trades 1/3/5/10/20/30/40/50, shape any/`>`/`1.5x`/`2x`/`=`/`<`, stop cap
   none/1/1.5/2/3, target floor none/1/2/3) around the `TOP` = 20 best, never a set
   already tried; until a round beats nothing kept, or `MAX_ROUNDS` = 5.
4. Winner (`is_winner`): money after the reality check in EVERY complete month AND in the
   newest 15 days; ranked by the worst complete month, then the worst 15-day stretch.
5. Keep (`keep`): append-only, never deleted, newest line per id wins, with the day and
   run that found it: `room_strategies.jsonl` in `room_strategies._home()` =
   `market_sweep.HOME / "forecast_v2"` = `~/.tradingagents/backtest/forecast_v2/` on this
   PC (not `~/.tradingagents/forecast_v2/` as the docstring and CLAUDE.md say). `finish`
   rewrites `research/p4/kept.json` - commit and push it, the daily re-test reads it
   from `origin/main`.

Kept today: **1,008** rule sets (windows: 483 on 30 days, 327 on 15, 198 on 7; shapes:
276 `>`, 223 `1.5x`, 196 any, 144 `2x`, 99 `=`, 70 `<`). First run (Oct 02, 2026):
replay 37007971331, 23,494,320 combinations, 3,139,117,865 trades; round 1 took 2 h 13
min; 662 kept. RCA-2026-10-02-E/F.

### 10.2 The daily re-test (`room_strategies_daily.py`)

Oct 07, 2026 (*"what do you mean saved strategy? it should be updated everyday justd
like the backtest"*). One step per supervisor tick in thread `room-strategies-retest`;
state `~/.tradingagents/backtest/forecast_v2/retest_state.json`.
* Due once a local day at or after `DUE_HOUR` = 1am (or at once if yesterday was missed).
* `replay.yml` on every account, coins dealt like Forecast v2, from `FIRST_CHECK` =
  Jul 01, 2026, `GROUPS` = classic,preset, written by `write_rule_for(kept)` = the
  loosest kept rule (today `wr=60,trades=20,tp=any,windows=7|15|30`).
* `research.yml` over each account's own replay with
  `scenarios=file:research/p4/kept.json`, `output=full`.
* Merge in its own process: every account's share checked WHOLE (`check_complete`) or
  nothing is published ("never half a market"); every kept rule set measured into
  `room_strategies_now.npz`, swapped in whole; `kept()` lays it over the never-delete
  store (only newer numbers replace a winner's trades and months).
* `RETRIES` = 1 per red stage, `POLL_S` 120 s, `RETRY_S` 30 min, a day older than
  `STALE_S` = 20 h is given up.

The Room strategies table (`GET /api/forecasts/room-strategies?from_day=&to_day=&
min_winrate=&min_profit=&window=&deployable=&find=&sort=&page=&rule_wr_min=&
rule_wr_max=`) re-measures every kept winner over exactly the chosen dates from its own
trades (those that CLOSED in the dates), filtered, sorted and paged 10 on the server; a
click lists that rule set's trades with a running total (`/trades`, CSV export up to
100,000 trades).

**Latest re-test**: made Dec 03, 2026 2:51pm, data to Dec 03, 2026 11:00am (trade span
Jul 04 - Dec 02, 2026); 1,008 re-tested. Over Sep 03 - Dec 02, 2026 only **23 of 1,008**
rule sets made a trade; the best was #83007877 (70% wins, 20+ trades in 15 days, any TP,
stop 1% or tighter, target 3% or wider): 42 trades, 28.6% won, +$1.88. Over the last 30
days the best was +$1.45 over 2 trades. A new re-test started Dec 14, 2026 9:31am.

Guards: `tests/test_prompt4_room_strategies.py`, `tests/test_room_strategies_retest_daily.py`,
`tests/test_room_strategies_no_trade_label.py`, `tests/test_room_strategies_rule_winrate_between.py`,
`tests/test_winning_room_strategy.py`. Status: live, daily.

---

## 11. The forecast prompts

`docs/FORECAST-PROMPTS.md` holds the prompts the page shows with copy buttons
(`room_forecasts.prompts()` reads the file):
1. **Make a new forecast** - which room is most likely to make money in the next 30 days,
   measured per room, saved with `python -m tradingagents.room_forecasts add <file>`.
2. **Look across every saved forecast** - grade old picks against what happened.
3. **Find the best room rules (every shape)** - grid 6 (8,064 rule sets) on a loose replay:
   `gh workflow run replay.yml -f shards=40 -f start=2026-07-01 -f groups=classic,preset
   -f write_rule="wr=40,trades=1,tp=any,windows=7|15|30"`, then `research.yml
   scenarios=6 chunks=4`.
4. **Find new winning room strategies and keep them** - section 10.1.

The `winning_room_strategy` skill reads the Room strategies table for a date range.

---

## 12. Commands

```
# rooms
python -c "from tradingagents import profiles; print(profiles.shown(), profiles.history_rooms())"
python -c "from tradingagents import profiles, strategy_watcher as sw
with profiles.using('4FC03172'): print(sw.status())"
python -c "from tradingagents import profiles, strategy_watcher as sw
with profiles.using('<ID>'): print(sw.retire_room())"          # off: watcher off + practice rows off
python -m tradingagents.v4_rooms retire_others                   # Nov 10, 2026 step

# Forecast v2
python -m tradingagents.forecast_v2_merge <base dir> [<options dir>] [--runs JSON] [--keep]
gh workflow run forecast.yml --repo <owner>/analyzer-x -f source_run=<replay run> -f end_ms=<ms> \
   -f start=YYYY-MM-DD -f stage=base -f rooms="<ID=w:on:off:trades:tp:cap;...>" -f families=<list>

# research
python -m tradingagents.watcher_research <result-name> <folder> [<folder> ...]
python -m tradingagents.room_strategies round1 round1
python -m tradingagents.room_strategies dispatch research/p4/round1.json daily 4 <replay> <replay repo> <end ms>
python -m tradingagents.room_strategies fetch <folder on G:> <repo>:<run> <repo>:<run>
python -m tradingagents.room_strategies daily round1 <folder> <replay>
python -m tradingagents.room_strategies finish round1c <folder> ~/.tradingagents/replay/reports-<replay> <replay>

# saved forecasts
python -m tradingagents.room_forecasts add <file.json>
```

---

## 13. Tests that hold this area

Rooms: `test_every_profile_is_its_own_room.py`, `test_main_tab_shows_every_rooms_trades.py`,
`test_room_restart.py`, `test_the_rooms_load_fast.py`, `test_an_idle_room_still_has_a_heartbeat.py`,
`test_skill_rooms_exist.py`, `test_skill_rooms_screen.py`, `test_v4_rooms.py`.
Watcher: `test_the_strategy_watcher.py`, `test_watcher_candidates_are_fresh.py`,
`test_watcher_reads_practice_since_switch_on.py`, `test_a_watcher_key_reaches_the_runner.py`,
`test_the_watcher_panel_says_what_it_did.py`, `test_the_watchers_decisions.py`,
`test_watcher_pages_and_demo_all_time.py`, `test_rooms_judge_on_15_days.py`
(`test_each_room_is_its_rule_set_by_id` recomputes room ids), `test_rooms_judge_on_short_windows.py`,
`test_rooms_run_only_target_over_stop.py`, `test_delisted_coins_leave_every_room.py`,
`test_daytime_rule.py`. Rules: `test_backtest_v2_keeps_target_over_stop.py`,
`test_two_to_one_after_fees.py`. Figures: `test_the_demo_column_reads_the_last_30_days.py`,
`test_a_deployed_row_is_always_measured.py`, `test_the_deployed_date_is_filled_in.py`.
Analytics: `test_room_forecast_features.py`, `test_backtest_a_room.py`,
`test_backtest_a_room_replays_its_rules.py`, `test_backtest_a_room_takes_a_rule_set_id.py`,
`test_room_replay_settles_by_the_minute.py`, `test_the_errors_tab_shows_each_rooms_errors.py`,
`test_pending_ledger.py`. Research: `test_the_watcher_replay.py`, `test_watcher_research.py`.
Forecast: `test_forecast_v2.py`, `test_forecast_pages_like_auto_trade.py`,
`test_the_forecast_pages_ten_rows.py`, `test_prompt4_room_strategies.py`,
`test_room_strategies_retest_daily.py`, `test_room_strategies_no_trade_label.py`,
`test_room_strategies_rule_winrate_between.py`, `test_winning_room_strategy.py`.

---

## 14. Open questions / things that looked wrong

1. **No room tab at all.** `profiles.shown()` is empty: every rule room is retired and the
   picker has switched off all three skill rooms (last picker pass Nov 17, 2026 8:52pm,
   nothing after). Backtest a room (`room_backtest.compare`, `room_replay._check_room`) and
   Room errors only accept shown rooms, so they refuse or show nothing for every room. The
   picker has not recorded a pass for almost a month - worth checking whether the v4 daily
   chain is still running.
2. **Forecast v2 and the Room strategies re-test both stalled from Dec 03 to Dec 14, 2026**
   (`done_day` 2026-12-03 in both state files, new chains started Dec 14 9:29am and
   9:31am). Not investigated; both wait on GitHub / the daily update.
3. **Forecast v2 has almost nothing left to replay.** The Dec 03 replay held 190
   strategies (695,845 on Oct 01). The best set beat random only 41 of 100. With every room
   off, `room_rules()` sends no room rules and the reality check (took 0.85, gap -0.08)
   rests on old stretches. Treat its ranking as weak evidence.
4. **Kept Room strategies barely trade now**: 23 of 1,008 traded in the last 90 days. A
   likely cause (not proved): every re-test walk applies `min_pay` 2.0 from
   `watcher_policy.DEFAULTS` (`raw_fast` merges `DEFAULTS`), so rule sets found before the
   Oct 16, 2026 2:1 rule mostly ask for rows that no longer pass. The page still lists all
   1,008 as "winners".
5. **Two id hashes for rule sets.** Rooms #55D32617..#CC94D9FB are
   `watcher_research.rule_id`; #09439DC2, #99E79CBA..#8F0C7926 and #BBE0A361 are
   `forecast_rules.rule_id`. The same rules therefore have two ids (#4FC03172 =
   Forecast v2's #562C0147; #CC94D9FB = #C2B0F302). `profiles.py`'s comment says the
   short-window rooms are `forecast_rules.rule_id` (true) and TRADING-ROOMS says the table
   rooms are research ids (true) - easy to confuse.
6. **#B52662ED had exactly #4FC03172's rules** (70/70/50, TP > SL, 2% cap, 30 days);
   `watcher_research.rule_id` of its rules is `4FC03172`.
7. **Switch-off does not re-check `min_trades`, `max_sl` or `min_tp`** (`watcher_policy.judge`
   checks only the TP rule, 2:1 and the off line). A row whose trades drop to 1 inside the
   window stays on as long as its win rate holds; a changed stop cap never removes a running
   row. Probably intended for `min_trades`, but not documented.
8. **`min_pay` is not a live rule** (`LIVE_RULES` lacks it), so `POST /api/trade/watcher
   {"cfg": {"min_pay": ...}}` is refused although Forecast v2 and prompt 4 treat it as a
   rule-set dial and #BBE0A361's comment calls it "the rooms' own 2:1 floor".
9. **The "noon" rule applies to main only.** CLAUDE.md says "switch-on once a day at or
   after noon"; in code a raw room (every room but main) switches on at any hour, i.e. just
   after local midnight (`_on_due`), and its comment says so.
10. **Main's watcher state has no `cfg` and no `mode`**: it ran on bare `DEFAULTS` (not raw,
    20 new a day, 100 slots, 3 per coin, profit and stored-cost floors) - unlike every other
    room, and unlike what docs/TRADING-ROOMS.md's table suggests.
11. **room_strategies store path**: the code writes `~/.tradingagents/backtest/forecast_v2/`
    (`market_sweep.HOME / "forecast_v2"`); the module docstring and CLAUDE.md say
    `~/.tradingagents/forecast_v2/room_strategies.jsonl`.
12. **docs/FORECAST-V2.md's "Files" and "Running it by hand" sections still describe
    `switch.json`, `POST /api/forecast-v2/switch`, the `avoid` input and "both accounts / 40
    machines"**; the code has no switch (always on), no `avoid` input and deals to three
    accounts (60 machines). The note at the top of the doc supersedes some of this, not all.
13. **`daytime_rule.is_stock` / `room_stats.STOCK_RULE` wording** still mentions MEXC's
    "STOCK" suffix; on Gate it asks the venue's list, but `room_stats.STOCK_RULE` text says
    "a symbol ending in STOCK".
14. **The daily UPDATE ALL BACKTESTS feeding the watcher uses `DAILY_TFS = ("15m","30m",
    "1h","4h")`** (no 1d) in `daily_update.py` - outside this area, but it means 1d rows'
    counts are not refreshed nightly for any room that judged them.
15. **Stray temp files** `state.json.<pid>...tmp` and `streak_bells.json.<pid>...tmp` in
    `~/.tradingagents/forecast_v2/` show interrupted swaps; harmless but never cleaned.
16. `portfolio_replay.py`'s docstring still talks about MEXC and Martingale doubling; the
    runner stakes flat since Sep 11, 2026 (rule 19).
