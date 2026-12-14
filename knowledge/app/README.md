# The analyzer-x app: every feature and every strategy

Written Dec 14, 2026 from a review of the whole repository: 154 Python modules (about 93,000 lines),
the React web app, 18 GitHub workflows and 491 test files. Nine helpers each read one area's code
(verified against CLAUDE.md and the docs, not copied from them) and wrote one detailed document. Each
area's summary is also saved in claude-mem (project `analyzer-x`, titles "analyzer-x map N/9"), so a
new session can recall it with a memory search.

## The app in one minute

The app looks for crypto and stock-token futures strategies on the Gate exchange and trades them in
PRACTICE accounts called rooms. GitHub's 60 machines (three accounts, 20 each) backtest every coin x
five timeframes (15m, 30m, 1h, 4h, 1d) every night with every real cost: the 0.075% fee each way, the
buy-sell gap of each trade's own minute (from Gate's order-book archive and the app's own recordings),
and funding. The results land in "Stored strategies" (Backtest v2). In each room a Smart Watcher
switches strategies on and off by their recent win rate. Forecasts predict which room rules will do
best, and several research programs searched for strategies that hold up on days they were not chosen
on. Real money is built but shut on Gate (no key).

The finding every research program reached: before costs the average trade earns about $0.00, and the
costs (about $0.23 per $100 traded) are the whole loss; strategies chosen from the past do no better
than random entries. The one lead that survived is trend-following on the cheapest crypto coins.

## The nine documents

| # | Area | What it covers |
|---|---|---|
| 1 | [Live runner and exchange](01-live-runner-and-exchange.md) | `auto_trader.py`: one runner per room, every entry check in order, practice and real orders, the ledger's actions, staking (flat, or doubling after a loss when the Martingale box is ticked), the one door to the exchange (`dataflows/exchange.py`), the live price feed, the shared price board |
| 2 | [Rooms, Smart Watcher, Forecast v2](02-rooms-watcher-forecast-v2.md) | every room ever configured (16), the watcher's switch-on and switch-off rules, the DEMO 30 DAYS figure, Backtest a room, Room strategies re-tested daily, Forecast v2's daily chain |
| 3 | [Backtest engine and costs](03-backtest-engine-and-costs.md) | `backtest_strategy`, Backtest v1 vs v2 (minute-exact exits), the grid (130 signals x 110 stop/target pairs = 14,960 per coin-timeframe), row ids, every cost and how per-minute costs are recorded and published |
| 4 | [Strategy catalog](04-strategy-catalog.md) | every signal: the 130 in the nightly grid (a table of all of them), and the stored groups Sep 25 Strat (`lx_`), Sep 27 ML (`ml_`), Oct 21 (`pt_`), Oct 22 (`cq_`), plus Crypto-Predictor (`cp_`) |
| 5 | [Cloud, jobs and stores](05-cloud-jobs-and-stores.md) | the 60 GitHub machines, all 18 workflows, every job kind, the live results door, the row index behind Stored strategies, where every store lives on disk |
| 6 | [Research programs](06-research-programs.md) | Crypto-Predictor switches, Pro Trader, confluence, all coins x all timeframes, the reviewed GitHub repos, the training materials - method and results |
| 7 | [Backtest v3](07-backtest-v3.md) | waiting post-only orders, equal-dollar risk, the four families (trend, breakout, strength, snap), the proof test, per-coin verdicts, the forward test |
| 8 | [Backtest v4, skill rooms, Forecast v4](08-backtest-v4-skill-rooms-forecast-v4.md) | the three Claude skills' strategies, real prices from recorded order books, the nightly chain, the practice follower, Forecast v4's 24,480 rule sets, the picker and the picker lab |
| 9 | [Web app, API and operations](09-web-app-api-and-operations.md) | every menu item and its routes (134), the supervisor's threads, `start.py`, the error issues and auto-fixer, hooks and skills |

Earlier knowledge in this folder: `../github-repos/` (36 reviewed GitHub repos, their best practices
and their backtest results) and `../sources/` (the free training materials).

## State on Dec 14, 2026 (the PC was off from about Dec 04)

- **Every room is off.** `profiles.shown()` is empty, so Auto Trade shows only the Main tab (every
  room's past trades). The picker switched the three skill rooms off between Nov 13 and Nov 17, 2026.
- **Backtest v2** was last refreshed Dec 03, 2026: 12,498,229 listed rows over 5,262 coin-timeframes.
- **Backtest v3's forward test** (148 trend strategies on 4h, followed hourly since Nov 05, 2026, no
  orders) stood at +$547.19 over 651 closed trades on Dec 03, 2026.
- **Forecast v2** last finished Dec 03, 2026; its best rule set beat random picks only 41 times in 100.

## Problems the review found (none fixed yet)

1. **Backtest v4's nightly refresh and the skill rooms' followers have been stopped since Nov 19, 2026
   5:00pm.** `~/.tradingagents/v4/daily_state.json` and the three rooms' `v4_follow.json` are filled
   with blank (zero) bytes, all written at that same minute - most likely a power cut during a write.
   The code refuses to overwrite a file it cannot read, so nothing restarts until those files are moved
   aside. (`forecast_v2.publish` swaps files in without forcing them to disk first.)
2. **The daily update leaves out the 1d timeframe** (`DAILY_TFS` has 15m, 30m, 1h, 4h), so 1d rows in
   Stored strategies date from Oct 19, 2026.
3. **`cf_fundfade` can never fire live**: it reads funding in the backtest, but the runner never passes
   funding to signals.
4. **CLAUDE.md is out of date in places**: the runner doubles the stake after a loss when a room's
   Martingale box is ticked (operator, Sep 17, 2026), not "flat always"; the order of the entry checks
   differs; the `blocked` ledger action is no longer written.
5. **Smaller ones**: stoch14 and willr14 are the same rule measured twice; the error fixer pushes to 2 of
   the 3 GitHub accounts; the exchange-keys panel saves to the MEXC store; `/` opens an off-menu v1
   page; two RCA entries share the id RCA-2026-11-17-A; `sweep_orchestrator` dispatches to one account;
   device-name junk folders (CON, AUX, NUL) sit in the v3 research store; Crypto-Predictor rows are
   written for a Stored strategies group that does not exist; no research corrects its winner for the
   number of tries (no Deflated Sharpe or PBO).

Each document ends with its own "Open questions" section with the details.
