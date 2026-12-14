# 06 — The research programs (strategy searches on GitHub, judged on unseen days)

Written Dec 14, 2026 from the code on `main` (head `5ac57fe02d13`), `CLAUDE.md`, `docs/research/`,
`knowledge/` and the tests. Read-only: nothing was run, dispatched or changed to write it. The strategy
RULES of each family (what makes a candle an entry) are documented by another helper; this file is about
how each research CHOSE, how it JUDGED, the luck bars and checks, the commands, the files, and what each
one found, with numbers and dates.

## In one minute

Between Oct 19 and Nov 18, 2026 the operator asked, again and again, "find me the strategy that wins".
Each ask became a research program: a family of entry rules, measured on every Gate coin and every
timeframe (15m, 30m, 1h, 4h, 1d) on GitHub's 60 machines (three accounts), with a setting CHOSEN on older
days and then JUDGED on newer days it never saw, beside RANDOM ENTRIES chosen the same way (the "luck
bar"). Every program answered the same thing: **after Gate's costs (0.075% fee each way plus the buy-sell
gap, about $0.23 per $100 traded) nothing picked from the past beats random entries on the days after,
and before costs the average trade makes about $0.00.** The one lead that survives is trend following with
a trailing stop on the cheapest crypto coins (+$0.17 to +$0.24 a trade, its 90% range touching zero).

| program | dates | what it searched | judged on | result |
|---|---|---|---|---|
| Crypto-Predictor switch search (`cpw_`) | Oct 19, 2026 | 7 rules of the operator's own app x 528 switch settings | the same 30 days (no unseen days; the check run re-measured winners) | best +$944.34 over 3,995 trades (BB Stoch S/D 1h), app's own presets lost; nothing filed |
| Pro Trader (`pt_`) | Oct 20-21, 2026 | 8 literature families + random, 64 settings | 120 unseen days | −$51,811.98 over 220,977 unseen trades (−$0.23/trade) vs random −$0.22; filed as group "Oct 21" |
| Confluence (`cq_`) Prompt 1 + 2 | Oct 21-22, 2026 | trigger x confirmations, 1,116 combos + 52 existing + random, seeded rounds | test days the search never read | +0.033R a trade before fees vs random, 90% range −0.079R..+0.146R: STOP; filed as group "Oct 22" |
| All coins x all timeframes (`acs`) | Nov 05, 2026 | picks from Backtest v2 rows, v3 per-coin verdicts, and the three Claude skills' strategies | newest 15 days (v2) / newest 30% (skills) / 90 unseen days (v3) | every way of choosing lost; skills −$1.21 a trade over 2,039,703 unseen trades; "forward-tested" v3 trend rows +$0.22/trade |
| Reviewed GitHub repos (`gh_`) | Nov 18, 2026 | 48 strategies of 22 public repos + random | newest 30% of candles | all 48 lost, −$0.83 a trade over 10,977,658 trades; random −$0.65 |
| Watcher rule research (prompt 4) | Sep 29 - Oct 02, 2026 | room switch-on/off rule sets | September (chosen on Jul-Aug) | pages via `research_merge` / `research_page`; winners became rooms |
| Training materials | Nov 17-19, 2026 | 56 free books/blogs/lectures | — | main lesson: correct winners for the number of tries (Deflated Sharpe, PBO) |

Every program follows the same house rules: all accounts' machines (`cloud_sweep.split_coins` over
`forecast_v2_daily.fleets_now()`), a fork synced before it starts (`cloud_sweep.sync_fleet`), runs found by
their title never "the newest run", a failed coin redone alone, every coin no machine reached NAMED,
results downloaded beside the store on G: (never the system drive), nothing switched on.

## Contents

1. [The shared method (how every program chooses and judges)](#1-the-shared-method)
2. [Crypto-Predictor switch search — `cpw_search.py`, `cpw_report.py`](#2-crypto-predictor-switch-search)
3. [Pro Trader research — `pro_search.py`, `pro_report.py`, `pro_checks.py`, `pro_page.py`, `pro_store.py`](#3-pro-trader-research)
4. [Confluence research — `cq_core.py`, `cq_search.py`, `cq_report.py`, `cq_store.py`](#4-confluence-research)
5. [All coins x all timeframes — `acs.py`, `acs_page.py`, `acs_page.html`](#5-all-coins-x-all-timeframes-acs)
6. [The reviewed GitHub repos — `gh_strats/`, `gh_results.py`](#6-the-reviewed-github-repos)
7. [Watcher rule research pages — `research_merge.py`, `research_page.py`, `replay_page.py`](#7-watcher-rule-research-and-replay-pages)
8. [Training materials — `training_manifest/fetch/text/digest.py`](#8-training-materials-pipeline)
9. [What `docs/research/` and `knowledge/` hold](#9-docsresearch-and-knowledge)
10. [Where everything is on disk](#10-where-everything-is-on-disk)
11. [Artifact links recorded](#11-artifact-links-recorded)
12. [Open questions / things that looked wrong](#12-open-questions--things-that-looked-wrong)

---

## 1. The shared method

**In plain words:** you never judge a strategy on the same days you picked it on. Each program splits
time into "choosing days" (older) and "judging days" (newer), picks on the first, and only reports the
second. Beside every result it runs random entries through the same rules and costs, picked the same way,
so you can see what luck alone would have produced.

* **The engine.** Every program except the GitHub-repos and skill runs measures with the nightly grid's
  own function, `.github/scripts/sweep_shard.py:run_pair` → `auto_trader.backtest_strategy`: Gate's
  candles, exits settled on the minute (`RES=1m`), each trade paying its own minute's order book where one
  exists (else the coin's usual cost, counted `cost_unmeasured`), funding over the hold, the runner's own
  refusals (`gate_blocked`, `chase_skip`, `closed_skipped`). The skill and GitHub-repo runs use the
  Backtest v4 skill engine (`skill_bt.step`), entry at the signal candle's close.
* **The machines.** Each program has its own workflow (`cpw.yml`, `pro.yml`, `cq.yml`, `acs.yml`,
  `skillbt.yml`) and shard script in `.github/scripts/`. A dispatch deals the market between every account
  that can run now (`jeremydevera`, `jeremydvera`, `jeremydevera0903-gif`: 20 machines each, `SHARDS = 20`
  in every module) and starts one run per account. An account that refuses is named; the others still run.
* **Finding the run.** Each workflow has a `run-name` built from the label (`title_of(label)`, e.g.
  `"Pro Trader research · <label>"`); `_start` waits up to 90 seconds for a NEW run with that exact title.
  `pro_search` and `cq_search` also ADOPT a run GitHub listed late (`_listed(repo, title, since)`) so a
  retry never starts the work twice.
* **Machines survive their 6-hour limit.** Shards rewrite their artifacts after every coin, redo a failed
  coin + timeframe alone (`PAIR_RETRIES = 2`, `COIN_RETRIES = 2`), and start no retry after
  `RETRY_CUTOFF_S = 4.8 h`.
* **The luck bar.** Random entries through the same engine, chosen by the same rule: `pt_rand` (Pro
  Trader), `cq_rn<seed><rate>` (Confluence, `RANDOM_SEEDS = 560` x 2 rates), `gh_random` (GitHub repos),
  each v3 coin's 200 random runs, and "the pair's average row" (acs v2 picks).
* **Nothing is switched on.** A row filed into Stored strategies is a measurement; a strategy reaches a
  room only through the rooms' own rules.

---

## 2. Crypto-Predictor switch search

**What it is.** The operator's own web app (github.com/jeremydevera/Crypto-Predictor-Web) has seven entry
rules, each with on/off switches. The search tried every combination of switches on every coin and
timeframe to find which setting wins. Asked Oct 19, 2026: *"use the strategy and switches and come up with
best combination for all coins"*, *"One run first"*.

**Where it lives.**
* `tradingagents/cpw_search.py` — `dispatch(label, days=30, base=5.0, configs="", state_name=STATE)`,
  `collect()`, `collect_check()`, `read_machines`, `coverage`, `cells`, `best_by_setting`.
* `tradingagents/cpw_report.py` — `ranking`, `twins`, `effects`, `choose`, `configs_arg`, `read_check`,
  `stats`, `page_rows`, `page_json`, plain words per switch (`PLAIN`, `words(name)`).
* `.github/workflows/cpw.yml` (inputs: `shards` 20, `timeframes` "15m,30m,1h,4h,1d", `coin_list`,
  `days` 30, `base` 5, `label`, `configs`), `.github/scripts/cpw_shard.py`.
* Rules: `signals_cpw` (prefix `cp_`), `cpw_indicators`, `cpw_rules` (another helper's area).

**The settings (528 in all, `signals_cpw.variants()`, counted Dec 14, 2026):**

| rule | prefix part | settings |
|---|---|---|
| FluxGate | `fg` | 128 |
| Elite Context Breakout | `ecb` | 96 |
| Elite Retest Reversal | `err` | 64 |
| Confirmation Model | `cm` | 64 |
| Supertrend + RelVol | `st` | 64 |
| BB Stoch S/D | `bb` | 64 |
| Breakout Retest | `br` | 48 |

Digit 0 of each switch is the app's own preset (`cpw_report.preset_of`). Exits are the grid's own
stop/target pairs for the timeframe (`br.pairs_for(tf)`, TP strictly above SL), never the app's.

**How it works.**
1. `dispatch` deals `forecast_v2_daily.market()` between accounts; each machine measures its coins over
   30 days with `run_pair`. Settings producing the SAME signals on a pair are measured once and credited
   to every setting that produced them.
2. Each machine writes `out/cpw-<N>.npz` (per setting x timeframe x stop/target: pairs traded, pairs in
   profit, trades, wins, profit — over every row and over rows the v2 list would show), `rows-<N>.jsonl`
   (best `CPW_KEEP = 5` rows per strategy per pair), and `cpw-report-<N>.json`.
3. `collect()` downloads both runs into `<V1 home>/cpw/` (`~/.tradingagents/backtest/cpw/`), adds every
   machine's sums into `merged/sums.npz`, refuses a machine that measured other settings, never adds a
   half-written copy, and names coins no machine reached.
4. `cpw_report.ranking` ranks each setting at ITS OWN best stop/target. Settings whose sums are identical
   on every stop/target of a timeframe are ONE strategy there (`twins`), ranked once.
5. `choose(merged, top=3, caps=(3.0, 1.0))` picks, per rule and timeframe, the 3 best DISTINCT settings,
   the app's preset, and the best inside TP <= 3% / SL <= 1% (so the page's max-TP/max-SL filters find
   something). `configs_arg` turns them into `name:tf:sl:tp,...`.
6. **The check run:** `dispatch(configs=..., state_name="check.json")` measures those winners again on
   every coin with every trade kept (`cpw_shard.verify_pair`; the row must equal the search's row field for
   field — `tests/test_cpw_check_run.py`). `page_rows` turns the trades into every kit column (worst
   losing run walked in closing order across coins, each half of the coins ranked on its own, last-N-days
   windows 1..31, `WINDOW_DAYS = 31`).

**Important limit, said on the page:** the stop/target is chosen on the same 30 days it is measured on.
There are no unseen days in this program.

**Result (search Oct 19, 2026 10:12pm, check run 11:29pm,
https://claude.ai/artifact/MPT37PzcrgjsF8fYpXXqLC):** 1,044 of 1,048 coins (4 Chinese-named coins not
reached), 5,220 coin-timeframes, 56,282,436 combinations that traded, 163 winners checked trade by trade
(175,930 trades). Best: BB Stoch S/D 1h #KWU8TKFD (only "close back inside the band" and "bigger chart's
200-average" ON) TP 8% / SL 3%: +$944.34 over 3,995 trades on 306 coins, 32.2% won. Winners win rarely
(30-45%; Confirmation Model 1d 63%). Strongest switch: FluxGate minimum quality 5 (+$771 to +$2,362 on
15m-4h). The app's own presets lost on most rules (FluxGate 30m −$2,498.44).

**Guards:** `tests/test_cpw_search.py` (11: dealt between accounts, unsynced fork named, sums add up,
download on the store drive, unreached coins named, half-written copy never added),
`tests/test_cpw_report.py` (8), `tests/test_cpw_check_run.py` (3), `tests/test_cpw_strategies.py` (no bar
reads the future: frames cut at 11 points).

**Status:** research only, finished. NOT in the nightly grid (`br.SIGNALS`), nothing filed or switched on.
Run state in `~/.tradingagents/backtest/cpw/{state.json,check.json,merged/}`.

---

## 3. Pro Trader research

**What it is.** "Think of yourself as a professional trader": 8 strategy families from published research
(trend, breakout, squeeze, abnormal day, moving averages, VWAP, sessions, pullbacks), each chosen per coin
on older days and judged on 120 days it never saw, against random entries chosen the same way. Asked Oct 20,
2026; the target was at least 2:1 after fees. Spec `docs/superpowers/specs/2026-10-20-pro-trader-research-design.md`;
literature `docs/research/2026-10-20-pro-trader-survey.md`.

**Families (`signals_pro.variants()`, 64 settings, counted Dec 14, 2026):** `tsm` 16, `brk` 8, `sqz` 8,
`abn` 6, `ma` 6, `vwm` 6, `ses` 4, `pull` 4, and `rand` 6 (random entries, the luck bar). Stop/target pairs
per timeframe (`signals_pro.BARRIERS_PCT`, SL%, TP%):

| tf | pairs |
|---|---|
| 15m | 0.4/1.5, 0.4/2.0, 0.6/2.0, 0.6/2.5, 0.8/2.5, 1.0/3.0 |
| 30m | 0.5/2.0, 0.6/2.5, 0.8/2.5, 1.0/3.0, 1.2/4.0, 1.5/5.0 |
| 1h | 0.7/2.5, 1.0/3.0, 1.2/4.0, 1.5/5.0, 2.0/6.0, 3.0/8.0 |
| 4h | 1.0/3.0, 1.5/4.0, 1.5/5.0, 2.0/6.0, 2.5/8.0, 3.0/8.0 |
| 1d | 1.5/5.0, 2.0/6.0, 2.5/8.0, 3.0/10.0 |

**Where it lives.**
* `pro_search.py` — `dispatch(label, coins=None, base=5.0, ...)`, `redo(state, repo, coins)`,
  `collect(state)`, `read_lines`, `read_json_parts`, `read_trades`; files under `<V1 home>/pro/`.
  States: `state.json` (search), `check.json` (check run), `store.json` (the "Oct 21" store run).
* `pro_report.py` — months, groups, candidates, the choice, the walk-forward.
* `pro_checks.py` — the checks a row must pass.
* `pro_page.py` — the check plan and the page's rows.
* `pro_store.py` — lands the store run as group "Oct 21".
* `.github/workflows/pro.yml`, `.github/scripts/pro_shard.py` (search and check), `pro_store_shard.py`.

**The windows (`pro_shard.WINDOW_DAYS`):** 15m and 30m 180 days, 1h 365, 4h 730, 1d 1,095. One walk gives
the whole window plus four test months counted by EXIT: trades that closed in the last 30, 60, 90, 120 days
(`FOLDS`, set into `br.SHORT_DAYS` in that process only). Per-minute order books for the newest
`FINE_DAYS = 45`; older trades pay the coin's usual cost.

**How the choice is made (`pro_report.py`).**
1. `months(lines)` cuts each line into 5 parts: before the four months (k=0) and months 1..4 (oldest →
   newest), from the closing counts.
2. `groups(stats)`: coins grouped by what they ARE, measured before the test months (asset kind, daily
   volatility third, trending or snapping back); a group under `MIN_GROUP = 8` coins joins its wider group.
3. `candidates(lines, upto)`: a setting that traded on the choosing days and pays at least 2:1 after the
   fees ITS choosing days paid (`choosing_paid`, never the whole window's average — code review Oct 20,
   2026); never the random baseline.
4. `choose(...)`: the group's default (the candidate that made the most over the group's coins, needing
   `GROUP_MIN_TRADES = 30` and `GROUP_MIN_WINS = 10`) — or the coin's own best when it made money with
   `OWN_MIN_TRADES = 15`, `OWN_MIN_WINS = 5` and beat the default by `OWN_MARGIN = $1` on the coin's own
   choosing days.
5. THE MAIN TEST: one choice from before all four months, judged on the 120 days. THE WALK-FORWARD
   (`walk_forward`): re-chosen before each month from everything closed before it; reported beside, never
   deciding a pass. Also re-chosen at 1.5x fees.

**The checks (`pro_checks.py`; `MUST = pay2, wins, range, random, stress, plateau`; when applicable
`halves, filters`):**

| check | passes when |
|---|---|
| pay2 | pays at least 2:1 after the fees its untouched-day trades PAID |
| wins | makes money with at least 20 WINS (`MIN_WINS`) on the untouched days |
| range | low end of a one-sided 90% range per trade (`Z90 = 1.6449`) above 0 |
| random | beats random entries with the same stop and target on the same coin |
| stress | still makes money at costs x 1.5 and every stop filling 0.1% worse (`STOP_WORSE = $0.10`) |
| plateau | neighbouring settings (one knob one step) make money on average |
| halves | a group choice made money on both halves of the group's coins |
| filters | every on/off filter in it helps (switching one off made less) |
| one minute late | cannot be measured (the engine has no entry delay) — said, never a silent pass |

A check that cannot be judged is `None`, and a MUST check is never passed by being unjudgeable
(`passed`). `break_even(sl, tp, rt)` prints the win rate at which a setting makes nothing.

**The page (`pro_page.py`).** `check_plan` writes the chosen settings with the search's own bars and costs
to `research/pro/<name>-plan.json.gz` (committed: `pilot-2026-10-20-plan.json.gz`,
`pilot-2026-10-20-b-plan.json.gz`, `full-2026-10-20-plan.json.gz`), which the check-run machines read.
`rows(...)` shows only each choice's 120 untouched days (`OOS_DAYS = 120`), its checks, the walk-forward,
a stable id (`backtest_report.row_code`), and `drift` naming any re-measured number that differs from
the search (profit tolerance $0.011). `money_pass` judges the random picks' money checks from counts
alone: how often luck alone passes. Margin $5, 20x, 150 rows per trade file (`FILE_ROWS`).

**Results.** Pilot https://claude.ai/artifact/4j3qJsqWRnBqATYoenNksj; whole market
https://claude.ai/artifact/Ux8QUuwhhW5GcoF4W9yJVe — 1,045 of 1,049 coins, 1,227,441 combinations,
2,255 picks: **−$51,811.98 over 220,977 unseen trades (−$0.23 a trade, 23.9% won), random entries −$0.22**;
every family lost; 2 rows passed every check (#B8SNWZCU TQQQX 30m MA 10/50, #VDVM7YXQ AWE 15m squeeze)
while 3 of 1,900 random picks passed the money checks against 3 of 2,255 real — the passes are luck. 357
coins (mostly stock tokens listed Sep 03, 2026) too young to judge.

**The group "Oct 21" in Stored strategies (`pro_store.py`).** Operator, Oct 20, 2026: *"okay deploy this
i want this new batch as group 'Oct 21'"*. `python -m tradingagents.pro_search dispatch "<label>" --store`
(`pro.yml store=1` → `pro_store_shard.py`: `run_pair` rows only, Backtest v2's 30 days + 300 lead-in, the
research's stop/targets), then `python -m tradingagents.pro_store collect [state]` (re-execs itself in the
v2 environment). Landing (`land`, ONE body `Group` shared with "Oct 22"): per answered pair, old `pt_` rows
replaced under the pair's lock (`market_sweep.rewrite_pair_rows`), the pair's watermark and state file
NEVER moved; rows streamed one pair at a time; a pair the report does not account for is dropped and named;
each hundred pairs filed into the index as soon as rewritten (`learn_collect.file_learned`); then the
group's sort index `rows_pt_profit` started. Report: `tradingagents/learned/oct21_report.json`. First run
Oct 20-21, 2026: 28 minutes on 40 machines, 1,061,323 rows, **792,271 listed**, 11.5 hours to file on
the spinning G:. `rows_index.GROUPS["oct21"]`, prefix `pt_`. NOT re-measured nightly. RCA-2026-10-21-A: a
family's rows never date a pair (a rebuild that let them would have kept 895,520 of 12.4 million rows).

**Guards:** `tests/test_pro_report.py` (8: the choice never reads the month it is judged on, random never
chosen), `test_pro_checks.py` (6), `test_pro_page.py` (7), `test_pro_store.py` (9: a newer Oct 21 row never
hides the pair's nightly rows), `test_pro_shard.py`, `test_pro_strategies.py`, `test_pro_indicators.py`.

**Status:** research finished (failed its own checks); group "Oct 21" is live in Stored strategies as a
frozen snapshot; nothing switched on.

---

## 4. Confluence research

**What it is.** "Research confluence for each coin and each timeframe, my goal is 2:1R" (Oct 21, 2026).
Prompt 1: find, per coin and timeframe, the combination of building blocks (a trigger plus one or two
confirmations of other families) and the stop/target with the highest WORST-CASE win rate, at 2:1R or
better after fees. Prompt 2: let the computer choose each trade's stop and target — only if Prompt 1's
entries beat random. Prompts word for word: `research/cq/prompts.md`; spec
`docs/superpowers/specs/2026-10-21-confluence-research-design.md`; plan
`docs/superpowers/plans/2026-10-21-confluence-research-phase-a.md`.

**The candidates (`signals_cq`, prefix `cq_`, `VERSION = "cq1"`):** 5 triggers x 7 confirmations = 1,116
combinations on 15m-1h crypto, + 52 existing `cf_`/`cx_` setups as `cq_ex<NN>` (3 that read funding left
out), + random entries (`RANDOM_SEEDS = 560` x 2 rates ≈ 1,120, about the real space). Two entry rules
inside every signal: no entry within 30 minutes of a US CPI/FOMC/jobs release
(`research/cq/us_news.json`, Oct 01, 2023 - Dec 31, 2026; outside it no entry at all) and no quiet weekend
candle (`QUIET_RATIO = 1.0`).

**The stretches (`cq_shard.py`), by the day each trade CLOSED:**

| tf | whole history | check days | test days | tuning |
|---|---|---|---|---|
| 15m, 30m, 1h | 365 | 60 | 120 | the rest (≥ 30 days) |
| 4h | 730 | 120 | 240 | the rest |
| 1d | 1,095 | 180 | 365 | the rest |

A coin too young for these is split in the same proportions of its own history (`windows_for`), never
skipped. Stops capped at 2% (`MAX_SL`, the rooms' cap). Order books per minute for the newest
`BOOK_DAYS = 45`.

**The search (`cq_core.py`, pure, no market data).**
* Score: Wilson lower bound of the TUNING days' win rate at z 1.645 (`wilson_low`; 3 of 3 = 52.6%, 90 of
  200 = 39.3%); needs `MIN_TUNE_TRADES = 20` tuning trades.
* Payout buckets: `PAYOUTS = (2, 3, 4, 5)` — what a win pays in losses after the coin's usual round trip,
  `(tp - c) / (sl + c)` (`payout_of`, `bucket`).
* Rounds (`search`): round 1 a seeded random draw of `round_size` (500); later rounds try neighbours of the
  best `top = 25` spread over payouts, plus 20% fresh random draws; never a candidate twice; up to
  `max_rounds = 100`; stop after `patience = 10` rounds with no payout improving on CHECK days, or no
  untried candidate, or `DEADLINE_S = 5.6 h`. Workflow input `SEARCH = "500,100,10"`.
* The pick per payout: of each round's champion, the best CHECK-days worst-case win rate; the final pick:
  the payout whose pick has the best check-days worst-case profit per trade in R (`worst_r`).
* The TEST days are never read (`tests/test_cq_core.py::test_the_test_days_never_change_a_choice`).
* Every run repeats exactly from its seed (`seed_of`).

**THE FIRST CHECK (`cq_report.first_check`) — the prompt's only early stop.** On the test days, the real
search's final pick vs the random search's final pick on the same coin + timeframe, BEFORE fees (each
trade's whole round trip added back), per trade in R (one R = the stop). The difference is taken per coin +
timeframe and AVERAGED PER COIN (a coin's timeframes share one price path). Go on only if the low end of the
90% range (Student t, n − 1 over coins) is above zero over at least `MIN_COINS = 10` coins; a pick with
fewer than `MIN_TEST_TRADES = 10` test trades on either side is left out and named.

**Commands.**
```
python -m tradingagents.cq_search dispatch [label] [--coins A,B] [--luck all|A,B] [--search 500,100,10]
                                  [--state NAME] [--force] [--store [--plan FILE]]
python -m tradingagents.cq_search redo <state-name> <owner/repo>
python -m tradingagents.cq_search collect [state-name]
python -m tradingagents.cq_search progress
python -m tradingagents.cq_report <state> [<state> ...]     # THE FIRST CHECK over several runs as one
python -m tradingagents.cq_store plan | collect [state]
```
No dispatch between 12:45am and 5:00am this PC's clock (`QUIET`, `quiet_hours()`; the nightly re-test and
backtest update need the machines) unless `--force`. Resume point: `~/.tradingagents/backtest/cq/progress.json`
(a new chat told "resume Prompt 1" reads it first; an unreadable one is kept aside, never overwritten).

**Results.**
* Pilot (20 coins, 92 coin + timeframes; 4h/1d Oct 21, 2026 11:51pm, 15m/30m/1h Oct 22, 2026 5:02am):
  679,000 candidates + 828,500 random; +0.048R a trade before fees vs random +0.000R, 90% range −0.066R
  to +0.163R over 20 coins, ahead on 9 of 20 → **STOP**. https://claude.ai/artifact/BkwHaSYNdkjoM68hu9JbME
* Every coin (Oct 22, 2026: *"i want you to run all godamn,"*): 1,056 coins x 5 = 5,280 coin + timeframes;
  4,221 searched (28,717,380 candidates + 3,156,820 random on 100 sample coins); 1,059 left out by name
  (683 on 137 coins Gate will not let the app hold at 20x, 369 where no stop ≤ 2% pays 2:1 on the coin's
  own fees, 6 with one candle, KIMCHI 1d). Main run Oct 22, 2026 9:03am (2 h 13 min on 60 machines).
  **First check over 67 coins: +0.033R a trade before fees vs random (real +0.065R, random +0.0316R),
  90% range −0.079R to +0.146R → STOP.** Prompt 2's own check: the search beat its random pick on 23 of
  226 coin + timeframes, random beat the search on 24 — luck — so Prompt 2 stopped and its TP/SL engine was
  never built. Page (12,861 picks): https://claude.ai/artifact/LjdTJfkfFUKk3Lxw3QT9Nk; Prompt 2's check:
  https://claude.ai/artifact/8wi95wHAjnZDeBf4XcsDxG. Recorded in `docs/research/graveyard.md`.
* Lessons bought (RCA-2026-10-22-A..G): join at the grain measured (coin + timeframe); a candidate must be
  tradeable by the runner; count a signal that raises; save each timeframe as it finishes; the coin is the
  unit of evidence; a venue name is data, never a URL fragment (`progress.ClaimBoard` left every
  Chinese-named coin unmeasured); a join across runs keeps the newest fact per key.

**The group "Oct 22" (`cq_store.py`).** Operator after the stop: *"Okay deploy them in production, i want t
to see then in stored strategies"*. `plan` writes `research/cq/store_plan.json` from the runs `STATES =
(full, full-b-0..5, full-c)`: 12,861 picks on 3,457 coin + timeframes of 862 coins, 1,103 names, each with
its plain words; never a random entry. `cq_search dispatch "<label>" --store` → `cq_store_shard.py` (each
pick at ITS OWN stop/target, Backtest v2's 30 days + 300 lead-in, minute exits, the cost check). `collect`
lands through `pro_store.land` (group `OCT22`, family `cq_`, index `rows_cq_profit`, report
`tradingagents/learned/oct22_report.json`); a pick with no row is named with why. First run Oct 22, 2026
6:32pm (runs 39865768523, 39865785980, 39865802107; 16 minutes on 60 machines): 12,090 rows,
**11,934 listed**; 771 picks with no row (400 refused by the runner's checks, 371 with no signal);
158,821 trades, 3.9% paid a coin's usual cost. NOT re-measured nightly.

**Guards:** `tests/test_cq_core.py` (12), `test_cq_report.py` (15), `test_cq_search.py` (9: quiet hours,
late run adopted, refused share named), `test_cq_store.py` (17: never a random pick, one landing body),
`test_cq_shard.py`, `test_cq_signals.py`.

**Status:** both prompts stopped by their own checks; group "Oct 22" live as a frozen snapshot; Phase B
(partial exits, time limits, limit-order entries, $1 risk) never ran.

---

## 5. All coins x all timeframes (`acs`)

**What it is.** The standing rule since Nov 05, 2026 (*"make i rule for this becaues i keep on repeating"*):
any strategy ask is answered as every coin x 15m, 30m, 1h, 4h, 1d x SEVERAL strategies each, taken first
from what is already measured, each chosen on older days and shown on newer ones beside a luck bar.

**Where it lives.** `tradingagents/acs.py` (pick, dispatch, collect, the skill runs' collect),
`tradingagents/acs_page.py` + `acs_page.html` (the page), `.github/workflows/acs.yml` +
`.github/scripts/acs_shard.py` (rebuild each v2 pick's trades), `skillbt.yml` + `skill_shard.py` (the skill
runs). Home: `market_sweep.HOME/acs` = `~/.tradingagents/backtest/acs/`. Plan: `research/acs/plan.json`.

**Three sources of rows.**

1. **Backtest v2 picks (`v2_picks`, `pick_pair`, `candidates`).** A v2 row holds 30 days with the newest 15
   inside it (`t15/w15/p15`), so its OLDER 15 days are the difference (`older`). A pick made money on the
   older 15 days with at least `MIN_OLD` older trades (15m 10, 30m 8, 1h 6, 4h 4, 1d 2), ranked by
   `RANK = cost_share` = round trip paid (`rt_paid`, else `rt`) ÷ target, lowest first; identical results
   kept once. `CANDIDATES = 5` per pair go to GitHub (losers on the older days flagged "lost on the older
   days" if needed); the page shows the first `PER_PAIR = 3` that come back. A coin too new for older days
   is flagged "TOO NEW TO CHECK". Beside each: the pair's AVERAGE row over the same days (`pair_bar`).
   Measured Nov 05, 2026 over 12,527,659 rows on 5,114 coin-timeframes: 8 ways of choosing were tried and
   EVERY one lost over the newest 15 days; the least bad (this one) 15m −$0.171, 30m −$0.187, 1h −$0.188,
   4h −$0.202 a trade, vs average rows −$0.232, −$0.254, −$0.273, −$0.215.
2. **Backtest v3 per-coin verdicts** of 2026 (`all-coins`) and 2025 (`all-2025`) (`V3_RUNS`), each beside
   its own 200 random runs; a group profitable in both years says so. "FORWARD-TESTED": profitable on
   2025's unseen days AND re-chosen by 2026's older days, judged on 2026's unseen days: 119 trade lists on
   67 coins, +$589.78 over 2,684 trades (+$0.22 a trade) vs random +$171.98; per coin +$3.86 over random,
   90% range +$1.21 to +$6.50, ahead on 46 of 67 — almost all trend on 4h. Followed live from Nov 05, 2026
   by `v3_forward` (another helper's area).
3. **The three Claude skills, RUN on the market** (`acs dispatch --skill --set <set>`, `skillbt.yml`,
   engine `skill_bt` / `skill_ta`): each setting chosen on the OLDER 70% of the candles (`skill_bt.SPLIT =
   0.70`) and judged on the newest 30%. Sets (`SKILL_PREFIX`):

   | set | file prefix | what |
   |---|---|---|
   | `bt` | `skill` | backtesting-trading-strategies' own 8 strategies x 3 settings x 2 stops, best 3 a coin-timeframe (15,933 rows) |
   | `ta` | `skillta` | technical-analysis + backtesting-frameworks setups, 42 a coin-timeframe, best 3 kept (15,857) |
   | `ta_all` | `skilltaall` | every one of those 42 on every coin-timeframe (226,380) |
   | `daily` | `skilldaily` | the 42 + the 15,933 pinned bt picks, funding charged — the Backtest v4 nightly run |
   | `gh` | `skillgh` | the reviewed GitHub repos' strategies (section 6) |

   Each row carries the skills' 7 checks as "Checks passed (of 7)": 30+ trades, a stop on every trade,
   money on unseen days, average win ≥ average loss, profit factor 1.2+, 80%+ of 200 Monte Carlo draws in
   profit, the coin's next bigger timeframe also in profit. A row is judged by the clock it was chosen by
   (RCA-2026-11-05-F): a skill row by trades that OPENED after its split, a v2 row by trades that CLOSED
   in its last 15 days. One BEST per coin-timeframe is chosen on OLDER trades only.

**Commands.**
```
python -m tradingagents.acs pick                         # writes research/acs/plan.json + <home>/picks.json
python -m tradingagents.acs dispatch [--label L] [--skip owner/repo] [--skill [--set bt|ta|ta_all|daily|gh]] [--coins A,B]
python -m tradingagents.acs collect [--skill --set S] [--merge <redo out folder>|redo]
python -m tradingagents.acs page                         # <home>/all-coins-strategies.html
```
`dispatch` refuses in the quiet hours (12:45am-5:00am), needs the committed plan (machines refuse another
`plan_id`), names a `--skip` account rather than queueing behind it. A named-coins dispatch is a redo with
its own state (`<prefix>-redo-state.json`); `merge_skill` lays a redo over the saved run.

**The page (`acs_page.py`).** Every figure worked out IN THE PAGE from the row's own trades; trades ride as
`[entry s, exit s, side, exit kind, profit x 10,000, stop % x 1,000 or −1, target % x 1,000 or −1]`;
gzipped + base64, never trimmed. A v2 row whose re-measured trades do not add up to its re-measured row
(tolerance $0.01 + $0.006 per trade) is REFUSED (`ValueError`), never printed. `write_split` splits a
large set into per-timeframe data files of up to `CHUNK = 15,000,000` characters (a data file never starts
with "_": the artifact service refuses it).

**Results.**
* Nov 05, 2026 v4: https://claude.ai/artifact/1CkQKpamRnvEqXQqp3vn4c — 36,963 strategies on 1,078 coins /
  5,318 coin-timeframes; 548 pass all 7 checks; on unseen days v2 −$0.36 a trade (average row −$0.43),
  skill −$1.10 (average setting −$1.37).
* Version 6 (Nov 05, 2026 7:00pm), 52,820 strategies: + 15,857 technical-analysis/frameworks rows:
  −$125,994.81 over 115,383 unseen trades (−$1.09 a trade), 4,571 of 14,254 in profit; least bad setup
  the pullback to the average (−$0.55), worst the filtered average cross (−$1.79). BEST per coin-timeframe
  (5,324): −$37,087.77 over 38,219 unseen trades (−$0.97 a trade).
* Every one of the 226,380 (*"i dont want top 3 show me all 226,380"*):
  https://claude.ai/artifact/8egaYi4Abxb9BgXDFZcQ8w — −$2,463,746.13 over 2,039,703 unseen trades
  (−$1.21 a trade), 53,329 of 188,683 that traded made money.

**Guards:** `tests/test_acs.py` (17: chosen on the older days never the newest, rank by cost share, a pair
with no usable row has no candidates), `tests/test_acs_page.py` (8: trades that do not add up refused,
judged by its own clock, nothing lost when split), `tests/test_skill_ta.py`.

**Status:** research and reporting tool, used on demand; the `daily` set is the live Backtest v4 nightly
run (another helper's area).

---

## 6. The reviewed GitHub repos

**What it is.** Nov 18, 2026: *"review all the github and make sure to document what's their strategies"*,
then *"run multiple agents to scrape them, do backtest, and send me results for all repository"*. 36 repos
and one topic page were read (notes in `knowledge/github-repos/OWNER__REPO.md`); every strategy that runs on
one coin's candles was ported and backtested on our whole market.

**Where it lives.** `tradingagents/gh_strats/` — `__init__.py` merges five batches
(`BATCHES = classic_a, classic_b, ml, rest, baseline`), each exporting `STRATEGIES`, `GRID` (the repo's own
settings first, at most 2), `STOPS` (the repo's own stop, else `DEFAULT_STOPS = (0.02,)`), `TARGETS`
(multiple of the stop, or None = out by stop/exit signal), `REPO_OF`, `RULE_OF`, `NOT_PORTED`. A name in two
batches is an error. `tradingagents/gh_results.py` — `collect`, `summary`, `write_note`, `write_page`.

**Counts (Dec 14, 2026):** 48 strategies (47 + `gh_random`), 72 strategy x setting x stop combinations a
coin-timeframe, 49 `NOT_PORTED` entries with reasons, 22 repos + the luck bar. Batches: `classic_a`
(je-suis-tm 9 rules, Log-zz-ikIO RSI bot, QuantConnect EMA cross), `classic_b` (NehrenD 5, sjev/twp 2,
hudson-and-thames, tmr-crypto, pybroker 5, agiprolabs 5, FinRL-Trading), `ml` (10 machine-learning repos,
re-trained by one causal walk-forward: first fit at candle `MIN_TRAIN = 500`, refit every `REFIT = 500`,
expanding window, scikit-learn stand-ins with `SEED = 42` replacing XGBoost/forest/SVM/LSTM), `rest`
(Danny-397 MA baseline, FinRL turbulence hold, stefan-jansen RSI reversion and momentum band, ahmedas91
reversal stand-in), `baseline` (`gh_random`: a hashed coin flip, rate 0.02, hold 10 candles, seeds 1 and 2).
Look-ahead in the repos was removed (Shooting Star's next candle, Dual Thrust's same-day range); price
units became fractions; every signal at candle i reads candles 0..i only (tests cut the frame).

**How it is measured.** `python -m tradingagents.acs dispatch --skill --set gh` on every account →
`skill_shard.py` with the Backtest v4 engine: entry at the signal close, fills at the recorded order book of
their own minute where one exists (else the coin's usual gap), Gate's fee both ways, funding, stops and
targets settled by the minute; judged on the NEWEST 30% of each coin-timeframe's candles. Stock tokens take
no entry on a dead zero-volume candle (RCA-2026-11-18-A: MDT's placeholder 0.01287 → 86.40 booked
+$719,692 on one $100 trade). Then `python -m tradingagents.gh_results collect|summary|note|page`:
`collect` streams each line into `<acs home>/skillgh/<tf>.jsonl` (~1 GB for the market; a redo's lines
replace the first run's) with `meta.json` naming every gap; `summary` pools per strategy, repo and
timeframe, beside `gh_random` of the same timeframe; `note` writes `knowledge/github-repos/RESULTS.md`;
`page` writes `<acs home>/github-repo-strategies/` through `acs_page.split_payloads`.

**Result (collected Nov 18, 2026 9:28pm, https://claude.ai/artifact/38jHY5XM5u2nuccx3jYYSq):** 5,160
coin-timeframes, 371,520 combinations. **All 48 lost after costs: 10,977,658 trades, −$9,088,185.96,
−$0.83 a trade.** Least bad: London Breakout −$0.56 (random −$0.65 pooled; by timeframe random 15m −0.76,
30m −0.83, 1h −0.43, 4h +0.02, 1d −0.17). No strategy beat random on all five timeframes. Before costs only
7 of 48 are above zero, all by $0.23 or less. ML repos no better (KennethMartin06's four −$0.65 to −$0.79).
The one cell worth a look: pybroker's "above the 30-candle average" on daily candles of 86 cheap coins
(+$1.21 a trade over 5,365 trades, random +$0.03) — but it is the best of ~240 cells and uses a 6% stop past
the 4.5% liquidation line. 193,009 trades lost more than the $5 margin (not capped by liquidation in the
engine).

**Guards:** `tests/test_gh_strats_plumbing.py` (12), `test_gh_strats_classic_a.py`, `_classic_b.py`,
`_ml.py`, `_rest.py`, `test_gh_text_is_utf8.py`.

**Status:** research only, finished Nov 18, 2026; nothing filed or switched on.

---

## 7. Watcher rule research and replay pages

**What it is.** Before the skill rooms, practice rooms were switched on and off by "watcher" rules (win rate
line, minimum trades, TP rule, max stop, window). The research replayed thousands of rule sets on GitHub
(`research.yml`, run from `watcher_research` / `room_strategies` — another helper's area) and these
modules add up the machines' results and draw the pages. The round-five winners became the rooms
#55D32617, #4FC03172, #B2404C0B, #6B08FF64, #CC94D9FB (https://claude.ai/artifact/UUNAie322TPyjJU8MaZtQo);
all retired Nov 11, 2026.

* **`research_merge.py`** — `python -m tradingagents.research_merge <name> <research-artifacts-dir>
  <replay-data-dir> [log_top]` → `~/.tradingagents/replay/research-<name>.json`. Puts every machine's
  closed trades of each rule set together (one strategy list for the whole run, slices put back in grid
  order) and scores the SUM with `watcher_research.score`: days, win rate, worst losing run and peak open
  are computed from the sum, never added from per-machine figures. Periods are FIXED in code:
  train Jul 01 - Sep 01, 2026, test Sep 01, 2026 → end. Only the best `log_top = 100` rule sets on
  July-August keep their September trade list (every list for 8,064 rule sets would be ~60 GB). With
  `reality` (prompt 4, Oct 02, 2026) each rule set also carries `p4` (`room_strategies.measure`) and each
  winner its whole trade list.
* **`research_page.py`** — `python -m tradingagents.research_page <name> [--data <folder>] [--split
  [--log-top N]]` → `~/.tradingagents/replay/research-<name>.html`. Every rule set a row: its dials, what
  it made on Jul-Aug (chosen) and September (never seen); every figure computed in the page; base margin box
  re-prices all. `unfair(cfg, write)` names a rule set that is NOT a fair test of its data (switches on
  below the data's write floor, asks fewer trades than the data held, or a target shape the data never held
  — RCA-2026-09-29-F). September figures come from the trade log itself so the card, table and log's TOTAL
  PROFIT are one sum (the replay's per-day rounding drifted up to 3 cents on 39 of 100 scenarios).
* **`replay_page.py`** — `python -m tradingagents.replay_page <run_id>` → `~/.tradingagents/replay/<run>.html`,
  the page of one watcher replay: every slot (coin, tf, signal, on/off and why) and every trade, base margin
  and last-N-days boxes re-cut everything, the note says whether exits were settled by the minute (since
  Oct 21, 2026) or by the candle, and warns that learned-formula groups (Sep 25 Strat / Sep 27 ML) were
  built from candles including August.

**Guards:** `tests/test_research_page.py` (6), `tests/test_replay_page.py` (6),
`tests/test_research_every_shape.py` (15), `tests/test_watcher_research.py`.

**Status:** tools kept; the room rules they served were retired Nov 11, 2026. On disk:
`~/.tradingagents/replay/research-r21round1c.json`, `research-rfround1c.json`, three `reports-<run>` folders
(Oct 16-17, 2026).

---

## 8. Training materials pipeline

**What it is.** Nov 17, 2026: the operator was given 56 free links (books, blogs, lectures, Q&A), found via
Reddit recommendation threads. The pipeline downloads only free ones, turns them into text, and builds a
digest in which every quote is checked word for word against the source. Plan:
`docs/superpowers/plans/2026-11-17-learn-from-training-materials.md`.

| module | does | key numbers |
|---|---|---|
| `training_manifest.py` | `research/training/manifest.json` (built from `links-free.txt`); every source has a `free` flag, `kind` pdf/html/repo; pirate/mirror hosts refused by name (`check`) | `KINDS = pdf, html, repo`; id = hash of the URL (`source_id`) |
| `training_fetch.py` | `fetch(src)`, `run(sources, only=)` → `<msw.HOME>/research/training-materials/` (`raw/`, `index.json`, `progress.json`) | `MAX_BYTES` 200 MB, `HOST_GAP_S` 2 s, `RETRIES` 3, `TIMEOUT_S` 60, robots.txt obeyed (unreadable robots refuses), no cross-site redirect, duplicates saved once, a repo read through its raw README |
| `training_text.py` | `extract(path)`, `run()` → `text/<id>.txt`, `text-progress.json` | `MIN_WORDS = 300`; a scanned PDF or a short page is marked unreadable, never summarised |
| `training_digest.py` | `assemble(entries, ...)` one HTML digest; `quote_problems` keeps a quote only if it appears in the source text (whitespace/case normalised) | header counts come from the entries, never typed |

There is no `__main__`; the plan's commands are inline, e.g. `.venv/Scripts/python -c "from tradingagents
import training_manifest as m, training_fetch as f; print(f.run(m.load()))"`, then `training_text.run()`.
Guards: `tests/test_training_manifest.py`, `test_training_fetch.py` (13, a real local `http.server`; the
module never uses the system temp folder), `test_training_text.py`, `test_training_digest.py` (5). An RCA
fixed a redirect check that refused 8 of 56 GitHub repos
(`test_a_repo_is_read_through_its_raw_readme_and_is_not_called_a_redirect`).

**Output:** `knowledge/sources/<id>.md` (56 notes), `knowledge/training-materials-links.md` (index: 55 read
first-hand, 1 second-hand — López de Prado's lecture 1, SSRN bars AI agents; first download saved 52,
refused 3, failed 1), `knowledge/training-materials-deep-analysis.md` (built Nov 18, updated Nov 19, 2026;
3,557 quotes each found word for word). Status: done.

---

## 9. `docs/research/` and `knowledge/`

| file | what it says |
|---|---|
| `docs/research/2026-10-20-pro-trader-survey.md` (600 lines) | The literature survey behind Pro Trader. With fixed barriers and no drift a trade wins SL/(TP+SL) and earns $0 before costs; the lift needed over random is cost/(TP+SL): 6.2 points at SL 1%/TP 2.69%, 3.4 at SL 2%/TP 4.69%. Only trend following has A-grade evidence (single-contract Sharpe 0.4-0.8), enough only on calm contracts with stops near 2%. Liquid coins trend, illiquid revert. Among 3.8M variants with 30 trades, the best chance win rate is ~73% when the truth is 30%. Ranks 11 families (#1 trend-gated closing breakout ... #11 liquidation rebound). Scripts: `pro-trader-survey-scripts/barrier_math.py`, `luck_counts.py`. |
| `docs/research/2026-10-22-why-the-system-does-not-profit.md` | Four research tracks (internal digest, survey, academic evidence, books, practitioners). Readable report https://claude.ai/artifact/Nbhge7m3MjVkF4R4qQTut3. Answer: before fees ~$0.00 a trade; the cost (0.075% taker each way + gap, median round trip 0.228%) is the whole loss. Advice: stop picking by recent results, cut cost per trade (limit orders), trailing exits for trend, test whole families against random with a luck correction, leverage last. Lists what was never tested. |
| `docs/research/2026-11-17-best-strategy-from-v2-v3-v4.md` | The /goal answer: the only repeatable edge is v3 trend + trailing stop on crypto with a usual gap ≤ 5 bp a side (107-159 coins a year): n20 4h btc_mood +$0.203/trade over 20,756 trades, 31% won, 17 of 25 months green, 90% range −$0.019..+$0.429; n50 1d btc_mood +$0.239. Cost gradient monotone (gap 0-0.03% +0.143 ... over 0.40% −0.821). v4: 2 of 534 cells made money on both sides of Oct 17, 2026. The practice runner cannot trade it (no post-only, no trailing stop). Scripts in `best-strategy-scripts/`. |
| `docs/research/graveyard.md` | One entry per idea that failed its pre-registered check, never deleted: the Oct 22, 2026 confluence entry (Prompts 1 and 2). |
| `docs/research/training-materials/` | One note (Carver "start here"). |
| `knowledge/github-repos/` | 36 repo notes, `README.md` (one table of every repo: strategy, costs, unseen days, worth), `BEST-PRACTICES.md` (splits, costs, baselines, luck, data honesty, before real money; "what this app does not do yet": Deflated Sharpe/PBO on 24,480 rule sets, cost sweep, neighbour scoring, shuffled-price test, block bootstrap, choose on some coins judge on others, buy-and-hold beside every result), `LINKS.md`, `RESULTS.md` (section 6). |
| `knowledge/sources/`, `training-materials-*.md` | Section 8. Ten lessons: the best of many backtests is luck; walk-forward alone is not enough; costs are certain; a stop is not a guaranteed exit; high win rate hides the loss; small samples lie; timing luck; choose by bad outcomes; a pick can pass unseen days and still be false; prefer smooth neighbourhoods. Top suggestion: correct winners for the number of tries. |

---

## 10. Where everything is on disk

`stores.V1.home` = `market_sweep.HOME` = `~/.tradingagents/backtest` (a junction onto G:).

| path | holds |
|---|---|
| `~/.tradingagents/backtest/cpw/` | `state.json`, `check.json`, `merged/` (sums.npz), `run-<id>/` downloads |
| `~/.tradingagents/backtest/pro/` | `state.json`, `check.json`, `store.json` and their `-collected.json`, `store-collect.log`, `run-<id>/` |
| `~/.tradingagents/backtest/cq/` | `progress.json`, `pilot-a/b`, `full`, `full-b-0..5`, `full-c` states + collected, reports, `phase-a-ledger.md`, `run-<id>/` |
| `~/.tradingagents/backtest/acs/` | `picks.json`, `state.json`, `skill*.json` + states, `trades-*.json`, `all-coins-strategies.html`, `all-skill-strategies/`, `github-repo-strategies/`, `skillgh/<tf>.jsonl` + `meta.json` |
| `~/.tradingagents/replay/` | `research-<name>.json/.html`, `<run>.html`, `reports-<run>/` |
| `~/.tradingagents/backtest/research/training-materials/` | `raw/`, `text/`, `sections/`, `index.json`, `progress.json`, `text-progress.json` |
| repo `research/` | `pro/*.json.gz` (check plans), `cq/prompts.md`, `cq/us_news.json`, `cq/store_plan.json`, `acs/plan.json`, `training/manifest.json`, `training/links-free.txt` |
| repo `tradingagents/learned/` | `oct21_report.json`, `oct22_report.json` (landing reports) |
| v2 `rows.db` | groups "Oct 21" (`pt_`, `rows_pt_*`) and "Oct 22" (`cq_`, `rows_cq_*`) |

---

## 11. Artifact links recorded

| page | link |
|---|---|
| Crypto-Predictor search + check | https://claude.ai/artifact/MPT37PzcrgjsF8fYpXXqLC |
| Pro Trader pilot | https://claude.ai/artifact/4j3qJsqWRnBqATYoenNksj |
| Pro Trader whole market | https://claude.ai/artifact/Ux8QUuwhhW5GcoF4W9yJVe |
| Confluence pilot | https://claude.ai/artifact/BkwHaSYNdkjoM68hu9JbME |
| Confluence all coins (12,861 picks) | https://claude.ai/artifact/LjdTJfkfFUKk3Lxw3QT9Nk |
| Confluence Prompt 2 check | https://claude.ai/artifact/8wi95wHAjnZDeBf4XcsDxG |
| 49 existing confluence types summed | https://claude.ai/artifact/KUSGMCCqF1vUNjxX1qrME6 |
| Why the system does not profit | https://claude.ai/artifact/Nbhge7m3MjVkF4R4qQTut3 |
| All coins x timeframes (v4 of page) | https://claude.ai/artifact/1CkQKpamRnvEqXQqp3vn4c |
| Every one of 226,380 skill strategies | https://claude.ai/artifact/8egaYi4Abxb9BgXDFZcQ8w |
| Reviewed GitHub repos' strategies | https://claude.ai/artifact/38jHY5XM5u2nuccx3jYYSq |
| Round-five room rule winners | https://claude.ai/artifact/UUNAie322TPyjJU8MaZtQo |

---

## 12. Open questions / things that looked wrong

1. **`cpw_shard.py` says its `rows-<N>.jsonl` are "for Stored strategies' Crypto-Predictor group", but no
   such group exists** in `rows_index.GROUPS` (only preset, classic, sep25, sep27ml, oct21, oct22), and
   CLAUDE.md says nothing was landed. The rows are computed and downloaded but nothing reads them.
2. **Quiet hours are not enforced everywhere.** `cq_search` and `acs` refuse a dispatch between 12:45am and
   5:00am; `cpw_search` and `pro_search` do not, though they use all 60 machines too.
3. **`research_merge.py` hard-codes its periods** (train Jul 01 - Sep 01, 2026, test Sep 01 → end).
   Merging any later research with it would mislabel its choosing and judging days.
4. **`docs/research/graveyard.md` says nothing from the confluence research was "filed into Stored
   strategies"** — true when written, but the same day the 12,861 picks were filed as group "Oct 22". The
   entry was never updated.
5. **The groups "Oct 21" and "Oct 22" are frozen snapshots** (the last 30 days as of Oct 20-22, 2026) and
   are not re-measured nightly, yet they sit beside live rows in Stored strategies; a reader filtering by
   win rate today sees two-month-old numbers. Their rows came from research that failed its own checks.
6. **Two sets of numbers for one confluence check:** CLAUDE.md quotes "+0.033R ... vs random", the
   why-it-does-not-profit note "+0.065R against random +0.0316R"; they agree (0.065 − 0.032 ≈ 0.033), but
   the graveyard quotes only the difference, which reads like the real pick's own figure.
7. **The GitHub-repo run does not cap a loss at liquidation**: 193,009 trades (1.8%) lost more than the
   $5 margin (−$1,458,973.90), so several repos (6%, 5%, 10% stops) look worse than they could trade.
   It changes no ranking, but the figures are not what the exchange would book.
8. **Several programs judge on overlapping "unseen" days.** CPW has no unseen days at all (stop/target
   chosen on the same 30 days); the acs v2 picks judge on the newest 15 days, a very short window; the
   skill runs' 30% split differs per coin by its age. Comparisons across programs are not like for like.
9. **No correction for the number of tries anywhere in these programs** (no Deflated Sharpe, no PBO),
   which both `knowledge/github-repos/BEST-PRACTICES.md` and the training analysis name as the top gap.
10. **`training_*` modules have no command line**; they are driven by inline `python -c` lines in the plan,
    so re-running the pipeline depends on reading that plan.
11. **`acs.home()` and the cpw/pro/cq homes resolve to the v1 store folder** (`~/.tradingagents/backtest`)
    even for v2-style work; fine today, but a reader looking under `~/.tradingagents/v2` will not find them.
