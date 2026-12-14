# 05 — The GitHub cloud machinery, the jobs, and the result stores

Written Dec 14, 2026 from the code on `main` (head `5ac57fe0`). Every number below was read from the
code or from the files on this PC that day; where CLAUDE.md and the code disagree it is said.

---

## In one minute

Your app does almost none of its heavy measuring on your own PC any more. When a backtest has to run
over the whole market, the app splits the coins into piles and sends one pile to each of your three
GitHub accounts (`jeremydevera`, `jeremydvera`, `jeremydevera0903-gif`), 20 free machines each — 60
machines in all. Each machine grabs one coin at a time off a shared "claim board" (so no coin is
measured twice), measures it, and hands the results back two ways: it posts each finished coin straight
to your PC through a temporary, signed, write-only "live door", AND it leaves a file on GitHub that your
PC downloads later ("collect"). Either way the rows land in one place per backtest version — the
"pair files" (one file per coin and timeframe) — through one rule, `cloud_sweep.land_rows`, which
refuses rows measured for the wrong version or on the wrong exchange and never shrinks a file.

From those pair files a SQLite "row index" (`rows.db`) is built: that is the list behind **Stored
strategies**. The index is rebuilt or topped up automatically (after each collect, and by a safety net
the site checks every 10 minutes), and the site folds its journal when it gets big.

Long jobs on the PC (download candles, collect, update one row, the full CSV ...) are each a separate
background process with a progress file, a STOP file and a log, and only one disk-heavy job runs at a
time. Once a day the site presses "UPDATE ALL BACKTESTS" for Backtest v2 by itself (the only thing a
timer is allowed to start), and it collects every finished run by itself. Everything big is kept on
`G:` — `~/.tradingagents` is a junction to `G:\tradingagents-home`.

There are 18 GitHub workflows. None has a schedule: every one is started by your PC (a button, a daily
tick, or a command), and only `ci.yml` runs on its own (on every push to `main`).

---

## Table of contents

1. [The whole path in one story](#1-the-whole-path-in-one-story)
2. [Where every store lives on disk](#2-where-every-store-lives-on-disk)
3. [The three GitHub accounts (60 machines)](#3-the-three-github-accounts-60-machines)
4. [Every workflow, one table](#4-every-workflow-one-table)
5. [The market sweep machine (`sweep.yml` + `sweep_shard.py` + `progress.py`)](#5-the-market-sweep-machine)
6. [The other shards, one by one](#6-the-other-shards-one-by-one)
7. [`cloud_sweep.py` — dispatch, watch, collect, land](#7-cloud_sweeppy--dispatch-watch-collect-land)
8. [`cloud_autopilot.py` — collects finished runs by itself](#8-cloud_autopilotpy--collects-finished-runs-by-itself)
9. [`daily_update.py` — the once-a-day UPDATE ALL BACKTESTS](#9-daily_updatepy--the-once-a-day-update-all-backtests)
10. [`db_jobs.py` — every job kind](#10-db_jobspy--every-job-kind)
11. [`live_ingest.py` — the live results door](#11-live_ingestpy--the-live-results-door)
12. [`rows_index.py` — the list behind Stored strategies](#12-rows_indexpy--the-list-behind-stored-strategies)
13. [`stores.py`, `parquet_store.py`, `storage_months.py`](#13-storespy-parquet_storepy-storage_monthspy)
14. [Learned-formula collects: `learn_collect.py`, `learn_verify.py`](#14-learned-formula-collects)
15. [`replay_collect.py`](#15-replay_collectpy)
16. [The full CSV: `full_export.py`, `csv_download.py`](#16-the-full-csv)
17. [Logs and pending: `backtest_logs.py`, `pending_ledger.py`](#17-logs-and-pending)
18. [`missing_row.py` and `ids_without_exchange.py`](#18-missing_rowpy-and-ids_without_exchangepy)
19. [Small helpers and retired pieces: `slow_cache`, `candle_autopilot`, `sweep_orchestrator`, `cloud_jobs`](#19-small-helpers-and-retired-pieces)
20. [The strategy families this machinery measures](#20-the-strategy-families-this-machinery-measures)
21. [API routes in this area](#21-api-routes-in-this-area)
22. [Guards (tests) by subject](#22-guards-tests-by-subject)
23. [Open questions / things that looked wrong](#23-open-questions--things-that-looked-wrong)

---

## 1. The whole path in one story

Say it is Dec 14, 2026 9:28am and your PC has just come back on after ten days off (the API's previous
log ends Dec 04, 2026 2:42am). Within 30 seconds the site's supervisor tick asks `daily_update.consider()`
whether Backtest v2's UPDATE ALL BACKTESTS is due; the last real run was Dec 03, 2026 11:06am, more than
24 hours ago, so it presses the button (`db_jobs.start("btupdate_v2", ...)`). That job reads the
exchange's whole market — 1,036 contracts that morning — and calls `cloud_sweep.dispatch_across`, which
deals the coins round-robin into three piles, syncs each fork to your code (`gh repo sync`), opens the
live door (a Cloudflare tunnel to `127.0.0.1:8788`), and starts `sweep.yml` on each account with
`res=1m`, `mode=update`, timeframes `15m,30m,1h,4h`, 30 days, $5. The run that went to `jeremydvera`
was run 49309673120 (Dec 14, 2026 9:34am, recorded in `~/.tradingagents/db_btupdate_v2.plan.json`).

On GitHub each of the 20 machines of each account starts at its own place in the alphabet and claims one
coin at a time by creating `claims/run-<id>/<coin>.json` on the `sweep-progress` branch (an atomic
create, so only one machine wins). For each coin it measures every timeframe through
`sweep_shard.run_pair` (the same engine as everything else: 130 signals x 3 thresholds x 110 stop/target
pairs, flat sizing, minute-exact exits, every minute's order-book cost), writes the rows to
`out/rows-<N>.jsonl`, and posts the pair, gzipped and HMAC-signed, to the live door. Your PC's
`live_ingest` writes it into `~/.tradingagents/v2/rows/<COIN>-<tf>.json` through `land_rows`. A machine
stops claiming at 4.8 hours and stops working at 5.2 hours so its artifact is uploaded before GitHub's
6-hour kill.

When the run ends, `cloud_autopilot` (every 5 minutes, one account per look) notices it is finished and
starts a `collect_v2` job, which downloads the 20 shard artifacts beside the store (never on `C:`),
lands every pair the live door did not already land, and then files the changed pairs into
`~/.tradingagents/v2/rows.db` (a sync for up to 500 pairs, a fresh ~70-minute rebuild for more). If
nothing filed the list within 30 minutes of the results landing, the site's 10-minute safety net
(`rows_index.keep_list_filed`) starts a filing program itself. Stored strategies then shows the new day.

---

## 2. Where every store lives on disk

`~/.tradingagents` (`C:\Users\Jeremy\.tradingagents`) is a junction to **`G:\tradingagents-home`**
(checked Dec 14, 2026: `pwd -P` resolves to `/g/tradingagents-home`). So every path below is physically
on `G:`, the spinning store drive; `C:` has ~118 GB and must not hold big scratch (CLAUDE.md "Big files
go where the STORE is").

The folders are named in ONE place, `tradingagents/stores.py` (`Store` dataclass, `V1`..`V4`,
`for_kind(kind)`: a kind ending `_v2` → V2, `_v3` → V3, else V1). `Store.env_for()` hands a child process
the five environment variables every module reads at import: `TRADINGAGENTS_SWEEP_HOME`,
`TRADINGAGENTS_CANDLES`, `TA_ROWS_DB`, `TRADINGAGENTS_PARQUET`, `TRADINGAGENTS_FINE_TF`.

| store | home | pair files | row index | parquet | `fine_tf` (row resolution) | jobs | status Dec 14, 2026 |
|---|---|---|---|---|---|---|---|
| **v1** (year-deep grid, bar exits) | `~/.tradingagents/backtest` | `backtest/rows/` | `backtest/rows.db` | `~/.tradingagents/parquet` | `""` | download, backtest, btupdate, collect, pairbt, export, stratbt | **Switched off** (Sep 24, 2026) and its data moved into the MEXC archive at the Gate cutover; the live `backtest/rows.db` is 36 KB and there is no `backtest/rows/` folder |
| **v2** (Backtest v2, minute exits, Gate) | `~/.tradingagents/v2` | `v2/rows/` (5,262 files) | `v2/rows.db` (7.8 GB; last rebuild Dec 03, 2026: 5,262 pairs, 12,498,229 rows in 1,170.6 s) | `~/.tradingagents/parquet-v2` | `"1m"` | download_v2, backtest_v2 (refused), btupdate_v2, collect_v2, pairbt_v2, export_v2 | **Live** |
| **v3** (waiting-order research) | `~/.tradingagents/v3` | — | (none used) | `parquet-v3` | `"v3"` | none (research files only: `research/`, `cloud/`, `verdicts*.json`, `pages/`, `forward/`) | research |
| **v4** (Claude skills' strategies) | `~/.tradingagents/v4` | — | `v4/rows.db` (0.77 GB, its own schema, `v4_store.py`) | — | `"skill"` | none (built by `v4_store build`) | live (read-only file) |

Other paths this area writes (all under `~/.tradingagents`, i.e. `G:`):

| path | written by | what it is |
|---|---|---|
| `<store>/state/<COIN>-<tf>...` | `market_sweep.save_states`, `land_rows` | per-pair "watermark" (`__last_ms__`, written LAST so the 256-byte tail read finds it) and saved positions |
| `<store>/candles/` | download jobs | candle cache (v2: 1-minute candles; no longer filled — machines fetch their own) |
| `<store>/tmp/` | `cloud_sweep._scratch()` | where artifacts are unpacked; leftovers older than `SCRATCH_TTL_S` = 6 h are swept |
| `<store>/exports/` | `full_export.export_dir` | the full CSV files |
| `<store>/rows_rebuild.json` / `.log` / `.lock` | `rows_index.rebuild` | rebuild progress, log, and the lock that says "a rebuild is running" |
| `v2/backup-before-2to1/` | Oct 27, 2026 cut | copy of every v2 pair file before the 2:1-after-fees cut |
| `v2/rows.before-rebuild.db` (7.6 GB) | `swap_in` | the retired index file kept after the last rebuild |
| `db_<kind>.json / .spec.json / .pid / .STOP / .HANDOFF / .log` | `db_jobs` | one set per job kind (section 10) |
| `db_btupdate_v2.plan.json` | `db_jobs._write_run_plan` | who took what in the last UPDATE; `cloud_run` is what `daily_update` reads |
| `daily_update.json` | `daily_update` | `enabled`, `last_ok`, `last_ok_run`, `last_try`, `why` |
| `cloud_autopilot.json` | `cloud_autopilot` | `collected` run ids, `collecting`, `collect_tries`, `fleet_turn` |
| `backtest/cloud_run.json`, `cloud_run_res.json`, `cloud_state_runs.json` | `cloud_sweep.remember/run_res/record_state_run` | the run being watched; which resolution each run was dispatched at (last 60); which runs hold saved positions (3 per timeframe, ≤ 85 days old) |
| `ingest_token`, `ingest_url.json`, `ingest_progress.json`, `ingest.log`, `ingest_cf.log`, `bin/cloudflared*` | `live_ingest` | the live door |
| `ingest_secret.<owner>_analyzer_x.sha` | `live_ingest.sync_secret` | which secret each account's `INGEST_TOKEN` holds (a hash, never the secret) |
| `pending_candles.json`, `pending_backtest.json`, `pending_candles_v2.json` | `pending_ledger` | pairs a run TRIED and FAILED |
| `db_retries.json` | `db_jobs` | auto-resume attempts per kind (max 20) |
| `rows_index.log`, `rows_index_asked.json` (≤ 200 pairs) | `rows_index` | indexer log; pairs the operator asked to file first |
| `replay/<run>.json` | `replay_collect` | the watcher replay result |
| `orchestrator.json/.log/.STOP` | `sweep_orchestrator` | legacy, last written Oct 10, 2026 |
| `archive-mexc-2026-10-10-0356/` | `venue_switch` (Oct 10, 2026 3:56am) | 79 MEXC-era folders and files moved aside (v1 `backtest`, `v2`, `parquet`, `parquet-v2`, every `db_*` file ...), listed in its `switch.json` |
| `G:\Download\<yyyy-mm-dd>\<h-mmpm> <name>.csv` | `csv_download` | the operator-chosen folder for the full CSV (the only place a date is NOT `fmt_when`) |
| repo `.run/api.log` | the API | the supervisor's one-line-per-change messages (`[daily-update]`, `[cloud-autopilot]`, `[supervisor]`) |

---

## 3. The three GitHub accounts (60 machines)

**What it is.** Each free GitHub account runs about 20 machines at once. The app uses every account it
can reach so a whole-market run finishes in a third of the time.

**Where.** `cloud_sweep.fleets()`, `usable_fleets()`, `split_coins()`, `sync_fleet()`, `dispatch_across()`,
`origin_fleet()`, `remote_for()`.

**How.**
* `fleets()` reads `git remote -v` and keeps every GitHub push URL, **non-origin remotes first, `origin`
  last**, de-duplicated. On this checkout (Dec 14, 2026) that is
  `jeremydvera/analyzer-x` (remote `colleague`), `jeremydevera0903-gif/analyzer-x` (remote `teammate`),
  then `jeremydevera/analyzer-x` (`origin`).
* `usable_fleets()` asks each for `gh workflow list` and keeps those that list the market-sweep
  workflow ("Market sweep (15m / 30m)"); a fork whose Actions tab was never opened lists nothing and is
  named with the fix ("open its Actions tab once").
* `split_coins(coins, parts)` deals ROUND ROBIN (coin 0 to pile 0, coin 1 to pile 1, ...), because the
  alphabetical board clusters stock tokens and young coins; a straight cut would hand one account twice
  the work.
* `sync_fleet(slug)` runs `gh repo sync <fork> --source <origin>` before each dispatch, so every account
  measures with the same code; a failed sync is recorded on the run as `stale`.
* `dispatch_across(...)` starts one run per account with its pile. **It will not split an unnamed board**
  (an empty coin list means "every coin" to each machine, so two runs would measure everything twice) —
  then it dispatches to ONE account and says so. One account refusing never throws away the others' runs
  (RCA-2026-09-22-B): the refused pile is named with its coin count.
* Every dispatch runs as the ACTIVE `gh` account (`jeremydvera`, per memory notes); each fork needs Actions
  enabled and the `INGEST_TOKEN` secret set (`live_ingest.sync_secret`).

**Who uses it.** Every cloud press: the sweep (BACKTEST, UPDATE ALL BACKTESTS v1/v2, the daily update),
and — through the shared `forecast_v2_daily.fleets_now()` + `split_coins` — the replay/research/forecast
chains, costs, v3, skill (v4), acs, cpw, cq and pro dispatchers (each of those modules references
`split_coins`/`fleets_now`/`dispatch_across`). `learn.yml` and `ml.yml` are started by hand, one per
account.

**Guards.** `tests/test_forty_machines_across_two_accounts.py` (incl.
`test_every_cloud_press_goes_through_the_splitter`, which fails if `api.py` calls `cs.dispatch(`
directly), `tests/test_the_panel_sees_every_accounts_machines.py`,
`tests/test_every_account_run_knows_its_store.py`.

**Status.** Live. CLAUDE.md's heading still says "40 machines across two accounts"; the third account was
added Oct 21, 2026 and `fleets()` picks it up from the remotes with no code change.

---

## 4. Every workflow, one table

All 18 live in `.github/workflows/`. Every one except `ci.yml` is `workflow_dispatch` only (no `schedule:`
anywhere — checked by grep). Every measuring workflow sets `TA_VENUE: gate` in its `env`
(`tests/test_every_workflow_names_the_exchange.py`). The usual shape is a `plan` job that prints
`shards=[0..N-1]`, a matrix job per shard with `timeout-minutes: 350` (GitHub kills at 6 h), and one
artifact per shard. GitHub allows at most **10** `workflow_dispatch` inputs; `sweep.yml` and
`forecast.yml` are at the limit, so a new input must replace one.

| workflow (name) | shard script | inputs (defaults) | what one machine does | started by | output | status |
|---|---|---|---|---|---|---|
| `sweep.yml` "Market sweep (15m / 30m)" | `sweep_shard.py` | shards 20, coins 0 (per-machine cap), timeframes `15m,30m`, res `""`/`1m`, days 30, base 5, mode full/update, state_runs, ingest_url, coin_list | claims coins off the board and measures the nightly grid per coin x timeframe (section 5) | `cloud_sweep.dispatch_across` from RUN ON GITHUB (`/api/cloud/dispatch`), UPDATE ALL BACKTESTS (`btupdate`, `btupdate_v2`), `daily_update` | artifacts `rows-<N>` (jsonl), `state-<N>`; a `merge` job only prints a summary | **live** (the nightly v2 update) |
| `gate_trial.yml` "Gate trial sweep" | `sweep_shard.py` | coin_list `BTC_USDT,AAPL_USDT`, timeframes `15m,1h`, res `1m`, days 30 | one-machine trial of the sweep on Gate | by hand | artifact | test tool (Oct 10, 2026) |
| `gate_probe.yml` | inline curl/python | none | can GitHub reach Gate's REST, archive and websocket? (10-minute job) | by hand | log only | test tool |
| `replay.yml` "Watcher replay" | `replay_shard.py` | shards 20, timeframes all 5, coin_list, start `2026-09-01`, base 5, groups `all` (classic, preset, sep25, sep27ml), write_rule | per claimed coin: candles from 30 days before `start` (+300 warm-up), the v2 costs, `fast_grid.walk`, exits by the minute; writes every combination that could ever pass the write rule, with its trades | `forecast_v2_daily`, `room_strategies_daily`, `room_strategies dispatch`, `replay_collect` (reads it) | `replay-<N>` (jsonl), `replay-report-<N>` | live (daily chains) |
| `research.yml` "Watcher rules research" | `research_plan.py` + `research_shard.py` | source_run, shards (count or list), end_ms, scenarios (5 = 144 raw rule sets, 6 = 8,064, `file:research/p4/<name>.json`), chunks, output full/daily, source_repo | replays its replay shard's coins for every rule set (`watcher_research.raw_fast`), hands back closed trades per rule set and part (train/test) | `room_strategies(_daily)`, `watcher_research` | `research-<shard>-<chunk>` (npz + json) | live (room strategies re-test) |
| `forecast.yml` "Forecast v2" | `forecast_shard.py` | source_run, shards, end_ms, start `2026-07-01`, stage base/options/custom, bases, rooms, families, custom | replays its replay shard's coins for the 576 base rule sets + rooms (+ streaks), or one option at a time | `forecast_v2_daily` | `forecast-<N>` | live (daily chain) |
| `costs.yml` "Costs per minute" | `costs_shard.py` | shards 20, days (empty = yesterday), coin_list, label | replays Gate's hourly order-book files into one cost reading per minute at $100 ($5 x 20) and adds them to that coin's month file as a RELEASE ASSET of this account | `costs_daily` (daily after 3:00 UTC; today-so-far from 7:00 UTC), `v3_coverage backfill` | release assets (`cost_store`) | live |
| `learn.yml` "Learned formulas (Sep 25 Strat)" | `learn_shard.py` | shards 20, timeframes all 5, coin_list, days 30, base 5 | per coin: costs, 1-minute candles, `formula_learner.learn_pair`, kept formulas measured by `run_pair` | by hand, one per account; landed by `learn_collect` | `learn-rows-<N>`, `learn-formulas-<N>` (+ report) | finished research group (Sep 25, 2026) |
| `ml.yml` "Sep 27 ML (decision trees)" | `ml_shard.py` | shards, timeframes, coin_list, base (days pinned 30 in the shard) | `ml_learner.learn_pair`, one stored row per kept model at its own TP/SL | by hand; `learn_collect --ml` | `ml-rows-<N>`, `ml-models-<N>` | finished research group |
| `pro.yml` "Pro Trader research" | `pro_shard.py` / `pro_store_shard.py` (`store=1`) | shards, timeframes, coin_list, base, label, check, store | search: 64 `pt_` settings over deep windows (15m/30m 180 d, 1h 365, 4h 730, 1d 1,095), four test months; store: the 58 real settings as v2 rows (30 d + 300 lead-in) | `python -m tradingagents.pro_search dispatch [--store]` | `pro-out-<N>` | finished (Oct 20-21, 2026) |
| `cq.yml` "Confluence research" | `cq_shard.py` / `cq_store_shard.py` (`store=1`) | shards, timeframes, coin_list, base, label, luck, search `500,100,10`, store | search for the best `cq_` combination per coin x timeframe per payout; store: each pick at its own stop/target as a v2 row | `python -m tradingagents.cq_search dispatch [--store]` | `cq-out-<N>` | finished (Oct 21-22, 2026) |
| `cpw.yml` "Crypto-Predictor switch search" | `cpw_shard.py` (+ `check_run.py`) | shards, timeframes, coin_list, days 30, base, label, configs (check run) | 528 `cp_` settings, identical signal sets measured once; keeps best 5 rows per strategy per pair + an npz summary | `python -m tradingagents.cpw_search dispatch` | `cpw-rows-<N>`, `cpw-summary-<N>`, `cpw-trades-<N>` | finished (Oct 19, 2026) |
| `v3.yml` "Backtest v3 research" | `v3_shard.py` | shards, coin_list, label, plan_id | `v3_measure.measure_coin` per claimed coin at $5 risk with 200 random runs; refuses (exit 2) if its plan is not the one named | `python -m tradingagents.v3_cloud dispatch <name> [--plan FILE]` | `v3-out-<N>` | research (Oct 27 - Nov 03, 2026) |
| `skillbt.yml` "All coins strategies - backtesting skill" | `skill_shard.py` | shards, coin_list, label, set `bt` / `ta` / `ta_all` / `daily` / `gh` | the Claude skills' strategies on every coin x 5 timeframes, chosen on the older 70%, judged on the newest 30%; `daily` = the 42 TA settings + pinned BT picks with funding, minute exits and recorded-book fills | `acs dispatch --skill --set ...`, `v4_daily` (daily, 00:05 UTC) | `skill-lines-<N>` | **live** (`daily`, the skill rooms) |
| `acs.yml` "All coins strategies - trade lists" | `acs_shard.py` | shards, coin_list, label, plan_id | re-measures each pick of `research/acs/plan.json` as a v2 row with its trades (`check_run`) | `python -m tradingagents.acs dispatch` | `acs-trades-<N>` | research (Nov 05, 2026) |
| `download.yml` "Market data download" | `download_candles.py` | coins ALL, timeframes, shards 10 | candles into the "market database" via secret `TRADINGAGENTS_DB_URL` | only `cloud_jobs.dispatch`, which nothing calls | database | **dead** (see section 23) |
| `archive-backtest.yml` "Archive backtest" | `archive_backtest.py` | coins, timeframes, days 365, base 5 | the shared grid off the candle archive into `backtest_results` (needs `TRADINGAGENTS_DB_URL`) | nothing in the code | database + report artifact | **dead** |
| `ci.yml` "CI" | — | — | `pytest -q` on Python 3.10-3.13, a clean-install import smoke, `ruff check .` | every push to `main` and every PR (cancels the previous run of the same ref) | — | live |

Shared helpers in `.github/scripts/`: `progress.py` (claim board + per-machine progress, section 5),
`check_run.py` (the "check run": re-measure chosen settings with every trade kept, by the search's own
function; used by `cpw_shard.py` and `pro_shard.py`), `research_plan.py` (prints the research matrix: only
replay shards that hold coins x the slices, because GitHub refuses a matrix over 256 jobs and run
37007971331 put all 1,098 coins on 19 of 40 machines).

---

## 5. The market sweep machine

**What it is.** One GitHub machine's share of the whole-market backtest. It needs no keys: candles,
funding, order books, fees and liquidation are public data.

**Where.** `.github/workflows/sweep.yml`, `.github/scripts/sweep_shard.py` (1,281 lines),
`.github/scripts/progress.py`.

**Inputs (environment, set by the workflow from its inputs).** `SHARD`, `SHARDS`, `COINS` (per-machine
cap, 0 = none), `TFS`, `MIN_DAYS` (0; the input slot was given to `res` on Sep 21, 2026), `RES` (`""` v1 /
`"1m"` v2 — a RESOLUTION, never a timeframe), `DAYS` (30), `BASE_MARGIN` (5.0), `MODE` (`full` / `update`),
`COIN_LIST`, `STATE_RUNS`, `INGEST_URL`, `INGEST_TOKEN` (repository secret), `TA_VENUE=gate`.

**How, step by step.**
1. `eligible()`: the whole market from `fx.trading_symbols()`, or exactly the named coins (coins the
   exchange does not trade are NAMED in the log, never silently dropped).
2. `coin_stream()`: **work is claimed, not sliced.** Each machine starts at `SHARD * len(coins) // SHARDS`,
   waits `SHARD * 0.7 s` to spread the first burst, then for each coin reads the board over `git` (free)
   and claims with a GitHub contents-API PUT of `claims/run-<id>/<coin>.json` on the `sweep-progress`
   orphan branch — a 422 means someone else got it. Three unreachable answers in a row stop the machine
   (better than double-measuring). Without a token (local runs) it falls back to the old static slice
   `coins[SHARD::SHARDS]`. Born from run 34004227228 (Sep 06, 2026): equal slices left 4 machines idle
   12-21 minutes.
3. `CLAIM_CUTOFF_S = 4.8 h`: no new claims after that; at **5.2 h** the machine stops so its artifact
   uploads before the 6 h kill.
4. Per claimed coin, every timeframe in `TFS` is queued and measured by `run_pair(sym, tf, out)`:
   * `MODE=update` with a usable saved position (downloaded from earlier runs' `state-*` artifacts, ≥ 2 GB
     free required) continues over new bars only (`continue_pair`); anything else is measured in full.
     **Backtest v2 never continues** (`dispatch_across` sends v2 no state runs, RCA-2026-09-28-B), so a v2
     UPDATE is a full 30-day measure every night.
   * fee (`at.taker_fee`), liquidation distance at the runner's leverage, funding history since
     `DAYS + 2` days ago, the book cost at `BASE_MARGIN * LEVERAGE`, the coin's USUAL cost
     (`br.charged_slippage`), the frame's own candles with `WARMUP_BARS = 300` lead-in, and on v2 the
     minutes (`fine_bars`) and each minute's recorded book.
   * every signal in `br.SIGNALS` (130), every threshold (3 per timeframe), every stop/target pair
     (`br.pairs_for(tf)`: 110 per timeframe), every sizing `br.sizings_for(RES)` (v2: flat only; v1: flat
     and martingale), through `at.backtest_strategy(fine=, reenter=br.reenter_for(RES), book=,
     recent_windows={1,2,3,4 days}, recent_from_ms=15 days ...)`. Rows carry `res`, `venue`, `t15/w15/p15`,
     `t1..t4`, `reenter`, `closed_skip`, `rt_paid`.
   * rows are BUFFERED and written only when the whole pair succeeds, followed by a
     `{"coin","tf","pair_done": true, "last_ms": ...}` marker.
   * the pair is posted to `INGEST_URL` (`post_pair`: gzipped JSONL, `X-Signature` HMAC over path+body,
     2 tries, 90 s timeout). The artifact is written either way: the post is speed, never the record.
5. **A failed pair is redone alone**: `PairFailed` sends it to a `retries` queue that runs only when there
   is no fresh work, after a `RETRY_COOLDOWN_S = 30 s` pause, up to `PAIR_RETRIES = 2`. A pair that never
   recovers is NAMED in the progress report (`failed`) at once — a machine killed at 6 h never reaches
   "done".
6. `progress.Reporter` PUTs `progress/run-<id>/shard-<n>.json` on the same branch every ~45 s (stage,
   done/total, rows, span, note, failed). One file per machine, so 60 machines never conflict. GitHub
   does not serve a job's log until it ends, which is why this exists; the PC reads it with a shallow
   `git fetch` (no API quota).

**Measured parity.** The shard's last log line: "PARITY: every threshold and every row ... exactly as
`market_sweep.run_pair` measures them". `tests/test_update_this_backtest_measures_the_shards_window.py`
and CLAUDE.md "Minutes for v2 exits" hold the PC's re-measure to the shard's window.

**Guards.** `test_shard_claims_work.py`, `test_sweep_shard_retry.py`, `test_shard_warmup.py`,
`test_shard_reports_its_dates.py`, `test_gate_shard_inputs.py`, `test_cloud_update_mode.py`,
`test_cloud_continue.py`, `test_v2_measures_on_github.py`, `test_progress_write_race.py`,
`test_the_progress_branch_does_not_eat_the_disk.py`.

---

## 6. The other shards, one by one

All of them reuse `sweep_shard.run_pair` / `coin_stream` / the claim board unless said otherwise, write
their artifacts after every coin (so a machine killed at 6 h still hands over what it finished), and
redo a failed coin alone.

* **`replay_shard.py`** (watcher replay, Sep 28, 2026): per claimed coin and timeframe, the frame's own
  candles from 30 days before `START` to now (+300 warm-up), the same costs as a v2 row
  (`learn_shard.charged`), the same signals (`auto_trader._dirs_for_backtest`) and the same fused walk
  (`fast_grid.walk`), priced by `fast_grid.trade_pnl`; since Oct 21, 2026 every exit candle is settled by
  the minute (`auto_trader.settle_in_minutes` over `backtest_report.fine_bars`). It writes only the
  combinations that could ever pass `REPLAY_WRITE` (the watcher's on-rule, or a research rule like
  `wr=60,trades=20,tp=any,windows=7|15|30`), each with its trades.
* **`research_shard.py`**: reads one replay artifact (`SRC`, `SHARD`, optionally another account's repo
  via `source_repo`), slices the rule-set grid into `CHUNKS`, runs `watcher_research.raw_fast` for each
  rule set over train (Jul 01 - Sep 01, 2026 by default) and test, and writes `research-<shard>.npz`
  (entry/exit as int32 minutes from Jan 01, 2026 UTC, profit float32, strategy index) + json. `OUT=daily`
  writes day totals only (prompt 4's search rounds).
* **`forecast_shard.py`**: stage `base` = the 576 base rule sets + the rooms' own rules + streaks; stage
  `options` = each option on the best bases; `custom` = one rule set (the what-if box, removed Oct 08,
  2026). Closed trades go home; `forecast_v2_merge.py` adds machines (account i's machine k numbered
  `i*100 + k`).
* **`costs_shard.py`** (Oct 10, 2026): for every claimed coin and asked day, Gate's hourly order-book
  archive replayed (`book_history`) into one reading per minute at `NOTIONAL = 100`, appended to that
  coin's month file as a release asset of THIS account (`gh release upload --clobber`, release created
  if missing). Every v2 shard on every account reads trades' costs from those assets (`cost_store`).
* **`learn_shard.py` / `ml_shard.py`**: see section 14.
* **`pro_shard.py`, `pro_store_shard.py`, `cq_shard.py`, `cq_store_shard.py`, `cpw_shard.py`**: the three
  research searches and their "store" runs (section 20).
* **`v3_shard.py`**: `COIN_RETRIES = 2`, `RETRY_CUTOFF_S = 4.8 h`; refuses (exit 2, reason in its report)
  when its checkout's plan id differs from `PLAN_ID`, no plan was named, the venue is not Gate, the plan
  cannot be read, or its coin list is empty (an empty list would mean the whole market on each account,
  RCA-2026-10-28-B). Writes `out/v3/<coin>.json.gz` + `v3-report-<N>.json`.
* **`skill_shard.py`**: sets `bt` (the backtesting skill's 8 strategies x 3 settings x 2 stops), `ta`
  (technical-analysis + backtesting-frameworks, best 3), `ta_all` (all 42), `daily` (all 42 + the pinned
  15,933 BT picks of `research/v4/bt_pinned.json`, funding charged, minute exits over
  `skill_bt.MINUTE_DAYS`, fills priced from the app's recorded books since Oct 17, 2026, usual gap from 30
  days of recorded minutes), `gh` (the reviewed GitHub repos' strategies, `gh_strats`). One line per
  coin-timeframe into `skill*-<N>.jsonl`.
* **`acs_shard.py`**: `RES=1m`, `MODE=full`; each pick of `research/acs/plan.json` measured as a v2 row with
  its trades; exit 2 if `PLAN_ID` differs.
* **`download_candles.py`, `archive_backtest.py`**: write to a database named by
  `TRADINGAGENTS_DB_URL`; their docstrings still say "MEXC public data". Nothing dispatches them.

---

## 7. `cloud_sweep.py` — dispatch, watch, collect, land

**What it is.** The bridge between the PC and the market-sweep workflow. It shells out to the `gh` CLI
(already logged in, credentials in the system keyring) and never handles a token itself.

**Key constants.** `WORKFLOW = "Market sweep (15m / 30m)"` (how the workflow is FOUND — the name must
never change; the run TITLE says what it measures), `SWEEP_DAYS = 30`, `MAX_COIN_LIST_CHARS = 8000`
(~600 coins on one command line; longer falls back to the whole board, said out loud),
`STATUS_CACHE_S = 30`, `STATUS_FAIL_S = 120`, `PROGRESS_BRANCH = "sweep-progress"`,
`PROGRESS_CACHE_S = 15`, `FETCH_FAIL_S = 60`, `DEAD_PACK_S = 3600`, `DEAD_LOCK_S = 600`,
`LIVE_LOCK_WAIT_S = 300`, `SCRATCH_TTL_S = 6 h`, `STATE_RUN_MAX_AGE_S = 85 days`,
`STATE_RUNS_PER_TF = 3`, `RES_MAP_KEEP = 60`.

**Functions that decide behaviour.**
* `available()` — can we dispatch? Judged by whether `gh workflow list` answers, never by
  `gh auth status` (which fails when ANY stored account is unhealthy, 2026-08-25). A fork that lists no
  workflows gets the exact click that fixes it.
* `grid_frames(tfs)` — drops `1m` (a download frame with no barrier grid) before anything leaves the PC.
* `dispatch(shards=20, coins=0, timeframes="15m,30m", min_days=0, days=30, base=5.0, mode="full",
  state_runs=(), live=True, coin_list=(), res="", slug="")` — names the coins (`symbols_of`: `BTC` →
  `BTC_USDT`), trims shards to the list length, opens the live door (`live_ingest.ensure(res=res)`,
  never fatal), calls `gh workflow run`, finds the run, and returns `{id, url, ...}`.
* `split_coins`, `sync_fleet`, `dispatch_across` — section 3.
* `status(run_id)` — shard-by-shard state, cached; a rate-limited answer serves the cache.
  `finished_at()` is the LAST machine's completion.
* `live_progress()` / `_fetch_progress()` — reads the progress branch over git (shallow fetch with
  `GIT_TERMINAL_PROMPT=0`, kills a hung git tree fast, clears a dead `.git/shallow.lock` older than 10
  minutes, sweeps partial packs of killed fetches) — `test_a_hung_git_cannot_blind_the_cloud_panel.py`,
  `test_progress_fetch_survives_a_lock_race.py`.
* `artifact_names(run_id)` / `fetch()` / `collect_into_store(run_id, slug)` — STREAMS each shard file a
  line at a time into the pair store, flushing each (coin, timeframe) when the pair changes (peak memory
  = one pair; 29.7M rows once killed a merge that held everything). Artifacts are unpacked in
  `_scratch()` = `market_sweep.HOME/tmp` (G:), falling back to the system temp WITH a warning
  (`test_no_artifact_is_unpacked_on_the_system_drive`, `test_a_killed_collect_does_not_leak_a_shard_forever`).
* **`land_rows(coin, tf, rows, marks=(), append=False)` — THE one store rule**, shared by the collect
  and the live door (RCA-2026-09-09-P bought "one implementation"):
  1. a row whose `res` differs from this process's `market_sweep.FINE_TF` raises `WrongStore` (a v2 row
     never lands in v1 and the reverse) — the collect refuses that ONE pair by name and keeps landing the
     rest (RCA-2026-09-28-B);
  2. a row whose `venue` (missing = `mexc`) differs from `venue.current()` raises `WrongStore`;
  3. `is_fresher(coin, tf, last_ms)` — equal is NOT newer, so a pair the live door already landed is
     `"stale"` at collect;
  4. **merge, never replace**: `msw.merge_pair_rows` keys on the combination (what this run measured
     wins, what it did not measure is kept). The old `save_pair_rows` here wiped 1,261,358 rows across
     267 pairs on Sep 10, 2026 (GPNSTOCK-15m 18,880 → 0) because a later run measured fewer;
  5. the watermark `{"__cloud__": true, "__last_ms__": ...}` is saved LAST.
  Returns `kept`, `empty` or `stale`.
* `record_state_run / state_runs_for(tfs, slug)` — which runs hold saved positions (newest first, per
  account) for an UPDATE; `remember / remembered / forget / working_run / run_res / cancel` — the run
  being watched survives a reload; `run_res(id)` says whether a finished run was v1 or v2, because GitHub
  does not expose dispatch inputs in `gh run list`.

**Status.** Live. Guards: `test_cloud_sweep.py`, `test_cloud_collect.py`, `test_cloud_run_is_visible.py`,
`test_cloud_percentage.py`, `test_cloud_status_never_waits_on_github.py`,
`test_gate_ids_and_landing.py` (venue refusal), `test_v2_measures_on_github.py`.

---

## 8. `cloud_autopilot.py` — collects finished runs by itself

**What it is.** The half of "automatic" that is allowed: when a market-sweep run finishes, its rows are
pulled into the store, because GitHub deletes artifacts after 14 days. **It never starts a run** — the
dispatch half fired a 20-machine run nobody asked for on Sep 09, 2026 (run 34285739222; *"no no no, i
want option to start the backtest"*).

**How.** `tick()` → `consider()` → `collect_finished(now, state)` on the API supervisor's 30 s loop:
* waits `CHECK_EVERY_S = 5 min` between looks, and does nothing while a `collect`/`collect_v2` runs;
* asks ONE account per look, in turn (`fleet_turn`), for its last 10 sweep runs — asking all at once
  multiplies the calls that 403'd the account for hours (RCA-2026-09-02);
* skips runs created before `venue.since()` (MEXC runs after the Gate cutover), cancelled/skipped runs,
  and runs with no artifact (remembered as done);
* starts `collect_v2` when `cloud_sweep.run_res(id) == "1m"`, else `collect`, with `{"run", "repo"}`;
* marks a run collected only when the collect job's own progress file says it finished; on error it is
  retried up to `COLLECT_RETRIES = 3`, then given up BY NAME.

State: `~/.tradingagents/cloud_autopilot.json`. The function `missing_by_timeframe` (pairs with candles
but never measured) remains for the panel. Guards: `test_cloud_autopilot.py`,
`test_autopilot_remembers_what_it_collected.py`, `test_a_collected_run_has_nothing_to_merge.py`.
Status: live (Dec 14, 2026 log: "nothing finished is uncollected").

---

## 9. `daily_update.py` — the once-a-day UPDATE ALL BACKTESTS

**What it is.** The only automatic thing allowed to START GitHub work (operator, Sep 28, 2026: *"yes i
want github to start once a day / ... if its greater than 24 hrs, you should automatically run it"*).

**How.** Every supervisor tick (30 s), `consider()`:
1. switched off on the Backtest v2 screen → nothing (`POST /api/v2/daily-update {"enabled": false}`);
2. `last_run()` = the newest of `daily_update.json`'s `last_ok` and `db_btupdate_v2.plan.json`'s `when`
   when it has a `cloud_run` (a press GitHub refused never resets the clock). Younger than
   `EVERY_S = 24 h` → "next run ...";
3. tries are spaced `RETRY_S = 30 min`; waits (named) while `btupdate_v2` runs, while a disk job holds
   the disk (`db_jobs.disk_holder`), or while ANY account still has a sweep queued/running
   (`_github_busy`);
4. `db_jobs.start("btupdate_v2", spec())` with `spec() = {"coins": [], "tfs": DAILY_TFS, "days": 30,
   "base": 5.0, "label": "daily", "deployed": [], "fresh": False}` — **`DAILY_TFS = ("15m", "30m", "1h",
   "4h")`, the Backtest v2 panel's default; 1d is not in the daily update** (held equal to JobsPanel by a
   test); a bell "Daily UPDATE ALL BACKTESTS started" goes out.
After a power cut the first tick is the same check, so there is no separate start-up path.
`tick()` never runs under pytest. Guard: `tests/test_the_update_runs_itself_once_a_day.py` (20).
Status: live — Dec 14, 2026 9:28am started (last run Dec 03, 2026 11:06am), next Dec 15, 2026 9:34am.

---

## 10. `db_jobs.py` — every job kind

**What it is.** Every long job the PC runs is its own detached process (`python -m tradingagents.db_jobs
<kind>`), so the page never freezes: the caller writes a spec file, the job writes a progress JSON the
page polls, STOP is a flag file checked between units of work, and output goes to
`~/.tradingagents/db_<kind>.log` with `PYTHONUNBUFFERED=1`. A `_v2` kind gets `stores.V2.env_for()`.
Spawned `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP` (`portable.DETACHED`).

### Job kinds

| kind | body | what it does | started from | disk job? | status |
|---|---|---|---|---|---|
| `download` | `_run_download` | v1 candles (15m-1d) into the PC's store; transient failures redone alone (`PAIR_RETRIES = 3`, `RETRY_PAUSE_S = 3`), lost pairs named in `db_download.lost.json` and the pending ledger | Candles screen | yes | **refused** (`V1_OFF`) |
| `backtest` | `_run_backtest` | the local v1 market grid | — | yes | **refused** (`LOCAL_SWEEP_KINDS`, `capacity.LOCAL_SWEEPS = False`) and `V1_OFF` |
| `btupdate` | `_run_btupdate` | v1 UPDATE: asks `capacity.plan`, sends frames to GitHub | Backtest v1 | yes | **refused** (`V1_OFF`) |
| `download_v2` | `_run_download(kind=...)` | 1-minute candles (`Store.tfs` = `("1m",)`) into `v2/candles` | Candles v2 | yes | live but rarely needed: machines fetch their own minutes |
| `backtest_v2` | `_run_backtest(files_key="backtest_v2")` | the old local v2 grid | — | yes | **refused** (`LOCAL_SWEEP_KINDS`) |
| `btupdate_v2` | `_run_btupdate_v2` | UPDATE ALL BACKTESTS on v2: whole market from `v2_board()` (`fx.trading_symbols()`, raises if empty — RCA-2026-10-11-D), `dispatch_across(..., mode="update", res="1m", shards=cap.CLOUD_RUNNERS=20)`, writes `db_btupdate_v2.plan.json`, finishes (`_finish_btupdate_cloud_only`) | Backtest v2 button, `daily_update` | yes | **live** |
| `collect` | `_run_collect(kind="collect")` | lands a finished v1 run (`collect_into_store`) | `cloud_autopilot`, `/api/cloud/merge` | yes | live for any v1 run still in flight |
| `collect_v2` | `_run_collect(kind="collect_v2")` | same body in the v2 environment, then `rows_index.file_after_collect()` | `cloud_autopilot` | yes | **live** (last: run 47146515010, Dec 03, 2026 2:28pm: 11,011,116 rows over 8 pairs, 1,376 pairs already landed live) |
| `pairbt` / `pairbt_v2` | `_run_pairbt` | "UPDATE THIS BACKTEST" on one row's pair: downloads candles first, re-measures the shard's window, re-files only that rule (`index_pair(signals=)`); ETA from `db_pairbt.rate.json` (fallback 8.1 rows/s) | a row's trade log | no | live |
| `export` / `export_v2` | `_run_export` → `full_export.run` | the full CSV (section 16) | "build the full CSV", `download_csv.bat` | no | live |
| `stratbt` | `_run_stratbt` | one deployed strategy replayed over a year (rule 21 deploy check) | Auto Trade | no | live |

### The rules inside

* **One disk** (`_DISK_JOBS` = download, backtest, btupdate, collect and their `_v2` twins;
  `disk_holder(kind)`): a v2 kind refuses while ANY disk job runs, a v1 kind refuses while a v2 one runs;
  v1 kinds among themselves are free. `pairbt`/`stratbt`/`export` are not disk jobs
  (RCA-2026-09-18-L: UPDATE THIS BACKTEST answered 409 for 21 hours). Refusal = `JobBusy` (HTTP 409,
  holder named).
* **v1 is off** (`V1_OFF = ("download", "backtest", "btupdate")`, `v1_off_why`): refused at the API door,
  not in `start()`, so the shared machinery and its tests still work; collect/pairbt/stratbt remain so
  a live trade's v1 id stays findable.
* **`LocalSweepsOff`**: `backtest`/`backtest_v2` refuse in `start()` itself while
  `capacity.LOCAL_SWEEPS` is False (since Sep 05, 2026).
* **Auto-resume** (`resume_if_died(kind)`, called every 30 s by the supervisor for backtest, download,
  btupdate, download_v2, backtest_v2, btupdate_v2): restarts a job that died unfinished from its own
  checkpoint, `MAX_RETRIES = 20` per kind (`db_retries.json`), not below `DISK_FLOOR_GB = 5`, and waits
  (without spending a retry) while the disk is held. A pid is checked with `PID_BIRTH_SLACK_S = 30` so a
  recycled pid is not a job (`test_a_recycled_pid_is_not_a_job.py`).
* **Memory planner** for local measuring (`WorkerPlanner`, `workers_for_ram`): `RAM_PER_WORKER_GB` 0.5
  for 15m/30m, 0.2 for 1h/4h/1d, `RAM_RESERVE_GB = 2`, `RAM_FLOOR_GB = 1`, a 20 s settled reading,
  paging growth stop at 50%.
* **Telemetry never ends a run** (`_write_progress`, `WRITE_REPLACE_BUDGET_S = 3`, RCA-2026-09-18-B: a v1
  backtest died at 3,948 of 4,124 pairs on a refused rename).
* **A failure names its exception type** (`MemoryError` has an empty `str`).
* Hand-off (`request_handoff`, `.HANDOFF` file) moves a running local sweep to GitHub; v2 refuses it.

Guards: `test_job_supervisor.py`, `test_db_jobs_retention.py`, `test_pair_retry.py`,
`test_download_retry.py`, `test_v2_jobs_have_no_cloud.py`, `test_a_progress_write_never_ends_a_run.py`,
`test_a_restart_never_cuts_a_download.py`, `test_resolve_pending_*`, `test_the_row_update_downloads_candles_first.py`.

---

## 11. `live_ingest.py` — the live results door

**What it is.** A small separate web server that lets GitHub's machines post each finished coin straight
to your PC, so results appear seconds after they are measured instead of hours after the run (run
34307921614 finished 7:32am on Sep 09, 2026 and was still importing at 10:42pm).

**Where / how.** `ensure(res="")` (called by `cloud_sweep.dispatch`) starts `python -m
tradingagents.live_ingest serve` with no window, in the v2 environment when `res` is set (a door serves
exactly ONE store; a door for the other store is stopped and replaced), then waits up to 90 s for a
public URL and checks it with `reachable()`. The server:
* binds **`127.0.0.1:8788`** (`INGEST_PORT`), serves only **`POST /rows`** and **`GET /up`**; every other
  path is 404. It is never the trading API on 8787;
* is reached through a **Cloudflare quick tunnel** this PC dials OUT to (`cloudflared`, downloaded once
  into `~/.tradingagents/bin`, ~55 MB); the URL (`*.trycloudflare.com`) is new every run;
* checks `X-Signature = HMAC-SHA256(secret, path + body)` with the 32-byte hex secret in
  `~/.tradingagents/ingest_token`; GitHub holds it as the repository secret `INGEST_TOKEN`
  (`sync_secret` pushes it to each account when it changed, tracked by `ingest_secret.<owner>_<repo>.sha`);
* `MAX_BODY = 64 MB`, coin names must match `^[A-Z0-9_.\-]{1,40}$`, timeframes from a fixed set;
* `land(payload)` decompresses the gzipped JSONL and calls `cloud_sweep.land_rows` per pair (the same
  rule as the collect), counting `kept`, `stale`, `bad` into `ingest_progress.json`;
* shuts itself after `IDLE_STOP_S = 3 h` with no post;
* when this PC's DNS cannot resolve a fresh tunnel name (the ISP resolver answers "non-existent"),
  `reachable()` asks Cloudflare's DNS-over-HTTPS instead (`_doh`, `_up_over_doh`);
* refuses to open anything while `PYTEST_CURRENT_TEST` is set.
The door does NOT file rows into `rows.db`; the list catches up through `file_after_collect` or
`keep_list_filed`. CLI: `python -m tradingagents.live_ingest serve|up|stop|token|status`.
Guard: `tests/test_live_results.py` (a real socket, real gzip, the real signature). Status: live. On
Dec 14, 2026 9:29am and 9:32am `ingest.log` shows "no tunnel: cloudflared exited" before a door opened at
9:30am — the tunnel sometimes fails to start, and the run still delivers through artifacts.

---

## 12. `rows_index.py` — the list behind Stored strategies

**What it is.** A SQLite file of every kept backtest row, so Stored strategies can sort and filter tens
of millions of rows in a second instead of re-reading every pair file (Aug 22, 2026: 28.6 s for 648,181
rows jammed the API). The pair files stay the source of truth; the index is rebuilt from them and can
never lose a measurement. 6,225 lines.

### The table
* `DB_PATH` = `TA_ROWS_DB` or `~/.tradingagents/backtest/rows.db` (v1). The API reads v2 through
  `using_db(path)` — a `ContextVar`, because one process serves every store (`iter_rows_in` for
  generators drained on another thread). `SCHEMA_VERSION = 3`.
* Table `rows` columns (`COLS`): id, coin, tf, signal, th, sl, tp, rr, sizing, lev, base, notional,
  trades, wins, losses, winrate, profit, funding, h1, h2, green, months, worst, dd, liqs,
  stop_reachable, days, bars, cost_of_tp, rt, gate, unclear, res, t15, w15, p15, t1..p4, reenter,
  closed_skip, rt_paid; plus a `pair` key and a per-pair summary table. Columns added later are
  `LATE_COLUMNS`, `ALTER TABLE ADD COLUMN` by every writer before it inserts (metadata only).
* `_connect` uses WAL, `synchronous=OFF` (every row is derived from a JSON file), `busy_timeout=60000`.
* **What is kept** (`_kept` → `backtest_report.index_keeps`): on v2, flat sizing only (Sep 24, 2026),
  TP > SL strictly (Oct 06, 2026) AND a win paying at least `PAY_RATIO = 2` losses after the row's own
  round trip (`pays_two_to_one`, using `rt_paid`, Oct 16, 2026). Since Oct 27, 2026 the pair files hold
  the same (`store_keeps`).
* **Only the pair's NEWEST backtest is listed** (`_newest_measure`, `_from_newest`, RCA-2026-10-19-B): a
  v2 row of a nightly-grid signal older than the pair's watermark stays in the file (the rooms read it)
  but not in the list; only nightly-grid signals (`br.SIGNALS`) may date a pair (RCA-2026-10-21-A: the
  `pt_` rows once made a rebuild keep 895,520 of 12.4M rows).

### Indexes
* `KEEP_INDEXES` (created by `ensure()`, never dropped by a fill): `rows_pair (pair)`,
  `rows_profit (profit DESC, id)`, `rows_coin (coin, profit DESC)`, `rows_winrate (winrate DESC, trades, id)`.
* On demand (built in a detached `--build <name>` child, one at a time, a lock file per index,
  `BUILD_LOCK_TTL_S = 6 h`; a read that needs a missing one answers HTTP 503 with the reason —
  `SortNotReady`): `rows_wr2/3/4` (wide win-rate lists), `rows_pr2` (wide profit), `rows_id`
  (`BUILD_FIRST`), `rows_signal`, and the **group partial indexes** `rows_conf_*`, `rows_lx_*`, `rows_ml_*`,
  `rows_pt_*`, `rows_cq_*` for each of profit / winrate / trades / dd (`GROUP_INDEXES`; `rows_cf_*` retired
  and dropped on sight).
* After a swap, the indexes the retired file had are queued and rebuilt one after another
  (`continue_index_queue`, RCA-2026-10-09-A).

### Groups (`GROUPS`, filter "group" on Stored strategies)
Signal-name RANGES, not `LIKE` (a range can use a partial index):

| key | label | prefixes | content |
|---|---|---|---|
| `preset` | Preset Confluence | `cf_`, `cx_` | 45 `cf_` setups + 10 `cx_` cascades of the nightly grid |
| `classic` | Classic | everything NOT in another group | the 75 original signals |
| `sep25` | Sep 25 Strat | `lx_` | learned formulas (learn.yml) |
| `sep27ml` | Sep 27 ML | `ml_` | decision-tree models (ml.yml) |
| `oct21` | Oct 21 | `pt_` | Pro Trader settings (pro.yml store run) |
| `oct22` | Oct 22 | `cq_` | confluence picks (cq.yml store run) |

### Reads
`query()` (sorts `SORTS`: profit, winrate, trades, dd), `count_exact()`, `iter_rows()`, `facets()`,
`recent_rows(days)` / `recent_rows_any()` (the rooms' 1/2/3/4/15-day switch-on search, one pass for all
short windows), `window_floors()` (floors re-applied to a window's own figures), `export_plan()`. Limits:
`QUERY_BUDGET_S = 20 s` (then `QueryTooSlow` with a named reason), `MAX_LIMIT = 5,000`,
`COUNT_CAP = 5,000`, `EXACT_COUNT_BUDGET_S = 600`, `DAYS_CSV_MAX = 2,000` (quick CSV over a days window),
`UNINDEXED_LIMIT = 200,000`, `WINRATE_SEEK_MAX = 150,000`, `WIDE_SEEK_MAX = 12,000,000`.
`clean_row_id`, `resolve_row_code` (finds the combination behind an id by enumerating the grid,
`RESOLVE_RATE = 1,000,000`), `balanced_score` (a 1-10 rating of win rate and profit together).

### How rows get filed (four paths)
1. **`sync(budget_s)`** — `stale_pairs()` (pair files whose mtime/size differ from the summary, plus
   `stale_watermark`, settling 60 s) are re-indexed one pair at a time with `index_pair`; `ask_first(pair)`
   puts the operator's own pair at the front. More than `BULK_PAIRS = 8` drops the on-demand indexes
   first (`_drop_on_demand_indexes`): measured 1.5 pairs/min with indexes against 75 without.
2. **`rebuild(resume=True, full_check=False)`** (`python -m tradingagents.rows_index --rebuild
   [--fresh] [--full-check]`) — loads a FRESH file from every pair file with no indexes, builds them,
   verifies (counts + `quick_check`), writes `rows.rebuild.db.ready`, and holds `rows_rebuild.lock` for
   its whole run (`rebuild_lock_held`: "is a rebuild running?" is a LOCK, never a pid — RCA-2026-10-19-A).
   The SITE swaps it in (`swap_ready_rebuild`, because only the process holding its readers' gate can
   rename the live file on Windows), keeping the old file as `rows.before-rebuild.db`. Measured: v1 at
   96,313,064 rows on Sep 10, 2026 took ~5.5 h (load 69.9 min at 70.3 pairs/min, four indexes ~89 min,
   verify ~3 h); v2 on Dec 03, 2026: 5,262 pairs, 12,498,229 rows, 1,170.6 s (269.7 pairs/min).
3. **`file_after_collect()`** (called by `collect_v2`, RCA-2026-09-28-C) — up to `BIG_FILL = 500` stale
   pairs: `sync(force=True)`; more: one detached `--rebuild` (~70 min), never two.
4. **`keep_list_filed(stores.V2)`** — the P0 safety net (RCA-2026-10-19-A), from the site every
   `LIST_CHECK_EVERY_S = 10 min`: if result files have been newer than the list for `LIST_BEHIND_S =
   30 min`, none landed in the last `LIST_SETTLE_S = 15 min`, nothing rebuilds and nothing writes, it starts
   `python -m tradingagents.rows_index --file` with v2's environment, logging to `v2/rows_rebuild.log`.

### The indexer process (v1)
`spawn_indexer()` runs `python -m tradingagents.rows_index` (the indexer: `start_keeping_up`, trickling
`TRICKLE_PAIRS = 1` a cycle while a sweep runs). It holds `rows_index.run.lock` (`take_run_lock`) for life;
`_ensure_or_wait` retries `ensure()` every `ENSURE_RETRY_S = 15 s` instead of dying on "database is
locked" (RCA-2026-09-14-B); the supervisor re-spawns it every 30 s. `rows_index.OFF` (beside the v1 DB)
is the operator's off switch; it does not exist on Dec 14, 2026 — the v1 indexer runs over the emptied
v1 file. **Backtest v2 has no indexer**: its list is filed by the paths above (`status()` says
`filed_by: "job"`).

### Housekeeping
* `fold_idle_wal(live)` — the site's 30 s tick, for v1 and v2: a journal over `IDLE_WAL_CAP = 64 MB` with
  nothing writing is checkpointed in its own thread, at most once per `IDLE_FOLD_EVERY_S = 5 min`
  (RCA-2026-10-07-C: a 6.05 GB valid journal made one open take 324.7 s).
  `checkpoint_if_bloated(cap=WAL_CAP_BYTES=2 GB)` for writers.
* `compact()` / `bloat()` (`BLOAT_PCT = 25`): rebuild into a fresh file rather than repair in place.
* `lock_holder()` names who holds the write lock; `busy_job()` / `other_store_job()` / `jobs_writing()`
  name the job using the disk; `status()` carries `indexer_running` (None = not known yet).

Guards: `test_rows_index.py`, `test_rows_index_backfill.py`, `test_index_*.py`,
`test_bulk_fill_drops_only_the_on_demand_indexes.py`, `test_rebuild_from_the_pair_files.py`,
`test_rebuild_guards.py`, `test_a_verified_rebuild_is_swapped_in_by_the_site.py`,
`test_a_rebuild_puts_back_the_indexes_it_swapped_out.py`, `test_an_idle_store_keeps_no_big_journal.py`,
`test_stored_strategies_keep_up_every_night.py` (15), `test_a_v2_collect_files_its_table.py`,
`test_the_indexer_is_never_allowed_to_stay_dead.py` (17), `test_index_stall_is_visible.py`,
`test_the_operator_can_switch_the_v1_indexer_off.py`, `test_wide_profit_index.py`,
`test_signal_filter_index.py`, `test_the_table_counts_its_rows_exactly.py`,
`test_empty_page_is_not_an_empty_store.py`.

---

## 13. `stores.py`, `parquet_store.py`, `storage_months.py`

* **`stores.py`** — section 2. The V3 comment lists the 16 `endswith("_v2")` gates and the readers that
  treat `fine_tf` as a candle frame; until they are checked no job runs with `V3.env_for()`.
* **`parquet_store.py`** (262 lines) — Parquet copies of recomputable bulk: `ROOT` = `TRADINGAGENTS_PARQUET`
  or `~/.tradingagents/parquet`; `candles/` (one file per contract and timeframe, zstd, atomic `.tmp` +
  rename) and `grids/` (`save_grid`; `GridSink` streams a sweep's rows pair by pair into ONE file so the
  fold never holds the grid in memory — the 2026-08-26 `MemoryError` after 2,367 pairs; fields outside the
  schema ride in an `extra` column and are named in `schema_extra`). `sizes()` for the storage screen.
  Measured: ~14x smaller than the old Neon database (2.6 MB vs 37.7 MB for 123,859 candles). Guards:
  `test_parquet_store.py`, `test_grid_from_store.py`.
* **`storage_months.py`** (740 lines) — the Storage screen's "per month" tables with delete:
  `KINDS = ("candles", "results", "delisted")`. Candles: deleting a month trims every candle file of that
  month AND EVERYTHING OLDER (never a hole in the middle — `refresh_candles` only fetches forward), parquet
  mirror trimmed too. Results: a "month" is when the pair was LAST MEASURED; deleting drops every pair
  measured then or earlier (index first via `forget_pairs`, then files and state). Delisted: every stored
  coin the venue no longer lists. Runs detached (`python -m tradingagents.storage_months --run <kind>
  <through>`), refuses while a writer of that store runs (`WRITERS`) or another process holds the index
  lock, waits up to `LOCK_WAIT_MS = 30 min`. Routes: `/api/storage/months`, `/api/storage/months/delete`,
  `/api/storage/delisted`. Known open issue (CLAUDE.md): `forget_pairs` holds one transaction across every
  pair (~14 min/pair on this disk). Guard: `test_storage_months.py`.

---

## 14. Learned-formula collects

* **`learn_collect.py`** — lands a finished `learn.yml` ("Sep 25 Strat", `LX`, `lx_`) or `ml.yml`
  ("Sep 27 ML", `ML`, `ml_`) run into the v2 store through ONE body (`land`). `python -m
  tradingagents.learn_collect <run_id> [slug] [--ml]` (re-launches itself with v2's environment),
  `--usual-costs` rebuilds `tradingagents/learned/usual_costs.json` (each coin's median round trip of its
  v2 rows, which seeds the learners' cost). Per coin+timeframe the run ATTEMPTED: the formulas/models in
  `signals_learned.LEARNED_FILE` / `signals_ml.MODEL_FILE` are replaced (commit the file after), the
  pair's old family rows removed from its pair file and the new ones added, then only those rules
  re-filed in the index, `FILE_BATCH = 100` pairs per batch. Sep 25 Strat REFUSES rows the report does
  not account for; Sep 27 ML drops them into `stray`. Refuses while a disk job runs. Reports:
  `learned/sep25_report.json`, `learned/sep27_ml_report.json`. Per CLAUDE.md, collecting took ~5 h per
  account. Guard: `test_sep25_learned_formulas.py`. Status: finished groups, not re-measured nightly.
* **`learn_verify.py`** — the "old-data test" of Sep 25 formulas: the 90 days BEFORE the learner's
  210-day window (`OLD_DAYS = 90`, `WINDOW_DAYS = 210`, `WARM = 300`, `RUN_END_MS = Sep 26, 2026`),
  passing when trades ≥ `min_trades(tf, 90)`, win rate beats its own break-even, and money made; written
  to `learned/sep25_verified.json`. The group that read it ("Sep 25 Strat · passed old-data test") was
  removed Sep 28, 2026, so nothing reads the file now; `FEE = 0.0002` is MEXC's fee. Retired.

---

## 15. `replay_collect.py`

Brings a finished `replay.yml` run home: downloads its `replay-<N>.jsonl` and `replay-report-<N>.json`
into `_scratch()`, merges them, cuts every intraday coin to ONE common end (the earliest last bar any
machine saw — later closes become open trades, so no coin sees further than another), runs
`watcher_replay.simulate`, and writes `~/.tradingagents/replay/<run>.json`. `group_of(signal)` names a
signal's Stored-strategies group. CLI: `python -m tradingagents.replay_collect <run_id> [--repo
owner/name]`. Guards: `test_replay_collect.py`, `test_replay_page.py`. Status: used by the watcher-replay
page; the daily chains have their own merges (`forecast_v2_merge`, `research_merge`).

---

## 16. The full CSV

* **`full_export.py`** — "every matching row, however many" (Sep 25, 2026: *"if the result is bilion i
  want to see billion in csv"*). A days window must re-measure each row from candles; the quick download
  stops at `DAYS_CSV_MAX = 2,000`. This job re-measures a COIN at a time (`market_sweep.window_rows` once
  per pair, `_retest_pair`), on every core but two, with RAM-aware workers (`EXPORT_GB_PER_WORKER = 0.2`),
  then writes through the quick download's own writer (`api.strategies_csv_lines`) — same columns and
  floors. Measured Sep 25, 2026: 14 ms a row a coin at a time against ~100 ms; 1,369,665 rows ≈ 32 min on
  10 cores. Files in `<store>/exports/`. Job kinds `export`/`export_v2` (not disk jobs). Routes
  `/api/(v2/)strategies/export`, `.../export/file`, `.../export/command`.
* **`csv_download.py`** — the same job from a command window with on-screen progress:
  `G:\analyzer-x\download_csv.bat --store v2 --min-winrate 85 --tp-over-sl --days 30`. It starts or
  JOINS the build (one filter at a time), then COPIES the file to
  `G:\Download\<yyyy-mm-dd>\<h-mmpm> <name>.csv` (`DOWNLOAD_DIR`, `TA_DOWNLOAD_DIR`; never a hard link;
  never over an earlier file; warns past Excel's 1,048,576 rows). The folder name is the one place the
  operator chose a non-`fmt_when` format.
Guards: `test_the_full_csv_holds_every_row.py`, `test_download_csv_from_cmd.py`,
`test_strategies_export.py`, `test_csv_carries_the_window.py`, `test_csv_export_streams_across_threads.py`,
`test_the_v2_csv_window_uses_the_v2_candles.py`.

---

## 17. Logs and pending

* **`pending_ledger.py`** — "pending" means a run TRIED a pair and it FAILED (operator, Sep 09, 2026),
  never "not done yet" (5,095 "pending" candles were just the clock moving). One file per kind
  (`pending_candles.json`, `pending_backtest.json`, `pending_candles_v2.json`); `record()` on failure,
  `clear()` on success, `pending()` worst first, `summary()` names pairs (reasons capped at
  `WHY_MAX = 160` chars). RESOLVE retries exactly these. Guard: `test_pending_ledger.py`.
* **`backtest_logs.py`** — the Backtest screen's LOGS section: pending pairs from two directory listings
  (cached `PENDING_CACHE_S = 20 s`), every pair each local job named, and what the GitHub shards lost read
  from the progress branch in a background thread (`CLOUD_CACHE_S = 60 s`, never on the request), names
  capped at `NAME_LIMIT = 40` per list. Route `/api/backtest/logs`. Guards:
  `test_backtest_logs_tabs.py`, `test_logs_panel_never_waits_on_github.py`,
  `test_backtest_capacity_and_logs.py`.

---

## 18. `missing_row.py` and `ids_without_exchange.py`

* **`missing_row.py`** — answers "why isn't #ID in the Backtest list?" from the app's OWN records
  (RCA-2026-10-13-C: #2WCGB7VB FASTSTOCK 15m was traded on MEXC and Gate does not sell FASTSTOCK).
  `explain(code, store_home=...)` reads every room's `strategy_watcher.jsonl` and `deployments.jsonl`
  (cached per file version), proves the combination hashes to the id (`_proved`), checks the pair file
  (`_pair_state`: not kept by 2:1, older backtest, exchange does not list it, no rows ...), and prints one
  plain reason. `warm()` preloads the cache. Guard: `test_a_missing_id_is_explained_from_your_records.py`.
* **`ids_without_exchange.py`** — one-time rewrite (pass `PASS = 2`, marker `ids_without_exchange.json`)
  of the ids saved between Oct 10 and Oct 13, 2026 while `row_code` hashed the venue: watcher records
  (`cooling` marks from before the switch are dropped), switched-on rows, decision logs, deploy logs,
  streak and re-test files — each id mapped only when a record proves it; written only if the file has not
  changed since it was read. Run by the API at startup (`api.py`). Guard: `test_ids_without_exchange.py`.
  Status: done (marker present), runs as a no-op.

---

## 19. Small helpers and retired pieces

* **`slow_cache.py`** — `BackgroundValue(name, reader, ttl)`: a slow `gh`/`git` read runs in ONE
  background thread and a request answers with the last value (a failure is a value too). Born from
  Sep 09, 2026: `/api/cloud/status` took 216.3 s and four polls held all four browser lanes. Used by
  `/api/cloud/status`. Guard: `test_cloud_status_never_waits_on_github.py`.
* **`candle_autopilot.py`** — would start a candle UPDATE when the store is `STALE_HOURS = 3` behind,
  `COOLDOWN_S = 1 h`. **Retired**: removed from the supervisor on Sep 09, 2026 (*"i dont want it, it will
  only update when i click update candle button"*); `test_the_supervisor_does_NOT_top_up` holds it out.
  The module and `test_candle_autopilot.py` remain.
* **`sweep_orchestrator.py`** — the Aug 2026 unattended supervisor (GitHub when reachable, local when
  rate-limited/offline, `TICK = 60 s`, `CLOUD_SHARDS = 20`, `GH_BUDGET_FLOOR = 200`, `MIN_DAYS = 0`).
  Started only by hand (`python -m tradingagents.sweep_orchestrator`); with `LOCAL_SWEEPS = False` it only
  dispatches or waits. **Legacy**: `orchestrator.log` last written Oct 10, 2026, and it calls the
  single-account `cs.dispatch` (section 23).
* **`cloud_jobs.py`** — a generic "dispatch any workflow" door for `download.yml`; nothing imports it.
  **Dead.**

---

## 20. The strategy families this machinery measures

This area does not define strategies; it measures them. What flows through it:

| group / prefix | defined in | variants | measured by | window / exits | landed as | result (from CLAUDE.md) | status |
|---|---|---|---|---|---|---|---|
| **Nightly grid** — Classic (75 signals) + Preset Confluence `cf_` (45) + `cx_` cascades (10) = **130** | `backtest_report.SIGNALS` | 130 signals x 3 thresholds x 110 stop/target pairs per timeframe (TP 0.2-20%, SL 0.1-8% by frame) x flat (v2) = up to 42,900 combinations a coin-timeframe; v1 also martingale | `sweep.yml` (`res=1m`) daily | 30 days + 300 bars lead-in, minute exits, each minute's recorded book, runner's cost / chase / closed-market refusals, re-entry like practice | v2 pair files → Stored strategies (TP > SL and 2:1 after fees only) | Oct 20, 2026 walk-forward over 3.8M v2 rows: ~$0.00 a trade before fees, the fee is the loss (memory note) | **live** |
| Sep 25 Strat `lx_` | `signals_learned`, `formula_learner` | one formula set per coin x timeframe | `learn.yml` | learn 180 d, choose 30 d | v2 rows, group sep25 | old-data test built, its group removed Sep 28, 2026 | finished |
| Sep 27 ML `ml_` | `signals_ml`, `ml_learner` | ~3 models per coin x timeframe, each at its own TP/SL | `ml.yml` | 30 d unseen | group sep27ml | — | finished |
| Crypto-Predictor `cp_` | `signals_cpw`, `cpw_rules` | 528 switch settings x 7 rules | `cpw.yml` | v2's 30 d | `backtest/cpw/` + artifact page | best BB Stoch S/D 1h #KWU8TKFD TP 8% / SL 3% +$944.34 over 3,995 trades, 32.2% won (Oct 19, 2026); nothing stored | research |
| Pro Trader `pt_` | `signals_pro` | 8 families, 64 settings (58 + random) | `pro.yml` (search), `store=1` (v2 rows) | deep windows; store: 30 d | group oct21: 792,271 listed (Oct 20-21, 2026) | −$51,811.98 over 220,977 unseen trades (−$0.23), random −$0.22 | finished, not re-measured nightly |
| Confluence `cq_` | `signals_cq`, `cq_core` | 1,116 combinations + 52 existing setups + random | `cq.yml` (search), `store=1` | deep / 30 d | group oct22: 11,934 listed (Oct 22, 2026) | first check +0.033R before fees vs random, range crosses zero: stopped | finished |
| Backtest v3 families (trend, breakout, strength, snap) | `v3_families` | 63 combinations | `v3.yml` | 365 d plan, newest 90 unseen | `v3/research/<name>` + verdict stores | 0 of 27 passed on the 3-coin check (Oct 27, 2026) | research |
| Claude skills (`skill`, `skillta`, `skilltaall`, `skilldaily`, `skillgh`) | `skill_bt`, `skill_ta`, `gh_strats` | bt 8x3x2, ta 42 per coin-timeframe, daily 42 + 15,933 pinned | `skillbt.yml` | older 70% / newest 30%; daily: minute exits, recorded-book fills | Backtest v4 (`v4/rows.db`) | −$1.21 a trade on unseen days for the 226,380 (Nov 05, 2026) | daily set **live** (skill rooms) |
| All-coins picks (acs) | `acs` | per plan | `acs.yml` | v2 row | artifact page | −$0.97 a trade for one BEST per coin-timeframe | research |
| Watcher / room rule sets | `watcher_policy`, `forecast_rules` | 144 / 8,064 / 576 base rule sets, prompt-4 lists | `replay.yml` → `research.yml` / `forecast.yml` | from Jul 01 / Sep 01, 2026 | `replay/`, forecast and room-strategies stores | (other helpers' areas) | live daily chains |

---

## 21. API routes in this area

| route | what |
|---|---|
| `GET /api/cloud/status` (slow_cache), `POST /api/cloud/dispatch`, `/cancel`, `/merge`, `/forget` | the GitHub run panel; dispatch goes through `dispatch_across` |
| `GET /api/jobs`, `GET /api/jobs/{kind}`, `POST /api/jobs/{kind}/start`, `/stop`, `GET/POST /api/jobs/{kind}/handoff` | every `db_jobs` kind (v1 kinds refused with `v1_off_why`) |
| `GET/POST /api/v2/daily-update` | the daily update's status and on/off switch |
| `GET /api/strategies`, `/api/v2/strategies`, `/count`, `/facets`, `.csv`, `POST /api/strategies/reindex` | Stored strategies over `rows_index` |
| `POST /api/strategies/{row_id}/update` | UPDATE THIS BACKTEST (`pairbt` / `pairbt_v2`) |
| `POST /api/(v2/)strategies/trades`, `GET /api/v2/strategies/trades-by-id` | a row's trade log |
| `POST /api/(v2/)strategies/export`, `/export/command`, `GET .../export/file` | the full CSV |
| `GET /api/backtest/logs`, `/capacity`, `/plan`, `/deployed`, `/storage`, `/history`; `POST /api/backtest/pending/resolve` | LOGS, pending, storage |
| `GET /api/storage/by-coin`, `/coverage`, `/sizes`, `/months`, `/delisted`; `POST /api/storage/months/delete` | storage screen |
| `GET /api/(v2/)candles/pending`, `/gaps`, `/completeness`, `/lost`, `/download-history` | candle store state |

---

## 22. Guards (tests) by subject

| subject | tests |
|---|---|
| accounts / splitting | `test_forty_machines_across_two_accounts.py`, `test_the_panel_sees_every_accounts_machines.py`, `test_every_account_run_knows_its_store.py` |
| workflows on Gate | `test_every_workflow_names_the_exchange.py`, `test_gate_shard_inputs.py`, `test_ci_scripts_use_names_that_exist.py` |
| the sweep shard | `test_shard_claims_work.py`, `test_sweep_shard_retry.py`, `test_shard_warmup.py`, `test_shard_reports_its_dates.py`, `test_the_sweep_window_is_thirty_days.py` |
| landing | `test_cloud_collect.py`, `test_gate_ids_and_landing.py`, `test_v2_measures_on_github.py`, `test_v2_reads_from_its_own_store.py`, `test_v2_store_is_its_own_folder.py` |
| live door | `test_live_results.py` |
| autopilot / daily | `test_cloud_autopilot.py`, `test_autopilot_remembers_what_it_collected.py`, `test_the_update_runs_itself_once_a_day.py` |
| jobs | `test_job_supervisor.py`, `test_pair_retry.py`, `test_v2_jobs_have_no_cloud.py`, `test_a_recycled_pid_is_not_a_job.py`, `test_a_progress_write_never_ends_a_run.py` |
| index | `test_rows_index*.py`, `test_index_*.py`, `test_rebuild_*.py`, `test_stored_strategies_keep_up_every_night.py`, `test_the_indexer_is_never_allowed_to_stay_dead.py`, `test_an_idle_store_keeps_no_big_journal.py`, `test_a_v2_collect_files_its_table.py` |
| kept rows | `test_backtest_v2_keeps_target_over_stop.py`, `test_two_to_one_after_fees.py`, `test_backtest_v2_keeps_flat_only.py` |
| disk | `test_cloud_sweep.py::test_no_artifact_is_unpacked_on_the_system_drive`, `::test_a_killed_collect_does_not_leak_a_shard_forever` |
| exports / logs / pending | `test_the_full_csv_holds_every_row.py`, `test_download_csv_from_cmd.py`, `test_backtest_logs_tabs.py`, `test_pending_ledger.py` |
| ids | `test_a_missing_id_is_explained_from_your_records.py`, `test_ids_without_exchange.py` |

---

## 23. Open questions / things that looked wrong

Noted, not fixed.

1. **The daily update leaves out 1d.** `daily_update.DAILY_TFS = ("15m", "30m", "1h", "4h")` (the panel's
   default), so the daily-timeframe v2 rows are only re-measured when someone presses the button with 1d
   ticked. The Dec 14, 2026 run (49309673120) went out with 15m/30m/1h/4h only. Whether that is wanted is
   the operator's call.
2. **`_run_btupdate_v2`'s docstring says it CONTINUES pairs over new minutes; it does not.**
   `dispatch_across` passes v2 no saved positions (RCA-2026-09-28-B), so every v2 pair is measured in full
   over 30 days each night. The behaviour is right; the words are stale (also the `pairbt_v2` comment that
   says v2 "rebuilds the frame from 1-minute bars", which `CLAUDE.md` says Gate paths no longer do).
3. **Stale "MEXC" words in cloud code**: `cloud_sweep`'s module docstring, `sweep.yml`'s header comment,
   `sweep_shard`'s "Public data only" note, `download_candles.py` and `db_jobs.live_symbols`' docstring
   ("Every symbol MEXC lists"), `learn_verify.FEE = 0.0002` (MEXC's floor; Gate's is 0.075%). The
   operator's rule is that MEXC in old text reads "the exchange", but these are in code comments that
   future sessions read.
4. **`download.yml`, `archive-backtest.yml` and `cloud_jobs.py` look dead.** They write to a database named
   by secret `TRADINGAGENTS_DB_URL` (the old Neon path) and nothing in `tradingagents/` dispatches them.
5. **`sweep_orchestrator.py` would break the all-accounts rule** if anyone ran it: it calls the
   single-account `cs.dispatch` (`sweep_orchestrator.py:401`), not `dispatch_across`. It is only started by
   hand and last logged Oct 10, 2026, so NEVER HAPPENED YET since the rule.
6. **`cpw_shard.py` says its rows are "for Stored strategies' Crypto-Predictor group"**, but
   `rows_index.GROUPS` has no such group (preset, classic, sep25, sep27ml, oct21, oct22) and no `cp_`
   prefix. CLAUDE.md agrees nothing was landed. A `cp_` row filed into v2 would silently sit under
   "Classic".
7. **`learn_verify.py` is orphaned.** Its docstring says the store's "passed old-data test" group reads
   `sep25_verified.json`; that group was removed Sep 28, 2026.
8. **The v1 indexer still runs over an empty v1 file.** `backtest/rows.db` is 36 KB (the real v1 store went
   to the MEXC archive), there is no `rows_index.OFF`, and the supervisor keeps re-spawning the indexer
   every 30 s. CLAUDE.md says the v1 indexer "has been switched off since Sep 24, 2026"; on disk the OFF file
   is absent and the log prints "indexer pid=already running". Harmless but wasted work and a confusing
   status.
9. **CLAUDE.md still titles the machines rule "ALL 40 machines — both accounts"** while there are three
   accounts / 60 machines; `capacity.CLOUD_RUNNERS = 20` per account is what each dispatch sends.
10. **The tunnel does not always start.** `ingest.log` on Dec 14, 2026 shows `cloudflared exited` at
    9:29am and 9:32am around a door that opened at 9:30am; runs still deliver through artifacts, but a
    failed door means results arrive only at collect time.
11. **Workflow input ceiling.** `sweep.yml` and `forecast.yml` are at GitHub's 10-input limit; any new knob
    must replace one (both files say so).
12. **Old v2 list file kept.** `v2/rows.before-rebuild.db` (7.6 GB, Dec 02, 2026) plus
    `rows.rebuild.db.BAD-oct21` / `.ready.HELD-oct21` sit beside the live 7.8 GB list; nothing deletes
    retired list files, so G: carries ~8 GB+ of old copies.
13. **`storage_months` delete of results** still relies on `forget_pairs`' single transaction across every
    pair (CLAUDE.md's "Still open"): a big delete freezes the index for its whole run.
