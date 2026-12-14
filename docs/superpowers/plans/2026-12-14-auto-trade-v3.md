# Auto trade v3 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A sidebar tab "Auto trade v3": a practice room that promotes and demotes Backtest v3 trend strategies by written rules and shows their practice results.

**Architecture:** `tradingagents/v3_room.py` holds the rules (pure functions), the daily picker (`run_day`) and the hourly follower (`follow_pass`, reusing `v3_forward.follow` with a new `until_ms`). `v3_page` gains `prepare_family` / `random_bar` so the research's own random-entry bar runs on a rolling window with no copy. Routes in `api.py`, a supervisor thread `v3-room`, one page in the webapp.

**Tech Stack:** Python (FastAPI, pytest), Next.js / React / Tailwind, the repo's `forecast_v2.publish` for whole-file writes.

**Spec:** `docs/superpowers/specs/2026-12-14-auto-trade-v3-design.md`

## Global Constraints

* Practice only: no order, no real money, no key; `v3_room` never imports `mexc_futures`, `gate_futures` or `auto_trader` order paths.
* Dates by `positions_view.fmt_when` / `fmtWhenMs`; never `toLocale*`, `strftime`, or a `Date` built from seconds.
* Every label derived from data or constants (rule words printed from the constants that run them).
* Filter where the data is: lists the server pages (trades, decisions) are paged and filtered in the query.
* Whole-file writes through `forecast_v2.publish`; an unreadable record is named and never overwritten.
* Commit through `python scripts/commit_own.py -F msg.txt <paths>`; message ends `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`; push to `origin`, `colleague`, `teammate`.
* No code after `if __name__ == "__main__":`.
* Constants (spec values): `GAP_PROMOTE = 0.0005`, `GAP_DEMOTE = 0.0008`, `WINDOW_DAYS = 180`, `MIN_TRADES = 30`, green share 2/3 of whole months, `DEMOTE_DAYS = 30`, `DEMOTE_MIN_TRADES = 10`, `MAX_ON = 20`, `COOLDOWN_S = 14 * 86400`, `RISK_USD = 5.0`, `COMBOS = (("v3_trend","n20","4h"),("v3_trend","n20","1d"),("v3_trend","n50","1d"),("v3_trend","n50","4h"))`, filter `btc_mood`, daily pass at 00:20 UTC.
* Builder calls (also listed in the spec): beats random = at least 90% of `LUCK_RUNS = 100` random-entry runs made less (`LUCK_PROMOTE = 0.10`); demote when more than 30% of them made as much (`LUCK_DEMOTE = 0.30`); one ON strategy per coin; "a whole month lost" = the newest whole calendar month in the window; a strategy that FAILS to be read is never demoted by the failure.

## Review Focus

1. A record file that cannot be read: the room stops and says why, never overwrites it (Task 3).
2. A walk that raises for one candidate or one ON strategy: named, the rest go on, an ON strategy keeps its last rows marked stale and is never demoted by the error (Tasks 3, 4).
3. The PC off for several days: one catch-up pass, each decision logged once, the follower resumes (Task 5).
4. Nothing passes: the screen says what was examined (scored this week of the total), never "no strategy exists" (Task 6).
5. Cap 20, one per coin, 14-day cooldown, a demoted strategy's open trade still finished and shown, new trades after the demotion not counted (Tasks 3, 4).

---

### Task 1: The research's random bar on a rolling window

**Files:** Modify `tradingagents/v3_page.py` (split `run_family`); Test `tests/test_v3_page_prepare.py`.

**Interfaces:**
- Produces: `vp.prepare_family(body: dict, *, fx=None, plan=None, now_ms=None) -> dict` (keys `p, plan, pre, t, i0, a, s0, vb, rule, forced, long_m, short_m, ok_l, ok_s, flags, spec, bar_ms, lead, start, end`); `vp.walk_prepared(prep: dict) -> dict` (the `v3_engine.walk` result); `vp.random_bar(prep: dict, walked: dict, runs: int) -> list[list]` (`[[trades, profit], ...]`, seeds `vrn.seed_of(sym, tf, fam, filt, k)`).
- `run_family`'s returned dict stays byte-identical.

- [ ] **Step 1: Write the failing tests** — `test_run_family_output_is_unchanged_by_the_split` (monkeypatch `vm.read_window` with a small fixed frame as `tests/test_backtest_v3_tab_families.py` does; assert `run_family` equals a golden dict recorded BEFORE the refactor by running the old code), `test_random_bar_has_one_pair_per_run_and_repeats`, `test_random_bar_draws_the_same_entries_per_month_as_the_real_walk`.
- [ ] **Step 2: Run** `pytest tests/test_v3_page_prepare.py -q`. Expected: FAIL (`prepare_family` missing).
- [ ] **Step 3: Implement** `prepare_family`, `walk_prepared`, `random_bar` by moving the lines of `run_family` between `p = parse_family(...)` and the `ve.walk(...)` call into `prepare_family`; `random_bar` calls `vm._random_runs(part, walked, ok_l, ok_s, vf.entry_days(fam, vb, tf), bar_ms, seeds, walk_kw, spec)["random"]` with `part = {"bars": vb, "a": a, "start": s0, "rule": rule, "forced": forced}` and `walk_kw` as `vm.measure_coin` builds it for the unseen walk. `run_family` calls both.
- [ ] **Step 4: Run** the new file plus `tests/test_backtest_v3_tab_families.py tests/test_v3_measure.py tests/test_v3_smoke.py`. Expected: all pass.
- [ ] **Step 5: Commit** `refactor(v3 page): prepare_family / random_bar so a rolling window uses the research's own random bar`.

### Task 2: The rules, pure

**Files:** Create `tradingagents/v3_room.py` (constants, `score`, `promote_verdict`, `demote_reason`, `rules_words`); Test `tests/test_v3_room_rules.py`.

**Interfaces:**
- `score(trades: list[dict], random_runs: list[list], gap: float | None, now_ms: int, window_days: int = WINDOW_DAYS) -> dict` with keys `trades, profit, per_trade, whole_months, green, last_month (float|None), last30_trades, last30_profit, luck_share (float|None), gap`. `trades` are `v3_forward._slim` shape; only `why != "END"` count; a month is the UTC month of `exit_ms`; whole months lie fully inside `[now - window, now]`; `luck_share` = share of runs whose profit is at least the real profit (None without runs).
- `promote_verdict(sc: dict) -> tuple[bool, str]` — the text names the first failing rule, or the figures that passed.
- `demote_reason(sc: dict) -> str | None`.
- `rules_words() -> list[str]` built from the constants.

- [ ] **Step 1: Write failing tests**: each promote rule alone failing (29 trades; profit 0.00; green 3 of 6 whole months with 4 needed; luck_share 0.11; gap 0.0006; gap None refused "gap unknown"); the exact edges pass (30 trades, 4 of 6 green, luck 0.10, gap 0.0005); each demote rule alone (last30 -0.01 over 10 trades, not over 9; newest whole month -0.01; luck 0.31, not 0.30; gap 0.0009, not 0.0008); an `END` trade is not counted; `rules_words()` contains "30 trades", "180 days", "20", "14 days" taken from the constants (change a constant with monkeypatch and the words change).
- [ ] **Step 2: Run** `pytest tests/test_v3_room_rules.py -q`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** the four functions; month keys from `time.gmtime(exit_ms / 1000)`.
- [ ] **Step 4: Run** the file. Expected: PASS.
- [ ] **Step 5: Commit** `feat(v3 room): the promote and demote rules, pure`.

### Task 3: State and the daily picker

**Files:** Modify `tradingagents/v3_room.py`; Test `tests/test_v3_room_pass.py`.

**Interfaces:**
- Consumes: Task 2; `forecast_v2.publish(path, text)`; `stores.V3.home`.
- Produces: `home() -> Path` (`<V3 home>/room`), `state_path()`, `class RoomUnreadable(Exception)`, `load_state() -> dict` (default empty state when no file; raises `RoomUnreadable` naming the error when the file exists but is not JSON), `save_state(st: dict) -> None`, `candidates(records_dir=None) -> list[dict]` (`{id, coin, family, tf, setting, filter}` from `~/.tradingagents/v3/research/all-coins/*.json.gz`: crypto only and `pre.flat_slip <= GAP_PROMOTE`, times `COMBOS`, id = `v3_page.family_id`), `walk_score(cand: dict, now_ms: int, *, fx=None, plan=None) -> dict` (calls `prepare_family` with `days=WINDOW_DAYS`, `risk_usd=RISK_USD`, `walk_prepared`, `random_bar(..., LUCK_RUNS)`; returns `score(...)` plus `trades`), `run_day(now_ms: int, *, walk=None, cands=None, log=print) -> dict` (the picker; `walk(cand, now_ms) -> score dict`).
- State shape: `{"version": 1, "enabled": True, "day": "YYYY-MM-DD" | None, "cands": [...], "on": {id: {coin, family, tf, setting, filter, since_ms, why}}, "off": {id: {..., "off_ms", "why", "until_ms"}}, "log": [{"at_ms", "id", "coin", "action", "text"}], "scored": {id: {"at_ms", "ok", "text"}}, "errors": [...]}`.

- [ ] **Step 1: Write failing tests** (injected `walk`): `test_the_first_pass_scores_every_candidate_and_promotes_the_best_twenty_by_profit_a_trade`; `test_a_later_pass_re_judges_every_on_strategy_and_one_seventh_of_the_rest` (day number mod 7); `test_a_strategy_is_demoted_with_its_reason_and_waits_fourteen_days` (not promotable on day 13, promotable on day 14); `test_one_on_strategy_per_coin`; `test_a_walk_that_raises_names_the_candidate_and_never_demotes_an_on_strategy`; `test_an_unreadable_record_stops_the_pass_and_is_never_overwritten` (file bytes identical after); `test_the_empty_room_says_what_was_examined` (state carries the scored count and the candidate count); `test_a_pass_the_same_day_does_nothing` (the `day` guard); `test_the_module_has_no_order_path` (source holds none of `mexc_futures`, `gate_futures`, `place_order`, `submit_order`, `create_order`).
- [ ] **Step 2: Run** `pytest tests/test_v3_room_pass.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** per the interfaces. Order inside `run_day`: load; stop if `enabled` is false or `day` equals today's UTC day; judge ON strategies (demote: move to `off` with `off_ms=now_ms`, `until_ms=now_ms+COOLDOWN_S`); choose the slice (sorted ids, index mod 7 equals day number mod 7; every candidate when `scored` is empty); score them; promote passers best-per-trade first while `len(on) < MAX_ON`, skipping cooling ones and coins already ON; append log rows; set `day`; save.
- [ ] **Step 4: Run** the file. Expected: PASS.
- [ ] **Step 5: Commit** `feat(v3 room): state and the daily picker`.

### Task 4: The follower

**Files:** Modify `tradingagents/v3_forward.py` (`follow(..., until_ms=None)`: trades opened at or after `until_ms` are dropped; default unchanged), `tradingagents/v3_room.py`; Test `tests/test_v3_room_follow.py`; `tests/test_v3_forward.py` must still pass.

**Interfaces:**
- `follow_pass(now_ms: int | None = None, *, run=None, fx=None, plan=None, log=print) -> dict` — walks every ON strategy (`since_ms` = its promotion) and every OFF strategy still holding an open trade (`until_ms=off_ms`); writes `<room>/follow.json` `{"ticked_s", "ticked", "rows": [follow rows + "status": "on"|"off", "since_ms", "off_ms"], "failed": [...], "summary": v3_forward.summary(rows)}` through `publish`; a row that fails keeps its last rows with `"stale": true`.
- `read_follow() -> dict | None`.

- [ ] **Step 1: Write failing tests**: `test_a_trade_opened_after_the_demotion_is_not_counted_and_the_one_open_at_it_is_finished`; `test_an_off_strategy_with_no_open_trade_leaves_the_follower`; `test_a_failed_walk_keeps_the_last_rows_stale`; `test_until_ms_default_changes_nothing` (`v3_forward.follow` called without it gives the same result as before).
- [ ] **Step 2: Run** them. Expected: FAIL.
- [ ] **Step 3: Implement** (`follow`'s `keep` filter gains `and (until_ms is None or int(t["entry_ms"]) < until_ms)`).
- [ ] **Step 4: Run** `pytest tests/test_v3_room_follow.py tests/test_v3_forward.py -q`. Expected: PASS.
- [ ] **Step 5: Commit** `feat(v3 room): the follower, with a demotion's cut-off`.

### Task 5: The loop, the lock and the routes

**Files:** Modify `tradingagents/v3_room.py` (`due_day(now_s, day)`, `due_follow(now_s, last_s)`, `tick(now_s=None)`, `locked(now_s)` with `room.lock` like `v3_forward.locked_pass`, `view(...)`, `trades_page(page, per_page=10, strategy=None, coin=None, sort="exit")`, `decisions_page(page, per_page=10)`, `switch(enabled: bool)`), `tradingagents/api.py` (near the `v3-forward` thread: thread `v3-room`; routes `GET /api/v3/room`, `GET /api/v3/room/trades`, `GET /api/v3/room/decisions`, `POST /api/v3/room/switch`); Test `tests/test_v3_room_api.py`.

**Interfaces:** `due_day` is true from 00:20 UTC when `day` is not today's UTC day (and at once when a day was missed); `due_follow` is `v3_forward.due`; `tick` never raises and does nothing under pytest. `GET /api/v3/room` returns `{ready, enabled, rules: [words], status: {day, ticked, on, off, candidates, scored_this_week, empty_words}, on: [row], off: [row], summary, failed, error}`; a row carries id, coin, family, tf, setting, filter, target, stop (`exit_words`), leverage (the latest trade's), profit, wins, losses, worst_run_usd, worst_run_trades, trades, open, since, why. Trades and decisions are paged and filtered in their routes (`page`, `pages`, `total`, `matched`, `total_profit` over the matched set).

- [ ] **Step 1: Write failing tests** with `TestClient` and a tmp V3 home: the shape of each route; `trades` filtered by `strategy` and `coin` reduces `matched`, and `total_profit` equals the sum of the matched trades; paging ten at a time; `empty_words` names "scored N of M candidates this week"; `switch` false stops `due_day`; `test_a_missed_day_catches_up_in_one_pass_and_logs_each_decision_once`; `test_the_tick_never_runs_under_pytest`.
- [ ] **Step 2: Run** `pytest tests/test_v3_room_api.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** the loop and routes; the supervisor line mirrors `v3-forward` (start a thread when none named `v3-room` is alive).
- [ ] **Step 4: Run** the file. Expected: PASS.
- [ ] **Step 5: Commit** `feat(v3 room): the loop, the lock and the routes`.

### Task 6: The tab

**Files:** Create `webapp/src/app/(admin)/trade-v3/page.tsx`, `webapp/src/components/trade-v3/AutoTradeV3.tsx`; Modify `webapp/src/layout/AppSidebar.tsx` (entry `{ name: "Auto trade v3", path: "/trade-v3" }` after Forecast v4 in the Auto Trade group); Test `tests/test_auto_trade_v3_tab.py`.

The page reads `/api/v3/room` (every 60 s), `/api/v3/room/trades` and `/api/v3/room/decisions`. Sections top to bottom: header words ("Practice only - no order is placed"), the rules as words, a status line with the on/off box (`POST /api/v3/room/switch`), the strategies table (ON then OFF; columns: id first, coin, timeframe, idea, TP, SL, leverage, trades, wins, losses, win rate, PROFIT / TOTAL $, worst losing run (sum over n trades), state, why), the trades table paged with TOTAL PROFIT, the decisions list paged, a risk box rescaling every dollar from the $5 measured, and find by ID opening that row's trades.

- [ ] **Step 1: Write failing tests** (source checks like `tests/test_backtest_v4_tab.py`): the sidebar entry sits inside the "Auto Trade" group; the page file renders `AutoTradeV3`; the component fetches the three routes, uses `fmtWhenMs`, no `toLocale`, no `new Date(` from seconds, contains "TOTAL PROFIT", "PROFIT / TOTAL", the risk box, find by ID, the switch box and the words "no order"; no `.filter(` over the trades or decisions arrays; the empty state prints `status.empty_words` from the server.
- [ ] **Step 2: Run** `pytest tests/test_auto_trade_v3_tab.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** the component with the existing `PageButtons`, `Badge`, `Table` pieces and `V3Forward.tsx`'s style; run `npm run build` in `webapp` (types must pass).
- [ ] **Step 4: Run** the tab test and the build. Expected: PASS and "Compiled successfully".
- [ ] **Step 5: Commit** `feat(auto trade v3): the tab`.

### Task 7: Rules file, release and check

**Files:** Modify `CLAUDE.md` (a section "Auto trade v3 — the practice room for Backtest v3"), `docs/superpowers/specs/2026-12-14-auto-trade-v3-design.md` (the builder's calls list).

- [ ] **Step 1:** Run the work's tests and the wiring guards: `pytest tests/test_v3_page_prepare.py tests/test_v3_room_rules.py tests/test_v3_room_pass.py tests/test_v3_room_follow.py tests/test_v3_room_api.py tests/test_auto_trade_v3_tab.py tests/test_v3_forward.py tests/test_backtest_v3_tab_families.py tests/test_v3_measure.py tests/test_ci_scripts_use_names_that_exist.py -q`, then `pytest -q -k "date_format or after_the_runner_entry or one_door or names_the_exchange"`. Expected: no new failure against the baseline.
- [ ] **Step 2:** Write the CLAUDE.md section (what it is, the rules as the constants state them, practice only, where the state lives, the guards by test name).
- [ ] **Step 3:** Commit and push to all three remotes; restart the back end (`.venv/Scripts/python start.py api`), then `curl /api/v3/room` and confirm the first pass starts (the state file appears, `day` is set).
- [ ] **Step 4:** Read the served JSON for the label checks (the browser tools are not available this session: say so).

## Self-review

Spec coverage: the tab (6), the picker rules (2, 3), the follower (4), the API, loop, limits, cooldown and rotation (3, 5), state safety (3), rule words from the constants (2, 6), the random bar with no copy (1), practice only (the source test in 3). Names are consistent across tasks (`prepare_family`, `random_bar`, `score`, `promote_verdict`, `demote_reason`, `run_day`, `follow_pass`, `view`, `trades_page`, `decisions_page`, `switch`).
