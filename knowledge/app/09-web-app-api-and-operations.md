# 09 — The web app, the API server and operations

Written Dec 14, 2026 from the code on `main` (head `5ac57fe02d13`). Everything here was read
from the files named; where `CLAUDE.md` and the code disagree, it is said in the last section.

---

## In one minute

The app you use in the browser is two programs on this PC. The **page** (a Next.js / React site,
port **8503**) draws every screen; the **back end** (`tradingagents/api.py`, a FastAPI server,
port **8787**) answers every question the page asks. The page passes everything under `/api/*`
straight through to the back end, so you only ever open one address: `http://localhost:8503`.

The back end does two jobs. It answers **134 routes** (98 GET, 36 POST) — every list, button
and filter on every screen. And when it starts, it runs a **supervisor**: a loop every 30
seconds that restarts anything that died (the trading rooms' runners, the row indexer, the
order-book recorder, crashed jobs) and starts the daily chains (nightly backtest update, cost
replay, Forecast v2, room re-tests, Backtest v4's refresh, the skill-room follower, the picker
lab). Separate threads switch practice strategies on and off (every 60 s), rebuild each
strategy's last 30 days (every 10 min), file every error as a GitHub issue (every 2 min) and
save the logs of red GitHub machines (every 10 min).

The menu has six entries: **Auto Trade** (with Errors, Forecast and Forecast v4 under it),
**Candles**, **Backtest**, **Backtest v3**, **Backtest v4** and **Claude skills**. The v1 Backtest
and Candles pages still exist at `/backtest` and `/candles` but are off the menu, and starting
v1 work is refused.

Operations: `python start.py` (or `start.cmd`) starts both programs, `start.py api` restarts only
the back end and the rooms (the page stays up), `start.py stop|status`. Errors become GitHub
issues on `jeremydevera/analyzer-x` and an unattended `claude -p` "fixer" checks each one (at
most 8 a day). Every prompt you type is recorded verbatim into `docs/OPERATOR-ASKS.md` by a
Claude Code hook (2,039 entries as of Dec 14, 2026 9:43am). Every fixed bug is written into
`docs/RCA.md` (332 entries, Sep 09 - Nov 18, 2026). There are 46 Claude skills in
`.claude/skills/`.

**State on Dec 14, 2026** (measured, see the last section): the site is up (API started 9:26am);
all three skill rooms were switched off by the daily picker (Nov 13-17, 2026), so Auto Trade shows
only its Main tab; and Backtest v4's daily refresh and all three rooms' follower records have been
**unreadable since Nov 19, 2026 5:00pm** — the files are full of zero bytes, so the refresh
reports itself stopped and waits for someone to move them aside.

---

## Contents

1. [How the pieces fit together](#1-how-the-pieces-fit-together)
2. [Starting, stopping and restarting](#2-starting-stopping-and-restarting)
3. [The menu at a glance (menu → shows → routes → back end)](#3-the-menu-at-a-glance)
4. [Every screen in detail](#4-every-screen-in-detail)
5. [The header and things on every page](#5-the-header-and-things-on-every-page)
6. [Every API route, grouped by screen](#6-every-api-route-grouped-by-screen)
7. [The supervisor and every background thread](#7-the-supervisor-and-every-background-thread)
8. [Errors become GitHub issues; the fixer checks them](#8-errors-become-github-issues-the-fixer-checks-them)
9. [GitHub machines' errors](#9-github-machines-errors)
10. [Smaller operations modules](#10-smaller-operations-modules)
11. [Scripts and deploy files](#11-scripts-and-deploy-files)
12. [Claude Code setup: hooks and skills](#12-claude-code-setup-hooks-and-skills)
13. [docs/OPERATOR-ASKS.md — how your words are recorded](#13-docsoperator-asksmd)
14. [docs/RCA.md — the bug log](#14-docsrcamd)
15. [Guard tests for this area](#15-guard-tests-for-this-area)
16. [Strategies in this area](#16-strategies-in-this-area)
17. [Open questions / things that looked wrong](#17-open-questions--things-that-looked-wrong)

---

## 1. How the pieces fit together

**In plain words:** the screen and the brain are separate programs, and the trading and the long
jobs are separate programs again, so closing the browser or rebuilding the page never stops a
trade or a backtest.

| piece | port | what it is | started by |
|---|---|---|---|
| Page (UI) | 8503 (`UI_PORT`) | Next.js 16 / React 19 / Tailwind 4 (TailAdmin template), production build | `start.py start` (`npx next start -p 8503`) |
| Back end (API) | 8787 (`API_PORT`), bound to 127.0.0.1 | FastAPI, `uvicorn tradingagents.api:app` | `start.py start` / `start.py api` |
| Room runners | none | `python -m tradingagents.auto_trader run`, one per room (`TA_PROFILE`) | Auto Trade's START RUNNER; restarted by the supervisor |
| Jobs | none | detached processes from `db_jobs` (downloads, backtests, collects, exports) | buttons; the daily update |
| Row indexer, order-book recorder | none | `rows_index --build`, `app_books` recorder | the supervisor |
| Live results door | 127.0.0.1:8788 | `live_ingest` (write-only, signed, behind a Cloudflare tunnel) | see CLAUDE.md "The live door" |

* **The proxy.** `webapp/next.config.ts` rewrites `/api/:path*` to `API_ORIGIN`
  (default `http://127.0.0.1:8787`), with `experimental.proxyTimeout = 1_800_000` (30 minutes),
  because Next's default 30 s timeout killed the operator's CSV downloads twice at 30.018 s and
  30.017 s. CORS in `api.py` allows only `localhost:3000` / `127.0.0.1:3000` (the dev server).
* **Which room a request is for.** `api.py:_ProfileMiddleware` reads the `X-TA-Profile` header
  (or `?profile=`) and sets `profiles.current()` for the request; an unknown room answers 404
  with the list of rooms. The browser sends the header only on `/api/trade/*` and `/api/ledger`
  (`webapp/src/lib/api.ts`, `setProfile` / `withProfile` / `roomBound`). No header = the room
  `main` (printed #09439DC2).
* **Which store a request is for.** Backtest v1 and v2 share most routes. v2's are the same paths
  under `/api/v2/...`; the route sets the `api._STORE` ContextVar to `stores.V2` (and
  `rows_index.using_db(...)`) for the length of the call. In the browser, `storeApi("v2")` in
  `lib/api.ts` builds every URL with the `/api/v2` prefix and picks the `_v2` job kinds
  (`download_v2`, `backtest_v2`, `btupdate_v2`).
* **Request lanes in the browser.** `lib/api.ts` lets at most `MAX_LANES = 4` requests run at
  once, keeps one lane for the header ("chrome") and gives rooms behind their tabs up to
  `BEHIND_LANES = 2`; a request whose page you left is dropped (`PageLeft`). Panels refresh with
  `lib/live.ts:useLiveRefresh` — they poll only while the browser tab is visible and fetch at
  once when you come back.
* **A new build reloads open tabs.** `next.config.ts` stamps one `BUILD_ID` into both halves;
  `components/NewVersionReload.tsx` asks `app/build-version/route.ts` every 20 s and reloads the
  tab when the server's build differs (Sep 29, 2026: *"i thought everyting you change will
  reflect to web autoamtically"*). Guard: `tests/test_an_open_tab_takes_a_new_build.py`.
* **Dates.** Every printed date goes through `fmtWhen` / `fmtWhenMs` in `lib/api.ts` (browser) or
  `positions_view.fmt_when` (Python): `Aug 03, 2026 8:03pm`.
* **The exchange's name.** Screens read it from `GET /api/venue` (`lib/venue.tsx`, `useVenueName`),
  never a literal "Gate" or "MEXC".

---

## 2. Starting, stopping and restarting

**In plain words:** one Python file starts the whole app on any computer; one command restarts
just the brain without taking the page down; nothing is ever killed by name, only by its process
number.

**Where:** `start.py` (413 lines), wrappers `start.cmd` (Windows: finds `.venv\Scripts\python.exe`)
and `start.sh` (macOS/Linux: `.venv/bin/python`), doc `docs/RUNNING.md`.

| command | what it does |
|---|---|
| `python start.py` / `start.py start` | waits for downloads in flight (up to `RESTART_WAIT_S` = 900 s, asking `GET /api/system/busy` every 5 s), frees 8787 (tree=False, so runners and jobs survive) and 8503 (tree=True), starts the API, runs `npm run build` in `webapp/` (a failed build is copied to `.run/build-failed.log`), starts `npx next start -p 8503`, waits up to `READY_SECONDS` = 30 s for health |
| `start.py api` | restarts ONLY the back end and the rooms: frees 8787, starts the API, probes `/api/health` up to `API_READY_TRIES` = 12 times with a 15 s timeout each, then runs `python -m tradingagents.room_restart` (each wanted room's runner ended by pid and started again on the new code; a room's WANT flag is never touched). Exit 0 ok, 1 back end did not answer (a bell is rung), 3 refused (under `TA_FIXER` with uncommitted code in `tradingagents/` or `start.py`), 4 a room failed to restart |
| `start.py stop` | waits for downloads, frees both ports by pid |
| `start.py status` | prints the pid on each port and whether the UI proxies the API |
| `--now` | skips the download wait |

Details that matter:

* **Ports are freed by PID, never by name** (`port_pids` via `netstat -ano` on Windows, `lsof`
  elsewhere) — `pkill -f streamlit` once killed the operator's own server.
* **No window.** `spawn()` uses `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW` on Windows, never
  `DETACHED_PROCESS` (RCA-2026-10-14-G: 695 leftover windows, ~13 GB of 16). Guard:
  `tests/test_detached_spawns.py`.
* **Environment.** The API gets `PYTHONUTF8=1` and `PYTHONUNBUFFERED=1`; every job inherits them.
* **Logs** go to `.run/` in the repo: `api.log` (the previous run kept as `api.prev.log`,
  `keep_previous`), `ui.log`, `build.log`, pid files `api.pid`, `ui.pid`. The error filer reads
  `.run/api.log`.
* **A restart never cuts a download** (RCA-2026-09-24-D; `tests/test_a_restart_never_cuts_a_download.py`).
* Guards: `tests/test_start_launcher.py`, `tests/test_start_api_only.py`, `tests/test_room_restart.py`.

`docs/RUNNING.md` (76 lines) repeats the commands, the "first time on a new machine" steps
(`python -m venv .venv`, `pip install -e .`, `cd webapp && npm install`), the port table, the dev
server (`npm run dev` on port 3000) and how to run the old Streamlit `app.py` on 8504.

**Status:** live. On Dec 14, 2026 `start.py status` showed 8787 held by pid 25172 and 8503 by
21788, health ok; `.run/api.pid` was written 9:26am.

---

## 3. The menu at a glance

The menu is `webapp/src/layout/AppSidebar.tsx`. The home page `/` redirects to `/backtest`
(the v1 page, off the menu — see section 17).

| menu item | path | what it shows | API routes it calls | back-end modules |
|---|---|---|---|---|
| Auto Trade → Auto Trade | `/trade` | the **Main** tab (every room strategy's past trades) and one tab per shown room: status ribbon, positions, strategies grid, watcher, keys, trade history, profit calendar, runner feed; a skill room shows its follower panel instead of strategies/watcher/keys | `/api/trade/profiles`, `/api/trade/summary`, `/api/trade/positions`, `/api/trade/positions/close`, `/api/trade/feed`, `/api/trade/strategies`, `/api/trade/settings` (GET/POST), `/api/trade/losscap/reset`, `/api/trade/record/reset`, `/api/trade/runner/start`, `/stop`, `/api/trade/halt`, `/api/trade/panic`, `/api/trade/supervisor` (GET/POST), `/api/trade/watcher` (GET/POST), `/api/trade/credentials*`, `/api/trade/history`, `/api/trade/history/rooms`, `/api/trade/pnl/daily`, `/api/trade/log`, `/api/trade/v4-follow`, `/api/reports/file/{name}`, `/api/jobs/stratbt` | `auto_trader`, `profiles`, `positions_view`, `strategy_watcher`, `rolling30`, `local_history`, `v4_follow`, `v4_picker`, `supervisor`, `dataflows.exchange`, `mexc_credentials` |
| Auto Trade → Errors | `/errors` | **Deployed Tabs**: every room's errors, grouped and paged; **GitHub machines**: every red GitHub job with its saved log | `/api/errors/rooms`, `/api/errors/github`, `/api/errors/github/log` | `room_errors`, `github_errors` |
| Auto Trade → Forecast | `/forecast-v2` | Backtest a room, Room strategies, Streaks, Best room rules this month, the prompts with copy buttons | `/api/forecast-v2`, `/api/forecast-v2/streaks`, `/api/forecast-v2/rules`, `/api/forecasts/room-backtest`, `/api/rooms/replay`, `/api/forecasts/room-strategies`, `/api/forecasts/room-strategies/trades`, `/api/forecasts`, `/api/forecasts/live`, `/api/forecasts/new` | `forecast_v2_api`, `forecast_v2`, `forecast_rules`, `room_forecasts`, `room_stats`, `room_strategies`, `room_replay` / `watcher_replay` |
| Auto Trade → Forecast v4 | `/forecast-v4` | counts of the walk over Backtest v4, **Best switch-on rules this month** (filters, ten a page, a pop-up with calendar and a clicked day's trades), **Rooms** (each picker rule as a room, day-by-day deploy/undeploy log) | `/api/forecast-v4`, `/rules`, `/rules/{id}/days`, `/rules/{id}/day`, `/rooms`, `/rooms/{id}` | `forecast_v4`, `v4_picker_rooms`, `v4_picker_lab` |
| Candles | `/candles-v2` | the 1-minute candle store: download / update / stop, completeness, gaps, lost pairs, pending, download history, candles by month with delete | `/api/v2/candles/pending`, `/gaps`, `/lost`, `/completeness`, `/download-history`, `/api/jobs/download_v2*`, `/api/storage/months`, `/api/storage/months/delete`, `/api/system`, `/api/system/staleness` | `db_jobs`, `market_db`, `candle_index`/`storage_months`, `sysmon` |
| Backtest | `/backtest-v2` | jobs panel (BACKTEST, UPDATE ALL BACKTESTS, GitHub runs per machine, daily update switch, delete delisted / months), **Stored strategies** (filters, find by id, CSV, each row's trades and UPDATE THIS BACKTEST), the account forecast (every switched-on row replayed together), storage | `/api/jobs/*_v2`, `/api/backtest/capacity`, `/api/backtest/plan`, `/api/backtest/deployed`, `/api/cloud/status`, `/dispatch`, `/cancel`, `/merge`, `/forget`, `/api/v2/daily-update`, `/api/storage/delisted`, `/api/v2/strategies`, `/count`, `/facets`, `/trades`, `.csv`, `/export*`, `/api/strategies/{id}/update?store=v2`, `/api/strategies/reindex`, `/api/v2/portfolio`, `/api/v2/backtest/storage`, `/api/venue`, `/api/contracts` | `rows_index`, `backtest_report`, `market_sweep`, `cloud_sweep`, `cloud_autopilot`, `daily_update`, `db_jobs`, `portfolio_replay`, `screen_log`, `csv_download`, `missing_row` |
| Backtest v3 | `/backtest-v3` | run one coin and one idea the v3 way (waiting orders, its own exit, fixed risk); the tested-ideas check; the forward test | `/api/v3/options`, `/api/v3/run`, `/api/v3/forward` | `v3_page`, `v3_engine`, `v3_verdicts`, `v3_forward` |
| Backtest v4 | `/backtest-v4` | every Claude-skill strategy with every trade, Backtest v2's filters, the daily refresh's state | `/api/v4/strategies`, `/api/v4/facets`, `/api/v4/strategies/trades`, `/api/v4/daily` | `v4_store`, `v4_daily` |
| Claude skills | `/claude-skills` | the 46 skills grouped by what they are for; click a tile for its whole SKILL.md | `/api/claude-skills`, `/api/claude-skills/{name}` | `claude_skills` |
| (off menu) | `/backtest` | v1 Backtest: jobs, logs, stored strategies, storage, deployment history, backtest history | the v1 versions of the Backtest routes, plus `/api/backtest/logs`, `/api/backtest/pending/resolve`, `/api/ledger`, `/api/deployments`, `/api/backtest/history`, `/api/backtest/storage` | same as Backtest, v1 store |
| (off menu) | `/candles` | v1 candle store (five timeframes) | v1 candle routes, `/api/storage/by-coin`, `/api/storage/coverage` | same as Candles, v1 store |
| (off menu) | `/forecast` | the first Forecast page: saved forecasts and "make a new forecast" | `/api/forecasts`, `/api/forecasts/new`, `/api/forecasts/live` | `room_forecasts`, `room_stats` |

Header on every page (section 5): `/api/health`, `/api/jobs`, `/api/notifications`,
`/api/notifications/read`, plus `/api/system` and `/api/system/staleness` beside job bars.

---

## 4. Every screen in detail

### 4.1 Auto Trade (`/trade`)

**What it is:** the trading terminal. The first tab, **Main**, is not a room: it lists every room
strategy's closed trades in one table with a Room column (operator, Oct 14, 2026: *"the main tab is
for seeing all room strategy past trades"*). Every other tab is one **room** — a trading profile
with its own settings, positions, trade record and calendar.

**Where:** `components/trade/AutoTradeScreen.tsx` (tabs; `RoomBody` per room, `AllRoomsBody` for
Main). The tab list is `PROFILES` in `lib/api.ts`, held equal to `profiles.shown()` by a test.

**Room panels** (`RoomBody`, in screen order):

| panel | file | what it shows / does | routes |
|---|---|---|---|
| Status ribbon | `SummaryRibbon.tsx` | runner up/down, modes, wallet, today, all-time, open; START RUNNER / STOP RUNNER, HALT ENTRIES / RESUME ENTRIES (a kill file blocks new entries; open positions keep their brackets), PANIC (needs `{"confirm": true}`; halts and closes every position at market), auto-restart toggle | `/api/trade/summary`, `/runner/start`, `/runner/stop`, `/halt`, `/panic`, `/supervisor` |
| Positions | `PositionsPanel.tsx` | open positions on both books (practice and real), ten a page, live price, close one at market | `/api/trade/positions`, `/positions/close`, `/feed` |
| Strategies grid | `StrategiesGrid.tsx` | deployed strategies (or the whole catalog), coins per strategy, books (practice / real), SAVE CONFIG, RESET CAP (forgive today's counted loss), RESET W/L (archives, never deletes), a per-strategy backtest | `/api/trade/strategies`, `/settings`, `/losscap/reset`, `/record/reset`, `/strategies/backtest`, `/api/jobs/stratbt`, `/api/reports/file/{name}` |
| Watcher | `WatcherPanel.tsx`, `SmartWatcherBox.tsx` | the room's watcher rules, what it runs, one page of its decisions; the "Smart Watcher" box (ticked = mode `act`, unticked = `off`) and the "trades real money" box | `/api/trade/watcher` (GET/POST `{"mode"}`, `{"live"}`, `{"cfg"}`) |
| Exchange keys | `CredentialsPanel.tsx` | where the keys came from (masked), save, forget, test (read, order, rest a stop) | `/api/trade/credentials`, `/forget`, `/test` |
| Trade history | `TradeHistory.tsx`, `DayTrades.tsx` | closed trades of one book, newest first, running total, monthly summary, paged on the server | `/api/trade/history` (`/history/rooms` on Main) |
| Profit calendar | `PnlPanel.tsx` (uses `calendar/`) | realized profit per day | `/api/trade/pnl/daily` |
| Runner feed | `FeedPanel.tsx` | the runner's own log lines | `/api/trade/log?n=200` |

**Skill rooms** (`follows: "v4"`, Nov 10, 2026) show the ribbon, positions, **Follows Backtest v4**
(`V4FollowPanel.tsx` → `GET /api/trade/v4-follow`: the rule in words, today's switched-on
strategies with their last-30-day record, the daily refresh, yesterday's agreement with the
backtest), history, calendar and feed — never the strategies grid, watcher or keys. Every write that
would arm something in such a room answers 409 (`api.py:_refuse_follower_room`, used by
`POST /api/trade/watcher`, `/settings`, `/losscap/reset`, `/record/reset`, `/runner/start`).

**How it works:** each tab's panels send `X-TA-Profile: <room id>`; the API's middleware routes the
request to that room's folder (`~/.tradingagents/profiles/<ID>/`, the room `main` being
`~/.tradingagents` itself). Hidden tabs keep loading but in the "behind" lanes.

**Status:** live, but on Dec 14, 2026 **no room tab is shown**: `profiles.shown()` is empty because
the ten older rooms and #09439DC2 were retired on Nov 11, 2026 and the three skill rooms
(#D7EN8BNV, #RSS7CUKH, #7T3VJU82) were switched off by the daily picker
(`~/.tradingagents/v4/picker.json`: #RSS7CUKH and #7T3VJU82 on Nov 13, 2026 8:53pm, "a whole month
lost money (worst -5.15), and no other rule set passes"; #D7EN8BNV on Nov 16, 2026 8:46pm / last
log line Nov 17, 2026 8:52pm, "worst -0.09"). So the screen is the Main tab only. The supervisor
still restarted the retired rooms' runners at this start (their runners exist only to finish open
practice trades, by design).

Guards: `tests/test_api_trade.py`, `tests/test_every_profile_is_its_own_room.py`,
`tests/test_main_tab_shows_every_rooms_trades.py`, `tests/test_skill_rooms_screen.py`,
`tests/test_skill_room_cover_waits_only_on_its_panels.py`, `tests/test_trade_panels_self_heal.py`,
`tests/test_the_positions_table_pages_at_ten.py`, `tests/test_the_trade_tables_work_on_a_phone.py`,
`tests/test_history_shows_the_trades_not_the_refusals.py`, `tests/test_the_watcher_panel_says_what_it_did.py`.

### 4.2 Auto Trade → Errors (`/errors`)

**What it is:** one page that answers "what went wrong" — each room's errors, and each failed
GitHub machine with its log.

* **Deployed Tabs** (`components/errors/DeployedTabsErrors.tsx` → `GET /api/errors/rooms` →
  `room_errors.report`): every room's log errors grouped by kind and normalised message, filtered and
  paged on the server. Its first read takes ~30 s on this disk, so the API warms it in a thread at
  startup (`room-errors`).
* **GitHub machines** (`GithubMachinesErrors.tsx` → `GET /api/errors/github`, `/api/errors/github/log`
  → `github_errors.listing` / `log_text`): see section 9.

Guards: `tests/test_the_errors_tab_shows_each_rooms_errors.py`, `tests/test_github_errors_are_saved.py`.
**Status:** live.

### 4.3 Auto Trade → Forecast (`/forecast-v2`)

**What it is:** THE Forecast page since Oct 02, 2026 (*"can i merge forecast to forecast v2"*). Top to
bottom: **Backtest a room** (`RoomForecasts.tsx:RoomBacktest` → `/api/forecasts/room-backtest` and the
day-by-day replay `/api/rooms/replay`), **Room strategies** (`RoomStrategiesSection` →
`/api/forecasts/room-strategies`, `/trades`: every winner prompt 4 kept, re-measured over the chosen
dates), then `ForecastV2.tsx` (**Streaks** `/api/forecast-v2/streaks`, **Best room rules this month**
`/api/forecast-v2/rules`, header `/api/forecast-v2`), then `RoomsAndBacktest` (the **prompts** with copy
buttons). Every list pages ten at a time with `components/common/PageButtons.tsx`
(`forecast_v2_api.PER_PAGE = 10`).

Back end: `forecast_v2_api.py` (filters and pages), `forecast_v2.py`, `forecast_rules.py`,
`forecast_v2_daily.py` (the daily GitHub chain, started from the supervisor), `room_forecasts.py`
(saved forecasts), `room_strategies.py` / `room_strategies_daily.py`. Full rules in CLAUDE.md
"Forecast v2 predicts; it never switches anything".

Guards: `tests/test_forecast_v2.py`, `tests/test_forecast_pages_like_auto_trade.py`,
`tests/test_the_forecast_pages_ten_rows.py`, `tests/test_replay_page.py`.
**Status:** page live; it predicts and switches nothing. (With every room retired, "Backtest a room"
has no shown room to pick — not checked on screen.)

### 4.4 Auto Trade → Forecast v4 (`/forecast-v4`)

**What it is:** Forecast v2's question — "which switch-on rule would have made money" — asked over
Backtest v4's skill-strategy trades, walked forward day by day.

**Where:** `components/forecast/ForecastV4.tsx` (684 lines). Sections: the header counts
(`GET /api/forecast-v4`), **Best switch-on rules this month** (`GET /api/forecast-v4/rules`: every
filter on the server — window, win rate, trades, money rule `none|made|pf15`, TP rule, stop cap,
timeframe, skill, coin cost, "made money at real prices" — ten a page, base-margin box; clicking an id
opens a **pop-up** (`Modal`, Nov 13, 2026) with the calendar `GET /rules/{id}/days` and the clicked day's
trades `GET /rules/{id}/day?day=`), and **Rooms** (`GET /api/forecast-v4/rooms`, `/rooms/{id}`: each of
the picker lab's 20 picker rules as a room, window = last N days or a date range, default this month,
"made money in these days" ticked; a room's log lists the switch-ons it deployed and undeployed each
UTC day). The Streaks route `/api/forecast-v4/streaks` still answers but the section was removed on
Nov 12, 2026.

Back end: `forecast_v4.py` (file `~/.tradingagents/v4/forecast.json`, 60 MB on Nov 18, 2026, plus
`walk-<built_s>/` folders), `v4_picker_rooms.py` (reads the picker lab's newest run),
`v4_picker_lab.py`. Guards: `tests/test_forecast_v4.py`, `tests/test_forecast_v4_calendar.py`,
`tests/test_forecast_v4_cheap_coins.py`, `tests/test_v4_picker_rooms.py`.
**Status:** page live; its data stopped advancing on Nov 18, 2026 9:43pm (last `forecast.json`) because
the daily refresh is stopped (section 17).

### 4.5 Candles (`/candles-v2`)

**What it is:** the 1-minute candle store behind Backtest v2 — download, top up, see what is missing.
Candles change only when you press a button; nothing tops them up by itself (the supervisor comment:
`candle_autopilot` was removed on Sep 09, 2026 after *"i dont want it, it will only update when i click
update candle button"*).

**Where:** `components/candles/DownloadScreen.tsx` (`store="v2"`), `DownloadHistory.tsx`,
`MonthsPanel.tsx`, `jobs/JobProgress.tsx` (shows `/api/system` CPU and RAM), `jobs/StaleCode.tsx`
(`/api/system/staleness`: which long process still runs old code). Routes: `/api/v2/candles/pending`,
`/gaps`, `/lost`, `/completeness` (contracts x 1m against v2's parquet, missing pairs named),
`/download-history`, `/api/jobs/download_v2` start/stop/status, `/api/storage/months` and
`POST /api/storage/months/delete` (409 for the current month, a running writer or a delete already
running).

Guards: `tests/test_candles_lost_route.py`, `tests/test_download_history_tabs.py`,
`tests/test_candle_update_reliability.py`. **Status:** live (v1 `/candles` off the menu; starting v1
`download` is refused, `db_jobs.V1_OFF = ("download", "backtest", "btupdate")`).

### 4.6 Backtest (`/backtest-v2`)

**What it is:** Backtest v2 — the same signals as v1 with every exit settled minute by minute,
measured on GitHub, stored on G:. The page, top to bottom (`app/(admin)/backtest-v2/page.tsx`):

1. **Jobs panel** (`components/backtest/JobsPanel.tsx`, 807 lines): BACKTEST, UPDATE ALL BACKTESTS
   (`btupdate_v2`), STOP, SWITCH TO GITHUB ACTIONS (hand-off), the GitHub runs per machine
   (`/api/cloud/status`, `/cancel`, `/merge`, `/forget`, `/dispatch`), the cost estimate
   (`/api/backtest/plan`), where it would run (`/api/backtest/capacity`), the switch for the
   once-a-day update (`GET/POST /api/v2/daily-update`), DELETE N DELISTED (`/api/storage/delisted`) and
   delete months.
2. **Stored strategies** (`StrategiesPanel.tsx`, 2,447 lines, the biggest component): the filtered
   list (`/api/v2/strategies`, exact count `/api/v2/strategies/count`, dropdown values
   `/api/v2/strategies/facets`), find by id, a row's trade-by-trade log
   (`POST /api/v2/strategies/trades`, replayed from 1-minute candles), the row's UPDATE THIS BACKTEST
   (`POST /api/strategies/{row_id}/update?store=v2` → job `pairbt_v2`), CSV (`/api/v2/strategies.csv`
   streamed, or the full CSV built in the background via `/api/v2/strategies/export`, `/export/file`, or
   a command line that saves to `G:\Download\yyyy-mm-dd\` via `/export/command`), and REINDEX
   (`POST /api/strategies/reindex`). Every Apply and CSV download is logged by `screen_log` (section 10).
3. **Account forecast** (`PortfolioForecast.tsx` → `GET /api/v2/portfolio?book=demo|live`:
   `portfolio_replay.forecast` — every switched-on row replayed together through the runner's gates,
   beside what practice actually did).
4. **Storage** (`BacktestStorage.tsx` → `/api/v2/backtest/storage`).

Back end: `rows_index` (the SQLite list `~/.tradingagents/v2/rows.db`), `backtest_report`,
`market_sweep`, `cloud_sweep`, `db_jobs`, `daily_update`, `missing_row` ("why is this id not listed").
Guards: `tests/test_api.py`, `tests/test_empty_page_is_not_an_empty_store.py`,
`tests/test_the_table_counts_its_rows_exactly.py`, `tests/test_the_strategies_route_never_waits_on_status.py`,
`tests/test_row_update_button.py` and the other `test_the_row_update_*` files,
`tests/test_the_filter_starts_at_tp_over_sl_and_30_days.py`, `tests/test_filter_ui_grouped.py`,
`tests/test_the_update_runs_itself_once_a_day.py`, `tests/test_the_update_confirm_names_the_whole_queue.py`.
**Status:** live.

### 4.7 Backtest v3 (`/backtest-v3`)

**What it is:** one coin and one idea run "the v3 way" on request — a waiting (post-only) order, the
idea's own exit, the same dollar risk every trade, every cost — plus the tested-ideas check and the
forward test.

* `V3Runner.tsx` → `GET /api/v3/options` (coins, the five timeframes, every stored signal, the four v3
  families, windows, risk box) and `POST /api/v3/run` (`v3_page.run` / `run_family`: reads only, no order,
  no store). Default risk $1 (the box); the research itself measures at $5.
* `V3Check.tsx`: the tested ideas from `verdicts.json` ("Check only — N coins, not the proof").
* `V3Forward.tsx` → `GET /api/v3/forward`: the 148 forward-tested rows (`research/v3/forward.json`),
  walked hourly by `v3_forward`.

Guards: `tests/test_backtest_v3_tab.py`, `tests/test_backtest_v3_tab_families.py`,
`tests/test_backtest_v3_tab_no_trade_words.py`, `tests/test_v3_forward.py`. **Status:** live, reads only.

### 4.8 Backtest v4 (`/backtest-v4`)

**What it is:** every strategy the Claude skills measured, with all its trades, filtered like Backtest v2.
`components/backtest-v4/V4Strategies.tsx` → `GET /api/v4/strategies` (every filter in the query:
min win rate, min trades, min profit at the base margin, min months green, max worst dip, max TP %,
max SL % (both ceilings), last N days/months re-added over trades that closed in the window, unseen
days only, made-money boxes, find by id, base margin), `GET /api/v4/facets`,
`GET /api/v4/strategies/trades`, `GET /api/v4/daily` (the refresh's state; reads only). Back end:
`v4_store.py` (`~/.tradingagents/v4/rows.db`, 0.77 GB on Nov 18, 2026), `v4_daily.py`.
Guards: `tests/test_backtest_v4_tab.py`, `tests/test_backtest_v4_store.py`.
**Status:** page live; data frozen at the Nov 18, 2026 build because the refresh is stopped.

### 4.9 Claude skills (`/claude-skills`)

**What it is:** a page listing every Claude skill in `.claude/skills/`, grouped by purpose, in plain
words (operator, Oct 15, 2026). `components/skills/ClaudeSkills.tsx` → `GET /api/claude-skills`
(`claude_skills.listing`), and clicking a tile opens `SkillDoc.tsx` → `GET /api/claude-skills/{name}`
(`claude_skills.skill_doc`: the whole SKILL.md plus the other notes in the folder, each extra .md up to
`DOC_MAX` = 120,000 bytes, all together `DOCS_MAX` = 600,000). The list is read from the folders on every
call, so a new skill appears without a restart; a skill not in `claude_skills.SKILLS` shows under "Not
sorted yet". "Runs by itself" is read from the skill's text or CLAUDE.md's "ALWAYS ON — `name`" lines
(10 such on Dec 14, 2026). Guard: `tests/test_the_claude_skills_tab.py` (fails until a new skill is sorted).

Groups on Dec 14, 2026: Coding 5, Checking the screen 6, Finding strategies 6, Trading checks 2,
Automation 2, How I talk to you 5, Design 13, Animation 5, **Not sorted yet 2 (`ai_stats`,
`crypto_skills`)** — so that test should be failing now (section 17).

### 4.10 Off-menu pages

* `/backtest` (v1): JobsPanel, LogsPanel (`/api/backtest/logs`, RESOLVE PENDING
  `POST /api/backtest/pending/resolve`), StrategiesPanel (v1 store), BacktestStorage, HistoryPanel
  (deployment history from `/api/deployments` and trades from `/api/ledger?actions=`), BacktestHistory
  (`/api/backtest/history`). Kept because live trades' ids may still be v1 ids; starting v1 jobs is
  refused with 409 (`db_jobs.v1_off_why`).
* `/candles` (v1): `DownloadScreen` for the five timeframes; `StoragePanel` (`/api/storage/by-coin`,
  `/api/storage/coverage`).
* `/forecast`: `RoomForecasts` default export — saved forecasts (`/api/forecasts`), the live room
  numbers (`/api/forecasts/live`, served from a background copy the supervisor refreshes) and "make a
  new forecast now" (`POST /api/forecasts/new`). Guard: `tests/test_the_forecast_tab_shows_saved_forecasts.py`.

---

## 5. The header and things on every page

| widget | file | polls | route |
|---|---|---|---|
| API status chip ("API unreachable") | `components/header/ApiStatus.tsx` | every 10 s | `GET /api/health` (must only list a directory: `parquet_store.sizes(rows=False)`) |
| Bell (notifications) | `components/header/NotificationDropdown.tsx` | every 20 s | `GET /api/notifications?limit=30`, `POST /api/notifications/read` (module `notifications`) |
| Running jobs | `components/header/RunningJobs.tsx` | every 4 s | `GET /api/jobs` (every job kind in one call: `api.JOB_KINDS` = sorted `db_jobs.FILES`: backtest, backtest_v2, btupdate, btupdate_v2, collect, collect_v2, download, download_v2, export, export_v2, pairbt, pairbt_v2, stratbt) |
| Theme toggle | `components/common/ThemeToggleButton.tsx` | — | — |
| New build reload | `components/NewVersionReload.tsx` | every 20 s | `/build-version` (Next's own route, not `/api`) |

---

## 6. Every API route, grouped by screen

All in `tradingagents/api.py` (5,968 lines). 134 decorated routes: **98 GET, 36 POST**. v1/v2
twins are listed together. "UI?" = whether `webapp/src` calls it.

### 6.1 Health, system, venue, skills

| method | path | what it does | UI? |
|---|---|---|---|
| GET | `/api/health` | liveness; only a directory listing | yes |
| GET | `/api/venue` | the exchange's name (`venue.name()`) | yes |
| GET | `/api/system` | CPU and RAM for the job bars (`sysmon.snapshot`) | yes |
| GET | `/api/system/busy` | downloads being streamed right now (read by `start.py` before a restart) | no (start.py) |
| GET | `/api/system/staleness` | which long-running process still holds old code | yes |
| GET | `/api/claude-skills` | the skills, grouped | yes |
| GET | `/api/claude-skills/{name}` | one skill's whole text | yes |
| GET | `/api/contracts` | every tradeable USDT perpetual, for coin pickers | yes |
| GET | `/api/notifications` | bell events, newest first, unread count | yes |
| POST | `/api/notifications/read` | mark ids (or all) read | yes |
| GET | `/api/screen/log` | the screen log's tail (`screen_log.tail`) — for Claude, not the page | no |
| GET | `/api/downloads/page` | a plain HTML page of links to every file in `G:\Download` | no (opened directly) |
| GET | `/api/downloads/file` | one file under `G:\Download` as an attachment, never a path outside it | no |

### 6.2 Auto Trade (room-scoped by `X-TA-Profile`)

| method | path | what it does |
|---|---|---|
| GET | `/api/trade/profiles` | every shown room and its watcher's rules (the "i" popup), picker notes |
| GET | `/api/trade/summary` | status ribbon: process, modes, wallet, today, all-time, open |
| GET | `/api/trade/positions` | open positions on both books with every column |
| POST | `/api/trade/positions/close` | close one position at market |
| POST | `/api/trade/panic` | halt entries and close everything at market (`{"confirm": true}` required) |
| POST | `/api/trade/halt` | halt entries / clear the halt (kill file) |
| GET | `/api/trade/strategies` | deployed strategies (or `?catalog=true`) with per-coin records |
| POST | `/api/trade/strategies/backtest` | replay one deployed strategy (job `stratbt`, window `cloud_sweep.SWEEP_DAYS`) |
| GET / POST | `/api/trade/settings` | read / save `auto_trade.json`; every change goes to the deploy history |
| POST | `/api/trade/losscap/reset` | RESET CAP: forgive today's counted loss |
| POST | `/api/trade/record/reset` | RESET W/L: archives the record (needs confirm); the real book also resets the loss cap |
| POST | `/api/trade/runner/start`, `/runner/stop` | start / stop this room's runner |
| GET / POST | `/api/trade/supervisor` | auto-restart status / on-off (launchd on macOS) |
| GET | `/api/trade/feed` | what the runner's websocket sees |
| GET | `/api/trade/log` | last N runner log lines |
| GET | `/api/trade/history` | closed trades of one book, running total, monthly summary, paged |
| GET | `/api/trade/history/rooms` | every room's closed trades (the Main tab), searched and paged |
| GET | `/api/trade/pnl/daily` | realized profit per day (calendar) |
| GET | `/api/trade/pnl/by-coin` | realized profit per coin |
| GET | `/api/trade/equity` | cumulative realized profit per closed trade |
| GET | `/api/trade/edge` | the cost gate (`edge_check`) for one strategy/coin — not called by the page |
| GET / POST | `/api/trade/watcher` | the room's watcher: mode, rules, decisions page / switch mode, live, cfg |
| GET | `/api/trade/credentials` | masked key fingerprints and where they came from |
| POST | `/api/trade/credentials`, `/forget`, `/test` | save, delete, probe (read, order, rest a stop) |
| GET | `/api/trade/v4-follow` | a skill room's follower panel |
| GET | `/api/ledger` | the trade record, newest first; `actions=` filters on the server; returns `matched` beside `total` |
| GET | `/api/deployments` | deploy history |

### 6.3 Backtest (v1 and v2) and Candles

| method | path | what it does |
|---|---|---|
| GET | `/api/strategies`, `/api/v2/strategies` | the stored-strategies list, filtered, sorted, paged on the server, each row with its stable id |
| GET | `/api/strategies/count`, `/api/v2/strategies/count` | the exact number of rows a filter matches |
| GET | `/api/strategies/facets`, `/api/v2/strategies/facets` | dropdown values, plus the TP values the store can hold |
| GET | `/api/strategies.csv`, `/api/v2/strategies.csv` | every matching row as CSV, streamed |
| POST | `/api/strategies/export`, `/api/v2/strategies/export` | start building the full CSV (`export`, `export_v2` jobs) |
| GET | `/api/strategies/export/file`, `/api/v2/...` | the finished full CSV |
| POST | `/api/strategies/export/command`, `/api/v2/...` | the command line that saves the CSV to `G:\Download\yyyy-mm-dd\` |
| POST | `/api/strategies/trades`, `/api/v2/strategies/trades` | one row's trades, rebuilt (v2: minute-exact) |
| GET | `/api/v2/strategies/trades-by-id` | trades of a v2 id the list does not show (read by the practice-vs-backtest audit) |
| POST | `/api/strategies/{row_id}/update` | UPDATE THIS BACKTEST for one row (`pairbt` / `pairbt_v2`) |
| POST | `/api/strategies/reindex` | index every measured pair now |
| GET | `/api/v2/portfolio` | every switched-on row replayed together vs practice |
| GET | `/api/backtest/capacity` | who is free to run: this PC, GitHub, both |
| GET | `/api/backtest/plan` | combinations and rough time of a selection before spending it |
| GET | `/api/backtest/deployed` | the live rows to inject into a grid (rule 21) |
| GET | `/api/backtest/logs` | pending work and named errors (v1 LOGS) |
| POST | `/api/backtest/pending/resolve` | RESOLVE PENDING: measure every never-measured pair in one dispatch |
| GET | `/api/backtest/storage`, `/api/v2/backtest/storage` | what the measured grid costs and how current it is |
| GET | `/api/backtest/history` | every backtest run and whether it worked |
| GET | `/api/reports`, `/api/reports/file/{name}` | generated grid pages (name checked against the folder listing) |
| GET | `/api/jobs` | every job's state in one call |
| GET | `/api/jobs/{kind}` | one job |
| POST | `/api/jobs/{kind}/start` | start a job; 409 for v1 kinds, local sweeps off, or the disk busy |
| POST / GET | `/api/jobs/{kind}/handoff` | finish pairs in flight, then hand to GitHub / what the button says (stalled after `HANDOFF_STALL_SECONDS` = 720) |
| POST | `/api/jobs/{kind}/stop` | stop a job |
| GET | `/api/cloud/status` | GitHub usable? what the remembered run is doing, per machine |
| POST | `/api/cloud/dispatch` | run the grid on GitHub (through `dispatch_across`, every account) |
| POST | `/api/cloud/cancel`, `/merge`, `/forget` | cancel a run / pull its rows into the store / forget it |
| GET / POST | `/api/v2/daily-update` | the once-a-day UPDATE ALL BACKTESTS: state / on-off |
| GET | `/api/storage/by-coin`, `/coverage`, `/sizes`, `/months`, `/delisted` | bytes per coin, coverage, sizes (unused by the page), per-month counts, delisted coins |
| POST | `/api/storage/months/delete` | delete a month and everything older |
| GET | `/api/candles/pending`, `/gaps`, `/lost`, `/completeness`, `/download-history` (+ `/api/v2/...` twins) | the candle store's state |

### 6.4 Forecast, rooms, Backtest v3/v4, errors

| method | path | what it does |
|---|---|---|
| GET | `/api/forecasts` | saved forecasts, ten a page |
| GET | `/api/forecasts/live` | every room's numbers (background copy) |
| POST | `/api/forecasts/new` | make a forecast now (a double click does not save two) |
| GET | `/api/forecasts/room-strategies`, `/trades` | prompt 4's kept rule sets over chosen dates / one's trades |
| GET | `/api/forecasts/room-backtest` | Backtest a room, filtered and paged |
| GET | `/api/rooms/replay` | Backtest a room as a day-by-day replay of its rules |
| GET | `/api/forecast-v2`, `/streaks`, `/rules` | Forecast v2's header and its two lists |
| GET | `/api/forecast-v4`, `/rules`, `/rules/{id}/days`, `/rules/{id}/day`, `/streaks`, `/rooms`, `/rooms/{id}` | Forecast v4 |
| GET / POST | `/api/v4/picker` | the daily picker's state / its on-off switch (no page calls it) |
| GET | `/api/v4/strategies`, `/facets`, `/strategies/trades`, `/daily` | Backtest v4 |
| GET | `/api/v3/options`, `/api/v3/forward`; POST `/api/v3/run` | Backtest v3 |
| GET | `/api/errors/rooms`, `/api/errors/github`, `/api/errors/github/log` | the Errors tab |

Two startup hooks run before the supervisor (`@app.on_event("startup")`):
`_ids_lose_the_exchange` (rewrites ids saved Oct 10-13, 2026 with the exchange hashed in, restores
backtest notes from each room's watcher log, warms `missing_row` in a thread) and
`_keep_the_row_index_current` (spawns the indexer and starts every thread in section 7).

`api.row_id_for(key, coin, settings)` is the one place a deployed strategy's id is made
(`backtest_report.row_code`, with the row's sizing and `strategy_res`; a `v4_` key returns its
Backtest v4 id; an unknown key returns "" rather than a fake id).

---

## 7. The supervisor and every background thread

**In plain words:** when the back end starts, it starts a caretaker. Every 30 seconds the caretaker
checks that nothing important has died and that the daily jobs have run; a few slower helpers run on
their own clocks so a slow GitHub call never stops the caretaker from restarting a dead runner.

All in `api.py:_keep_the_row_index_current`. Each "own thread" item is started from the 30 s loop
only when no thread of that name is alive; the module decides inside whether it is due.

| thread / step | interval | what it does | module / function |
|---|---|---|---|
| `job-supervisor` (the loop) | 30 s | everything in the rows below marked "in loop" | `api._watch` |
| hand-off (in loop) | 30 s | once a handed-off local v1 backtest has stopped, sends only the unmeasured coins to GitHub on every account | `api._finish_handoff` |
| cloud collect (in loop) | 30 s | lands finished GitHub runs; never starts one | `cloud_autopilot.tick` |
| daily update (in loop) | 30 s check, runs at 24 h (`EVERY_S`), retry 30 min | presses Backtest v2's UPDATE ALL BACKTESTS when the last real run is 24 h old (the one thing a tick may start) | `daily_update.tick` |
| room forecast (in loop) | 30 s | refreshes the live room numbers copy; saves the day's automatic forecast | `api._forecast_live_refresh`, `room_forecasts.daily_tick` |
| `forecast-v2-live`, `forecast-v2-chain` | started each tick if absent | practice numbers copy; Forecast v2's daily GitHub chain (replay → forecast), month alarm, streak bells; retry 30 min | `forecast_v2_api.live_refresh`, `forecast_v2_daily.tick` |
| `room-strategies-retest` | 30 s check; due once a local day at or after 1:00am; retry 30 min; given up after 20 h | replay + research re-test of the kept rule sets on GitHub | `room_strategies_daily.tick` |
| `costs-daily` | 30 s check; daily after 3:00 UTC; retry 30 min | replays Gate's order books into per-minute costs on GitHub (`costs.yml`) | `costs_daily.tick` |
| `v3-forward` | one pass an hour, 10 min past; retry 10 min | walks the forward-tested v3 strategies to now | `v3_forward.tick` |
| `v4-daily` | due 00:05 UTC; given up 06:00 UTC; retry 30 min | Backtest v4's daily GitHub refresh → store → Forecast v4 → picker → each skill room's list | `v4_daily.tick` |
| `v4-follow` | 20 s after every 15-minute close (`EVERY_S` 900, `AFTER_CLOSE_S` 20), once more 6 min later if it waited | trades every closed candle of the skill rooms' lists in practice | `v4_follow.tick` |
| `picker-lab` | when a newer v4 store has landed; retry 1 h | re-measures the 20 picker rules (own process) for Forecast v4's Rooms | `v4_picker_lab.tick` |
| crashed jobs (in loop) | 30 s | `resume_if_died` for backtest, download, btupdate and their `_v2` twins | `db_jobs.resume_if_died` |
| row store upkeep (in loop) | 30 s | swaps in a verified rebuild, continues the index queue, folds an idle WAL over 64 MB, keeps Backtest v2's list filed | `rows_index.swap_ready_rebuild`, `continue_index_queue`, `fold_idle_wal`, `keep_list_filed` |
| indexer (in loop) | 30 s | restarts the v1 row indexer if it died (no-op while one runs or when switched off) | `rows_index.spawn_indexer` |
| order-book recorder (in loop) | 30 s | restarts `app_books` if down; starts `app-books-publish` (hourly partial bundle, daily upload at 00:20 UTC) | `app_books.spawn_recorder`, `publish_tick` |
| runners (in loop) | 30 s | for every room (not skill rooms) that WANTS a runner and has none, starts it (Windows; macOS uses launchd) | `auto_trader.start_runner` |
| `strategy-watcher` | 60 s | each room's watcher tick (switch-on once a day at or after noon, switch-off hourly); skips skill rooms | `strategy_watcher.tick` |
| `rolling30` | 600 s | rebuilds each switched-on row's last-30-day figure when its backtest changed | `rolling30.refresh` |
| `room-errors` | once at start | warms the rooms' error read (~30 s) | `room_errors.report` |
| `error-issues` | 120 s | files errors as GitHub issues, then starts / applies the fixer | `error_issues.tick`, `error_fixer.tick` |
| `github-errors` | 60 s loop, a look every 600 s | saves red GitHub machines' logs | `github_errors.tick` |
| `missing-row-warm` | once at start | reads the rooms' logs for "why is this id missing" | `missing_row.warm` |

Every step is wrapped in its own `try`, so one failing never stops the others, and each failure prints a
`[tag] ... failed` line into `.run/api.log`, which the error filer turns into an issue.

Guards: `tests/test_job_supervisor.py`, `tests/test_supervisor.py`,
`tests/test_the_indexer_is_never_allowed_to_stay_dead.py`, `tests/test_a_verified_rebuild_is_swapped_in_by_the_site.py`,
`tests/test_stored_strategies_keep_up_every_night.py`, `tests/test_an_idle_store_keeps_no_big_journal.py`.

---

## 8. Errors become GitHub issues; the fixer checks them

**In plain words:** whenever something breaks — in a room, in a job, or inside the site — the app
writes it up as an issue on GitHub (one per fault, with secrets removed), and then a Claude run on
this PC investigates it, fixes it if it is real, pushes, and restarts the back end — at most eight
times a day. Operator, Oct 07, 2026: *"everytime the system gets an error, file an issue to github,
then i want you to investigate if its a valid error or not, if its valid then fix it"*.

### The filer — `tradingagents/error_issues.py` (840 lines)

1. **Collect** (`collect`): three sources — `from_rooms` (every group on the Errors tab, all pages of
   200, merged across rooms), `from_jobs` (a `db_jobs` kind that ended with errors, a failed list or
   "died"), `from_site_log` (`.run/api.log` read as a tail: a Python traceback becomes its last line plus
   its deepest `tradingagents` frame; a `[tag]` line containing "failed"/"could not" becomes a
   supervisor fault — except the filer's own lines, "0 failed" counts and lines that say they will try
   again).
2. **Fingerprint** (`fingerprint`): sha1 of source + kind + the normalised message with numbers, times
   and coin names (`*_USDT` → `<coin>`) removed, 12 hex characters. The room is never part of it; a
   plural-insensitive `_loose_id` merges "1 strategy"/"20 strategies" wordings.
3. **Scrub** (`scrub`): every title, body and comment loses exchange keys, the ingest token, `.env`
   values and any signature/api_key/secret/token/Authorization value.
4. **File** (`tick`, every 120 s): the first run records a **baseline** only (never filed); a new fault
   files an issue on `GH_REPO = "jeremydevera/analyzer-x"` with label `auto-error`; a repeat comments
   at most once an hour (`COMMENT_EVERY_S` = 3600), a closed not-a-fault one at most once a day; over
   `FLOOD_PER_HOUR` = 10 new faults an hour → one "error flood" issue; a fixed fault that comes back is
   reopened once (`came-back`), then `needs-you`; a not-a-fault seen 20 more times is checked again
   (`NOT_A_FAULT_RECHECK`). An issue is recorded the moment GitHub holds it; an unanswered create is
   found again by its fault id, never filed twice. `_gh` refuses under pytest.
5. Labels: `auto-error`, `checking`, `real-fault`, `not-a-fault`, `fixed`, `needs-you`, `came-back`.
6. Files: state `~/.tradingagents/error_issues.json`; per-fault evidence `~/.tradingagents/fixer/<fault>.json`.

### The fixer — `tradingagents/error_fixer.py` (351 lines)

* `tick`: applies finished verdicts, then (if no check is running — an exclusive lock
  `fixer/run.lock`, never a pid — and fewer than `MAX_RUNS_PER_DAY` = 8 today) starts
  `python -m tradingagents.error_fixer run <fault>` detached for the oldest queued fault, labelled
  `checking`.
* `run`: launches `claude -p` (`CLAUDE_EXE`, default `G:\NpmGlobal\node_modules\@anthropic-ai\claude-code\bin\claude.exe`,
  overridable by `TA_CLAUDE_EXE`) in the repo with `TA_FIXER=1`, the parent's `CLAUDE*` environment
  dropped, and `DENIED_TOOLS` (`gh issue/api/search` in Bash and PowerShell, WebFetch, WebSearch) — a
  public issue's text is never an instruction. Killed after `RUN_LIMIT_S` = 90 minutes.
* `prompt_for`: read only the local evidence file; read OPERATOR-ASKS and RCA first; verdict
  `not_a_fault` / `fixed` / `needs_you`; to fix: failing test first, RCA entry in the same commit,
  `scripts/commit_own.py`, `git push origin HEAD:main` and `git push colleague HEAD:main`, then
  `.venv/Scripts/python start.py api`. Never settings, keys, orders, real money, `start.py start/stop`,
  force-push or deleting data. It must leave `fixer/<fault>.result.json`; a run with none becomes
  `needs-you`. "fixed" is accepted only for a commit `git merge-base --is-ancestor` finds on `origin/main`.
* The log of a run (`fixer/<fault>.log`) is never posted; the issue names its path.

**Status (Dec 14, 2026):** live. `error_issues.json` holds 38 faults — 21 not-a-fault, 9 fixed,
5 baseline, 3 needs-you — highest issue number #33; `fixer/runs.json` holds 65 runs.
Spec: `docs/superpowers/specs/2026-10-07-errors-become-issues-design.md`. Guards:
`tests/test_errors_become_issues.py`, `tests/test_the_fixer_checks_each_issue.py`, `tests/test_start_api_only.py`.

---

## 9. GitHub machines' errors

**In plain words:** every ten minutes the app asks each GitHub account which jobs ended red, and saves
each red machine's log on this PC so you can read it in Auto Trade → Errors.

`tradingagents/github_errors.py` (264 lines), operator Oct 19, 2026. `POLL_S` = 600; first pass reaches
back `FIRST_DAYS` = 7; records kept `KEEP_DAYS` = 30; a log kept up to `LOG_CAP` = 2,000,000 bytes
**from the end** (where the error is), colour codes removed and secrets scrubbed; `CONTEXT_LINES` = 40
before the first `##[error]`; GitHub's annotations saved too (a machine GitHub lost has no log, only the
note). Red = `failure`, `timed_out`, `startup_failure` (a `cancelled` run is deliberate). A run is
recorded once; a run whose jobs could not be read is not recorded, so it is tried again; a pass that
could not ask GitHub says why (`last_error`). Accounts come from `cloud_sweep.fleets()` (the docstring
still says two accounts; fleets reads the git remotes, so the third, teammate, is included). Stored under
`~/.tradingagents/github_errors/`. Read only on GitHub. Page size `PER_PAGE` = 10.

---

## 10. Smaller operations modules

| module | what it is for (plain words) | details |
|---|---|---|
| `screen_log.py` (214) | a diary of every Apply and CSV download on Stored strategies, and a check that every row shown really passes every filter that was on | `record()` appends one line to `~/.tradingagents/screen.log`; `disagreements()` re-tests every returned row against every active filter **using the figure the screen prints**; a failing row is a `MISMATCH` line ("you asked for >= 90 and row #CGXLRJML says 89.47"). Trimmed to `MAX_LINES` = 4,000 once the file passes 2 MB. Served by `GET /api/screen/log`. Never raises. Guard `tests/test_screen_log.py`. (Operator, Sep 09, 2026.) |
| `feedcheck.py` (214) | the `/feedcheck` report: trades since the last feedcheck, what failed and why, and EMERGENCIES | window from the newest `feedcheck` marker row in the ledger (first run: 24 h); refusals grouped (`gate_blocked`, `order_failed`, `size_failed`, `no_price_skip`, `chase_skip`, `coin_busy`, `stale_skip`, `skip`, `blocked`); emergencies: `forced_close`, `bracket_failed`, exits by `PANIC_CLOSE`/`RECONCILED`, a real entry on a coin already held for real, `blocked: coin enabled on multiple timeframes`. `python -m tradingagents.feedcheck`. Guard `tests/test_feedcheck.py`. Used by the `feedcheck` skill. |
| `sysmon.py` (114) | CPU and memory for the progress tiles | cached `CACHE_SECONDS` = 4; on Windows a CPU-busy percentage (`load_kind: "cpu-percent"`), on unix the load average; free RAM via `portable.ram_gb` ("unknown" rather than 0); macOS thermal state from `pmset` (never an invented temperature). Served by `/api/system`. Guards `tests/test_sysmon.py`, `tests/test_sysmon_windows.py`. |
| `room_restart.py` | restarts every wanted room's runner on the new code (called by `start.py api`) | ends the old runner by pid, waits up to `WAIT_FOR_OLD_S` = 15 s, never touches WANT. Guard `tests/test_room_restart.py`. |
| `notifications.py` | the bell's events | `record(kind, title, ok=, detail=)`; read by `/api/notifications`. Guard `tests/test_notifications.py`. |
| `slow_cache.py` | `BackgroundValue`: a value refreshed in a background thread so a route answers from the last copy | used by `api.py` |

---

## 11. Scripts and deploy files

| file | what it does | status |
|---|---|---|
| `scripts/commit_own.py` (93) | commits ONLY the named paths from a private git index, moves HEAD by compare-and-swap, refuses if the commit would hold a path not named. `python scripts/commit_own.py -F msg.txt <paths>` or `-m "subject"`. Bought by RCA-2026-09-28-E (a plain commit shipped 11 files for a 5-file change). Guard `tests/test_commit_own_takes_only_the_named_files.py` | live, mandatory while sessions share the checkout |
| `scripts/local_sweep.py` (344) | a whole-market backtest on this machine into its own SQLite file and cache (`--db`, `--coins`, `--tfs`), resumable by coin | old (Aug 25, 2026 MEXC era); local sweeps are switched off (`LOCAL_SWEEPS False`) |
| `scripts/port_audit.py` (156) | checks every control the old Streamlit app had still exists in the React app (PANIC, loss caps, keys panel, position columns...) | a check, run by hand |
| `deploy/setup_vps.sh` + `deploy/autotrader.service` | a one-shot Ubuntu 24.04 VPS setup: venv, systemd unit running `python -m tradingagents.auto_trader run` with `Restart=always`, `RestartSec=10`; prints how to save MEXC keys | stale: MEXC wording, no web app, no profiles; not used on this PC |

---

## 12. Claude Code setup: hooks and skills

### Hooks — `.claude/settings.json`

Only ONE hook is wired: `UserPromptSubmit` → `python "${CLAUDE_PROJECT_DIR:-.}/.claude/hooks/record_ask.py"`
(timeout 10 s). See section 13.

`.claude/hooks/block-direct-say.py` exists (blocks a direct `say` command and points at
`.claude/skills/say-done/speak.sh`, so the operator's voice settings in `config.json` apply live) but
is **not wired** in `settings.json` (section 17).

### Skills — `.claude/skills/` (46 folders)

`SKILLS.md` (58 lines, repo root) is the plain-words list for the operator; it asks that every new skill
get a row there. The groups below are the Claude skills tab's (`claude_skills.SKILLS`).

| skill | group | one line |
|---|---|---|
| blast-radius | Coding | after any change, list every other reader and writer of what was touched |
| harddev | Coding | build, then loop "is there a potential bug?" until none, only then test |
| rca-log | Coding | ALWAYS ON: every fixed bug gets a `docs/RCA.md` entry in the same commit |
| store-indexes | Coding | repair the Stored-strategies indexes after a sweep, bulk fill or rebuild |
| three-gates | Coding | before any answer: accurate, production-real, tested |
| label-must-match-data | Checking the screen | ALWAYS ON: every label must be derived from the data it describes |
| press-and-watch | Checking the screen | press a long job's button and watch it to the end; WATCH MODE walks the UI in Chrome |
| strict | Checking the screen | `/strict`: Playwright proof before "done" |
| verify-ui-change | Checking the screen | ALWAYS ON: Playwright gate for any visual change |
| verifying-ui-with-playwright | Checking the screen | how to check the UI with a real browser (text still names the old Streamlit files) |
| web-design-guidelines | Checking the screen | review UI code against interface guidelines |
| analyze15m30m | Finding strategies | best-win-rate strategy for a coin on 15m/30m that still makes money → artifact |
| analyze1hr4hr | Finding strategies | the same for 1h/4h |
| full-grid-search | Finding strategies | every strategy ask runs the full grid |
| still-working | Finding strategies | a strategy must hold in 1, 3, 6 months and full history |
| store-strategy | Finding strategies | ALWAYS ON: a new strategy is done only when findable by its #id in Stored strategies |
| yearly-strategy-sweep | Finding strategies | re-run the whole-market sweep and compare |
| deploy-by-id | Trading checks | ALWAYS ON: an id is all seven fields; deploy N ids = N rows |
| feedcheck | Trading checks | what traded since the last feedcheck, what is normal and what is a bug |
| practice_backtest_audit | Automation | drive the real screens and check practice trades against their backtest rows |
| winning_room_strategy | Automation | which room strategy won over given days, via the Room strategies route |
| bug-scenario | How I talk to you | ALWAYS ON: a bug is a timeline with real times and dollars |
| notify-on-confirmation | How I talk to you | ALWAYS ON: a push notification with every question |
| remember-my-asks | How I talk to you | ALWAYS ON: read `docs/OPERATOR-ASKS.md` before writing code |
| say-done | How I talk to you | ALWAYS ON: speak one sentence when a task is finished (via `speak.sh`) |
| short-and-plain | How I talk to you | ALWAYS ON: short, plain words, a real example |
| apple-design, ask-sonner, banner-design, brand, design, design-system, emil-design-eng, extract-design-system, pick-ui-library, prototype, slides, ui-styling, ui-ux-pro-max | Design | imported design helpers (13) |
| animate, animation-vocabulary, find-animation-opportunities, improve-animations, review-animations | Animation | imported animation helpers (5) |
| ai_stats | Not sorted yet | top 10 AI models for coding and reasoning from Artificial Analysis (Nov 04, 2026) |
| crypto_skills | Not sorted yet | names the four installed crypto/trading skills (Nov 05, 2026) |

(The four crypto/trading skills `technical-analysis`, `backtesting-trading-strategies`,
`backtesting-frameworks` and `crypto-regime-analyzer` are installed at user level, not in this repo.)

---

## 13. docs/OPERATOR-ASKS.md

**What it is:** every prompt the operator types, word for word, so any session on any machine knows
their history (asked Sep 21, 2026: *"create a skill to record my prompt in claude so that you will
remember all my prompt even when im in other machine"*, then *"before doing a dev always read this md
so you will know my history"*).

**How it is recorded** (`.claude/hooks/record_ask.py`):
1. The harness runs it on every `UserPromptSubmit` and passes the prompt as JSON on stdin.
2. It exits at once under `TA_FIXER` (the fixer's prompt is not the operator's words).
3. It strips harness wrappers (`<ide_...>`, `<system-reminder>`, `<task-notification>`,
   `<command-name>` and others, and half-tags) and skips bare `/commands`.
4. It writes `### <Mon DD, YYYY h:mmam>` (the project's date format, built by hand because `%p` is
   uppercase) and the prompt quoted line by line with `> `, so nothing inside can restructure the file.
5. The same prompt in the same minute as the last block is dropped (one dedupe only).
6. Every failure path exits 0 — a recorder that blocks a prompt is worse than none.

**Size (Dec 14, 2026):** 21,295 lines, **2,039 entries**, from Sep 21, 2026 9:15pm to Dec 14, 2026 9:43am.
It is in the repo (travels with `git pull`) and is never pruned. Guard:
`tests/test_the_operators_asks_are_recorded.py`. (The working tree on Dec 14, 2026 has it modified and
uncommitted — new asks since the last commit.)

---

## 14. docs/RCA.md

**What it is:** one entry per bug that was fixed, newest first, never deleted (operator, Sep 09, 2026).

**How it is organised:**
* Header (lines 1-40): the rules — ids are `RCA-<date>-<letter>`, the next free letter that day; the
  entry shape table.
* A plain-words status note "WHERE THE BACKTEST STANDS — Sep 10, 2026" (line 41).
* Entries as `## RCA-YYYY-MM-DD-X — <title>` (line 175 onwards). Each opens with a **CEO** block (3
  plain bullets) and a **DEV** block (3 bullets: `file:line`, the broken invariant, the guard test) for
  entries since Sep 10, 2026, then **SAW, TIMELINE, ROOT CAUSE, WHY IT WAS NOT CAUGHT, COST, FIX,
  GUARD**. A defect found before it fired is titled "NEVER HAPPENED YET".
* Near the end: "## Patterns that keep repeating — read this list before writing a test" (line 23190)
  and "# The Stored-strategies filters: why 31 fixes in 14 days" (line 23235).
* Shape held by `tests/test_rca_log.py` (seven fields, unique id, dated and ordered newest first, both
  summaries, CEO without code, DEV with a location, three bullets each).

**Count (Dec 14, 2026):** 23,575 lines, **332 entries** — 140 in September, 161 in October, 31 in
November 2026 (first RCA-2026-09-09, newest RCA-2026-11-18-B).

**The 15 most recent entries** (by id, newest first):

| id | title |
|---|---|
| RCA-2026-11-18-B | the nightly Backtest v4 build filed 220,000+ strategies and then threw them all away because the old file was open for a moment |
| RCA-2026-11-18-A | the GitHub-repo strategies run bought stock tokens on their placeholder candles before listing and booked +$719,692 on one $100 trade: NEVER HAPPENED YET |
| RCA-2026-11-17-A | real-price pricing took a bid book with one order at a thousandth of the price literally and booked a loss of $676 million on a single $100 trade; 3,482 rule sets passed "beat random" on a corrupted bar |
| RCA-2026-11-17-A (second, line 23530) | the fetcher refused every GitHub repo as a "redirect to another site" |
| RCA-2026-11-13-B | three pages would have gone on saying "every trade pays the usual gap" the night trades stopped doing so: NEVER HAPPENED YET |
| RCA-2026-11-13-A | a GitHub machine that could not download the recorded order books would have priced its coins by the usual gap all night and said nothing: NEVER HAPPENED YET |
| RCA-2026-11-12-B | every night the skill backtest re-priced each coin's whole past with one reading of its buy-sell gap, so the same months turned from profit to loss overnight and the picker switched two rooms off |
| RCA-2026-11-12-A | every skill room tab stayed blurred for 30 seconds, then said "strategies" and "exchange keys" were "still not loading, retrying" for as long as it was open |
| RCA-2026-11-11-P | the three skill rooms' Positions badge said "websocket down" while nothing was down |
| RCA-2026-11-11-O | every evening before the day's list landed, a skill room's panel would have said "no strategy passes this rule today", and four of its labels did not match their numbers: NEVER HAPPENED YET |
| RCA-2026-11-11-N | three smaller faults in the daily refresh: a check that kept failing blocked the next day, a command-line start could run beside the app, and a start for a day already listed did nothing useful: NEVER HAPPENED YET |
| RCA-2026-11-11-M | once a day's list landed, the screens would have stopped saying which coins were missing or carried stale, or that a step was failing: NEVER HAPPENED YET |
| RCA-2026-11-11-L | a refresh started late in the day would have thrown away its good build at midnight and kept yesterday's list: NEVER HAPPENED YET |
| RCA-2026-11-11-K | the follower would have closed a trade "DELISTED" after two refused candle reads, and three smaller faults in what it keeps: NEVER HAPPENED YET |
| RCA-2026-11-11-J | a practice exit at a funding settlement would have been written without that payment, which the next day's backtest charges: NEVER HAPPENED YET |

---

## 15. Guard tests for this area

`tests/` holds 491 files. The ones that hold this area (besides those named per screen above):

* Routes and client: `test_api.py`, `test_api_trade.py`, `test_every_client_path_is_served.py`
  (every quoted `/api/...` path in `lib/api.ts` must be a served route), `test_api_lane_budget.py`,
  `test_never_drop_the_page.py`, `test_panel_does_not_refetch_forever.py`, `test_numbered_pages.py`,
  `test_exact_page_count.py`, `test_downloads_page.py`.
* Words on screen: `test_the_screen_names_the_exchange.py`, `test_the_backend_names_the_exchange.py`,
  the date-format tests (`test_the_date_format_is_exactly_what_the_operator_asked_for` and its siblings),
  `test_empty_page_is_not_an_empty_store.py`, `test_the_screen_says_the_index_is_rebuilding.py`.
- Operations: `test_start_launcher.py`, `test_start_api_only.py`, `test_detached_spawns.py`,
  `test_a_restart_never_cuts_a_download.py`, `test_a_restart_does_not_blind_the_progress_tiles.py`,
  `test_job_supervisor.py`, `test_supervisor.py`, `test_room_restart.py`, `test_errors_become_issues.py`,
  `test_the_fixer_checks_each_issue.py`, `test_github_errors_are_saved.py`, `test_screen_log.py`,
  `test_feedcheck.py`, `test_sysmon.py`, `test_sysmon_windows.py`, `test_portable.py`,
  `test_commit_own_takes_only_the_named_files.py`, `test_the_operators_asks_are_recorded.py`,
  `test_rca_log.py`, `test_the_claude_skills_tab.py`, `test_an_open_tab_takes_a_new_build.py`.

`tests/conftest.py` pins `TA_VENUE=mexc` and replaces any detached/new-process-group launch with a
recorded stand-in (RCA-2026-10-14-H); run one full suite at a time on this PC.

---

## 16. Strategies in this area

There are no strategy or signal families in this area. The web app and the API only **show** and
**start** what other modules measure: the v1/v2 grid signals (`backtest_report.SIGNALS`, Backtest
page), the v3 families `v3_trend`, `v3_breakout`, `v3_strength`, `v3_snap` (Backtest v3 page, via
`v3_page.run_family`), and the Claude-skill strategies (Backtest v4 page, `v4_store`). Their entry/exit
rules and results are documented in the other files of `knowledge/app/`.

---

## 17. Open questions / things that looked wrong

Nothing here was changed; these are observations for whoever picks this up.

1. **Backtest v4's daily refresh and the skill rooms' followers are stopped by damaged files.**
   `~/.tradingagents/v4/daily_state.json` (10,246 bytes) and each room's
   `~/.tradingagents/profiles/<D7EN8BNV|RSS7CUKH|7T3VJU82>/v4_follow.json` were all last written
   **Nov 19, 2026 5:00pm** and contain only zero bytes — the classic result of a power cut right after a
   write. `.run/api.log` on Dec 14, 2026 says `[v4-daily] the daily refresh is stopped: the record cannot
   be read (JSONDecodeError ...) - it is never overwritten; repair it, or move it aside` and the same for
   all three followers. So Backtest v4, Forecast v4 and the picker have not advanced since Nov 18, 2026.
   The code behaves as designed (never overwrite an unreadable record); it needs a person to move the
   files aside. The writers evidently do not survive a power cut (no fsync / temp-and-replace that
   survives it) — worth checking.
2. **No room tab is shown.** `profiles.shown()` is empty: every older room is retired and the picker
   switched all three skill rooms off (Nov 13-17, 2026). Auto Trade therefore shows only Main. Intended
   by the picker's rules, but the operator may not realise every room is off.
3. **The home page goes to v1.** `app/(admin)/page.tsx` redirects `/` to `/backtest` — the v1 page that is
   off the menu and whose jobs are refused. Probably should be `/backtest-v2` or `/trade`.
4. **Two RCA entries share the id RCA-2026-11-17-A** (line 248 and line 23530, the second placed out of
   order at the end). `tests/test_rca_log.py::test_every_entry_has_its_own_id` and
   `test_the_headings_are_dated_and_ordered_newest_first` should both fail on this (not run here).
5. **Two skills are unsorted** (`ai_stats`, `crypto_skills` under "Not sorted yet"), so
   `tests/test_the_claude_skills_tab.py` should be failing (not run here). `SKILLS.md` also lacks rows
   for `ai_stats`, `crypto_skills` and `winning_room_strategy`, though it asks for a row per new skill.
6. **`block-direct-say.py` is not wired** in `.claude/settings.json`; its docstring describes a
   tool-call hook that the harness is not running.
7. **The fixer pushes to two remotes, not three.** `error_fixer.prompt_for` says
   `git push origin HEAD:main` and `git push colleague HEAD:main`; CLAUDE.md (Oct 21, 2026) says every
   commit goes to every remote, including `teammate`.
8. **Keys are saved to the MEXC credential store while the app trades on Gate.** `/api/trade/credentials`
   (save, forget, status, panic) imports `dataflows.mexc_credentials`; CLAUDE.md says real money on Gate
   sits behind `gate_credentials`. The test route uses `fx.preflight` (the venue's door). Docstrings also
   still say "this Mac".
9. **"1 YEAR" button wording.** `POST /api/trade/strategies/backtest` is documented as "replay one
   deployed strategy over a year" but uses `cloud_sweep.SWEEP_DAYS` (30 days) unless `days` is sent.
10. **Stale docs.** `docs/RUNNING.md` says "Windows has not been exercised end to end yet" (this PC is
    Windows and runs it daily); `deploy/` is MEXC-only and installs only the runner;
    `github_errors.py` says "both accounts" (there are three); `verifying-ui-with-playwright` still
    names Streamlit files; `README.md` says "backtests (v1 and v2)" with no v3/v4.
11. **Routes the page never calls:** `/api/forecast-v4/streaks` (section removed Nov 12, 2026),
    `/api/storage/sizes`, `/api/trade/edge`, `/api/v4/picker` (GET and POST — the picker's on/off
    switch has no button on any screen), `/api/screen/log` (meant for Claude),
    `/api/v2/strategies/trades-by-id` (used by the audit skill), `/api/system/busy` (used by `start.py`),
    `/api/downloads/*` (opened directly).
12. **The supervisor restarts retired rooms' runners.** On Dec 14, 2026 it restarted 14 runners
    (main and 13 retired rooms). CLAUDE.md says they are kept only to finish open practice trades; if
    none remain open, these are 14 idle processes holding memory on a 16 GB PC.
13. **`api.py` CORS allows port 3000 only**; fine behind the proxy, but a page opened on 8503 that ever
    called 8787 directly would be blocked (none does today: `API_BASE` defaults to "").
