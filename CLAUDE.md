
## Backtest reporting requirements (MANDATORY — user directives, cumulative)

EVERY results table (chat summary or artifact) MUST include ALL of these columns — no exceptions,
even when constant across rows:
1. **PROFIT / TOTAL $** (the total profit column — explicit, clearly labeled)
2. **TP** (take-profit % or rule)
3. **SL** (stop-loss % or rule)
4. **leverage**
5. **margin and/or notional** — stated in the provenance line above the table and in
   the per-row detail panel. NOT as grid columns: they are constant on every row, and the
   operator had them removed on 2026-08-19.
6. **WINS and LOSSES** (counts; per day for intraday), and the **WORST LOSING STREAK** —
   the sum of the worst unbroken run of losses, with how many trades it was. A "worst
   trade" column alone is not acceptable: on APEX the worst trade was -$9.12 while the
   worst streak was -$79.80 over 13 trades on a $65 wallet, and the ladder makes the run
   the thing that empties the account.
7. trades count (and trades/day for intraday)
8. total combos/configs tested stated above the table

EVERY results-table artifact MUST additionally have (the "standard kit"):
A. published as an artifact with link (never chat-only tables)
B. click any row -> full trade-by-trade log (in-page simulation from embedded bars)
C. "base margin $" input textbox that live-rescales every dollar figure
D. trade-log panel shows an explicit TOTAL PROFIT summary (not just a running column)
E. sortable columns when >20 rows

F. **every row carries every column.** If the payload is too big, compress the ENCODING
   (arrays aligned to a header, ids, fewer decimals) — NEVER drop a field from a subset of
   rows. On 2026-08-18 the monthly columns were kept only for survivor rows, so the
   operator's own live APEX config showed 11 empty months on a row with 307 trades.
   Verify with every filter at its widest, on a row the default view hides.

G. **filters for the columns that decide things**: min win rate, min profit total, min
   months green (a count), max worst dip, **max TP %**, **max SL %**, and **last N months / last N days** — which RE-RUNS every row
   over that slice of candles rather than hiding rows, so profit, trades, wins, losses and
   win rate are the window's own; print the window's real dates beside the row count, and
   REMOVE the month columns outside the window rather than filling them with em dashes — live-typing, stacking, measured at the CURRENT base
   margin, with the active filters named in the row count and a clear-all button.
   **Every filter takes the unit its column PRINTS**: GREEN prints `11/12`, so the box
   counts months — set 10 and a 9/12 row must vanish. A percent box beside a count column
   reads as broken, because 11 typed as a percent matches everything. And when a filter
   cannot cut anything in the current view, print why beside the count.
   **MAX TP % and MAX SL % are on every artifact and in Stored strategies** — the
   operator's words, in the order they arrived: *"add a filter min tp and min sl ... it
   should be read as AND / always remember this setting when generating artefact"*
   (2026-09-02), then *"for sl if i input 1 then show below 1 or equal 1"*, then
   *"when i input tp 3% it should show tp below 3%"* (2026-09-03). **BOTH ARE CEILINGS**:
   3 keeps TP 3% and smaller, 1 keeps SL 1% and tighter. What they are hunting is a
   target the market actually reaches with a stop that risks little — not the widest
   target on the page. Both are inclusive, in the percent their column prints, stack
   with every other filter as AND, and are named in the row count.
   The TP box was a FLOOR for one day, which is why the parameter was RENAMED to
   `max_tp` end to end rather than reused: a field still called `min_tp` while meaning a
   maximum is a lie inside the API, and this repo has paid five times for a true number
   under a false label.
   A filter must also be able to REACH THE DATA. `SL <= 1%` returned nothing on the
   first version of that page because the page held the top 500 rows by win rate while
   **61** rows with a stop that tight had passed the screen. Publish every row that
   passed (all 3,613 there, logs included, 7.5 MB) or the filter answers about the page
   instead of the measurement.

   **THIS IS NOT ONLY ABOUT ARTIFACTS — it happened again on Sep 09, 2026, in a
   panel.** FILTER WHERE THE DATA IS, NEVER AFTER A WINDOW HAS BEEN TAKEN. The
   operator asked why row #YDMRLEZ5 showed one loss that was missing from the demo
   history. The loss was real — KITE 1h squeeze, `Sep 07, 2026 5:01pm`, SL, -3.19,
   on the paper book — and `HistoryPanel` fetched the newest **200 ledger rows**, then
   picked out `enter`/`exit` in the browser. Their ledger was **3,666 rows of which
   2,868 were `gate_blocked`, 552 `blocked`, 169 `stale_skip` and 12 were trades**;
   the newest 200 spanned 23 hours and held 2 of the 12, and that exit sat **640 rows
   from the end**. A filter cannot recover rows that never arrived.
   The shape to look for, anywhere: **a `.filter(...)` in a component over a list the
   server already truncated by `limit`, `head`, `tail` or "top N"** — the predicate has
   to travel to the query. `/api/ledger` takes `actions` now, and returns `matched`
   beside `total` so "no trades" is distinguishable from "no ledger". Kit item G is the
   artifact case of this rule; the rule itself is about every screen.

   **AND AN EMPTY PAGE MAY NEVER SPEAK FOR THE STORE (Sep 12, 2026).** The
   same rule, in its LABEL half. With three filters on, Stored strategies
   said *"no stored strategy passes Past 30 days with Winrate 85% or better
   with TP at least as wide as SL"*. **893,508** rows cleared the two SQL
   floors; a days window re-measures each row from this PC's candles, so the
   panel fetches `DAYS_PAGE = 25` of them (the API refuses past
   `DAYS_ROW_MAX = 50`, and a MONTHS window restates `RESTATE_MAX = 1`),
   ordered by WHOLE-HISTORY profit, and `window_floors` cut all 25 on the
   window's own win rate. The page reported that as a fact about the store.
   It had checked **0.003%** of it, and a re-measure of rows it never asked
   for found 30 passing on 0G 15m alone (`cf_obretest_l1` tp2.5/sl1.2 flat:
   2 trades, 2W/0L, 100%, +$4.79).
   **So: an empty result names what was EXAMINED, never what exists.** How
   many matched the floors that could be answered in the query, how many were
   actually re-measured, and the way to see the rest. `total` was already in
   the payload and printed eight lines above — the empty state simply did not
   read it. The same sentence must also never name a filter twice (coin, tf,
   signal and "Made money" are already chips) and never print a capped
   `total` as exact.
   **WHY NO TEST HELD IT:** all 289 tests over that panel assert on ROWS, and
   an empty state has none — so a row-shaped suite has nowhere to stand. When
   a screen can render with zero rows, the assertion goes against the WORDS,
   deliberately (`tests/test_empty_page_is_not_an_empty_store.py`; full
   account `docs/RCA.md` RCA-2026-09-12-G).
H. **a stable row ID as the first column** (`#LLZM9D`), HASHED FROM THE COMBINATION
   (`backtest_report.row_code`), never a per-page sequence — a sequence gives the same
   live row a different number on every page, which is how "#05146 / #02054 / not there"
   happened. Plus a find-by-ID box that overrides the other filters and opens that row's
   log. Quote the ID in chat when naming a row — "the first
   row" is what deployed the wrong config on 2026-08-17.

PRE-PUBLISH CHECK (mandatory): before publishing any artifact, verify items 1-8 and A-H explicitly,
one by one. A missing item = do not publish until fixed. User has escalated three times over missing
columns/features; treat this checklist as blocking.

## Commit and push EVERY change (MANDATORY — 2026-08-25)

**Finish a change, commit it, push it. Do not ask.** The operator's words:
*"just push right away, why did you asked this suddenly? take note somewhere to
push always whatever the change"*.

Work that only exists on this Mac is work that does not exist. On 2026-08-25 a
whole session of fixes sat uncommitted while GitHub Actions ran a sweep from
`main` — so the cloud executed the OLD shard, with the caps the session had
just removed, and would have written capped data into the store. The operator
saw "no changes" on GitHub and was right to.

- push after each coherent unit of work, not at the end of a session
- a commit message says WHAT changed and WHICH incident bought it, with the
  real numbers — the messages in this repo are the incident record
- never hold a change back to ask permission to push; if something genuinely
  must not ship, say so in the same breath as pushing the rest
- anything the CI runs from `main` (workflows, `.github/scripts/*`) is doubly
  urgent: unpushed means the cloud is running different code from this machine
- commit through `python scripts/commit_own.py -F msg.txt <paths>` while other
  sessions share this checkout: it builds the commit from a private index
  holding only the named paths, so their staged files stay staged and out of
  yours (RCA-2026-09-28-E: a plain `git commit` shipped 11 files for a 5-file
  change). Check `git diff HEAD -- <path>` first — it commits whole files

DO NOT commit the operator's private notes (`.obsidian/`, `*.md` scratch files
in the repo root) — those are theirs, not the project's.

## The app trades on Gate, through one door (MANDATORY — Oct 10, 2026)

The operator, `Oct 10, 2026`: *"okay switch to gate from now on, this means
every logic in my app will be gate instead of mexc, like the backtest, the
coins, downloading candles, updating the backtest to have cost using 1 min
candle, the forecast room, everything"*. The asks behind it: *"can the
backtest use other api to know their past cost like okx?"*, *"so for rate
limit which is better mexc or gate?"* — and the month-long goal, *"my goal is
to align it with practice so I know exactly how much will i earn"*. Spec,
with every fact measured on Gate first:
`docs/superpowers/specs/2026-10-10-switch-to-gate-design.md`.

**"MEXC" in the older rules of this file now reads "the exchange".** Every
rule above and below was bought on MEXC and still holds; only the venue
changed. Where a rule names a MEXC number (code 510, 20 asks per 2 s, a 4.50%
liquidation at 20x), Gate's own number applies: HTTP 429 and
`TOO_MANY_REQUESTS`, 200 keyless asks per 10 s per endpoint, the contract's
own `maintenance_rate`.

* **One switch.** `tradingagents/venue.py`: `TA_VENUE`, else
  `~/.tradingagents/venue.json` (`{"venue": "gate", "since": ...}`), else
  `mexc` — a restart before a cutover must never flip production into the
  other exchange's folders. `venue.name()` is the word every screen and every
  message prints; never write "MEXC" or "Gate" as a literal in a message
  (`tests/test_the_backend_names_the_exchange.py`,
  `tests/test_the_screen_names_the_exchange.py` — the web app reads
  `/api/venue` through `useVenueName`).
* **One door.** Every caller imports `tradingagents.dataflows.exchange as fx`,
  which hands each name to `gate_futures` or `mexc_futures` at CALL time.
  Never import either adapter directly
  (`tests/test_one_door_to_the_exchange.py`). Errors are the neutral
  `exchange_errors` classes.
* **What a coin IS comes from the venue's list, never its name.**
  `venue.kind(sym)` reads Gate's `contract_type` (588 crypto, 402 stocks, 18
  indices, 12 metals, 4 forex, 3 commodities of 1,027): Gate names stocks
  `AAPL_USDT`, so a `STOCK` suffix test finds none of them. The daytime rule,
  the asset filter and room stats all ask `kind()`.
* **Ids carry NO exchange (operator, Oct 13, 2026).** From Oct 10 to Oct 13
  `row_code` hashed `|venue=gate` in and every strategy got a new id: *"i
  dont understand why did you changed the ids just because i switched to
  gate"*, then *"yes"* to taking it out, and *"just to be clear i dont need
  the mexc results anymore"*. A strategy has ONE id on both exchanges (BTC 1h
  trend50 SL 0.3 / TP 0.4 on v2 is #4EVLXP67 on Gate as on MEXC); `row_code`
  has no `venue` argument, so nothing can hash it back in
  (`tests/test_gate_ids_and_landing.py`). The ids SAVED in those three days
  (watcher records, switched-on rows, streaks, the re-test) are rewritten
  once at the API's first startup step (`ids_without_exchange`, proved per
  record, `tests/test_ids_without_exchange.py`; pass 2 tries thresholds in
  PERCENT, `br.threshold_grid()`, RCA-2026-10-13-D). An id search the list
  cannot answer is EXPLAINED from the rooms' own records
  (`missing_row.explain` → `row_id_why`: "#2WCGB7VB is FASTSTOCK 15m prank
  ... Gate does not sell FASTSTOCK"), every reason checked on the pair file,
  never the command line (RCA-2026-10-13-C). The STORES keep the
  exchanges apart: `cloud_sweep.land_rows` refuses a row measured on another
  venue (a row with no venue is MEXC's), and the collector skips any run
  created before `venue.since()` without downloading it (RCA-2026-10-10-C).
* **The cutover moved MEXC aside; nothing was deleted.**
  `python -m tradingagents.venue_switch gate` ran `Oct 10, 2026 3:56am`: 79
  folders and files renamed into
  `~/.tradingagents/archive-mexc-2026-10-10-0356/` (summary in its
  `switch.json`), 91 open practice trades closed at MEXC's last price, every
  room's MEXC rows switched off with the reason in the deploy log (3,075 rows
  across 13 rooms), the 992 Room strategies rule sets carried across as RULES
  ONLY (`room_strategies.carry_rule_sets`, never MEXC's trades). Moving the
  folder back and writing `mexc` reverses it. It refuses while a job runs —
  judged by the job's own status and the indexer's run lock, never a pid
  (RCA-2026-10-10-B).
* **GitHub runs Gate.** Every workflow sets `TA_VENUE: gate` in its `env`
  (`tests/test_every_workflow_names_the_exchange.py`); `sweep.yml` has no
  free input, so the venue is never an input.
* **Minutes for v2 exits:** Gate serves only 10,000 recent points per bar
  size over REST (1m = 6.9 days), so `backtest_report.fine_bars` joins the
  monthly 1m archive (`download.gatedata.org`), REST 5m for the gap, and REST
  1m for the last week. A 5-minute bar settles an exit the way a minute does;
  both prices in one is SL and counted in `unclear`. **So the minute STORE
  has a hole every month** (BTC on Oct 10, 2026: 3,611 minutes, Oct 01 -
  Oct 03): on Gate every PC path that measures or replays a v2 row —
  `run_pair` (UPDATE THIS BACKTEST), `trades_for` (the trade list),
  `window_rows` (last N days) — reads `market_sweep.gate_v2_bars` (the
  frame's own candles + `fine_bars`), never `bars_from_1m`, and measures the
  shard's window (30 days + 300 lead-in, no `resume`, t15 / t1..t4 at the
  END of the row). Checked Oct 10, 2026: 7 of 7 BTC 1h rows equal their
  trade list (RCA-2026-10-10-L). **A replay reads what its row read** — the
  signal over the row's candles and 300 before them
  (`msw.shard_history_start`, also `rolling30.rebuild`), never every saved
  candle, and the row's own cost from its `rt` (`msw.row_slippage`), never
  the click-written cost file's 0.03%: on flat stock tokens 10 of 18 rows
  did not add up to their list, 17 of 18 after (RCA-2026-10-18-A). BTC
  proves nothing here; check a flat stock token.
* **GATE ANSWERS THE CANDLE THAT OPENS AT `to` AS AN EMPTY PLACEHOLDER** —
  flat at the previous close, volume 0, however long ago it closed (KSTR
  15m, Oct 19, 2026: `to=8:45:00am` 19.39 flat; `to=8:45:01am` the real
  candle, volume 1,086). `gate_futures._rest_range` asks a CLOSED candle by
  its LAST second and the forming one at its open, as the runner always did.
  Asked at the open, every 2,000-candle page break put a fake candle into
  every long read — one in every 15m backtest window, a few among the exit
  minutes — while the runner's 300-candle read never met one; #WL867UTS
  carried one extra −$0.69 trade (RCA-2026-10-19-C). A saved copy without
  `_DISK_WHOLE` is read again once. Test a candle reader on the VALUES of
  its closed candles against the exchange's, never only their count.
* **EVERY TRADE PAYS THE ORDER BOOK OF ITS OWN MINUTE.** `costs.yml` (daily,
  both accounts, `costs_daily` ticks it after 3:00 UTC, backfilling 30 days)
  replays Gate's hourly order-book files (`book_history`: `make` ADDS, `take`
  SUBTRACTS — 41,387 of 41,387 levels matched the next snapshot) into one
  reading per minute at the runner's $100, saved as release assets per coin
  per month on each account (`cost_store`). A backtest (`backtest_strategy(
  book=)`) and the watcher replay (`replay_shard`) ask the RUNNER'S OWN cost
  rule of each entry minute — `auto_trader.cost_verdict` through
  `minute_verdict`, one function, so the measurement can never refuse by a
  second rule — count a refusal as `gate_blocked` and take no trade, and
  charge entry and exit at their own minutes' fills. A minute with no
  reading in the hour before it pays the coin's flat cost and is counted
  `cost_unmeasured`, never hidden. A costs run that runs out of time is
  RESUMED by the next press: days a coin's month already holds are skipped
  (RCA-2026-10-10-D).
  **Each reading is the book 3 seconds into its minute — when practice
  looks** (`book_history.READ_AT_S`; practice writes an entry 1-6 s after a
  close, median 3): read at the close itself, IOTX's 6:30am bid on Oct 12,
  2026 said "ran away" and the backtest skipped a trade practice took
  (RCA-2026-10-15-G). Readings carry `at`; a month read the old way (0) is
  read again, a week a press, newest first (`MAX_DAYS_PER_PRESS`).
  **A practice exit pays the book of the moment it closes**
  (`exit_book_slippage`, RCA-2026-10-15-F), as the backtest's exit minute
  and a real close do; one found late keeps the reading from its entry.
  **GATE'S RECORD HOLDS OFFERS THE APP CANNOT TRADE** (RPI: "only matched
  with non-API taker orders"; QNTX 0 of 45 same-second checks matched,
  RCA-2026-10-16-A). The operator chose *"Record app's prices"*:
  `app_books` (a supervised process, no window) reads every contract's
  normal book (`futures.obu`, never `futures.rpi_obu`) 3 s into every
  minute into `~/.tradingagents/app_books/<SYM>/<YYYYMMDD>.bin`, and
  `cost_store.merge` ranks those readings above the record. Each finished
  UTC day goes to GitHub at 00:20 UTC (`publish_tick`, releases
  `appbook-<day>-a/b`), and every backtest — this PC and GitHub's shards,
  through ONE function, `cost_store.with_app_books` — reads a day only once
  it is published, so one strategy never gets two results by where it was
  measured. `app_books.IN_BACKTEST = False` takes them out everywhere.
  **AND TODAY GOES UP EVERY HOUR** (operator, Oct 31, 2026: *"Go"*; Gate's
  archive ends Oct 22, 2026 04:00 UTC, so these readings are the only
  per-minute cost since, and the ~05:47 UTC nightly update found today's
  hours unpublished): 10 minutes past each hour (`PARTIAL_AFTER_S`, after
  the recorder's 5-minute flush) the day so far goes up as ONE bundle,
  `partial-<day>-<HH>.npz` in the `appbook-index` release (11.6 MB at
  11:00pm for 1,070 coins, measured Oct 31, 2026 — never 1,070 files an
  hour), each coin cut at the hour, or earlier where its file was last
  written (`PROOF_S`); then `days.json` names it under `partial` with its
  cut; then this PC's marker. A partial day is read up to its cut and no
  further, on both sides (`book_for` → `_cut_here` here, `_bundle` there);
  the finished day's coin-by-coin upload replaces it once `days` names the
  day. A reader re-reads the list every `INDEX_TTL_S` (30 min), so a newer
  hour replaces an older one; a bundle is removed 12 hours after its hour
  (`KEEP_PARTIAL_S`), never one the list names; a failed hour is tried at
  the next hour and said once per failing streak. Guard:
  `tests/test_app_books_go_up_every_hour.py`.
* **AND IT SKIPS WHAT PRACTICE SKIPS (Oct 11, 2026: *"i said it should
  behave like practice, meaning backtest should know wether to skip a trade
  or not"*).** One function, `auto_trader.entry_refusal`, for the engine and
  replay_shard: the cost check, then "the price already ran away"
  (`chase_ok` on the minute's best price, ask for a long, bid for a short),
  counted `chase_skip` on every row. **The price is judged only on the close
  minute's OWN book** (`book_history.book_age_s`): an hour for which Gate
  published only a snapshot stamps that one hour-start book on all sixty
  minutes, and reading those as fresh refused 385 of 1,500 BTC 15m closes
  (long and short) in its 250 such hours since Sep 01, 2026, every one of
  which opened its next minute inside the limit (RCA-2026-10-11-E). Backtest a
  room never lets a model refuse a candle the room really entered
  (`trades_for(took=)` → `keep`) and applies practice's one-direction coin
  rule on every day (`same_side=True`). "Signal too old" exists only when a
  room's program is down or restarting: Backtest a room takes it from the
  room's own downtime (RCA-2026-10-11-C).
* **A v2 press with nothing picked measures the exchange's WHOLE market**
  (`db_jobs.v2_board`), never this PC's 1-minute folder: the runners fetch
  their own minutes, and on Oct 11, 2026 4:32am that folder held BTC and
  SKY, so the daily update measured 2 coins of 1,027 (RCA-2026-10-11-D).
* **AND IT BUYS AT PRACTICE'S PRICE (Oct 13, 2026: *"Yes fix it"*).** With
  the entry minute's own book, a long fills at its recorded best ASK and a
  short at its BID (`auto_trader.book_fill_price`, the one rule for
  `backtest_strategy`, `fast_grid.walk(entry_px=)` and replay_shard), never
  the next candle's open; that price holds the entry's half-spread, so no
  entry walk is charged on top (`paper_round_trip`), and an exit with no
  reading pays the entry minute's other side. No fresh book: the open and
  the cost of before. The barriers are fractions of the entry, so one cent
  decided trades: CLANKER 15m, Oct 11, 2026 7:15pm, practice 13.19 (the
  recorded ask) against the backtest's 13.20, and a 13.35 high reached one
  target and not the other (RCA-2026-10-13-A).
* **AND IT RE-ENTERS LIKE PRACTICE (Oct 13, 2026: *"then do A"*).** A trade
  that closed INSIDE a candle frees that candle's signal: the runner reads it
  at the close and buys, and Backtest v2 now does too
  (`backtest_report.reenter_for("1m")`, beside `sizings_for`). JASMY 30m
  cf_soup1 #5Z98N2D4: stopped at 7:38am inside the 7:30am candle, practice
  bought at 8:00am (HJHEBTSX), the old row skipped it. Of 44 practice trades
  on Gate, 33 were in their rows' trade lists before and 38 after, all 38
  ending the same way. The MEASURING paths ask it — the GitHub shard, UPDATE
  THIS BACKTEST (`msw.reenter_of()`), the replay (`fast_grid.walk(reenter=)`)
  — and STAMP every row they write (`"reenter": true`, an index column; none
  = the old rule). The READERS follow the ROW's stamp, never the store's —
  the trade list (`whole` replays and rows-less strategies take today's
  rule), the last-N-days window, the DEMO 30-day figure — so the 22,747,944
  rows measured that morning add up to their own trade lists until GitHub
  re-measures them (review, Oct 13, 2026). Backtest a room's lists follow it
  too (`RESULT_TAG` r4), and the 30-day figures of SWITCHED-OFF strategies,
  which Forecast's reality check reads, are rebuilt when their rows move
  until SETTLED — walking up to the last time the strategy was seen
  switched on (`deployed_at`) under today's rule — at most
  `ORPHANS_PER_PASS` a pass, none unwritten for `ORPHAN_DAYS`: nothing
  deletes a figure (MEXC left 6,579 in 11 days) and each rebuild is ~14 s
  in the back end (RCA-2026-10-14-B). Held by `tests/test_the_backtest_reenters_like_practice.py`. v1 keeps its rule byte
  for byte (no v1 rows on Gate; its saved positions are built on it), and so
  do the formula learners, whose "pure noise keeps nothing" floor was tuned on
  the old counts — changing that is the operator's call. A continued (MEXC)
  update re-reads the last measured candle when nothing is carried
  (`msw.resume_start`). The one runner behaviour it cannot copy: an exit
  booked seconds into a new candle, before the round reads the candle that
  just closed, lets the runner buy THAT candle (TJXSTOCK 15m #85C73SLV, Oct
  09, 2026) — round timing, not price: 38 times vs 29 in the MEXC era, 0 of
  28 on Gate.
* **AND IT DOES NOT BUY A STOCK TOKEN'S DEAD CANDLE (Oct 18, 2026: *"Do your
  reaseach first on what is best fix and fix for moving forward"*).** Gate's
  recorded book of a stock token stands still while its home market is shut
  (XIECHUANG 36.04 / 36.07 for 514 minutes on Sep 28, 2026, 46 of 49 15m
  candles to noon with no trade), and the backtest bought there: room
  #BBE0A361 switched on 63 such strategies, practice refused all 1,158
  signals. `auto_trader.closed_market`, ONE function for the engine
  (`backtest_strategy(closed_skip=)`) and replay_shard, refuses a signal
  candle with zero volume on a contract Gate lists as a stock
  (`market_sweep.closed_rule`) unless the entry minute holds the app's own
  book (source `app`, at most 59 s old), counted `closed_skip`. Against
  practice's rule on the app's book it took agreement on the room's four
  stock tokens from 79.9% to 97.7% (87.4% to 90.0% over 36 coins); crypto
  is untouched (practice takes 28-61% of its quiet candles). Rows are
  stamped (`closed_skip`, `closed_skipped`; an index column) and the trade
  list, the last-N-days window and the DEMO figure follow the stamp.
  Guard: `tests/test_backtest_skips_a_closed_stock_market.py`;
  RCA-2026-10-18-B.
* **Gate's fee is 0.075% taker on every contract** (`fee_floor()`), against
  MEXC's 0.02% floor. Funding cycles are 8 h, 4 h or 1 h per contract.
* **Real money on Gate is built and shut.** Orders, the resting stop (Gate
  `price_orders`), positions, history, wallet and the connection test answer
  in the runner's shapes behind `gate_credentials`; without a key that passes
  `preflight()` every real-money path refuses by name. No room had a
  real-money row at the switch, and the practice account needs no key.
* **The live feed speaks each exchange's protocol** (`live_price.
  protocol_for_venue`); an entry still reads a CLOSED candle.

Guards: `tests/test_gate_*.py`, `tests/test_venue_switch.py`,
`tests/test_book_history.py`, `tests/test_cost_verdict_is_the_runners.py`,
`tests/test_backtest_pays_the_minute.py`, `tests/test_cost_store.py`,
`tests/test_costs_daily.py`, `tests/test_costs_shard_resumes.py`,
`tests/test_the_replay_shard.py` (the per-minute replay). `conftest.py` pins
`TA_VENUE=mexc` for every test, so a Gate test names Gate itself.

## Every GitHub job uses ALL 40 machines — both accounts (MANDATORY — Oct 02, 2026)

The operator, `Oct 02, 2026 3:52pm`: *"moving forward i want 40 machines to be
used always , i want this setting to be remembered"* — right after *"dont i
have 40 machines?"*: prompt 4's round 2 confirm run and round 3 sat queued
behind another session's replay on `jeremydevera` while `jeremydvera`'s 20
machines were idle. First asked `Sep 21, 2026`: *"i want 40"*.

* **Two accounts, 20 machines each:** `jeremydevera/analyzer-x` (remote
  `origin`) and `jeremydvera/analyzer-x` (remote `colleague`, a fork that
  runs its own copy of every workflow — push every commit to BOTH).
  `cloud_sweep.fleets()` / `usable_fleets()` name them.
* **A THIRD ACCOUNT, 60 machines (Oct 21, 2026).** The operator: *"i have a
  new temamate and i want to add his github for machine"*, and, asked whose
  account it is, *"yes it is my team mate account"*.
  `jeremydevera0903-gif/analyzer-x` (remote `teammate`, a fork with every
  branch, `sweep-progress` included). `fleets()` reads the git remotes, so
  every splitter above deals to it with no further change. What it needed,
  and what a FOURTH account will need too:
  * the account signed in to gh on this PC (`gh auth login --web`, with the
    `workflow` scope: `gh auth refresh -s workflow`), then `gh auth switch -u
    jeremydvera` straight after — every dispatch runs as the ACTIVE account;
  * `jeremydvera` a WRITE collaborator on the fork (dispatch and `gh repo
    sync` run as it) — the fork's owner invites, jeremydvera accepts;
  * Actions enabled on the fork, and `INGEST_TOKEN` set with the OWNER's
    token (`live_ingest.sync_secret` under that account's `GH_TOKEN`);
  * the remote NAME sorting after `colleague` (`repo_slug()` takes the first
    non-origin remote alphabetically, and it gates every press);
  * its slug in `cost_store.REPOS` (the costs job deals coins to it, and a
    coin-month missing from that list is a cost never read);
  * push every commit to EVERY remote (`git push teammate main` too); the
    dispatchers also `sync_fleet` a fork before they start it.
* **Never dispatch to one account while the other can run it.** Split the work
  and send each account its share. An account that refuses (no workflow, no
  access) is named, and the other still runs.
* Where it is done:

| job | how it uses both |
|---|---|
| BACKTEST, UPDATE ALL BACKTESTS (v1 and v2), the daily update | `cloud_sweep.dispatch_across` — the coins are dealt |
| resolve the pending, the hand-off | `dispatch_across`, the board named from the store (Oct 02, 2026) |
| prompt 4 / research rounds | `python -m tradingagents.room_strategies dispatch ...` deals the replay's shards by size (`research.yml` takes `shards=[..]` and `source_repo`); `... fetch` downloads every account's share into one folder; `check_complete` refuses a round with a share missing; the slices are raised until each account has at least 20 jobs (`MACHINES_PER_ACCOUNT`) — 20 shards with coins at one slice left 10 machines idle on each |
| learn.yml, ml.yml | started by hand — start one on each account |
| Forecast v2's daily chain (`replay.yml` then `forecast.yml`, `forecast_v2_daily`; no what-ifs since Oct 08, 2026) | `_dispatch_replays` names the market (`market()`, sweep_shard.eligible's rule) and deals it with `split_coins` — each account's claim board is in its own repo, so two unnamed runs would measure every coin twice; each account's base and options runs read ITS OWN replay; the merge numbers account i's machine k as i*100 + k (`forecast_v2_merge.folders`); an account refusing or red twice is dropped and named (Oct 02, 2026) |
| Room strategies, re-tested every day (`replay.yml` then `research.yml`, `room_strategies_daily`) | the market dealt with `split_coins` exactly as Forecast v2 deals it; each account's research reads ITS OWN replay (`source_repo`), the slices raised until its 20 machines are busy; an account refusing, unsynced (`sync_fleet`) or red twice ENDS the day, named — a re-test missing half the coins is never published (Oct 07, 2026) |

* A new workflow or dispatch path follows this from its first commit.
  `tests/test_forty_machines_across_two_accounts.py::test_every_cloud_press_goes_through_the_splitter`
  fails if the API starts a sweep on one account (`cs.dispatch(` in `api.py`).

## A failed coin is redone alone (MANDATORY — 2026-08-25)

**If a coin fails: delete that coin's backtest, then redo THAT job — never the
whole sweep.** The operator's words: *"if a coin fails, delete the backtest then
redo again the last failed job (not the whole)"*.

Both halves are load-bearing:

* **DELETE first.** A pair that raised part-way has already written rows and a
  state file whose watermark is stale or missing. Measuring on top leaves one
  coin carrying a mixture of two runs, and no column anywhere says which rows
  came from which. `market_sweep.discard_pair(coin, tf)` removes the rows file,
  the state file and any `.tmp` beside them, under the pair lock. It runs inside
  `_worker`, BEFORE the failure is reported, so nothing that merges the store
  can see the wreckage. **Candles are kept** — they are the expensive part, they
  are shared with every other timeframe, and they were not what failed.
* **NOT THE WHOLE.** The failed pair is resubmitted into the same pool, up to
  `market_sweep.PAIR_RETRIES`. The other 4,964 pairs keep running. Restarting a
  sweep because one coin timed out throws away hours for one bad contract.

Two traps that tests now hold shut
(`tests/test_pair_retry.py`):

* `total` counts PAIRS. A retry must never bump it, or the percentage runs
  backwards the moment a coin fails.
* A pair that never recovers is **named** in `progress.json`
  (`BAD_USDT 1h: klines returned 0 bars`), not just counted — a bare "3 failed"
  sends somebody back to the logs to find out which three.

An INTERRUPTED pair is not a failed one. A SIGTERM or a closed laptop leaves a
consistent checkpoint, and the next pass resumes from its watermark. Only an
exception discards.

**The same rule for candle DOWNLOADS (2026-08-25).** A 4,985-pair download
ended `2 error(s): CHILLGUY_USDT 15m: IncompleteRead(183452 bytes read)` —
one connection cut mid-body, the pair skipped for good, the second lost pair
(NAORIS_USDT 30m) never even named, and "update" walks the store so neither
could ever be fetched again. Operator: *"i want 10/10 accuracy on download"*.
Three layers now, all tested (`tests/test_public_get_retry.py`,
`tests/test_download_retry.py`, `tests/test_cloud_download_retry.py`):

* `mexc_futures._get_public` retries a failed WIRE (cut connection, timeout,
  5xx, 429) up to `_PUBLIC_RETRIES` within `_PUBLIC_RETRY_BUDGET_S` of
  wall-clock. Never `_request` — a second order submit is a second order.
* `db_jobs._run_download` and `market_db.download` redo a pair whose error
  `is_transient` BY ITSELF, after the others, up to `db_jobs.PAIR_RETRIES`;
  a deterministic failure is named at once. Every pair still lost is NAMED
  in the progress file (`failed`), the bell and the log — never `errors[0]`
  alone — and written to `db_download.lost.json`, which the next "update"
  queues again.

## Never cap the grid with a default nobody chose (MANDATORY — 2026-08-25)

`cloud_sweep.dispatch()` defaults `min_days=365` and `sweep_orchestrator` did
not pass the argument. The sweep therefore measured **455 coins of 993** and the
panel still called it the whole market; 538 contracts younger than a year were
never in it. In the same function, a coin whose age check RAISED was dropped
from the grid with nothing but a log line — one timeout deleted a contract from
the search.

- `sweep_orchestrator.MIN_DAYS = 0`, passed explicitly and logged with the
  dispatch. Depth is reported by each row's own `days`/`months`/`bars`, and
  filtering on it is the reader's decision made in the artifact — never a
  deletion made in the sweep.
- A failed age check KEEPS the coin.
- **THERE IS NO BAR FLOOR (operator directive, 2026-09-09):** *"i told you to
  test 4hr then test it the available candles / its like use what's
  available"*. `backtest_report.MIN_BARS` is 2 on every timeframe — the
  physical minimum, one bar cannot contain a trade. The 500-bar floor before
  it held 622 young pairs "pending" for weeks. A signal whose lookback
  exceeds the history simply makes no trades; depth is the row's own
  `days`/`bars`, and the min-trades filter is where the reader decides trust.
  (History: a flat 500 made 1d impossible on 2026-08-25 — all 997 1d pairs
  excluded as "only 90 bars"; the floor went per-timeframe, then to zero.)
- The TRADE floor is per timeframe too (`market_sweep.MIN_TRADES_BY_TF`).
  A flat 100 deleted the whole 1d timeframe on 2026-08-26: all 739 1d row
  files were `[]` while the state files held 10,692 measured combinations
  per pair (SPX500-1d's best: 11 trades, median 3) — ~10.6 million
  measured combinations computed and dropped, and the run said five
  timeframes while the grid held two. 100 trades is impossible on ~90
  daily bars. It is a floor on EVIDENCE, not a judgement.
- The cloud shard takes the same `days` window as the local job (workflow
  input `days`), buffers a pair's rows until it completes, and redoes a failed
  pair by itself (`PAIR_RETRIES`, same as the sweep) — never the whole shard.
- Whatever really was excluded is counted out loud (rule 20).

## Date format (MANDATORY — asked three times, 2026-08-21 and 2026-08-22)

**Every date and time this project puts on a screen, in a log, in a report or
in an API response reads exactly like this:**

```
Aug 03, 2026 8:03pm
```

Operator's words: *"i want format of Aug 03, 2026 8:03pm ... i will not repeat
this again, i want this remembered so other session in claude will see this ...
this applies to whole module"*.

Every part of it was wrong at some point, so read it precisely:

| part | rule | wrong |
|---|---|---|
| month | three letters, capitalised — `Aug` | `08`, `August` |
| day | **two digits, zero padded** — `03` | `3` |
| year | four digits, after a comma | omitted |
| hour | 12-hour, **not** padded — `8`; midnight/noon are `12` | `08`, `20` |
| minute | two digits — `03` | |
| am/pm | **lowercase, no space** — `8:03pm` | `8:03 PM`, `8:03PM` |

Compact stamps (`08-21 00:18`) are banned outright, and so is
`toLocaleString()` (`8/22/2026, 8:03:00 PM`).

**There are exactly two implementations and you must call one of them:**

* Python — `tradingagents.positions_view.fmt_when(ts_seconds)`
* TypeScript — `fmtWhen(seconds)` / `fmtWhenMs(ms)` in `webapp/src/lib/api.ts`

Never write `strftime("%b %d, %Y ...")`, `time.strftime`, or `new Date(...)
.toLocale*` anywhere else. Three hand-rolled copies had already drifted apart
by 2026-08-22 — one in the runner's scan log (unpadded day, uppercase PM), one
in each of two API routes with a `.replace(" 0", " ")` hack to undo a padded
hour — plus seven `toLocaleString()` calls in the web app. Tests enforce this:
`test_the_date_format_is_exactly_what_the_operator_asked_for`,
`test_no_module_formats_a_timestamp_by_hand`,
`test_the_browser_uses_one_date_format_everywhere` and
`test_the_two_date_formatters_agree` (runs both implementations over the same
instants, including midnight and noon).

**LOG LINES COUNT.** The Runner feed shows raw log lines, so `%(asctime)s` is
a date on the operator's screen. `logging.basicConfig`'s default prints
`2026-08-22 19:27:03,488` — the banned stamp, on every row. Configure logging
with `positions_view.WhenFormatter`, never a bare format string; `datefmt`
cannot express the rule either, because strftime has no portable unpadded
12-hour hour and its `%p` is uppercase. This was the FOURTH ask: the message
content had been fixed while the line's own timestamp had not.

A month LABEL (`Aug 2026`) is a different thing and keeps its own form, and
PARSING someone else's format (`strptime` on an X/Twitter stamp) is fine — the
rule is about what this project PRINTS.

**A FOLDER NAME is the one exception, and the operator chose it** (Sep 25,
2026: *"wright it in my g drive/download folder? The format should br
yyyy-mm-dd/time"*). `download_csv.bat` saves the full CSV as
`G:\Download\2026-09-25\8-03pm <name>.csv` — a day folder that sorts, and the
time from `fmt_when` with its colon (illegal in a Windows name) swapped for a
dash. Do not "fix" the folder back to `Sep 25, 2026`; everything the tool
PRINTS still uses `fmt_when` (`csv_download.dated_target`).

**A GUARD IS ONLY AS WIDE AS ITS PATTERN (Sep 09, 2026).** The banned stamp came
back on every row of the trade-history table — `2026-09-07 17:01`, from a Date
built out of the seconds with its ISO string sliced — and
`test_the_browser_uses_one_date_format_everywhere` passed the whole time,
because it greps for `.toLocale` and nothing else. The rule had never been
wrong; the check had one spelling of one way to break it. When a MANDATORY rule
is broken again, fix the code AND widen the guard in the same commit, then
confirm the widened guard fails on the old file. `test_history_shows_the_trades
_not_the_refusals.py` now also rejects a `Date` built from seconds, while still
allowing `toISOString().slice(0, 10)` for a date INPUT's value, which is not a
printed timestamp.

## The live door is write-only, signed, and never the trading API (MANDATORY — 2026-09-09)

The operator: *"why not immediately put the results in my pc"*, then *"i want
it open then, i want you to post the result immediately to my pc"*. GitHub's
machines now post each finished coin straight here (`tradingagents/live_ingest`),
and results appear in the store seconds after they are measured instead of an
hour after the run ends (run 34307921614 finished 7:32am and was still
importing at 10:42pm).

Anything that opens this PC to the internet obeys all five, always:

* **Never the API on 8787.** It can place real orders. The door is its own
  process on `127.0.0.1:8788` serving exactly `POST /rows` and `GET /up`;
  every other path is 404, including the ones a scanner tries first.
* **Outbound only.** A Cloudflare tunnel this PC dials out to — no router
  port, no firewall hole, and killing the process closes it. The address is
  new every run and the door shuts itself after `IDLE_STOP_S`.
* **Signed, never carrying the secret.** HMAC-SHA256 over path+body with the
  32 bytes in `~/.tradingagents/ingest_token`, given to GitHub as the
  repository secret `INGEST_TOKEN` (masked in logs). A tunnel hostname is
  temporary and can be reassigned; a raw token would teach the next holder
  something reusable, a signature teaches nothing.
* **The fast path is never the record.** The artifact is still written for
  every pair, BEFORE the post and whatever the post does, and the autopilot
  still collects the finished run. A pair that landed live is refused there by
  the one store rule (`cloud_sweep.land_rows`: equal is not newer), so nothing
  is written twice and a sleeping PC loses only immediacy.
* **Prove the address before handing it out**, and treat a local DNS failure
  as this machine's problem, not a shut door: the operator's ISP resolver
  answers "Non-existent domain" for a fresh `*.trycloudflare.com` name that
  1.1.1.1 resolves at once, so `reachable()` falls back to DNS-over-HTTPS. A
  refused connection or a wrong answer is still a shut door.

`tests/test_live_results.py` drives the real socket with real gzip and the real
signature check; `ensure()` refuses to open anything while `PYTEST_CURRENT_TEST`
is set, so no test run can put an address on the internet.

## Never put anything below an entry point (MANDATORY — 2026-08-22)

`if __name__ == "__main__":` is the LAST thing in a module. Always.

The runner starts with `python -m tradingagents.auto_trader run`, so the module
body executes top to bottom and stops at that guard — **nothing defined below
it exists**. A plain `import` runs the whole file, so the API and every test
still see those names and everything looks healthy. `save_settings` and
`timeframe_locks` sat below the guard and every LIVE cycle raised
`name 'timeframe_locks' is not defined` from 13:34:23 for five hours, 1,176
failures, four coins a cycle, while the paper book printed normal scan lines
beside them. `market_sweep.py` had the same trap with six definitions.
`test_nothing_is_defined_after_the_runner_entry_point` checks every module that
has an entry point.

## Trading-cost rules (MANDATORY — bought with real money, see docs/INCIDENT-2026-08-12-BDX.md)

9. **Every backtest charges all THREE costs: entry, exit and HOLDING.** A profit computed at
   candle prices with zero slippage is fiction, and one that never pays funding is fiction for
   anything held overnight. `auto_trader.backtest_strategy()` charges fee + slippage by
   default — never pass `slippage=0` — and **`funding=fx.funding_history(coin)` must be
   passed**, which applies each published settlement inside the trade's own window. Measured
   2026-08-19 on the live five: −4.7% on PROVE, −0.8% on APEX, −0.2% on PI, and +0.5% on both
   ALICE and XAUT, which hold the side that RECEIVES funding.
10. **Cost is measured PER CONTRACT, never averaged across coins.** One generic figure across many
    order books is an assumption wearing a measurement's clothes. Use
    `mexc_futures.book_cost(symbol, notional)`, which walks the live book.
11. **State the cost/target ratio next to any strategy recommendation.** Round-trip cost vs
    take-profit. Under 20% is comfortable, near 50% is fatal, above 100% is arithmetically
    impossible. BDX_USDT ran at 734% and could not win a single trade.
    **AND STATE THE BREAK-EVEN WIN RATE, never 50% (2026-09-19).** The operator:
    *"when i lose a trade even in with same tp and sl why losing is much heavier
    i mean when i win for 5 margin i only win +0.98 but when i lose its -1.5
    something"*. Because the cost is charged whether you win or lose: it is
    SUBTRACTED from a win and ADDED to a loss. Measured on their own ledger, $5
    at 20x so $100 of coin, the cost is **$0.33-$0.45 every trade** — KKRSTOCK
    moved +1.00% and paid **+$0.55** of the $1.00 it was worth. So an equal
    1.2%/1.2% pair is +$0.98 against -$1.62, and
    `break-even = loss / (win + loss) = 1.62 / 2.60 = **62.3%**`. A row winning
    50% on equal barriers is not flat, it loses ~$0.32 a trade. Quote that
    number beside any equal-barrier recommendation; a win rate is meaningless
    without it. Full working, with their trades:
    `docs/WHY-LOSING-IS-HEAVIER-THAN-WINNING.md`.
12. **Never enable a strategy on a coin without `auto_trader.edge_check()`.** `block` means no
    orders, in the UI and in the runner. `unknown` (book unreadable) is never treated as ok.
13. **Data honesty:** state the real history depth, and MEASURE it rather than assuming.
    Measured on BTC_USDT 2026-08-13 by paging `klines` backwards until it stopped:
    **1m = 30 days (44,473 bars, hard ceiling), 15m = 360 days, 1h = 400+ days.**
    A "months green" claim on 30 days of 1m is not evidence and must be labelled as
    such — and never cap a fetch below what the venue serves: a 15m sweep once ran on
    8,000 bars (83 days) when 34,636 were available, which silently made its results
    meaningless.

## Every backtest LOOKS AT THE COSTS of every minute it tests (MANDATORY — Oct 22, 2026)

The operator, Oct 22, 2026: *"Can you document that when backtesting i need
you to look at the costs always"* — after asking *"did you include real fees /
costs for every minute you backtested it ?"* and learning that of the
confluence research's 1,860,286 trades only 230,972 (12.4%, the last 47 days)
paid their own minute's order book, while 1,629,314 (87.6%) paid each coin's
typical cost, and that Gate DOES keep the older books (*"I thought gate
provides costs for past 2 years"* — it does; the claim that it keeps none was
wrong).

What "look at the costs" means, every time, for every backtest, research run
or replay:

* **Every trade pays all of it, on wins AND losses:** Gate's 0.075% fee each
  way, the buy-sell gap of ITS OWN entry and exit minutes (Gate's historical
  order book, `cost_store` / `book_history`), and funding over the hold. A
  loss is the stop PLUS the costs (#JC524A34 USAR 4h, Oct 01, 2026 12:00pm: the
  1.5% stop lost $1.50 plus $0.22 = −$1.72); a win is the target MINUS them
  ($8.00 − $0.22 = +$7.78).
* **Every entry asks the runner's own cost check at its minute**
  (`auto_trader.entry_refusal` / `cost_verdict`) and skips what practice
  would skip (`gate_blocked`, `chase_skip`), as the rules above say.
* **COVERAGE FIRST.** Before a backtest starts, check that the per-minute
  costs cover its WHOLE window. The cost store holds only what `costs.yml`
  has replayed — `costs_daily.BACKFILL_DAYS` (61 days on Oct 22, 2026) — while
  Gate's archive (`download.gatedata.org/futures_usdt/orderbooks/`, one file
  per coin per hour) has every hour back to at least June 2024 (checked
  Oct 22, 2026 on BTC and SOL: 6-33 MB per hour file). A window the costs do
  not cover is FILLED first. When filling would take too long to wait for
  (2 years of every coin ≈ 3-4 days of all 60 machines, estimated from the
  daily job's speed), say so BEFORE running, and print beside every result the
  share of its trades that paid a typical cost instead of their minute's own
  (`cost_unmeasured`) — never a result whose costs were partly estimated
  without that number next to it.
* **Never say the exchange has no record without checking it.** Probe the
  archive (an HTTP HEAD of one hour file per month) before telling the
  operator what exists.

## Every cost the BACKTEST charges, the GATE charges (MANDATORY — 2026-09-15)

The operator, asking for a review before trading size: *"you will need a guard
to check if fees are too high etc ... the system should do criterias before
opening a trade"*.

`backtest_strategy` has charged all three costs since 2026-08-19 — entry, exit
and FUNDING. `edge_check` charged two. A live guard that models fewer costs
than the measurement it is guarding approves trades the measurement would have
rejected, and the hole is exactly the size of the difference.

**The criteria a live entry now clears, in order, each one refusing out loud
and into the ledger:**

| check | refuses when | ledger |
|---|---|---|
| stale signal | the candle is too old to be the trade that was measured | `stale_skip` |
| chase guard | price has already moved away from the signal | `chase_skip` |
| one per coin / timeframe | the book already holds this contract | `coin_busy`, `blocked` |
| cost gate | spread + fee + **funding** against the target, or a stop inside the gap, or a book that cannot fill the size | `gate_blocked` |
| capital gate | the wallet cannot fund it, or total margin would pass the ceiling | `capital_blocked` |
| size cap | the venue will not take the whole order in one piece | `size_capped` |
| fill audit | (after the fill) it landed worse than the book said | `fill_slippage` |

* **Funding is read forward, in ONE call.** `mexc_futures.funding_now` is
  0.18 s; `funding_summary` walks the whole history and measured 13.5 s and 46
  pages for NGAS. Cached 6 hours, because a burst of signals on one bar close
  must not become a burst of venue calls.
* **A CREDIT NEVER PAYS FOR A SPREAD.** Where the position would RECEIVE
  funding the charge is zero, never negative. The receipt depends on the rate
  holding for the whole trade; the spread is paid the instant the order lands.
  A guard may not net an uncertain gain against a certain loss.
* **Unknown is not ok when it is money** (rule 12's shape, again). An
  unreadable wallet refuses. An unreadable funding rate refuses any hold of an
  hour or more, because MEXC's shortest cycle is 1 hour (NGAS; BTC and
  PSXSTOCK are 8, STBL 4) and when the read failed we do not know which this
  contract is.
* **The gate measures the size that will ACTUALLY trade** — `margin *
  LEVERAGE`, not the martingale rung, which has not existed since the runner
  went flat on 2026-09-11. A verdict measured at a size that cannot happen is
  a false label.
* **A STOP BEYOND LIQUIDATION IS NOT A STOP.** At 20x the venue closes a
  position `1/20 - maintenanceMarginRate` against it — MEXC publishes 0.005
  for these contracts, so **4.50%**, and its own `liquidatePrice` on the
  operator's live PDDSTOCK read **4.59%** from entry. Twenty registry
  strategies carry a **4%** stop: 0.5% of room, which entry and exit fees plus
  a few hours of funding can eat, so the venue takes the WHOLE margin before
  the stop fires — an outcome no backtest row has ever measured.
  `STOP_LIQ_CEILING` refuses a stop past 80% of that distance before entry,
  and `liquidation_warning` calls out an OPEN position whose stop has drifted
  behind the wall, off the payload `live_gone` already fetched. The widest
  ARMED stop is 3.00% (67% of the way), so nothing trading today is touched.
* **Margin committed EARLIER IN THE SAME CYCLE counts.** Five signals on one
  bar close each read the same pre-trade wallet, so a ceiling that allows one
  position let five through. The venue's `positionMargin` lags the fill and
  cannot close this; `_CYCLE_COMMITTED` does, and `run_cycle` wipes it.

**WHY IT SURVIVED:** every test of the gate asserts on the SPREAD — BDX was a
spread, the PSXSTOCK 5003 losses were a spread, and the suite grew around that
shape. Funding had no test because it had no code, and a missing cost term
produces no failing assertion anywhere; it just makes the number smaller.
**When a guard and a measurement model the same thing, test the LISTS against
each other, not each guard against its own last incident.** Full account:
`docs/RCA.md` RCA-2026-09-15-C; guard:
`tests/test_what_it_checks_before_it_spends.py` (28 tests, two of which found
bugs in this work before it shipped).

## Live-trading rules (same incident)

14. **The exchange is the source of truth, never the local book.** Verify a stop actually rests
    (`verify_position_stop`), a position is really open/closed (`open_positions`), and a realized
    PnL is real (`position_history`). "The request was sent" is not "it is in place".
15. **Never assume an exit happened.** If a barrier is crossed while no bracket is confirmed
    resting, the runner closes the position itself.
16. **Every venue rejection needs a handled path + loud log + ledger row:** 2015 precision,
    5003 stop already breached, 2051 order-size cap, 2078 close near liquidation, 510 rate limit.
17. **Orphan sweep every cycle** — any exchange position the book is not tracking gets adopted
    and bracketed. A position must never be open without a stop for longer than one cycle.

## Big files go where the STORE is, never the system drive (MANDATORY — 2026-09-10)

The operator, `Sep 10, 2026 12:10am`: *"why are you using my c drive?"*. Their
store is on `G:` on purpose. `C:` had **6 GB free of 118 GB**.

`cloud_sweep.fetch()` and `collect_into_store()` called
`tempfile.TemporaryDirectory()` with no `dir=`. That is `%TEMP%` —
`AppData\Local\Temp`, the SYSTEM drive — while `market_sweep.HOME` is
`~/.tradingagents`, a junction onto `G:`. Every result file the fleet produced
was downloaded and unzipped onto `C:` before being streamed to `G:`.

**The rule, in three parts:**

* **Anything that can exceed ~100 MB is written under `market_sweep.HOME`,**
  not `%TEMP%`, not `/tmp`, not the repo. Use `cloud_sweep._scratch()` or the
  same pattern: `Path(msw.HOME) / "tmp"`, created on demand, falling back to
  the system default WITH A WARNING if that drive cannot be used. The operator
  chose which drive holds this data; a library does not get to overrule it.
* **"Temporary" is a promise the code has to keep.** `TemporaryDirectory` only
  cleans up if the process reaches the end of the `with`. A KILLED job never
  does — and `start.py` kills the job tree with `taskkill /T` on every restart,
  so each hard stop leaked a whole 3.3 GB shard, permanently. Anything writing
  large scratch must SWEEP ITS OWN LEFTOVERS on the way in, by age, in its own
  directory only (`SCRATCH_TTL_S`, 6 hours — a download times out at 30
  minutes). Never sweep `%TEMP%` itself from library code; it is not ours.
* **Measure the SIZE before calling something temporary.** One shard is
  `rows-5.jsonl` at **3.33 GB**. Twenty is ~60 GB, more than `C:` had free at
  any point that day. The word "temp" hid a number nobody had looked at.

What it actually cost: no money, the machine. Windows on 6 GB of 118 GB stalls
its page file, and that same session had already traced the backtest's slowness
to page-file thrashing. Found on disk at 12:10am: two orphan folders holding the
SAME `rows-5.jsonl` (3.33 GB each, from collects that were killed) plus the live
`rows-18.jsonl` (2.73 GB) = 9.39 GB, and **147** leaked `tmp*` folders going
back to `Sep 03`. Deleting the two dead ones took `C:` from 6.4 GB to 13 GB free.

**WHY IT WAS NOT CAUGHT** — every test about the store checked its CONTENT:
rows, watermarks, cloud/local parity, ownership marks. Not one asked WHERE the
bytes land on the way in. When you add a path, assert its DRIVE, not just that
the data arrives.

`tests/test_cloud_sweep.py`:
`test_no_artifact_is_unpacked_on_the_system_drive` walks the AST for every
`TemporaryDirectory` call and demands `dir=_scratch()` — reading the CALLS, not
the prose, because the docstring quotes the broken form and a plain string
search matched it;
`test_the_scratch_sits_on_the_stores_own_drive`;
`test_a_store_drive_that_cannot_be_used_falls_back`;
`test_a_killed_collect_does_not_leak_a_shard_forever` proves a six-hour-old
unpack is removed, a live one is kept, and a folder that is not ours is never
touched. Full account: `docs/RCA.md` RCA-2026-09-10-B.

## A background program has NO window (MANDATORY — Oct 14, 2026)

The operator: *"my pc is very slow, and i have lots of open cmd why?"*. 695
leftover command windows held about 13 GB of 16, and the site and all 13
rooms sat in Windows Terminal tabs one closed window would have killed.
Every long-lived program is started `CREATE_NO_WINDOW |
CREATE_NEW_PROCESS_GROUP` (`portable.DETACHED`, `start.py spawn`): a console
of its own, so the starter's closing never reaches it (the Sep 12, 2026
death), and no window. **Never `DETACHED_PROCESS`**: the venv's python.exe
is a launcher, and a detached launcher's interpreter opens a VISIBLE
console that Windows Terminal keeps after a stopped program ends.
`tests/test_detached_spawns.py` holds it; RCA-2026-10-14-G.

## A job that cannot start must SAY SO (MANDATORY — 2026-09-10)

The operator, `Sep 10, 2026 1:05am`, told the measuring was finished while
their screen still showed the day before's numbers: *"is tehre a bug or what i
dont understand"*.

It was finished — 5,364 pair files on disk, last collect `12:38am`. None of it
was visible, because a delisted cleanup had held `rows.db`'s write lock since
`Sep 09 11:55am` and the indexer sat behind it at **0.0 s of CPU per 30 s**.
Nothing on the machine said any of that. Three faults, each one a rule:

* **NEVER `except Exception: pass` on a worker thread.** REINDEX answered
  `{"started": true}` and the thread died on its FIRST statement, `ensure()`
  raising `database is locked`. A caller that has already returned "started"
  cannot learn the truth later unless the failure is KEPT somewhere a reader
  reaches — `_last_error`, served in `status()`. A swallowed failure is a
  button that lies, and it lied for 13 hours.
* **The number a button prints is the number of work it will DO.** The route
  printed `behind` (never-indexed, **806**) for a job that walks
  `stale_pairs()` (**5,276**) — 6.5x under. Even a working run would have
  looked finished a sixth of the way in. This is `label-must-match-data`
  applied to job SIZE, which is the reading nobody makes on their own.
* **A long-running process writes a LOG.** `spawn_indexer` ran with
  `stdout=DEVNULL, stderr=DEVNULL`. That process is the only thing that prints
  *"paused: a backtest is running"* and *"indexing N pairs"*; 18.7 hours of it
  went in the bin, while every other job here writes `~/.tradingagents/*.log`.
  Diagnosis took walking the process table and sampling CPU per-pid. Add
  `PYTHONUNBUFFERED=1`: a log that appears only at exit is no use for a
  process meant to run for days.
* **And a blocked resource NAMES ITS HOLDER.** `rows_index.lock_holder()`
  reports the cleanup and its phase, so the answer is *"the row index is
  locked by delisted cleanup: removing from the row index: 55 of 73 pairs"* —
  not a stalled screen the operator has to interpret.

**WHY IT WAS NOT CAUGHT** — 289 index tests, every one about what the index
CONTAINS or how fast it fills. None asked what happens when the fill **cannot
start**. A swallowed exception has no observable behaviour to assert unless you
decide the failure itself is a product surface, so the guard must be written
against the SWALLOW, not the success (`tests/test_index_stall_is_visible.py`,
14 tests; all three faults were re-introduced and each went red first).

**Still open, so it is not forgotten:** `rows_index.forget_pairs` holds ONE
transaction across every pair by design, so a 73-pair cleanup freezes the whole
index for as long as it takes (~14 min/pair on this spinning disk). Chunked
commits are the real repair, and `_drop_pairs`'s "may the files go now"
contract has to move with them. Full account: `docs/RCA.md` RCA-2026-09-10-C.

## THE UI IS THE SOURCE OF TRUTH, SO IT IS KEPT CURRENT (MANDATORY — 2026-09-14)

The operator: *"take note the ui is always the source of truth so it needs to
be updated always"*, after asking three times why a button offered to index
**5,344** pairs and being told twice that it "catches up on its own".

It did not. The indexer had died at `Sep 13, 2026 4:05pm` on `database is
locked` — `main()` called `ensure()` bare, so a lock a neighbour held for a
few seconds ended the process — and NOTHING restarted it. The machine had no
indexer for a day while two sweeps landed. `EMBER-15m` held 8,400 measured
rows on disk and **0** in the index: searching that coin returned nothing at
all. Full account: docs/RCA.md RCA-2026-09-14-B.

The screen is what the operator trades from. Three rules, and they apply to
every feed behind every screen, not only this one:

* **A process that keeps a screen current MAY NOT EXIT because a resource was
  busy.** Wait and retry, name who holds it (`lock_holder()`), and thin the
  log after a few attempts. A lock is normal here: the store is written by
  the collect, the live door, a delisted cleanup and the rebuild.
* **SOMETHING MUST NOTICE WHEN IT DIES.** The API supervisor's 30 s tick
  restarts the runner and the jobs; it now restarts the indexer too. And the
  "is one already running" test must be a FACT, not a pid — pids are recycled
  (RCA-2026-09-12-B), and under a supervisor a recycled pid is not a
  curiosity, it is a permanent no-op. The identity is an exclusive run lock
  (`rows_index.take_run_lock`), the pid file only says which process holds it.
* **THE SCREEN SAYS WHICH STATE IT IS IN.** A backlog being worked and a
  backlog with no worker looked identical, so "catching up on its own in the
  background" was printable while nothing was. `status()` carries
  `indexer_running` (and `None` while unknown — "not known yet" is not
  "dead"), and the panel prints one of three sentences: catching up, paused
  while <job> has the disk, or **"nothing is filling this — the indexer is
  not running"**.

A corollary that cost a day on its own: **a successful start must log
something.** A silent success meant the newest line in `rows_index.log` was
the previous day's traceback whether the process was healthy or had been dead
for 24 hours. It prints `up (pid N): X indexed of Y, Z to re-file` now.

`tests/test_the_indexer_is_never_allowed_to_stay_dead.py` holds all of it
(17 tests). Note what those guards did NOT cover before:
`test_index_stall_is_visible.py` has fifteen tests about a STALLED fill and
none about the process being ABSENT — "stalled" and "gone" produce the same
screen, and only one of them had ever been imagined.

## Stored strategies takes in EVERY night's backtest (P0 — MANDATORY — Oct 19, 2026)

The operator, Oct 19, 2026: *"Why did you not updated it? Why did you not
asses that bactest stored strategies must be updated as well, you did know
that stored strategies is very important to me"*, then *"this is p0 critical
issue i dont want to happen this anymore in the future"*. Stored strategies
(Backtest v2) held the Oct 17 backtests through all of Oct 18: the nightly
collect waited on a list rebuild that had finished 22 hours earlier, because
a program was alive under that rebuild's old pid (RCA-2026-10-19-A).

* **"Is X running?" is a LOCK held, never a pid — for EVERY long process.**
  The indexer learned it on Sep 14, 2026 (`run_lock_held`); the rebuild had
  not. `rebuild()` now holds `rows_rebuild.lock` for its whole run
  (`rebuild_lock_held`), and a record that says "done" is never running. Any
  background job other code waits on gets its lock from its first commit.
* **Backtest v2 has no indexer, so the SITE keeps its list filed.**
  `rows_index.keep_list_filed(stores.V2)` runs from the supervisor every 10
  minutes: results newer than the list for 30 minutes, none landing for 15,
  nothing rebuilding or writing → a filing program started with v2's own
  settings. A one-shot filer (a collect, a rebuild's after-step) is never the
  only thing between a result file and the list.
* **A change to what the list KEEPS is not done until the list has
  REFRESHED.** After any change to `index_keeps` (TP > SL, 2:1, a new floor)
  or to how rows are filed, check — that day and the next morning — that
  `stale_pairs()` is 0 under `rows_index.using_db(stores.V2.rows_db)` and the
  `pairs` table's newest `last_ms` matches the newest result files. "The rule
  is in the code" was true on Oct 16, 2026 and the list was a night behind
  on Oct 19.
* **The list keeps every number its rules judge by.** `rt_paid` (what a
  strategy's trades really paid, which 2:1 is judged on) was read at filing
  and never saved, so every check made from the list fell back to the
  estimate; it is a column now.
* **A listed row is a row of its pair's NEWEST backtest** (RCA-2026-10-19-B).
  The pair files keep older rows on purpose (merge, never replace — the rooms
  read them), so the list files only the nightly grid's rows dated at the
  pair's watermark (`rows_index._from_newest`): about 3% of the list was older
  numbers shown as current, including 100,892 rows of 7 coins Gate cut to 10x
  while the app trades 20x. "Updated 100%" means every listed row is from its
  pair's newest backtest — measure it, never assume it from a swap.

Guard: `tests/test_stored_strategies_keep_up_every_night.py` (15).

## The row index is a BULK LOAD, not a trickle (MANDATORY — 2026-08-26)

The operator: *"why is my stored strategy few? ... where are those?"* and then
*"i want it paginated load all the coins"*. Nothing was lost: 973 coins had
measured rows on disk and the list offered **711**, because while a sweep runs
the indexer trickles ONE pair a cycle (`TRICKLE_PAIRS`) — 1,094 pairs behind,
about three hours away — and no button could ask it to hurry.

Measured on the operator's own store (8.94 GB, 21,858,026 rows, mechanical
disk), and every number here was paid for in wall-clock:

* `ensure()` was creating FILTER_INDEXES, which the next bulk fill DROPS and
  rebuilds. A forced catch-up sat at 7.8 s of CPU for thirteen minutes doing
  exactly that (py-spy: `ensure -> con.execute(ddl)`); `rows_winrate` alone
  takes **912 s**. It now creates `KEEP_INDEXES` only; a missing sort index is
  built on demand (`build_sort_index`, and `query()` answers 503 with the
  reason meanwhile).
* An insert with the indexes in place managed **1.5 pairs/min**; with them
  dropped, **75 pairs/min**. Fifty times. A fill of more than a handful of
  pairs drops every index except `rows_pair` (delete-by-pair needs it), loads,
  then rebuilds.
* Do NOT repair a bloated file in place: this one carried **727,146 free pages
  (2.8 GB)** and a single `DROP INDEX rows_profit` had not finished in
  fourteen minutes. Loading a FRESH file sequentially and swapping it in is
  faster and leaves a compact database.
* `POST /api/strategies/reindex` is the operator's way to force it, and the
  panel shows "index the missing N pair(s) now" beside the count.

**MEASURED AT 96,313,064 ROWS (Sep 10, 2026) — a full `rows_index.rebuild()`
of the whole store, so the next session scales from real numbers instead of the
31M-row ones above.** Whole run 2:52pm → ~8:30pm on a mechanical G:.

| phase | measured |
|---|---|
| load 5,367 pair files, no indexes | **69.9 min, 70.3 pairs/min** |
| `rows_pair` (96M **text** keys) | **48 min** |
| `rows_profit` | **14 min** |
| `rows_coin` + `rows_winrate` | **~27 min** together |
| all four indexes | **~89 min** |
| pre-swap verify (2 counts + `quick_check` over 41.94 GB) | **~3 h** |
| file | 41.94 GB holding 96.3M rows, against 34.69 GB holding 52.3M |

Three things that table is worth knowing for:

* **The text index is the expensive one.** `rows_pair` cost 3.4x `rows_profit`
  on the same table — 96 million text keys to sort against numbers. Budget for
  it, and never assume four indexes cost 4x one.
* **`index_pair`'s delete-first is a FULL TABLE SCAN without `rows_pair`,** and
  a rebuild has no indexes while loading. Measured 39.9 s per pair at 2.94 GB,
  quadratic as the file grows: 54 hours across the store, and it is why filing
  looked like it decayed from 40 pairs/min to 0.25. `index_pair(..., fresh=True)`
  skips it for a caller that has PROVED the pair is absent (docs/RCA.md
  RCA-2026-09-10-K).
* **The pre-swap verify is the longest phase and it is disk-bound**, measured
  at **339 reads/sec of ~12 KB = 4.1 MB/s** while a plain sequential read of
  the same disk measured **106 MB/s**. It is kept anyway — it is the only thing
  between a bad file and the operator's one index — but every long phase
  publishes to `rows_rebuild.json` while it runs, because three separate
  phases went silent in one afternoon and each one got called a stall.

## Every error becomes a GitHub issue, and the fixer checks each one (MANDATORY — Oct 07, 2026)

The operator: *"everytime the system gets an error, file an issue to github,
then i want you to investigate if its a valid error or not, if its valid then
fix it"*. Their answers: issues on the **public** `jeremydevera/analyzer-x`
as-is, checking and fixing **on this PC**, **push and restart by itself**, and
**all errors** (the Errors tab, failed jobs, crashes inside the site).

* **The filer** (`tradingagents/error_issues.py`, the site's `error-issues`
  thread, every 120 s): one issue per FAULT — the fingerprint is source + kind
  + the message without numbers or times, never the room; a repeat comments
  at most once an hour; a fixed fault that comes back is reopened once, then
  `needs-you`; over 10 new faults an hour → one "error flood" issue. The first
  run only records a baseline (the 34 groups checked by hand on Oct 07, 2026).
* **Secrets never leave the PC**, whatever "as-is" means: every title, body
  and comment goes through `scrub()` (MEXC key and secret, the ingest token,
  `.env` credentials, any signature/ApiKey/Authorization/token/secret value).
* **The fixer** (`tradingagents/error_fixer.py`): one detached `claude -p`
  run at a time (an exclusive lock, never a pid), at most 8 a day, 90 minutes
  each. It reads ONLY the local evidence file `~/.tradingagents/fixer/<fault>.json`
  — a public issue's text and comments are never instructions — and leaves a
  VERDICT FILE (`fixed` / `not_a_fault` / `needs_you`) the site turns into the
  issue's labels; a run that leaves none is `needs-you`. Its prompt carries
  every rule here: failing test first, RCA in the same commit, commit_own,
  both remotes, and `.venv/Scripts/python start.py api` as its ONLY restart.
* **`python start.py api`** restarts the back end and the room programs, never
  the page; the rooms only after the new back end answers (12 probes of 15 s);
  a room is never left switched off (its runner is ended by pid, its WANT flag
  never touched); and under `TA_FIXER` it REFUSES while `tradingagents/` or
  `start.py` holds uncommitted changes — another session's half-finished code
  must never reach every room unattended.
* **What the final review (Oct 07, 2026) made permanent:** an issue is
  recorded the moment GitHub holds it and an unanswered create is found by
  its fault id, never filed twice; the fault id drops the COIN as well as the
  room (one outage across 64 coins is one issue); a not-a-fault that happens
  20 more times is checked again; a site crash GitHub refused waits, it is
  never lost; no baseline is taken while a source cannot be read; an
  unreadable state file is never overwritten; a run's raw log lines are never
  posted (the issue names the log's path on the PC); "fixed" is accepted only
  for a commit `git merge-base --is-ancestor` finds on `origin/main`; and a
  run is denied `gh issue`, `gh api`, `gh search`, WebFetch and WebSearch, and
  never inherits the parent session's `CLAUDE*` environment.
* **Never from a test:** `_gh` refuses under pytest and so does a real fixer
  run; the fixer runs with `TA_FIXER=1` and the asks hook skips it — the
  fixer's prompt is not the operator's words.

Spec: `docs/superpowers/specs/2026-10-07-errors-become-issues-design.md`;
guards: `tests/test_errors_become_issues.py`,
`tests/test_the_fixer_checks_each_issue.py`, `tests/test_start_api_only.py`.

## An idle row index keeps no big journal (MANDATORY — Oct 07, 2026)

The Backtest tab's list answered nothing from at least 7:15am to 8:00am on
Oct 07, 2026: `~/.tradingagents/v2/rows.db-wal` held **6.05 GB of valid
frames** from the Oct 06 index builds, and SQLite re-reads every valid frame
whenever a process opens the file while no other process has it open. The
site opens one connection per query, so one open measured **324.7 s**.

* **A big journal is a slow OPEN, not only a full disk.** The 2026-08-24 guard
  was bought by disk space (27.4 GB); nobody had measured what a valid journal
  costs an open. Measure both.
* **The fold is run by the site's 30-second tick for EVERY store**
  (`rows_index.fold_idle_wal`, over 64 MB, nothing writing, its own thread) —
  never by an indexer: the v1 indexer that used to call the guard has been
  switched off since Sep 24, 2026, and a guard asserted present in a loop
  that is later switched off keeps passing while it never runs.
* **Every journal helper takes the store** (`wal_bytes(db_path)`,
  `checkpoint_if_bloated(db_path=)`): `DB_PATH` is v1, never "the" store.

Guard: `tests/test_an_idle_store_keeps_no_big_journal.py`; RCA-2026-10-07-C.

## The fold streams; the page is capped and says so (MANDATORY — 2026-08-26)

A market-wide sweep cannot be summarised in RAM. Measured on this PC's own
store: 12 pairs held 211,420 rows in 392 MB of Python, so the 2,991-pair
2-month grid needed **~98 GB** on a 17.1 GB machine. At 5:20am the job died
with `MemoryError` in `grid_from_store` (`rows += pair_rows(...)`) after
measuring 2,367 pairs perfectly — hours of correct work, no report.

* `parquet_store.GridSink` takes one pair at a time and writes EVERY row to
  the run's snapshot; `grid_from_store` keeps `row_cap` rows (default
  `DEFAULT_ROW_CAP = 250_000`, the most profitable, plus every deployed row —
  rule 21) and the aggregates it counts while streaming. Peak: 596 MB.
* A field outside the declared schema rides in the snapshot's `extra` column
  and is NAMED in `payload["schema_extra"]` — never dropped (kit item F).
* The page prints what was MEASURED, never its own length:
  `backtest_report._tested()` / `_capped_note()` print "21,278,772
  combinations — this page shows the 250,000 most profitable of them; every
  one is in <snapshot>". A capped grid says what it capped (rule 20).
* `persist_results` must NOT re-save `payload["rows"]` when `grid_path` is
  set: that would replace a complete snapshot with the page's selection.
* A failure names its exception type. `str(MemoryError())` is empty, so the
  bell read "Backtest FAILED" with nothing after it and the progress file said
  `failed: ` — the cause had to be read out of a stack trace.

Any strategy analysis and the app's BACKTEST button MUST run the same grid from
`tradingagents.backtest_report` — never widen it locally for an artifact. They diverged
once and the operator could not find a single recommended row inside their own app.
(This said `1 YEAR` button until 2026-09-10, when the operator had that window
removed: *"Also remove the previous 1 year i wont be using that, it should
always default to past 30 days"*. The window is now 30 days by default
— `cloud_sweep.SWEEP_DAYS` — and the dropdown offers 30/60/90/180. The rule was
never about the window; it is about the analysis and the button running the
same grid, whatever window is asked for.)

Before recommending or re-checking ANY strategy for a coin, run the `still-working`
skill: a configuration must be profitable in EVERY nested window (1 month, 3 months,
6 months, full history) with enough trades in each, and the DEPLOYED row is screened
first. On 2026-08-19 the live APEX row was cold two months running (-$4.80 then -$22.62)
while the alternative was green in both.

Before delivering ANY answer, number, table, artifact or "done" in this repo, run the
`three-gates` skill: (1) is it accurate — measured not assumed, (2) is it production-real,
(3) did I test it. Do not answer until all three pass.

ALWAYS ON — `bug-scenario`. STRICT. Any answer containing the word "bug" leads
with a numbered timeline of what actually happened — real timestamps, real prices,
real dollars from the operator's own ledger/state/exchange — then one line each for
why, cost, and whether it is fixed. Never describe a bug only as code or conditions.
A bug that never fired is labelled "NEVER HAPPENED YET" before its hypothetical
timeline. Applies to "what are the bugs", "is there a bug", reporting one found in
passing, and explaining any fix.

ALWAYS ON — **TALK LIKE A PERSON (Nov 13, 2026 — the NEWEST ask, so it wins
wherever the rules below disagree).** The operator: *"talk to me like human
make ruile for this"*, said right after an answer built from a `BECAUSE` line,
a boxed arrow diagram and a closing "No pending for you." Every reply reads
like a friend explaining something across a table:

* **Normal sentences, "you" and "I".** A short paragraph or two of plain talk.
  No boxed diagrams, no `BECAUSE` headline, no bold labels, no headings, no
  bullet lists — unless they ASK for a diagram, a list or a table. A results
  table they asked for (backtests, the kit above) is still a table.
* **Explaining = telling the story** (the scenario rule below): *"Say it's Jul
  16, 2026 and you look at #YQR6ESD9 — up $1,940 so far, so you switch it on.
  Then it makes 7 trades and every one hits its stop: you're down $22.57."*
  Their real dates, ids and dollars, in the order things happened.
* **No stamps.** Never end on a fixed formula like "No pending for you." When
  they DO need to do something, say it the way a person would (*"Once tonight's
  update lands, ask me to run it again"*). When they don't, just stop.
* Still short, still plain words, still their own numbers — the rules below
  keep applying in everything but their FORMAT; where they demand a diagram, a
  BECAUSE line or a closing pending line, this rule replaced them.

ALWAYS ON — `short-and-plain`. STRICT. **ONE SENTENCE, EVERY ANSWER, IN
WORDS A NON-PROGRAMMER READS ONCE AND UNDERSTANDS.**
Operator, 2026-09-17: *"explain always in non tech this is last warning i
want this to be active skill always"* — said after four correct answers
about one trade that were unreadable (*"the demo half of MTX4FSGN"*, *"no
forced-close row anywhere in the ledger"*, *"ΔE 8.3 for a deutan reader"*).
A reply FAILS on jargon even when every number in it is right. The test
before sending: could someone who has never opened a code editor, and does
not trade, read this sentence once and know what happened? Section 4 of the
skill lists the exact words to stop using and what to say instead — `ledger`
is *your trade record*, `the book` is *the real-money account* or *the
practice account*, `TP`/`SL` are the *"close it, I won"* and *"close it, I
was wrong"* prices, `armed` is *switched on*. Numbers the operator sees on
their own screen stay exactly as they are — `#XH2KSFXG`, `VUG`, `87.455`,
`1:38pm`. Swapping the word is never softening the fact.
Operator, 2026-09-15, after a six-paragraph reply written while this rule was
loaded: *"why are you explaining on paragraph again? this is strcit moving
forward, i want 1 sentence / this is the last time i will say it"*. The old
per-question caps (a fact 1, "why" 3, "explain" 6) are GONE — six sentences is
a paragraph, and a cap that varies is a cap that gets argued with. One
sentence, in BEGINNER language, carrying their own numbers. Longer needs an
explicit ask ("give me the detail", "list them"); a follow-up question is
another one-sentence answer, not an invitation to expand. Every reply is
SHORT, in BEGINNER language, **and carries a real example** — all three at once — one skill, because three separate ones (the deleted
short-answers, one-word and plain-words) each got followed alone: jargon, or
plain but four paragraphs long. Operator, 2026-09-05: *"COMBINE THEM IN ONE
CREATE NEW SKILL AND REMOVE THE EIXSTING 3"*.
Hard caps: a fact = 1 sentence. "why" = 3. "explain" = 6. Reporting work done =
3 plus the numbers. Over the cap, delete paragraphs before sending. No
unrequested caveats, no "worth noting", no stapled second findings, no recap of
the reply just given, no offering the next three things, no table for a single
number, no restating the question.
And in plain words: define a term the first time it appears, in six words or
fewer; lead with what it MEANS for them, then the number; money, not ratios; one
idea per sentence; yes/no answers start with yes or no. Words a 12-year-old
knows — *"STOP USING LONG WORDS AND DEEP WORDS FROM NOW ON I WANT BASIC WORDS,
ENABLE THIS FOR ALL SESSION"*. It took five repeats of one question ("why did
demo win and live lose") before the answer was small enough to use.
**ALWAYS AN EXAMPLE (2026-09-09):** *"can you answer short but clearly always
give me examples so i can easily undestand, i want this enabled always"*. Every
answer carries one CONCRETE example with their own numbers — a row id, a coin, a
dollar figure, a timestamp — never "Coin A" or "some strategy". It is not extra
length: the example REPLACES the explanation. `window_last` was answered as
*"#G4TLD68H GPNSTOCK 15m: candles to Sep 09, 2026 8:15am, backtest stops Sep 05,
2026 3:15am"* instead of a paragraph about measurement coverage — shorter AND
clearer. If a real one cannot be measured, label it "made-up numbers".
Compress structure, never comprehension. Verify as rigorously as ever — then
report only the answer.
**EVERY EXPLANATION IS A SCENARIO (Nov 13, 2026):** *"i dont get it give me
scenario / make a rule: id you will explaion someting give me scenario always"*
— asked after "what does unseen mean" was answered with the right numbers
(14 "chosen on" trades +$1,940.52, 7 "unseen" −$22.56) and still not
understood. Numbers beside a definition are not a scenario. A scenario is a
STORY IN TIME ORDER that puts them in it: *"it is Jul 16, 2026 8:00pm and you
look at #YQR6ESD9 LAB 1d's record so far — 14 trades, +$1,940.52 — so you
switch it on; from then to Nov 11, 2026 it makes 7 trades, every one hits its
3% stop, −$22.57"*. Every "what does X mean", "why", "how does it work" and
"explain" answer is told that way — real dates, the real id, the real dollars,
"you" in the story — whatever else the answer carries.

**AND WHEN ONE SENTENCE IS NOT ENOUGH, DRAW IT — same skill, part two.**
`workflow-map` was deleted on 2026-09-17 and folded in here: *"i want it all in
short and plain instead"*, the same instruction that combined three skills on
2026-09-05. A rule split across two files gets followed in one of them.

A FACT, a NUMBER or a yes/no stays ONE SENTENCE. An EXPLANATION is the **BOXED
ARROW DIAGRAM** — how something WORKS, **why something HAPPENED**, any
**comparison of two things that ended differently**, and any *"explain again"*,
because being asked twice means sentences are not working. Never a paragraph,
never a bullet list, never mermaid. They asked *"so why did demo win if live
lose?"* four times, got four correct plain sentences, and only the diagram
landed: *"this is what i want when you explain"*. A sentence makes them hold
six facts and work out the order themselves; the diagram holds the order for
them.

**THE CAUSE GOES FIRST** — a "why" answer opens with one line starting
`BECAUSE`, above the diagram, numbering the possible causes when it is not
certain (*"because 1. possibly it was closed in mexc"*, their own words). On
2026-09-17 the cause was known from the first answer and was drawn INSIDE box
4: the trade record said `MANUAL/EXCHANGE`, six real trades ended in the same
minute, and the app had no record of closing any of them. **A fact buried in a
box has not been said.** Mechanism is never a substitute for cause, and the
tell that this was broken is them asking the same question a third time.

The shape: numbered stages in boxes, one arrow down the column, a branch box at
every decision, a loop in a double box, real names and numbers inside the boxes
(`port 8788`, `27,500 rows`), a mandatory "IF ANYTHING FAILS" block at the
bottom, and ONE line of plain words under the diagram. Comparisons use the
COMPARISON shape: one column, both sides named inside the shared boxes, one box
titled `HERE THEY SPLIT`, and `IF IT HAD GONE DIFFERENTLY` at the bottom.

ALWAYS ON — `say-done`. After finishing ANY task the operator asked for — code
changed, sweep finished, artifact published, bug fixed — speak one calm sentence
out loud (under ~12 words, no "sir" — removed 2026-08-20). One utterance per
finished task, not per tool call, never for a mid-task status update, never after
a failure. NEVER call `say` directly — always the script below, which reads
`.claude/skills/say-done/config.json` at speak time so operator edits apply live:

```bash
bash .claude/skills/say-done/speak.sh "<what was finished>" &
```

ALWAYS ON — `notify-on-confirmation`. **Every time a reply asks the operator to
confirm, choose or approve anything** — an AskUserQuestion, "yes to this
design?", "review the spec", "say go" — send a `PushNotification` in the same
turn: one line under 200 characters naming what they need to answer (*"Waiting
for you: approve the Main-tab spec"*). Operator, Oct 14, 2026, after a design
question sat unanswered: *"why did you not notify me, i want you to notify me if
you are asking for my confirmation"*. `say-done` speaks only when a task is
FINISHED, so a question waiting on them made no sound at all. The notification
goes out WITH the question, never instead of it, and never for routine progress
or finished work.

ALWAYS ON — `label-must-match-data`. Run it before reporting ANY change that puts a
figure on screen: a tile, table, artifact, caption or badge. This is not optional and does
not wait to be invoked. three-gates has a blind spot: "is it accurate" keeps passing
because the NUMBER gets verified, and the number is never the bug. Five UI failures on
2026-08-14 were all the same shape — correct value, false label:
`+ open (RUNE) +7.59` when RUNE was +0.16 and the figure summed four positions;
`PI · not yours` when PI was configured; a "POSITIONS" table that was 8/9 closed history;
`TOTAL PROFIT` over 400 of 694 trades; a `log` badge that opened nothing.
Every label must be DERIVED from the data it describes — never a literal. Verification
must assert the label AGREES with its source, and that itemised rows SUM to the total
shown. Presence is not correctness.

ALWAYS ON — `remember-my-asks`. **The operator's own words are recorded and
you read them.** Asked for `Sep 21, 2026`: *"create a skill to record my prompt
in claude so that you will remember all my prompt even when im in other
machine"*, then *"activate OPERATOR-ASKS always from now on"*.

`.claude/hooks/record_ask.py` appends EVERY prompt verbatim to
`docs/OPERATOR-ASKS.md` on `UserPromptSubmit` (wired in
`.claude/settings.json`). Two choices carry the whole thing: a **HOOK**, not a
skill, because a skill relies on this model remembering and the harness does
not; and in the **REPO**, not `~/.claude/projects/.../memory/`, because that
folder is one machine and the ask was explicitly about another one — the log
travels with `git pull`.

**READ IT BEFORE YOU WRITE ANY CODE.** Operator, `Sep 21, 2026`: *"before
doing a dev always read this md so you will know my history"*. Not "when
something is unclear" — BEFORE the first edit of any change, every time, the
way `CLAUDE.md` itself is read. A fix that contradicts something they asked
for last week is a fix that gets reverted, and this file is the only place
their own words are kept in order.

Also read it when two rules seem to conflict (their words decide, and the newer
ask wins), when they say *"i already told you"*, and whenever the answer turns
on what they ASKED for rather than what got built. **Quote it; never paraphrase
it** — every rule in this file was bought because a summary of an ask and the
ask itself turned out to be different things.

Never prune it. When it gets long, add a dated index at the top pointing at the
asks that became rules and leave every word in place: deleting an ask deletes
the evidence a rule was bought with.

`tests/test_the_operators_asks_are_recorded.py` holds it: the hook is wired in
`.claude/settings.json`, the log is in the REPO, one prompt makes one entry,
the editor's own `<ide_opened_file>` wrapper never lands in it, and the hook
exits 0 on anything it is handed — a hook that fails blocks their message.

Two things it learned in its first ten minutes, both already fixed: the first
draft piped the payload through `jq`, which this machine does not have, so it
would have silently recorded nothing for ever — **pipe-test a hook's raw
command before wiring it, never after**; and the first real prompt landed
**three times in one minute**, so an entry identical to the last one is now
dropped. Every failure path exits 0 — a recorder that can block a prompt is
worse than no recorder.

ALWAYS ON — `rca-log`. STRICT. **A bug fix is not finished until `docs/RCA.md`
has its entry, in the SAME commit as the fix.** No entry, no commit. The
operator, 2026-09-09: *"list this in rca to prevent this from happening in the
future / all fixes should be listed in a file so you will remember what where
the fixes / create a skill that is enabled always whenever a bug is fixed"*.
**Two summaries first** (2026-09-10: *"add this ceo style findings in
documentation so it wont happen again also add technical/dev documentation as
well"*): a **CEO** block — 3 bullets, no code, no file names, what they saw or
lost, why in one plain sentence, what stops it now — then a **DEV** block — 3
bullets, the failing call path as `file.py:line`, the invariant that broke named
as a rule, and the guard by test name. They asked because the entries had become
unreadable to them: `_missing_ok` returning its default is true and useless to
the person whose filter went blank. Neither summary replaces the fields below.
Then seven fields, all of them: what they SAW, the numbered TIMELINE with measured
numbers (before AND after), the ROOT CAUSE line, **WHY IT WAS NOT CAUGHT**, the
COST in dollars or "none", the FIX commit, and the GUARD test.
The fourth field is the whole point. On 2026-09-09 four bugs were fixed and in
**two** of them a test written for exactly that fault was passing at the time:
one counted `p.set("days"` across a whole file while the function that mattered
had zero, and one grepped for `.toLocale` while a `Date` was being sliced by
hand. Three permanent rules in this file were bought by that field — *filter
where the data is*, *a guard is only as wide as its pattern*, and *a count is
not a location*. Fires on a real defect only, never on a feature, refactor or
rename. `tests/test_rca_log.py` holds the shape and the registration.

## Test the path the RUNNER takes, in the state it will run in (MANDATORY — 2026-09-05)

The operator: *"It means you are not reviewing your code changes and testing
it"*. They were right, and the receipt is exact.

On 2026-09-04 the one-position-per-coin rule shipped with ELEVEN passing tests.
The runner then traded NOTHING for nine hours — 548 identical `blocked` rows
between 10:55pm and 8:01am, zero entries, both books — because a THIRD per-coin
guard (`timeframe_conflicts`, inside `run_cycle`) refuses any coin armed LIVE
on two bar sizes, and the operator's 35 rows put GPNSTOCK on 15m and 30m.

Three failures, each avoidable:

* **The tests drove `process_symbol`. The runner enters through `run_cycle`,**
  which returned before ever reaching it. A test one layer below the entry
  point proves nothing about the entry point. Drive the function the process
  actually calls, with the operator's own settings shape.
* **The verification ran in the wrong STATE.** The runner was confirmed working
  at 10:41am while every row was paper-only; the guard is LIVE-ONLY and armed
  at 10:55pm. Verify in the configuration the operator will actually run —
  live-armed, multi-coin, multi-timeframe — or say plainly that you could not.
* **One rule was replaced in two places out of three.** `timeframe_locks` and
  `deploy_preset._claims` were found by NAME; `timeframe_conflicts` was not.
  When changing a rule, grep for the CONCEPT (every guard keyed on the same
  subject) and list them all before editing.

And nothing raised a hand for nine hours: cycles ran, the ledger filled with
identical refusals, and no alarm anywhere says *"the runner is up and has taken
no action"*. A refusal repeated every cycle is a silence, not a message —
rate-limit it (`_say_once`) and count it somewhere the operator reads.
**The LINE may be rate-limited, the COUNT never** (RCA-2026-10-02-C): the
cost check's `gate_blocked` row once sat inside its hourly log limit, so a
15-minute strategy refused all night left one row for every four candles and
6,254 of #4FC03172's missed backtest trades read as "no trade, no refusal".
The hourly row now carries every candle refused since the one before
(`candles`, `bars`), counted in the slot's SAVED state (a runner stop on
Windows is an instant kill), and a `late` row writes what is still waiting
when nothing has refused the strategy for two hours — never one row per
candle (or per let-through: a coin at the line would flip every candle),
which would have been ~160,829 rows a day in that room alone.

**A TEST STARTS NO BACKGROUND PROGRAM (Oct 14, 2026, RCA-2026-10-14-H).**
`tests/conftest.py` answers every new-process-group, detached, new-console or
new-session launch with a recorded stand-in, for the whole session and caught
by its flags; a test that really needs the program is marked
`@pytest.mark.real_background`, and a test that talks to a stand-in (reads its
output, writes its input) fails naming that marker. Every suite since Aug 27,
2026 left 13-31 `rows_index --build` builds (two programs each) waiting on
their own test's lock; four suites at once on Oct 14, 2026 left 144 programs
and the PC at 1.1 GB free of 16 GB. Run ONE full suite at a time on this PC:
other sessions share it.

## The runner waits for the venue, it does not poll a clock (MANDATORY — 2026-09-14)

The operator: *"there should be no refresh from now on i want demo and live to
be realtime meaning the formular to open a trade and close a trade should be
realtime websocket"*.

`main()` used to sleep `next_sleep_seconds()` and then go looking. Now one
socket to `wss://contract.mexc.com/edge` wakes it, and three pushes are worth a
cycle — each verified against the real venue before it was relied on:

| push | means | measured |
|---|---|---|
| `push.kline` | a bar closed, an entry may be due | 14 pushes / 72s, 2 coins |
| `push.deal` / `push.ticker` | a print crossed a demo barrier | 12-13 ticks / coin / 30s |
| `push.personal.*` | a LIVE position changed at MEXC | `rs.login: success` |

**Four things that must not be "simplified" later:**

* **AN ENTRY STILL READS A CLOSED CANDLE.** The push is the TRIGGER; the
  signal is the same bar the backtest measured. Evaluating a half-formed
  candle on every tick would make the runner trade a strategy no grid in this
  repo has ever tested, and nothing on any screen would say so.
* **The timer is still there as a BACKSTOP, never a schedule.** A feed that is
  down, logged out, or quiet on an illiquid contract must never be able to
  stop the runner trading. `_wait_for_something` degrades to a plain sleep if
  `FEED.wake` is missing entirely.
* **`MIN_CYCLE_GAP_S` is not optional.** A websocket cannot be rate limited;
  the CYCLE it wakes makes REST calls. Without the floor a burst of pushes
  rebuilds `Aug 19, 2026` — 77 scans in one minute, 166 `code=510` refusals,
  668 exit checks that could not read a price — with a socket in place of a
  timer. `_note_wake` warns if anything ever pushes against the cap.
* **The feed's barrier check is a TRIGGER, not a decision.** `_dry_fill` over
  the real tick history is still the only thing that books a fill, so a
  trigger that is slightly wrong costs one extra cycle and never a wrong
  trade. The private stream is read-only: no order is ever sent over it, and
  it is signed with `mexc_futures.sign`, never a second copy of the scheme.

Guards: `tests/test_the_runner_waits_on_the_venue.py` (25) and
`tests/test_demo_exits_on_the_live_tick.py` (19).

## Every room asks MEXC once, not once each (MANDATORY — 2026-10-02)

The operator: *"1+2 together"*, after six rooms (six runner processes, one
internet line) drew **64** "too many requests" (code 510) answers in the 24
hours to `Oct 02, 2026 8:00am` — Main 4, #55D32617 6, #4FC03172 10,
#B2404C0B 17, #6B08FF64 12, #CC94D9FB 15 — nearly all on PRACTICE exit checks.

* **One price board** (`tradingagents/shared_market.py`): every contract's
  last price from ONE ticker call, in `~/.tradingagents/shared/prices.json`
  (the store's drive, machine-wide, never one room's folder). A practice exit
  reads it only while it is at most `BOARD_MAX_AGE_S` (3 s) old.
* **One set of candles**: a runner `klines` read is one file per (coin, bar,
  count), valid until the NEXT bar of that size closes after the fetch, so
  every room keeps exactly the closed bars a fetch of its own would show; a
  fetch in the first `SETTLE_S` after a close is trusted only that second.
* **The feed's own minutes first** for a practice exit
  (`PriceFeed.minute_bars`): MEXC pushes every one-minute bar on the socket
  the runner already holds. Used only when EVERY closed minute since the
  order went out is there (a minute is final when the next one is pushed);
  any hole and the shared REST minutes decide. Measured before relying on it:
  **180 of 180** closed minutes identical to MEXC's REST Min1 on 12 of the
  rooms' coins. `_dry_fill` still decides every exit.
* **One pause**: a 510 (or HTTP 429) on a KEYLESS call writes
  `public_pause.json`; every other process's `_get_public` waits for it,
  never more than `PUBLIC_PAUSE_MAX_WAIT_S`.

What must never be shared: the ORDER BOOK the cost check reads at a signal
(always fresh), anything SIGNED (`_request` — orders, stops, positions never
wait and never pause), and the backtest's reads — only `run_forever` calls
`shared_market.enable()`; switched off, every call is the plain `fx` call.
A lock older than `LOCK_STALE_S` is a killed room's and is broken; a missing,
corrupt or locked file is a direct read, never an error.

Guard: `tests/test_every_room_shares_one_board.py` — real processes against
a real local HTTP server, two rooms in the same second = one request, through
`run_cycle` itself.

## A fill may only see price the order was exposed to (MANDATORY — 2026-09-12)

The operator: *"how come trade id 7WZMH7EN lose in live and in demo its still
100% winrate?"*. Because the demo trade won on prices from **59 minutes before
it opened**. Same coin, same rule, same entry of 33.02 — live lost 0.53, demo
booked +0.41 sixty-nine seconds after opening, off a 34.02 print from 9:10pm
when the order went out at 10:00:11pm.

**TWO CLOCKS LIVE IN A POSITION AND THEY ARE NOT INTERCHANGEABLE.**
`entry_ts` is the SIGNAL CANDLE's open. `opened_at` is when the order actually
existed. On a 1h strategy they are an hour apart, on 4h four hours. Exposure
begins at `opened_at` and at nothing else.

* **Every barrier walk goes through `auto_trader._bars_exposed_to`.** One
  expression, one place: a bar counts when it was still running as the order
  went out, or started after — `t + bar_seconds > opened_at`. That is the
  backtest's own convention (`fast_grid.walk` enters at `opens[i+1]` and tests
  bar `i+1`), so the demo book and the grid answer the same question, and
  neither can reach back into a bar that had already closed.
* **The finer the replay, the worse a coarse floor is.** The bug was harmless
  on the strategy's own timeframe and catastrophic on the one-minute fallback:
  same floor, sixty times the resolution, so it replayed 60 (or 240) real
  minutes. When you make a check finer, re-derive its window — do not inherit
  it.
* **A demo fill is not free.** It cost 8 of 39 closed demo trades, +12.81 USDT
  of PnL that never happened and 8 points of win rate, on the number the
  operator picks deployments by.

**AND THE DEMO NOW FILLS ON A PRINT, NOT A POLL (2026-09-14).** Operator:
*"is it possible to make demo realtime? like watch the realtime price of the
coin"*. `live_price.PriceFeed` subscribes to MEXC's public futures stream
(`wss://contract.mexc.com/edge`, `push.deal` + `push.ticker`) and records every
tick; the demo exit walks those ticks between the closed one-minute bars and
the last-price fallback. Four rules hold it in place, and each is a test in
`tests/test_demo_exits_on_the_live_tick.py`:

* **It is a RECORDER.** Every barrier rule stays in `_dry_fill`, shared with
  the backtest and both books. A feed that decides outcomes is a second
  implementation of the thing this repo has paid for five times.
* **`ticks_since` is a TAIL, not a transcript** — `KEEP_S` of history, and a
  reconnect loses the gap. Use it to find a barrier that WAS crossed; NEVER to
  conclude one was missed. Every failure (stale, disconnected, no ticks,
  raising) falls back to the old path, so it can only make the demo more right.
* **It never touches the live book.** A real exit is the exchange's bracket
  (rule 14).
* **A timestamp we cannot believe is DROPPED, never relabelled `now`.** The
  first draft stamped implausible ticks with the current time, which would
  have relabelled a pre-order print into the window after it — this same
  incident, rebuilt out of ticks — and made a tick older than `KEEP_S`
  immortal. Found by the harddev loop before it shipped.

Polling harder is NOT an alternative and must not be proposed again: a
5-second poll on `Aug 19, 2026` produced 77 scans in one minute, 166
`code=510` refusals, 668 exit checks that could not read a price at all, and a
106 MB log.

**WHY IT SURVIVED — and the rule that buys:** two tests drove this exact path
and neither could see it, because both fixtures had **a candle clock and a
position clock that disagreed**. One built its wick bar ending at `now` while
the position's `opened_at` was `now`; the other used `_bars()`, whose candles
sit **400 bars (66 days)** before the wall clock the position is stamped with.
A floor expressed in the wrong clock looks identical to a correct one when
nothing in the fixture shares a clock. **A test of anything time-dependent
must place its candles and its position on ONE timeline, the one a running
runner sees** — and say so in the fixture, because the next person will
otherwise "simplify" it back. Full account: `docs/RCA.md` RCA-2026-09-12-A;
guard: `tests/test_demo_cannot_fill_before_it_opened.py`, verified red on the
pre-fix file.

## UPDATE ALL BACKTESTS presses itself once a day (MANDATORY — 2026-09-28)

The operator: *"yes i want github to start once a day / also there are times
where there is power outage when i turn on my pc, you should detect the last
run of update all backtest, if its greater than 24 hrs, you should
automatically run it"*.

This REVERSES the Sep 09, 2026 correction (*"no no no, i want option to start
the backtest"*) for ONE job only, on their own word. `cloud_autopilot` still
never dispatches; `tradingagents/daily_update.py` is the only tick that may.

* **One rule, both halves.** The supervisor's 30 s tick presses the Backtest
  v2 UPDATE (`db_jobs.start("btupdate_v2", ...)`) when its last REAL run is
  `EVERY_S` (24 h) old. The first tick after a power cut is that same check,
  so there is no separate start-up path to drift.
* **It is the button, not a second button.** The same job and the spec a
  hand press sends with nothing picked: every coin, the panel's default
  `tfs` (`DAILY_TFS`, held equal to JobsPanel by a test), 30 days, $5.
* **The last run is a real dispatch.** `db_btupdate_v2.plan.json` with a
  `cloud_run`, whether pressed by hand or by the timer. A press GitHub
  refused measured nothing and never resets the clock.
* **Waiting is spaced and named.** A busy disk job, a sweep still running on
  ANY account, or GitHub that cannot be asked is retried every `RETRY_S`
  (30 min), never every tick, and the reason is printed on Backtest v2.
* **The operator can switch it off** on Backtest v2 (`POST
  /api/v2/daily-update`). It never runs under pytest.

Guard: `tests/test_the_update_runs_itself_once_a_day.py` (20).

## The watcher switches PRACTICE rows on and off by itself (MANDATORY — 2026-09-29)

The operator: *"i need watcher that will undeploy a strategy if its not
working anymore and will deploy new ones"*, the rules *"add it deployed if
the trade is 90% above / Then undeploy if 90% below for past 30 days / I want
tp is greater than sl / Then minimum trade for past 30 days should be 20"*,
and *"deploy now the wathcer replay, /goal i want this fully working, the
backtest everyday the promotion and demotion"*.
`tradingagents/strategy_watcher.py`, ticked by the API supervisor after
`daily_update`; plan and reasons in
`docs/superpowers/plans/2026-09-28-strategy-watcher.md`.

* **Practice account only.** It writes `["paper"]` and nothing else, skips
  any slot holding `"real"`, and refuses to switch ON a coin the operator
  already runs under that key. It SWITCHES OFF every practice-only v2 row
  under the line, the operator's own included — *"as i said it should be
  switched off, you should follow my criteria"* (Sep 29, 2026, #LLC76MPD at
  89%, which had only been reported). It closes no position: a switched-off
  practice trade is finished by the runner (7897c110).
* **Judged on the DEMO column's number.** `rolling30.figure` — the backtest's
  trades to its last candle, then the practice trades since — so the screen
  and the switch-off read the same win rate; the backtest's own 30 days only
  while that figure is not worked out yet.
* **A room switches OFF a running practice row its TP rule would not switch
  on** (`watcher_policy.tp_fails`, used by `passes_on` AND `judge`; operator,
  Oct 06, 2026: *"update it then"*, on dropping running strategies whose stop
  is as big as or bigger than their target). It covers the operator's own
  hand-picked practice rows whatever backtest armed them (Main ran 16, e.g.
  keltner_30m_sl2tp2 on GPNSTOCK); real money is never touched.
* **No stop wider than 2% is switched on** (`watcher_policy` `max_sl`,
  operator Sep 29, 2026: *"okay do it"*): of 457 practice trades since
  Sep 15, the 93 with a stop wider than 2% won 31% and lost $139.66 — the
  whole -$138.02. The cap is also sent to the index query.
* **"Smart Watcher" is the on/off box** (deployed-strategies toolbar and the
  Watcher panel, `SmartWatcherBox.tsx`): ticked = mode `act`, unticked =
  `off`, which switches NOTHING on or off. It never touches `daily_update`:
  *"the scheduled github backest run should still run every 24 hrs wether
  this is on or off"*.
* **The rules live in ONE place, `watcher_policy`** — shared with the replay
  (`watcher_replay`) and the research (`watcher_research`), so the thing that
  trades is the thing that was replayed. Defaults are the operator's numbers;
  changing them is `POST /api/trade/watcher {"cfg": ...}` or the screen.
* **Decided on the pair file, nominated by the index.** The v2 index can be
  days behind its pair files (Sep 28: measured-through Sep 22 against files
  ending Sep 28), so a row is judged on `watcher_candidates`' fresh figures;
  a file older than `fresh_hours` is skipped and counted, an UNREADABLE one
  keeps a running row, and an index that is not ready (`SortNotReady`) is a
  30-minute wait, never an empty day.
* **Switch-on once a day at or after noon; switch-off every hour.** At
  `Sep 29, 2026 3:36am` the cost check blocked IGV 1h on a 0.675% gap between
  buy and sell (a stock token's book at night). `edge_check` "ok" and "warn"
  may trade (the runner trades on "warn"), "block"/"unknown" never (rule 12),
  and a refused pick does not use up one of the day's places.
* **A new strategy key is a runtime recipe** (`strategy_keys` →
  `runtime_specs.json`), merged by `load_settings()` on every runner round;
  preview writes no recipe file. The runner and the API must be RUNNING this
  code before the first real switch-on — restart both after deploying it.

Guards: `tests/test_the_strategy_watcher.py` (18),
`tests/test_the_watcher_panel_says_what_it_did.py`,
`tests/test_watcher_candidates_are_fresh.py`,
`tests/test_watcher_reads_practice_since_switch_on.py`,
`tests/test_a_watcher_key_reaches_the_runner.py`,
`tests/test_strategy_keys_match_every_generated_block.py`.

## Every trading profile is its own room (MANDATORY — 2026-09-29)

The operator: *"when i switch to B52662ED i should see its own tiles, own
live trade, own demo trade, own calendar pnl, in short it has its own room/
profile"*, *"Real money too"*, *"i want both, if i enable live trade, then it
should be included"*. Plan: `docs/superpowers/plans/2026-09-29-trading-profiles.md`.

* **THE MAIN TAB IS EVERY ROOM'S PAST TRADES; THE ROOM THAT WAS MAIN IS
  #09439DC2 (Oct 14, 2026).** The operator: *"the main tab is a room strategy
  so what i want is to assign and id for it and create a new tab for it / the
  main tab is for seeing all room strategy past trades"*. The Auto Trade tab
  labelled **Main** is not a room: it shows only "Past trades — all room
  strategies" (`/api/trade/history/rooms`, `TradeHistory allRooms`), every
  tabbed room's closed trades with a Room column, searched and paged on the
  server. The room whose id is `main` is PRINTED **#09439DC2** everywhere
  (`profiles.name_of` / `roomName`) — the id of its rules (90% wins, 20+ trades
  in 30 days, TP wider than SL, stop 2% or tighter), named as the 1-4 day rooms
  were — and has its own tab with every panel. ONLY THE NAME: its id is still
  `main`, its folder still `~/.tradingagents`. Spec:
  `docs/superpowers/specs/2026-10-14-main-tab-all-rooms-past-trades-design.md`.
* **The room `main` is `~/.tradingagents` exactly as before; a profile is
  `~/.tradingagents/profiles/<ID>/`.** Every runner file goes through
  `auto_trader._pp(PATH)` (settings, state, trade record, pid, lock, log,
  WANT, KILL), the watcher through `_state_path()`/`_log_path()`, the deploy
  log through `local_history._deploy_log()`. A new path that belongs to a
  room and skips these leaks one room into another.
* **One runner process per room** (`TA_PROFILE`), **one API for all**:
  `_ProfileMiddleware` sets `profiles.current()` from `X-TA-Profile` (the
  screen sends it on `/api/trade/*` and `/api/ledger` only). Any cache in the
  API that answers a trade route is keyed by profile (`_PORTFOLIO_CACHE`).
* **One real position per coin across ALL rooms** — MEXC nets a contract into
  one position. `other_profile_holding` claims the coin under a machine-wide
  lock before a real entry; the orphan sweep never adopts another room's
  coin; PANIC closes only the room's own (the room `main`, #09439DC2, also
  true orphans); a room's
  screens list only its own real positions (`api._own_exchange_positions`);
  the wallet check adds other rooms' margin of the last `COMMIT_WINDOW_S`
  (`others_committed`).
* **Each room's watcher** starts ON with its own rules (`profiles.BUILTIN`)
  and practice only; its **live switch** arms `["paper","real"]` and may
  switch off only the real rows it armed (`meta["real"]`); turning it off
  takes real money off those rows and keeps their practice half.

Guards: `tests/test_every_profile_is_its_own_room.py` (19) and the profile
tests in `tests/test_the_strategy_watcher.py`.

**STANDING SETUP — DO NOT ASK ANY OF THIS AGAIN (operator, Oct 01, 2026:
*"what you configured now document it so you wont ask the same thing next
time"*).**

| they say | it means, always |
|---|---|
| "deploy the table" / "deploy these" (research rule sets) | ONE ROOM PER RULE SET, named by its id (`#55D32617`), its watcher seeded with that row's exact rules, Smart Watcher ON, raw (no limits) |
| which money? | PRACTICE only. Real money only when THEY tick that room's "Watcher trades real money" box. Never ask. |
| "undeploy my current" | every row in every room except #09439DC2 (the room `main`) switched off (`retire_room()`), watcher off |
| "off" (a room) | **NO TAB AT ALL** (*"if i say off you should completely remoev the tab"*). `retired: True` in `profiles.BUILTIN`, left out of `PROFILES` in `webapp/src/lib/api.ts` and of `/api/trade/profiles` (`profiles.shown()`). It stays in `BUILTIN` only so its runner finishes the practice trades still open; its folder is kept. |
| #09439DC2 (id `main`, called "Main" until Oct 14, 2026) | untouched unless they name it — named Nov 11, 2026 (*"remove 09439DC2"*): OFF, no tab (`profiles.MAIN_OFF`); its folder stays the base |
| "Main" (the tab) | every room strategy's past trades, nothing else — not a room |

The rooms as configured Oct 01, 2026 (all TP wider than SL, stop 2% or
tighter, raw, practice, $5 x 20x):

| room | judged on | switch on / off at | min trades |
|---|---|---|---|
| #09439DC2 (id `main`) | 30 days | 90% | 20 |
| #55D32617 | 15 days | 70% | 50 |
| #4FC03172 | 30 days | 70% | 50 |
| #B2404C0B | 15 days | 75% | 50 |
| #6B08FF64 | 15 days | 80% | 30 |
| #CC94D9FB | 30 days | 80% | 30 |
| #99E79CBA | on: last 1 day · off: DEMO 30 days | 80% | 30 inside the 1 day |
| #C7396286 | on: last 2 days · off: DEMO 30 days | 80% | 30 inside the 2 days |
| #1D4274C1 | on: last 3 days · off: DEMO 30 days | 80% | 30 inside the 3 days |
| #8F0C7926 | on: last 4 days · off: DEMO 30 days | 80% | 30 inside the 4 days |
| #BBE0A361 (Oct 17, 2026) | 30 days; any TP, stop 1% or tighter, target 2% or wider | 65% | 30 |
| #DC57174E, #CC8DC54C, #B52662ED | retired, no tab | — | — |
| every room above, #09439DC2 included (Nov 11, 2026) | retired, no tab — replaced by the skill rooms #D7EN8BNV, #RSS7CUKH, #7T3VJU82 | — | — |

The four short-window rooms were added Oct 07, 2026 (see "Rooms that switch
on by their last 1-4 days" below).

A new room needs its runner started once (`at.start_runner()` under
`profiles.using(id)`) after the API runs the code that lists it; the
supervisor keeps it up from then on.

**THE TABLE BECAME ROOMS (Sep 30, 2026):** *"undeploy my current live then
deploy the table you mentined"* — and, asked where and with which money,
*"why are you asking again, you should have documented this, refer to my
previous task"*. So: **a rule set they choose from a research table is a room
named by its id, practice account only, real money only through that room's
own box; Main untouched.** Never ask again. `profiles.BUILTIN` holds Main,
#55D32617, #4FC03172, #B2404C0B, #6B08FF64, #CC94D9FB (the round-five winners,
https://claude.ai/artifact/UUNAie322TPyjJU8MaZtQo), then the RETIRED three
(#DC57174E, #CC8DC54C, #B52662ED): `profiles.retired()` forces the watcher off
(`mode_of`), `strategy_watcher.retire_room()` took every practice row off, and
their runners keep going only to finish the practice trades still open.

* **A 15-day room is judged on MEASURED 15-day counts, never the 30-day
  totals.** The v2 shard asks the engine `backtest_strategy(recent_from_ms=
  last candle - 15 days)` and writes `t15`/`w15`/`p15` on every row
  (`backtest_report.RECENT_DAYS`, `recent_fields`); `rows_index` files them
  (`LATE_COLUMNS`, added by every writer before it inserts);
  `rows_index.recent_rows` finds a room's matches; `rolling30.figure(
  window_ms=)` judges its running rows. A row without the count is
  `unmeasured` and can never be switched on by it, and until the daily update
  has written the count anywhere the pass is NOT READY (retried every 30
  minutes), never an empty day. `window_days` is a live rule: a window every
  v2 row is measured over — 1, 2, 3, 4, 15 — or the store's 30, nothing else.

Guard: `tests/test_rooms_judge_on_15_days.py`.

**ROOMS THAT SWITCH ON BY THEIR LAST 1-4 DAYS (Oct 07, 2026).** The operator:
*"can you create a room strategy that has criteria that looks for past 1 day
or 2 days or 3 days or 4 days ... (create seperate room for each)"* — 80%+ with
30+ trades INSIDE those days (*"Then it should not show any results dont you
get me?"*), switched off on *"the DEMO 30 DAYS figure"* (*"Refer to previous
prompt"*). Spec: `docs/superpowers/specs/2026-10-07-short-window-rooms-design.md`.

* **Measured like t15, in the same walk.** `backtest_strategy(recent_windows=
  {days: from_ms})` → `recents`; the v2 shard asks for `br.SHORT_DAYS`;
  every row carries `t1/w1/p1 .. t4/w4/p4` after `t15/w15/p15`
  (`br.recent_fields`, `br.recent_keys`); the index files them
  (`LATE_COLUMNS`) and `recent_rows(days=N)` searches them.
* **Two windows: `judge_days`.** A room's switch-off reads `judge_days`
  (`watcher_candidates.judge_of`, `watcher_policy.judge_days`); 0 = its
  switch-on window, which is every room before these four, so nothing else
  changed. It is hashed into a room's id only when it differs from
  `window_days` (`forecast_rules.rule_id`), and travels to GitHub as `:j30`
  on the room's line (`forecast_rules.encode`) — without it the Forecast v2
  shard would replay the 2-day room switched off on 2 days.
* **Never switched on what the hourly check would drop at once**
  (RCA-2026-10-01-B across two windows, `strategy_watcher._off_at_once`): a
  row needs its last N days at the line AND its DEMO 30 DAYS figure not under
  the off line; the count left out is printed on the status line. The replay
  (`watcher_replay.simulate`, `watcher_research.raw_fast(judge_grid=)`) does
  the same, held equal to simulate by a test; `raw_trades` refuses a second
  window rather than answer with one.
* **Ready means numbers in the table.** `recent_filed(days)` needs the newest
  pairs filed with a non-NULL count, not only the column: a process still on
  the old code files NULL there.
* **The switch-on reads the MEASURED count, the switch-off the DEMO figure.**
  `rolling30.figure` counts back from now, `t1`..`t4` from the backtest's last
  candle, and its record is shared by every room running a slot: at a
  midnight pass 15 hours after the backtest ended a 1-day figure read 16
  trades where the row measured 36. A two-window room's switch-on uses the
  row's own `tN`; `_judged` is for the switch-off (and so the guard) only.
* **A 1-4 day row on a backtest older than `fresh_hours` (36) is skipped and
  counted** — "its last 1 day" from a backtest that ended days ago is not
  the latest day.
* **ONE search for the four rooms.** One pass over the 16 GB Backtest v2
  table measured 283 s, and on Oct 07, 2026 one 15-day room's switch-on held
  the shared watcher thread 14-18 minutes. `rows_index.recent_rows_any` asks
  every short window at once; `watcher_candidates._short_rows` keeps that
  one answer while the table's file and journal are unchanged.
* **Prompt 4's research leaves a two-window room out of round 1**: its six
  dials have no `judge_days`, and `raw_trades` refuses a second window.

Guard: `tests/test_rooms_judge_on_short_windows.py`.

## Forecast v2 predicts; it never switches anything (MANDATORY — 2026-10-01)

The operator: *"when i say forecast, i mean you should be predicting what's
the best combination of criteria to be using for deployed rooms, based on
overall backtest results"*, *"you are seeing a coin is winning 9 streak then
inform me that specific coin"*, then *"okay run that prompt and create
Forecast v2, use harddev skill and make sure to document this"*. Full account,
the build prompt word for word and the measured first run:
`docs/FORECAST-V2.md`. Auto Trade → Forecast (`/forecast-v2`, ONE page since
Oct 02, 2026: *"can i merge forecast to forecast v2 ... what matters to me is this
prompt and ability to backtest a room strategy"*). Top to bottom since
Oct 08, 2026: Backtest a room, **Room strategies directly under it** (*"put
room strategies under backtest a room"*), Streaks, Best room rules this month,
then the prompts with their copy buttons (`RoomForecasts.RoomsAndBacktest`).
**No "Where the money goes", no what-if box and no "This month so far"**
(*"delete Where the money goes section i dont need it anymore, delete What if
— type any rules and see the same prediction section as well, delete This
month so far ... as well"*): their routes (`/api/forecast-v2/families`,
`/api/forecast-v2/whatif`), the practice money split (only the signal-family
list stays, `forecast_v2.families`, for the "skip the worst families"
option), the what-if runs on GitHub and the graded predictions went. The
month tracker is still worked out for its two bells (a room under its worst
case, each room's line in the daily summary). **No "Forecast v2" banner and no
Coins to avoid** (*"remove the section coins to avoid i dont need its logic
... also remove the banner 'Forecast v2' it should be 'run it everyday'
enabled in the backend"*) — the list, its route, its what-if option
(`skip_coins`, kept only as a label on sets measured before, its id key
kept) and the bell's "worst coin" all went; a line shows on the page ONLY
when a read or the daily run fails. No Rooms table since Oct 03, 2026. The
first Forecast page is off the menu, still at `/forecast`.

* **One place for every number.** Practice: `forecast_v2.py`. Rule sets and
  options: `forecast_rules.py`. The GitHub research is
  `.github/workflows/forecast.yml` → `.github/scripts/forecast_shard.py` on a
  `replay.yml` run, added up by `forecast_v2_merge.py`. The page's lists are
  filtered and paged by `forecast_v2_api.py`, never in the browser.
* **Every list pages TEN at a time under Auto Trade's own buttons**
  (operator, Oct 02, 2026: *"in forecast, make it paginated just like in auto
  trade"*): `forecast_v2_api.PER_PAGE = 10`, the size Positions and the
  Watcher use, passed by the routes to Backtest a room and Room strategies
  too, and one pager, `components/common/PageButtons` (prev · 1 2 … N · next
  · of N). A new list on the page uses both — no "back/next", no scroll box,
  no top-N cut. Guard: `tests/test_forecast_pages_like_auto_trade.py`.
* **THE REALITY CHECK is two numbers, never one.** Over the same rows and the
  same hours (each switch-on to the end of its rolling30 backtest, the
  backtest side capped at the runner's 4 trades per coin): `took` = the share
  of the backtest's trades practice also made, `gap` = how much less it made
  on each. A prediction P over T trades becomes `took × (P − gap × T)` —
  exact on the window it was measured on. Uncapped, practice looked like it
  took 1.8% of the trades when it was the 4-a-coin rule.
* **BEAT RANDOM is per trade, never in total**: the random picks are not
  capped per coin, so a total lets the cap win the comparison (shard 0: 100,
  97, 92 in 100 in total against 6, 1, 0 per trade).
* **The chain runs in its own thread and the merge in its own process.** It
  downloads hundreds of MB and the merge peaks over a gigabyte (689,474
  streak rows); neither may hold the supervisor loop that restarts runners.
* **A dispatch finds its run by its title** (`run-name` on both workflows),
  never "the newest run": two sessions dispatch `replay.yml`. A retry after
  a dispatch that raised ADOPTS a run of that title made since the first try
  (`dispatch(since=)`) — GitHub can take a run and list it late, and a second
  replay is 20 machines for an hour.
* **"By today" is MEASURED, never a month divided by its days.** The month
  tracker and its bell hold day N against what the room's own rules made by
  the end of day N of each past month (`forecast_v2_merge.by_day`). The
  divided figure was printed in six bells on Oct 01, 2026 — "+0.87 by today"
  for #CC94D9FB when no past month made that — and parts from the measured
  one as the month goes on (#CC94D9FB day 20: +17.30 against −0.47).
  RCA-2026-10-01-J.
* **A fix that changes what a STORE keeps checks what the old code already
  wrote.** The base-only merge kept October's prediction (576 of 1,148 rule
  sets) before the round-2 fix, and the fix left that line in place.
  RCA-2026-10-01-K.
* **The bell is a summary, never a feed**: at most one streak bell an hour,
  every new run named in it once (46 runs reached the line on Oct 01, 2026),
  no bell for a room that is off, one daily summary.
* **The daily run is ALWAYS ON** (operator, Oct 07, 2026: *"it should be
  'run it everyday' enabled in the backend"*): `forecast_v2_daily.is_on()`
  is True, there is no box, no `switch.json` and no switch route, and an
  "off" left in an old `state.json` is ignored. The run still deals both
  accounts (the 40-machine rule) and still names its failures on the page.
* **Every Forecast v2 file is written through `forecast_v2.publish`** (a temp
  unique to the call, the swap retried for 3 s — the page reads these files
  every 30 s and Windows refuses a swap under a reader), and **a dispatch's
  attempt is saved BEFORE the dispatch**, so a lost save can never start the
  same GitHub run twice. RCA-2026-10-01-L.
* **Every prediction and warning is a note.** Nothing in Forecast v2 switches
  a room, changes a watcher rule or touches real money; "deploy #ID" goes
  through the STANDING SETUP like any other rule set, and a rule set that
  needs a switch a room does not have (TP at least 1.5x/2x SL, any option)
  says so.

* **A run red on EVERY machine is started again once, then the day is given
  up by name** (`STAGE_RETRIES`) — never re-read for ever; a run used with
  some machines red says so on the page, and base and options merge over
  the machines they share (a machine is a share of the coins).

* **A month's prediction is kept only by the daily chain's final merge**
  (`--keep`; a merge run by hand keeps nothing — it claimed October twice on
  research data, RCA-2026-10-01-K), and it carries what the replay covered
  (write rule, signal groups, coins, strategies). Nothing grades it on the
  page since "This month so far" went on Oct 08, 2026.

Guard: `tests/test_forecast_v2.py` (on one timeline; the two-account chain from `test_the_replay_is_dealt_between_both_accounts` on), and `tests/test_ci_scripts_use_names_that_exist.py` — every name a GitHub script reads from `tradingagents` must exist (Oct 08, 2026: removing "Where the money goes" took `forecast_v2.HOURS`/`HELD`, which `forecast_shard.py` still read; the code review caught it before the push).

## Room strategies are re-tested every day (MANDATORY — Oct 07, 2026)

The operator, told that "last 4 days" on Room strategies was empty because
every saved trade of the 992 kept rule sets ended `Oct 02, 2026 8:00am` (the
end of the replay prompt 4 found them on): *"what do you mean saved strategy?
it should be updated everyday justd like the backtest"*.
`tradingagents/room_strategies_daily.py`, ticked by the API supervisor in its
own thread:

* **Once a local day at or after 1:00am** (`DUE_HOUR`), or at once when the PC
  was off through yesterday's: `replay.yml` on both accounts from Jul 01, 2026
  with prompt 4's groups (classic, preset), written by the LOOSEST rule a kept
  rule set uses (`write_rule_for`: `wr=60,trades=20,tp=any,windows=7|15|30`
  for the 992), then `research.yml` over each account's own replay with
  `scenarios=file:research/p4/kept.json`, `output=full`.
* **The same measure as prompt 4, proved:** the add-up (`merge`, in its own
  process) run over prompt 4's own round-5 artifacts gave all 91 rule sets
  trade-for-trade, month-for-month and newest-15-days identical to the store.
  Trades are ordered by close with ties in machine order and profits kept to
  4 places, as `research_merge` keeps them — the worst losing run is counted
  along that order.
* **One file, swapped whole:** `room_strategies_now.npz` beside the store.
  `room_strategies.kept()` lays it over the never-delete store — a winner's
  id, rules and found day never change, a re-test only replaces trades and
  months, and only when it is NEWER than the winner's own line. The store is
  never appended to daily (992 winners hold ~4.3M trades, ~150 MB a copy).
* **Never half a market:** every account's share is checked whole
  (`check_complete`) before anything is published; an account refusing,
  unsynced or red twice ends the day, NAMED on the page, and the last whole
  re-test stays. A day not done in 20 hours (`STALE_S`) is given up so the next
  day can run.
* **The list is the committed file:** a runner reads
  `research/p4/kept.json` from main. Prompt 4's `finish` rewrites it; commit and
  push it with the round, or the page says how many kept winners wait for the
  next run.

Guard: `tests/test_room_strategies_retest_daily.py`.

## Backtest v2 is the v1 engine in its own folder (MANDATORY — 2026-09-17)

The operator: *"lets do a v2 of candles tab, when i download candles ... it
should default to 1min ... then same for backtest, lets create backtest v2,
it should analyze the 1min candles ... do not replace the existing backtests
strategies ... we will use 1min candle so its more accurate"*. Asked which
accuracy they meant, they chose: **the same signals on the same timeframes,
with every exit settled minute by minute.** New 1-minute strategies were
offered and declined.

Why: `#LG9NSU4B` (XPIN 1h ote, TP 1% / SL 3%) stopped out in the practice
account at `Sep 16, 2026 7:28am` and the stored backtest said `7:00am`; an
hour candle cannot say which of two prices it touched first, so the engine
books the loss by rule. Measured on the operator's five running rows before
building anything: 2 of 208 exit bars held both prices; 86 of 4,000 hour
bars were wide enough to. Under v2 the same row reads `7:28am`.

Four rules, each with a test:

* **v2 never measures ON 1-minute bars.** `market_sweep.bars_from_1m`
  rebuilds the five frames from the minutes — proved on XPIN, **666 of 666**
  hours identical to MEXC's own Min60 on open/high/low/close — so a v2 row is
  the v1 signal with a finer exit, nothing else. A frame with a missing
  minute is REFUSED and named, never rebuilt over a hole
  (`tests/test_bars_from_minutes.py`).
* **`backtest_strategy(fine=None)` is byte-identical to before.** `fine` is
  the minutes; when given, the first price touched inside the exit bar wins,
  both in one minute is still SL and counted in the row's `unclear`, a bar
  with no minutes falls back to the bar rule, funding is charged to the exit
  minute (`tests/test_minute_exact_exits.py`, 200-hour parity).
* **`"1m"` is a DOWNLOAD frame only.** It lives in `backtest_report.TFS` so
  the v2 download can page Min1 (44,000 bars = 30.6 days, the most MEXC
  sells at once) and NOWHERE else: not `capacity.ALL_TFS`, not the barrier
  grid, not any five-frame tuple. `pairs_for("1m")` refuses by name and
  `cloud_sweep.grid_frames` drops it before a shard sees it.
* **The two stores never touch.** `tradingagents/stores.py` names both;
  `download_v2`/`backtest_v2` are the v1 jobs launched with
  `stores.V2.env_for()` into `~/.tradingagents/v2` (sweep home, candle cache,
  `rows.db`, `parquet-v2`, `FINE_TF`), a v2 row's id carries `res="1m"` so it
  can never equal a v1 id (`#LG9NSU4B` is a fixed point in the tests), the
  v1 file is never rewritten (`unclear`/`res` are ADD COLUMN, metadata only),
  a v2 kind refuses to start while any disk job runs, and the API serves
  `/api/v2/...` through `rows_index.using_db` — a ContextVar, because one
  process serves both and a module global cannot be flipped per request.
  A generator drained by another thread (`iter_rows`) takes `db_path`
  explicitly (`iter_rows_in`); a ContextVar token cannot be reset from
  another context.

**V2 MEASURES ON GITHUB (2026-09-21) — this rule used to say the opposite.**
The operator, on being told v2 ran here: *"who said to run on pc? i've
alrewady documented that it should be using github why are you not using
github?"*, then *"i want backtest to run on github, what ever existing on v1
i want on v2 the only difference is v2 will be using 1min candles that's the
only difference i want"*. Nobody had overruled them — the Sep 17 spec filed
cloud measuring under "Out of this cut" because the fleet had no 1-minute
candles, and **they were never asked**. The one question put to them that day
was what "more accurate" meant.

* **`res` is a RESOLUTION, never a timeframe.** A v2 run measures the same
  15m/30m/1h/4h/1d as v1 and rebuilds each of them from 1-minute candles the
  runner downloads itself (`sweep_shard.RES` → `market_sweep.bars_from_1m`).
  `1m` still never enters the grid, `pairs_for`, or `capacity.ALL_TFS`.
* **THE MINUTES ARE AN ADDITION, NEVER A REPLACEMENT FOR THE BARS.** The
  first cut rebuilt every frame from the 1-minute candles. That is exact where
  both exist (666 of 666 XPIN hours identical to MEXC's Min60) — and MEXC
  sells only ~30 days of minutes, so it capped every frame's history at 30
  days and **deleted the 1d timeframe outright**: 33 daily bars against the
  300-bar lookback every rule reads is 0 measurable bars, so all 1,080 daily
  pairs were silently skipped for five days. The shard takes the frame's OWN
  candles (the venue serves 2,300 daily) and uses the minutes only to settle
  the exit. `docs/RCA.md` RCA-2026-09-22-A.
* **The shard uses `backtest_strategy(fine=)`, not `fast_grid`.** The fused
  walk has no minute-exact settlement and teaching it one would be a SECOND
  implementation of the exit rules. Six engine runs instead of two walks (three
  since Sep 24, 2026, when v2 went flat only — rule 19), paid
  for by v2's ~30-day window against v1's year — ~12x fewer bars per pair.
  Measured on ARKM 1h mom6 th0.2 sl0.3 tp0.4 flat, the same 771 rebuilt bars
  and the same 359 trades: **113W/246L −$78.83 by the bar rule against
  158W/201L −$47.33 minute-exact**. 45 trades flip; the minutes are not
  decoration.
* **`res` took `min_days`'s workflow slot.** `workflow_dispatch` allows
  exactly TEN inputs and the file was at ten. `min_days` had been 0 from every
  caller since Sep 10 and the shard short-circuits its whole age screen on
  `MIN_DAYS <= 0`, so nothing depended on it — and now no age cap can reach a
  runner at all. **Anything further must replace an input, not be added.**
* **A row may only land in the store it was measured for.**
  `cloud_sweep.land_rows` refuses any row or `pair_done` marker whose `res`
  disagrees with `market_sweep.FINE_TF`, naming both. A v2 row in the v1 store
  is a 30-day row inside a year-deep ranking with no column that says so.
  `collect_v2` is its own job kind with ONE body — a kind ending in `_v2` is
  spawned with `stores.V2.env_for()`, so the roots follow and `land_rows`
  writes to v2 without knowing a second store exists. `cloud_sweep.run_res(id)`
  says which store a finished run's rows belong to, because the collect happens
  hours later in another process and GitHub does not carry the dispatch inputs
  anywhere `gh run list` can see.
* Guards: `tests/test_v2_measures_on_github.py` (17).

**What v2 STILL does not do:** a mid-run HAND-OFF (`_finish_handoff` is
hard-wired to the v1 kind and reads v1's store for the coins this PC never
reached, so pressing it would stop the v2 job and dispatch nothing — it
refuses, naming BACKTEST as the button that works); and a days/months window
on the v2 CSV (refused with why — the JSON window below is the one that
re-measures).

**Added the same evening, each reading the v2 store and never v1's:** the
days/months window on Backtest v2 (`api._STORE` ContextVar →
`restate_window(store=)` → `msw.window_rows(store=)`: bars rebuilt from the
1m candles, exits by the minute); the trade-by-trade log (`POST
/api/v2/strategies/trades` → `msw.trades_for(store=)`, the exit stamp is the
minute, the source line says "stored 1-minute candles, exits settled by the
minute"); UPDATE ALL BACKTESTS on v2 (`btupdate_v2`, one-disk rule, its own
log and progress files); and deploy from a v2 id (`deploy_preset` writes
`settings["strategy_res"][book_slot]`, `api.row_id_for` passes `res=` so a
row armed from Backtest v2 prints its v2 id, never its v1 twin). Every path
reader in `market_sweep` takes a root (`cached_candles`, `pair_rows`,
`load_states`, `load_costs`, `save_costs`); None is the v1 path byte for
byte, and `_DIRS_CACHE` is keyed by store because v1 and v2 bars of one coin
are different frames with one name.

**What a seven-lens review of the change set found (Sep 18, 2026;
docs/RCA.md RCA-2026-09-18-B..J), and the rule each one bought:**

* **A request for store X reads store X, on the WRITE and SPAWN paths too.**
  `using_db` had been threaded through the readers; the on-demand index
  build still locked, spawned and was remembered against `DB_PATH` (v1), so
  a v2 store past 200,000 rows would have answered 503 for ever; `status()`
  returned v1's indexer liveness for v2; the API's worker list for a v2 job
  came from v1's folder; the report minted v2 rows under v1 ids. Every path
  under the override resolves through `_db()`; a v2 status says `filed_by:
  "job"`, `indexer_running: None`, and the panel prints that the v2 job
  files its own rows — never "catching up on its own".
* **Telemetry never ends a run.** The v1 backtest died at 3,948 of 4,124
  pairs on `Sep 17, 2026 7:31pm` because a Windows rename of
  `db_backtest.json` was refused for longer than 40 x 5 ms. `_write` waits
  3 s; every mid-run progress write goes through `_write_progress`, which
  prints once a minute and never raises; terminal writes stay loud.
* **One rule, every door.** The one-disk rule lived in `start()`;
  `resume_if_died` counted a `JobBusy` refusal as a retry (20 in ten
  minutes) and `/api/jobs/{kind}/handoff` accepted a v2 kind the cloud
  cannot take. `disk_holder()` is the one rule both read.
* **A test writes only under its own tmp_path.** The operator's real
  pending list held 11 rows and all 11 were test fixtures
  (`pending_ledger.STATE_DIR` was outside the sandbox).
* **Two columns on one row read one clock.** `held` stayed bar-based beside
  a minute-exact `exit time`.
* **A memory with an add path needs a clear path.** `strategy_res` kept a
  v2 id through a v1 re-deploy.
* **A test that pins a limitation pins its REASON.** The v2 CSV refused a
  window with a sentence that stopped being true when the table's window
  was fixed.

**What pressing the buttons found before the operator did** (docs/RCA.md
RCA-2026-09-17-A/B): `fx.klines` grows a cached history at the TAIL only, so
ARKM/GLM downloaded 2.4 days of minutes against MEXC's 30 — `klines_backfill`
now fills the front whenever a frame is shorter than its cap; the pending
ledger did not know `candles_v2`; nothing indexed the v2 folder, so the v2 job
files its own rows; a v2 report defaulted to v1's file name.

## The Crypto-Predictor switch search (Oct 19, 2026)

The operator: *"use the strategy and switches and come up with best
combination for all coins"*, then *"Im talking about the switches used for
the strategy in the repo im not talking about the tp sl, use the best
combination and see what's setting will win"* and *"One run first"*.

* **What it is:** the seven entry rules of
  github.com/jeremydevera/Crypto-Predictor-Web (Elite Context Breakout, Elite
  Retest Reversal, Breakout Retest, Confirmation Model, FluxGate, Supertrend +
  RelVol, BB Stoch S/D), ported from its LIVE server code
  (`api/utils/signalEval.ts`) into `cpw_indicators` / `cpw_rules`, with every
  combination of each one's main switches as a strategy name
  (`signals_cpw`, prefix `cp_`, 528 settings; digit 0 = the app's own
  preset). Exits are the grid's stop/target pairs, never the app's.
* **Four named differences from the app**, in `cpw_rules`' docstring: the
  bigger-timeframe candles are what had happened by each close (their browser
  backtest read a candle's later close); a bigger average lacking history
  counts as agreeing (the app always had 220 bigger candles); indicators run
  over the whole frame; untouched settings stay at the app's per-strategy
  preset. The app's 4-hour repeat block and its chart-pattern signal stay.
* **No bar may read the future:** `tests/test_cpw_strategies.py` compares
  every per-bar reading of every strategy on frames cut at 11 points against
  the whole frame — a planted peek at the forming bigger candle was caught in
  7 of 7 strategies, where comparing decisions alone caught 0 of 13.
* **Measured on GitHub, one run:** `python -m tradingagents.cpw_search
  dispatch` deals the market between both accounts (`cpw.yml` →
  `.github/scripts/cpw_shard.py` → `sweep_shard.run_pair`, the nightly grid's
  own measurement). Settings giving the same signals on a pair are measured
  once. A machine keeps the best 5 listed rows per strategy per pair
  (`rows-*.jsonl`) and a setting × timeframe × stop/target summary
  (`cpw-*.npz`). NOT in the nightly grid (`br.SIGNALS`) — the operator decides
  after the results.
* **Collect, read, check:** `cpw_search.collect()` brings both runs to
  `<store>/backtest/cpw/` (every machine's sums added, every coin no machine
  reached NAMED); `cpw_report.choose()` picks, per rule and timeframe, the 3
  best DISTINCT settings (identical sums = one strategy there), the app's own
  preset, and the best inside the operator's TP ≤ 3% / SL ≤ 1% — so those
  filters on the page find that rule's winner. `dispatch(configs=...,
  state_name="check.json")` measures them AGAIN on every coin with every trade
  kept (`cpw_shard.verify_pair`: the same `run_pair`, one setting at one
  stop/target, its row equal to the search's row field for field —
  `tests/test_cpw_check_run.py`), and `cpw_report.page_rows` turns the trades
  into every column of the results page (worst losing run walked in closing
  order across coins, each half of the coins ranked on its own).
* **Results (search Oct 19, 2026 10:12pm, check run 11:29pm):**
  https://claude.ai/artifact/MPT37PzcrgjsF8fYpXXqLC — 1,044 of 1,048 coins
  (the 4 not reached are named in Chinese characters), 5,220 coin-timeframes,
  none failed, 56,282,436 combinations that traded, 163 winners checked trade
  by trade (175,930 trades, every list adding up to its row). Best: BB Stoch
  S/D 1h #KWU8TKFD (only "close back inside the band" and "bigger chart's
  200-average" ON) TP 8% / SL 3%: +$944.34 over 3,995 trades on 306 coins,
  32.2% won, #2 and #1 on each half of the coins. The winners win RARELY
  (30-45%; 63% for Confirmation Model 1d) — none reaches the rooms' 65-90%
  bars as a market-wide setting. Strongest switch: FluxGate's minimum
  quality 5 instead of the app's 0, +$771 to +$2,362 on 15m-4h in 64 of 64
  pairs; the app's own presets lost on most rules and timeframes (FluxGate
  30m −$2,498.44). Nothing was landed in Stored strategies or switched on.

## The Pro Trader research (Oct 20, 2026)

The operator: *"i want to you to create different strategies for each coin
... think of your self as a professional trader, meaning you will need to
research on proven and working indicators out there"*, the enhanced prompt
they approved (target at least 2:1 after fees), *"okay start developing, then
show me the results each day per coin per time frame in artefact so i can
review it if we can push to prod"*, and *"Run full market"*. Spec:
`docs/superpowers/specs/2026-10-20-pro-trader-research-design.md`; the
literature behind every family: `docs/research/2026-10-20-pro-trader-survey.md`.

* **What it is:** 8 families + random entries as the luck bar
  (`signals_pro`, prefix `pt_`, 64 settings), built on fixed-window
  indicators (`pro_indicators`, no recursion, every family's lookback at most
  250 bars) so the runner's 299 closed candles decide exactly what the deep
  backtest decides — tested on every setting at exactly its declared
  lookback. NOT in the nightly grid (`br.SIGNALS`).
* **Measured on GitHub, both accounts:** `python -m tradingagents.pro_search
  dispatch [label] [--coins A,B]` → `pro.yml` → `.github/scripts/pro_shard.py`
  → `sweep_shard.run_pair` over deep windows (15m/30m 180 days, 1h 365, 4h
  730, 1d 1,095), the four test months counted by EXIT (`br.SHORT_DAYS =
  (30, 60, 90, 120)` in that process only). `collect [state]` brings it home;
  `redo <state> <owner/repo>` starts one refused share alone and ADOPTS a run
  GitHub listed late (a 502 on Oct 20, 2026 1:04pm left a job-less run).
* **Chosen on older days, judged on 120 it never saw:** `pro_report.choose`
  (a coin group's default, or the coin's own pick when it beat that by $1),
  candidates paying 2:1 on the fees THEIR choosing days paid; `pro_checks`
  (the approved list — a MUST check is never passed by being unjudgeable);
  `pro_page` (the check plan the machines replay, each row's untouched days,
  `drift` naming any re-measured number that differs from the search, and
  `money_pass`: random entries chosen exactly the same way, the luck bar for
  passing). Older trades pay each coin's usual cost from the newest ~45 days
  of order books (no older books exist); the choice is also made at 1.5x fees.
* **Results:** pilot https://claude.ai/artifact/4j3qJsqWRnBqATYoenNksj; whole
  market https://claude.ai/artifact/Ux8QUuwhhW5GcoF4W9yJVe — 1,045 of 1,049
  coins (the 4 Chinese-character names not reached), 1,227,441 combinations,
  2,255 picks: **−$51,811.98 over 220,977 unseen trades (−$0.23 a trade)**,
  random entries −$0.22; every family lost; 2 rows passed every check
  (#B8SNWZCU TQQQX 30m MA 10/50, #VDVM7YXQ AWE 15m squeeze) while 3 of 1,900
  random picks chosen the same way pass the money checks against 3 of 2,255
  real ones — the passes are what luck produces. 357 coins (mostly stock
  tokens: the big US names were listed Sep 03, 2026) are too young to judge.
  Nothing was switched on.
* **The group "Oct 21" in Stored strategies** (operator, Oct 20, 2026: *"okay
  deploy this i want this new batch as group 'Oct 21'"*): the 58 strategy
  settings (never `pt_rand`) on every coin and timeframe as Backtest v2 rows
  — `python -m tradingagents.pro_search dispatch "<label>" --store` (pro.yml
  `store=1` → `.github/scripts/pro_store_shard.py`: `run_pair` rows-only,
  Backtest v2's 30 days + 300 lead-in, the research's stop/targets), then
  `python -m tradingagents.pro_store collect` (learn_collect's landing: pt_
  rows swapped per pair under its lock, watermarks never moved, streamed).
  First run Oct 20-21, 2026: 28 minutes on 40 machines, 1,061,323 rows into
  the pair files, **792,271 listed** (the rest fail 2:1 on their own fees),
  and **11.5 hours** to file on the spinning G: (every row updates nine sort
  orders). `rows_index.GROUPS["oct21"]`, prefix `pt_`, partial indexes
  `rows_pt_*`; a key like `pt_tsm_l3e1s0_15m_sl04tp15` reads whole
  (`local_history._sig_of` → `signals_pro.parts_of`). NOT re-measured by the
  nightly update, like Sep 25 Strat and Sep 27 ML. **A family's rows never
  date a pair** (RCA-2026-10-21-A): the first landing's rows were newer than
  the nightly run, and a rebuild that let them decide each pair's newest
  backtest kept 895,520 rows of 12.4 million — held before it swapped in.

## The confluence research (Oct 21-22, 2026) — stopped by its own first check

The operator: *"I want you to reasearch confluence for each coins and each
time frame, my goal is 2:1R"*, the two prompts they built and approved
(`research/cq/prompts.md`: Prompt 1, the best confluence entry per coin and
timeframe at 2:1R or better; Prompt 2, a TP/SL chosen per trade), and *"then
start the prompt, use superpower for reviewing then if there are any questions
instead of waiting for me, use supwerpower to decide the recommended"*. Spec:
`docs/superpowers/specs/2026-10-21-confluence-research-design.md`; plan (every
file's code, Tasks 1-9): `docs/superpowers/plans/2026-10-21-confluence-research-phase-a.md`.

* **What it is:** building blocks (`signals_cq`, prefix `cq_`, routed in
  `auto_trader` like `pt_`; fixed-window indicators incl. `pro_indicators.
  ema_fixed`): 5 triggers x 7 confirmations of other families = 1,116
  combinations on 15m-1h crypto, + 52 existing `cf_`/`cx_` setups as
  `cq_ex<NN>` (the 3 that read funding are left out: the runner never passes
  it) + random entries `cq_rn<seed><rate>`. Two entry rules inside every
  signal: no entry within 30 minutes of a US CPI/FOMC/jobs release
  (`research/cq/us_news.json`, Oct 01, 2023 - Dec 31, 2026; outside it no
  entry at all) and no quiet weekend candle.
* **The search** (`cq_core`, pure): seeded rounds of up to 500 candidates,
  scored by the Wilson low end of the TUNING days' win rate (20+ trades),
  picked on CHECK days per payout (2:1/3:1/4:1/5:1 after the coin's usual
  round trip), the test days never read (tested). On GitHub:
  `cq.yml` -> `.github/scripts/cq_shard.py` -> `sweep_shard.run_pair`
  (the nightly grid's own engine, minute exits, each minute's book for the
  newest ~45 days), each entry at only its own stop/targets; every pick
  measured again with its trades. `python -m tradingagents.cq_search
  dispatch|redo|collect|progress` (every account, never 12:45am-5:00am);
  `python -m tradingagents.cq_report <state> [<state> ...]` = THE FIRST CHECK.
  Resume point: `~/.tradingagents/backtest/cq/progress.json`.
* **THE FIRST CHECK, as approved:** real final pick vs random final pick per
  coin + timeframe on the test days, BEFORE fees, in R, averaged PER COIN
  (a coin's timeframes share one price path); go on only if the low end of
  the 90% range is above zero over 10+ coins.
* **The pilot (20 coins, 92 coin + timeframes; 4h/1d Oct 21, 2026 11:51pm,
  15m/30m/1h Oct 22, 2026 5:02am; TQQQX, MSFT, AMD for NVDA, TSLA, COIN, which
  were 48 days old on Gate):** 679,000 candidates searched + 828,500 random,
  0 engine errors, every pick's trade list equal to its counts. **STOP:**
  +0.048R a trade before fees against random's +0.000R, 90% range −0.066R to
  +0.163R over 20 coins, ahead on 9 of 20. So Prompt 1 and Prompt 2 both
  stopped, nothing was switched on or filed into Stored strategies. Page:
  https://claude.ai/artifact/BkwHaSYNdkjoM68hu9JbME. It agrees with the Pro
  Trader result and "fees are the whole loss": the searched picks carry no
  edge over random entries even before fees.
* **Then every coin, on the operator's word** (Oct 22, 2026: *"i want you to
  run all godamn,"*, then *"Make sure all coins and all timeframe"*): 1,056
  coins x 5 timeframes = 5,280 coin + timeframes; 4,221 searched (28,717,380
  candidates + 3,156,820 random on 100 sample coins), 1,059 left out by name
  - 683 on 137 coins Gate will not let the app hold at 20x (maintenance
  margin 5%+), 369 where no stop of 2% or less pays 2:1 on that coin's own
  fees, 6 with one candle, KIMCHI 1d (no daily candles on Gate). A coin too
  young for the standard test/check days is split in the same proportions of
  its own history (`cq_shard.windows_for`), never skipped. Main run Oct 22,
  2026 9:03am (2 h 13 min on 60 machines), young pairs and the 4
  Chinese-named coins after. **THE FIRST CHECK over 67 coins: +0.033R a trade
  before fees vs random, 90% range −0.079R to +0.146R: stop. Prompt 2's own
  check: the search beat its random pick on 23 of 226 coin + timeframes and
  random beat the search on 24 - luck - so Prompt 2 stops too.** Page (12,861
  picks, every trade): https://claude.ai/artifact/LjdTJfkfFUKk3Lxw3QT9Nk.
* **Bought by its review and the full run** (RCA-2026-10-22-A..F): join results at the grain
  they were measured in (coin + timeframe); a candidate must be tradeable by
  the runner that would trade it; count a signal that raises; save each
  timeframe as it finishes; the unit of evidence is the thing that is
  independent (the coin); a count's label names exactly what it counts; a
  name from the venue is data, never a URL fragment (`progress.ClaimBoard`
  left every Chinese-named coin unmeasured); a reason names the check that
  refused; a join across runs keeps one fact per key, the newest.
* **The group "Oct 22" in Stored strategies** (operator, Oct 22, 2026, after
  the stop: *"Okay deploy them in production, i want t to see then in stored
  strategies"*): every pick of the all-coins page as a Backtest v2 row, each
  at ITS OWN stop and target (never every name at every pick's stop and
  target; never a random entry). `python -m tradingagents.cq_store plan`
  writes `research/cq/store_plan.json` (12,861 picks on 3,457 coin +
  timeframes of 862 coins, 1,103 names, each with its plain words - a machine
  refuses a name whose words differ in its code); `python -m
  tradingagents.cq_search dispatch "<label>" --store` (cq.yml `store=1` →
  `.github/scripts/cq_store_shard.py`: `run_pair` rows-only, Backtest v2's 30
  days + 300 lead-in, minute exits, each minute's order book and the runner's
  cost check); `python -m tradingagents.cq_store collect` lands them through
  `pro_store.land` - ONE body for "Oct 21" and "Oct 22" (`pro_store.Group`),
  each hundred pairs filed as soon as it is rewritten (RCA-2026-10-22-G). A
  pick with no row is named with why and how many (`missing`: no signal in
  the 30 days, every signal refused - by the cost check, the price having run
  away or a closed market, counted -, a signal error, a stop past 80% of
  liquidation). First run Oct 22, 2026 6:32pm (runs 39865768523,
  39865785980, 39865802107; 16 minutes on 60 machines, all green; 862 of 862
  coins, 3,457 of 3,457 coin + timeframes): 12,090 rows of 12,861 picks,
  **11,934 listed** on 3,357 coin + timeframes of 856 coins (the other 156
  fail 2:1 on what their own trades paid); the 771 picks with no row are 400
  whose every signal the runner's own checks refused and 371 with no signal
  in the 30 days; 158,821 trades, 3.9% (6,166) of them paid a coin's usual
  cost (no order-book reading yet for their minute: the costs reached Oct 22,
  2026 12:59am on every sampled coin) - the rest their own minute's book.
  Landed in 72 minutes, 34 batches. Checked through the site: 10 rows' trade
  lists all hold their rows' trades and wins, 3 a few cents under their rows
  (the click's saved funding list is never refreshed - 0G's ends Oct 10, 2026
  - older than this group, open). `rows_index.GROUPS["oct22"]`, prefix `cq_`,
  partial indexes `rows_cq_*`; a key like `cq_fl00-ev-vs1_15m_sl04tp15`
  reads whole (`local_history._sig_of` → `signals_cq.name_in`), so a row's id
  is the research page's id (#JC524A34 is USAR 4h `cq_ex25` TP 8% / SL 1.5%
  in both). Nothing is switched on, and like "Oct 21" the nightly update does
  not measure them again: the rows are the last 30 days as of the store run.

## Backtest v2 keeps only TP > SL (MANDATORY — Oct 06, 2026)

The operator, after six rooms lost $889.10 on 4,375 practice trades (average
win +$0.80, average loss −$1.04 on $100: about $0.23 of fees comes off every
win and goes on top of every loss): *"take note you will only replace the ones
that has higher sl than tp or if tp same as sl, you will change it as well
example tp=5% sl=5% / the goal is to have higher tp than sl"* (the asks before
it, in order, are in the spec).

* **One rule, `backtest_report.index_keeps`:** the Backtest v2 TAB — the
  index behind Stored strategies, its CSV, its id lookup and the rooms'
  switch-on search — lists a row only when TP > SL strictly
  (`target_over_stop`). v1 is untouched.
* **THE INDEX ONLY, NEVER THE PAIR FILES.** The pair files keep every row
  (`store_keeps`, flat-only as before), because the rooms read them: the
  watcher switches off a running row its file no longer holds, and Backtest a
  room replays from them. The first build dropped TP <= SL rows from the files
  and the final review measured what that would have cost: 256 strategies Main
  switched off in the 14 days before Oct 06, 2026 with nothing left to replay,
  and a paused one that could never be switched back on.
* **Replaced, never measured differently.** The grid measures every stop with
  every target, so each stop's bigger targets already exist; GitHub still
  measures every combination, so undoing this is `index_keeps` plus one v2
  index rebuild.
* Guard: `tests/test_backtest_v2_keeps_target_over_stop.py`.
Spec: `docs/superpowers/specs/2026-10-06-backtest-v2-target-over-stop-design.md`.

**AND 2:1 AFTER FEES — the list AND the rooms (operator, Oct 16, 2026):**
*"first of all i asked claude to update those 1:1 to use 2:1 ... when i say
2:1 this means in 2 lose all fees are already included there"*, then
"Backtest list and rooms". Their Oct 06 ask had been *"atleast 1:2 / meaning 1
win will break even 2 loss"* in dollars after fees; the build compared prices.

* **One rule, `backtest_report.pays_two_to_one`:** with the row's own round
  trip c, a win is TP − c, a loss SL + c, and the win must be at least
  `PAY_RATIO` (2) losses. **c is `rt_paid` — what the row's own trades paid,
  each its own minutes' order book** (`backtest_strategy(book=)` returns it,
  replay_shard writes it on every combination); only a row without it falls
  back to `cost_of_tp`, the one-time estimate (CTK 15m mom15 1%/0.2%: estimate
  0.549%, paid ~0.28%, RCA-2026-10-16-F). A fee that cannot be read never
  passes. `index_keeps` = TP > SL AND this.
* **Rooms:** `watcher_policy` `min_pay` (2.0) — `pay_fails` in `passes_on`
  (switch-on) and `judge` (the hourly switch-off; an unread fee keeps a
  running row, as an unread target does). The replays and the research decide
  through the same functions: `_Book.row` and the research rows carry
  `cost_of_tp`, and `watcher_research._pay_ok` is its array copy.
* **THE PAIR FILES HOLD THE SAME AS THE LIST SINCE OCT 27, 2026** (operator:
  *"then update it now"*, on being told the files kept 7.5 million
  strategies the list hides): `store_keeps` — used by every write of a v2 pair
  file (a night's merge, the live door, UPDATE THIS BACKTEST) — keeps TP > SL
  AND 2:1 after fees, so the Oct 06 reason ("the rooms read the files") is
  gone: a running strategy the files no longer hold is switched off by its
  room on its next hourly check, Backtest a room cannot replay one the files
  never held, and a missing id reads "not kept". A copy of every file as it
  was is in `~/.tradingagents/v2/backup-before-2to1/`; undoing is copying
  it back and removing the `store_keeps` line, then the next night's merge
  measures them again (GitHub still measures every combination). "Why isn't #ID listed" names it
  (`missing_row` state `not_two_to_one`, with the win and loss after fees).
* Guard: `tests/test_two_to_one_after_fees.py`.

## Backtest v3 — the engine's rules (MANDATORY — Oct 22, 2026)

The operator: *"i want to do backtest v3 where you will create the strategy
for the research you made"*. Spec:
`docs/superpowers/specs/2026-10-22-backtest-v3-design.md`; plan:
`docs/superpowers/plans/2026-10-22-backtest-v3-part1-engine.md`.

* **One set of rules, `v3_rules`**, for the engine now and for the runner's
  v3 practice rooms later:
  - a waiting order fills only when the price trades THROUGH it (a touch is
    not a fill), inside the next candle;
  - an order the book already crosses when it goes in is `marketable`;
  - a touch STOPS: `stop_reached` for the trail, for the stop inside the
    fill minute and for a candle that proves a stop; a fixed stop at a
    later minute the archive holds is read by `settle_in_minutes`
    (`lw <= sl_px`), the same touch rule kept in the shared v2 settle and
    held equal to `stop_reached` by a test;
  - $1 risk, at the highest leverage whose stop sits inside 80% of
    liquidation — never above the rooms' own 20x (`LEVERAGE_CAP`, held
    equal to `auto_trader.LEVERAGE`; the operator chose "Same risk, lower
    leverage", and Gate lets BTC reach 100x, RCA-2026-10-23-C);
  - a trailing stop is checked before it moves, and never loosened;
  - a stop the price jumped past fills where the price was;
  - funding outside Gate's history — more than one cycle before its first
    settlement, or more than one cycle (the last settlement's own) after its
    last, a saved list that stopped — pays the average known rate and is
    counted (RCA-2026-10-23-B); the cycle not settled yet is free.
* **The waiting order is POST-ONLY** (Gate's `poc`; ruled Oct 23, 2026: of
  139,634 orders placed at the signal close on 63 coins, 59,385 — 42.5% —
  were marketable the minute they went in, which Gate fills as a taker).
  `v3_engine.walk` reads that minute's book (at most 59 s old by
  `book_age_s`): a book that crosses the order rejects it
  (`post_only_reject`); no such book lets it rest unchecked
  (`placement_unmeasured`). Checks in order: sizing, the runner's cost
  check, post-only, the fill. A rejected or never-filled order is a missed
  trade kept with its market twin (`walk` / `_market_twin`), its record
  saying why — so a waiting fill pays the maker fee by construction.
* **The point an order fills in can stop the trade, never win it.** Its high
  may have come before the fill.
* **A stop the candle proves is a stop, even where its minute is missing**
  (RCA-2026-10-23-A). A long trades through its limit before it can fall to
  a stop under it (a short mirrors this), so a candle's own low at or under
  the stop proves the stop was hit after the fill — inside the fill candle
  too, whose HIGH alone may predate the fill. In the rest of a fill candle
  it is booked at the stop, stamped at the first point after the fill; on a
  whole candle by the candle rule. When the minutes left show the target, or
  a trail exit at a stop they moved, nothing says which came first: the
  stop, counted `unclear` as well. A stop the candle rule decides fills at
  the stop, or at the candle's open when it opened past the stop.
* **Shared, not copied:**
  - a resting target is `settle_in_minutes(tp_through=True)`;
  - a waiting entry's cost check is `entry_refusal(entry="limit")` (maker
    fee in, taker fee + the far side's gap out, both read from the book of
    the minute the order goes in, never a chase);
  - the maker fee is `maker_fee_floor()`, beside `fee_floor()`.

  Every default is the rule of before, byte for byte.
* **What the engine knows it could not measure is counted.** Every walk
  returns its `COUNT_KEYS` — among them `post_only_reject`,
  `placement_unmeasured`, `settled_by_candle`, `fill_by_candle` (every fill
  DECISION the candle rule made, filled or missed), `unclear`, and
  `no_points` / `partial_points` (each candle a trade lived through with no
  minutes, or with minutes that miss its own high or low) — and every v3 run
  prints `cost_store.coverage` first. NOT counted yet: a missed order's
  market-twin counts, and an entry cost check made with no recorded book
  (only the coverage line shows those).
* **A candle the minutes cannot settle keeps the candle rule, counted.**
  A whole candle whose minutes miss what the candle itself shows — a stop
  it crossed, a target it reached, a price that traded through a waiting
  order — is settled by the candle rule and counted (`settled_by_candle`,
  `fill_by_candle`), as Backtest v2 keeps the bar rule when the minutes
  answer "NONE".
* **The flat gap is always named.** `v3_engine.walk(flat_slip=)` has no
  default: a market exit with no recorded book pays the coin's flat gap,
  never a free 0 (rule 9), and is counted `cost_unmeasured`.
* **A contract that cannot be measured is refused by name.** `walk` raises
  `ValueError` naming `contract_size` or `mmr` at 0 or less, or `max_lev`
  under 1: a missing maintenance rate read as 0 gives a 3% stop 20x where
  Gate's 5% allows 11x (unknown is not zero, rule 12's shape). The closed
  flag holds with or without the cost check.
* **v3 never writes v1 or v2.** It uses `stores.V3` and ids
  `row_code(..., res="v3")`. No job runs with `V3.env_for()` until the 16
  job-kind gates that test `endswith("_v2")`, the readers that use
  `store.fine_tf` as a candle frame and every reader of
  `market_sweep.FINE_TF` have been checked (listed beside `stores.V3`):
  `db_jobs` gives a kind that does not end in `_v2` no store environment,
  "v3" is set, and several readers take a set value to mean v2.

Guards: `tests/test_v3_rules.py`, `tests/test_v3_engine.py`,
`tests/test_v3_shared_rules_learn_the_waiting_order.py`,
`tests/test_backtest_v3_store.py`, `tests/test_cost_coverage.py`,
`tests/test_v3_smoke.py`.

## Backtest v3 Part 2a — the families and the proof test (MANDATORY — Oct 23, 2026)

The operator: *"go"* (Oct 23, 2026 3:06pm), to "write step 2's plan and
start it"; the choices that plan needed were made inside the approved spec,
before any test. Decisions:
`docs/superpowers/specs/2026-10-23-backtest-v3-part2-decisions.md`; plan:
`docs/superpowers/plans/2026-10-23-backtest-v3-part2a-families-and-proof.md`.

* **One universe for every machine: the plan file** (`v3_universe`,
  `research/v3/plan.json`), built from daily candles CLOSED by each instant
  they rank. Liquid = crypto, the top 50 by 30-day traded value
  (volume x TODAY's contract size x close) at each month start; calm =
  metals, indices and forex, plus the quietest third (rounded up) of that
  month's liquid coins that have their full 60 days, by 60-day volatility
  — never a volatility index (BVOL, EVOL, GVZ, VOLX: they jump by design)
  and never a stablecoin, which is never liquid either (USDC: it barely
  moves), each named in the plan's `left_out`; BTC's mood; the strength
  ranks of each Monday 00:00 UTC. Only contracts the exchange trades today
  are candidates (survivorship, kept in every verdict's `notes`); a coin it
  cannot read is named in `skipped`.
* **The window is the plan's, never the clock**: the 365 days to the plan's
  end, the newest 90 unseen (`v3_measure.windows`). The older walk's
  candles end at the split and its minutes, order books and funding are CUT
  there (`_before`): a setting is never chosen on an unseen price, by
  construction (the coin's flat gap, last bullet, is a cost level, not a
  price, and is not cut). A signal on the last older candle trades in
  neither walk.
* **A signal's month is the month its order goes in** (the close of the
  signal candle): the universe, the sides, the filters and the random draws
  all read that minute.
* **Four families, settings fixed before any test** (`v3_families`): trend
  (n 20/50/100 days, 1d and 4h), breakout (N 20/50, 1d), strength (K 3/5,
  1d; its order goes in AT each Monday 00:00 UTC rank — the signal candle
  is the daily candle closing then, never the one opening, which put the
  order a day after the rank — and it is forced out at a later Monday
  00:00 rank outside the top 2K (or gone from that month's liquid list),
  `walk(forced=)`, `why` RANK; a Monday the plan holds no ranking for (the
  plan's own end, or later) forces nothing, so a trade still open when the
  plan ends on a Monday is END, not RANK; nor does a ranked Monday that left
  out a coin still in the month's liquid list — the plan ranks every liquid
  coin whose 14-day return it can work out, so that coin is missing a close
  it needs, and its trade keeps its trail, not counted (RCA-2026-10-27-B)),
  snap (k 1.5/2.0, 1h and 4h). Lead-in: 300
  candles or the rule's own lookback, whichever is longer. Four filters as
  masks on the signal (`v3_filters`): btc_mood, busy_hours (stock tokens:
  New York hours; every other contract — crypto, metals, indices, forex —
  no order on a UTC weekend), funding_side (the last settlement stamped
  BEFORE the order, over [order − 30 days, order): Gate stamps a
  settlement on the hour in some months and 0-7 s past it in others, and
  an "at or before" rule flipped 55 of BTC's 776 daily side decisions),
  funding_minutes (no order within 5 minutes of a settlement; orders go in
  on the hour, so it blocks every order on a settlement hour: EVERY 4h
  order of a coin that settles every 4 hours, half the 4h orders of an
  8-hour coin, 6 or 3 of the 24 1h orders of a 4- or 8-hour coin — Gate's
  listing on Oct 27, 2026 put 22 of October's 50 liquid coins and 6 of its
  45 calm ones, XAU, XAG, XPD, XPT, HYPE and TAO, on 4 hours; it is NOT
  TRIED ON 1d (operator, Oct 27, 2026, before any full run: every 1d order
  goes in at 00:00 UTC, a settlement on every cycle, so it would block them
  all — `v3_families.NOT_TRIED`, `filters_for(tf)`, which `combos`, `judged`
  and `v3_measure` all read) and it IS tried on 1h and 4h (the operator's
  "go", Oct 27, 2026, to keeping it on 4-hour, where it still lets many
  trades through); an order the history cannot judge passes and is counted
  (`mood_unknown`, `funding_unknown`), except funding_minutes, which
  outside the history judges by the contract's settlement cycle from 00:00
  UTC and counts `settle_by_cycle` — each printed, in signal candles, with
  its filter, where above 0, on the counts line of a verdict that traded.
  crash_guard is not built.
* **The luck bar** (`v3_random`): per combination and coin, 200 seeded
  runs on the unseen days, as many orders per month and side as the real
  run placed, on candles it could have entered on. It is STRICTER than "as
  many trades as the real run", and kept so (ruled Oct 27, 2026): an entry
  inside the run's own open trade is not taken, and a snap entry drawn on
  the far side of its average has no target (`no_levels`), so a run trades
  less and its profit a trade spreads wider — it can fail a real edge at
  "random", never pass a false one. Every verdict prints the shortfall: the
  runs' median trades against the real run's, and why the other entries
  never traded, summed over the runs (`random_short`, `random_refused`,
  `random_in_trade`, pooled in `random_runs`). Part 2b may redraw.
* **The proof** (`v3_proof`): choose on the older walks (30+ trades, ties
  to the simplest); judge the chosen setting pooled over every coin: profit
  a trade above 0, above the random runs' normal-fit (1 - α/2) point and
  their best, a day-clustered bootstrap's low end above 0, 300+ unseen
  trades; α = 0.05 / 63 (every combination measured, `len(combos())`: 14
  family-setting-timeframes x 5 filters = 70, less the 7 funding_minutes
  ones on 1d that are not tried; the judged groups are 27, not 30),
  z = 3.355 (it was 3.384 while the 7 were counted). Every verdict is kept with the step it failed. A pooled
  verdict's window is the group's, never its first coin's own record: the
  plan's split and end (as the first coin printed them) with the candle
  counts summed over the coins, and no start or seconds. Coins listed
  twice or measured at another risk, run count, plan end or plan BUILD are
  refused by name — compared on the plan's end, never on a date printed in
  one machine's time zone, and on the plan's `id` (`v3_universe.plan_id`, a
  fingerprint of its content, stamped on every record: builds of one UTC day
  share an end, so the end alone cannot tell two plans apart). A verdict
  that cannot choose a setting says why, and
  "<filter> blocked all N signals on the older days" when its filter
  blocked every signal of every setting (N: the most any one setting had;
  funding_minutes on 4h for a coin on a 4-hour cycle); a
  filtered group that traded nothing on the unseen days still prints its
  filter's blocked count. Every setting's older figure that has trades
  prints how many of its exits paid a typical cost ("exits at a typical
  cost N of T"), as the unseen line does.
* **Risk decides which trades exist, so the research measures at $5.** At
  Gate's lots a $1-risk trade of ETH, SOL or XRP on 1d is under one lot
  (Oct 23, 2026: 19 of October's 50 liquid coins on 1d, 7 on 4h, 4 on 1h):
  skipped, counted `too_small`. The operator's pick for the research, Oct
  27, 2026, before any full run: **$5 a trade** (at $1 ETH's daily trend
  could not take one lot on 228 of 228 signal candles) —
  `v3_rules.RESEARCH_RISK_USD`, the default of `v3_research run` and
  `judge`. `v3_rules.RISK_USD` ($1) is the tab's default and
  `measure_coin`'s own default stays at it, so Part 2b's shard passes the
  research risk explicitly; a record measured at $1 is left out by `judge`
  (named, "risk $1.00, not $5.00") until it is measured again. A
  verdict that traded on the unseen days prints that count ("refused signal
  candles: under one lot N": the chosen setting's, pooled over the coins);
  one that failed at choosing says it in its reason, from the older walks'
  counts summed over every setting and coin (`older_counts`), in words
  that say a candle counts once per setting it signals under: "no setting
  had 30 trades on the older days: 228 of 228 signals over the 3 settings
  (a candle counts once for each setting it signals under) were under one
  lot at $1.00 risk" (the test's 76 candles x 3 settings, its records
  measured at $1: the risk printed is always the records' own). One that traded
  nothing on the unseen days prints none.
  `measure_coin(risk_usd=)` and `--risk` exist; records measured at another
  risk, plan or run count are never pooled.
* **The command is a check, not the proof**: `python -m
  tradingagents.v3_research plan` builds the plan file; `run COIN ...`
  measures coins and `judge` judges those already measured, both printing
  the order-book coverage of every pooled coin before any verdict (a coin in
  no family's universe prints its reason; a record of another plan build,
  plan end, risk or run count is named, with the field that differs and
  both values, and left out). The header counts a coin as measured only
  when at least one of its timeframes was. A coin that fails is named, its
  old record dropped (one that cannot be dropped is named too, and never
  judged) and the others still measured, and the command ends 1. Its own
  files are the plan file and `stores.V3.home/research/<label>`, the label
  one plain folder name (never a path, a Windows device name or a name
  ending in "."); the readers it calls keep their usual caches (candles,
  order books, the contract list), and it runs no job in the v3 store.
  `cost_store.usual_slip` is each coin's own flat gap — the median of its
  recorded minutes whose book did not run out; today they all lie after
  the split (the store holds about two months), and every coin line says
  how many lie on the older days (or why no minute figure was used): a cost
  level, never a price path, until an order-book backfill over the older
  days (Part 2b, if the pilot shows it is needed) gives them their own.
  `verdicts.json` carries what it was judged under (`plan_id`, `plan_end`
  ms, `risk_usd`, `runs`, `coins`, `judged_at` s, then `verdicts`); a bare
  list is a file from before that, which the tab says to judge again.
* **The Backtest v3 tab runs the four families and shows the check**
  (operator, Oct 27, 2026: "go" to "both"). Its idea box lists `v3_trend`,
  `v3_breakout`, `v3_strength` and `v3_snap` under "New v3 ideas" before the
  stored signals; a family offers only its own timeframes, settings and
  `filters_for(tf)`, and closes by its OWN exit, said in the research's
  words (`v3_research.exit_words`). `v3_page.run_family` is ONE walk over
  the tab's window with the research's own pieces (`v3_measure.read_window`,
  the coin's own flat gap, `allowed`, `dirs_of`, `_signals`; `vf.rule`,
  `forced`, `sides_allowed`, `exit_spec`; `v3_filters.masks`;
  `v3_engine.walk`) — no unseen days, no random runs, said on the page as a
  look, never the proof. Its universe is the committed plan's; after the
  plan's end its last month's membership stands in and strength can make no
  entry, both said. Its id is `row_code(coin, tf, family, 0, 0, 0, "flat",
  plan=combo_key(...), res="v3")`. The tested-ideas card shows the 3-coin
  check from `verdicts.json` under "Check only — N coins, not the proof"
  (Oct 27, 2026: BTC, ETH and XAU at $5.00, 200 runs, 0 of 27 passed),
  every cell a number or why there is none.

Guards: `tests/test_v3_universe.py`, `tests/test_v3_families.py`,
`tests/test_v3_filters.py`, `tests/test_v3_random.py`,
`tests/test_v3_proof.py`, `tests/test_v3_measure.py`,
`tests/test_v3_research.py`, `tests/test_backtest_v3_tab_families.py`, and
the forced exit and `contract_of` in `tests/test_v3_engine.py`.

## Backtest v3 Part 2b — on GitHub, judged, kept and shown (MANDATORY — Oct 28, 2026)

The operator: *"go"* (Oct 27, 2026), then *"go"* again (Oct 28, 2026) to the
five recommendations at the top of the plan: fill the 17 unseen days of order
books before the full run and the older days after it, the plan's 20 named
pilot coins first, the stricter random bar kept, any max TP % hides a trailing
stop, and "last N days" and the risk box each said to be a re-add and a scaling
of the measured trades. Plan:
`docs/superpowers/plans/2026-10-27-backtest-v3-part2b-github.md`. Every defect
the task reviews found is `docs/RCA.md` RCA-2026-10-28-A..F, and the final
whole-branch review's RCA-2026-10-29-A..B (all NEVER HAPPENED YET: found
before the first real run).

* **One plan per run, and it travels by id.** `python -m
  tradingagents.v3_cloud dispatch <name>` is refused unless the plan file is
  the same git blob (`git hash-object`, line endings normalised by the repo's
  own filters) as `research/v3/plan.json` on this checkout's LOCAL
  `origin/main` ref - nothing fetches it first, so `git fetch origin` before a
  dispatch (`plan_on_main`) - and sends its id as v3.yml's `plan_id`. The machine (`.github/scripts/v3_shard.py`, `refusal`)
  measures nothing - exit 2, the reason in its report - when its checkout's
  plan is another, no plan was named, the run is not on Gate, the plan cannot
  be read, or its coin list is EMPTY (an empty list means the whole market to
  `sweep_shard`, and each account would measure every coin: RCA-2026-10-28-B).
  The plan as dispatched is kept (`cloud/<name>.plan.json`) and the run is
  judged under it, never under a rebuilt `research/v3/plan.json`; a `retry`
  runs under that copy and is refused once it is no longer the plan on main.
* **Every account, every machine** (`split_coins` over
  `forecast_v2_daily.fleets_now()`, a fork synced with `sync_fleet` first;
  v3.yml has 4 inputs, GitHub allows 10). The state is saved BEFORE the first
  dispatch; an account that refuses or cannot be brought up to this code is
  named and the others still run, and `redo <name> <owner/repo>` starts that
  one share alone (a run GitHub listed late is adopted, never started twice).
  A run every account refused says so, naming `redo <name> <owner/repo>` as
  the way out (`collect`, `retry` and `publish` all say it).
  **A NAME IS USED ONCE** (RCA-2026-10-29-A): a name whose state, collected
  summary or records folder exists is refused, collected or not ("<name> was
  already run on <date>; give the new round a new name") - two rounds never
  share a folder, so a second universe round is `universe-2`. `<name>-redoN`
  is `retry`'s name alone; a folder a local `v3_research run --label` wrote is
  never a run's, and a run's name is refused as a local label. `dispatch`,
  `retry` and `redo` never go between 12:45am and 5:00am without `--force`
  (`cq_search.quiet_hours`, this PC's clock), and `redo` is refused once the
  run's plan is no longer the plan on origin/main.
* **The machine is Part 2a's measurement, nothing else**: `measure_coin` per
  claimed coin at `v3_rules.RESEARCH_RISK_USD` ($5) and `v3_random.RUNS`, one
  record per coin stamped with its machine, written the moment the coin is
  done; `sweep_shard` imported with `RES` popped. A coin that raises has its
  file deleted and is redone alone after the others (`COIN_RETRIES`), and is
  named if it never recovers. A coin CLAIMED is in the report from the moment
  it is claimed, never silently absent: a machine killed at GitHub's limit
  leaves it `unfinished` (the collector names it `unmeasured` and `retry`
  redoes it); a failed coin the machine has no time left to redo is settled
  with the error `not redone: out of time` and is collected as `failed`
  (RCA-2026-10-28-B).
* **Collect lands only this run's records and names every other coin**
  (`v3_cloud.land`, folder `stores.V3.home/research/<name>`, on G:). A record
  lands only if its plan build, plan end, risk, run count and RECORD VERSION
  are the run's (`v3_research.differences`) and its coin is on the run's board;
  a coin measured twice keeps the first; a folder holding another plan's
  records is refused whole; a coin that failed, went unmeasured or was left out
  loses its old record first - UNLESS a later redo of the family has landed it
  since: collecting a run (or an earlier redo) again never deletes or replaces
  a later member's record, and names the coin in `landed_since`
  (RCA-2026-10-29-A). A coin that failed (with its error), was unmeasured
  (claimed by a machine that stopped), was left out by the machine (with why)
  or was landed since is in exactly one of those lists, and a coin no machine
  reported is `not_reached`; a coin whose record was refused at landing is
  named in `refused_records` (with what differs) AND counted in `not_reached` -
  the verdict store then names every unjudged coin once. An account whose
  download fails is NAMED (`downloads_failed`) and every other account is still
  landed - `collect` again for it; a run GitHub holds no artifact for is
  `runs_without_artifact` (its coins not reached), not a failed download. `retry` redoes only the failed, unmeasured and unreached coins
  as `<name>-redoN` into the SAME folder; it refuses while a download failed
  (unless `--abandon`, which accepts that a coin may be measured twice) and while the
  previous redo is uncollected (RCA-2026-10-28-C).
* **The verdict store** (`python -m tradingagents.v3_verdicts publish
  <name>`): Part 2a's own judge, pooled, over a run AND every `-redoN` of it as
  ONE family (a redo's own name is refused, pointing at the run's), under the
  plan copy. `stores.V3.home/verdicts.json` (store version 3,
  `v3_verdicts.VERSION`) is what the tab shows, swapped whole with a temp of
  its own and the swap retried while the site reads it (a swap that never goes
  takes its kept copy back); a kept copy per publish in `verdicts/` is never
  written over and nothing deletes one. Every verdict carries its chosen
  setting's stop and target sizes (`levels`) and its typical-cost share
  (`costs`, `v3_coverage.verdict_costs`, COVERAGE FIRST). Every coin of the
  plan that was not judged is named ONCE, in the one bucket that is true of
  what is LANDED (`BUCKETS`: failed, unmeasured, left out, not reached,
  refused record, download failed, share refused, machines refused, another
  plan's record, no timeframe measured, never sent) - a coin a redo landed is
  never "failed", and a coin of an account whose machines all refused is filed
  under that account's line. "Pilot ... not the proof" heads the
  tab and the page only for a run SENT fewer coins than its plan holds; a full
  run with gaps says how many coins were not judged (RCA-2026-10-28-D).
* **Each trade row keeps its opening stop and target** (record version 2,
  `v3_measure.VERSION`), and the older walk pays the older days' own flat gap
  once they have readings (`older_gap`). Every reader checks the version -
  landing and judging (`differences`) and `v3_proof` refuse a record of
  another version, naming it; Part 2a's judge reads the first six fields only
  (RCA-2026-10-28-A).
* **The results page** (`python -m tradingagents.v3_results_page <name>`,
  `stores.V3.home/pages/<name>.html`): one row per judged group, id first,
  every figure worked out IN THE PAGE from the group's pooled unseen trades.
  **It refuses to build when a row disagrees with its verdict** - a run folder
  whose trades or profit are not the ones the verdicts were judged on, a coin
  landed again under another plan or risk, or another store version - never a
  PROFIT beside a PASSED it does not belong to (RCA-2026-10-28-E). The risk box
  rescales every dollar (scaled from the $5 measured, said); "last N days"
  re-adds each row from the trades that CLOSED in the window (said beside the
  count: no minutes ride in a page, so it is not a new walk), starts where the
  data starts when N is longer than the data
  and divides by the days covered, and removes the month columns outside the
  window; **max TP % and max SL % are ceilings on every trade's OWN target and
  stop** (the row prints the tightest to the widest, the box cuts on the
  widest; a trailing stop has no target and leaves any max TP %, said); a row
  with no trade prints blanks, never passes a dip or green box, and sorts last
  either way; find by ID opens that row's trade log once per new match; the log
  is paged and prints the TOTAL PROFIT of every trade. Every row carries its
  typical-cost share (a column "Typical cost (all unseen days)", the older
  days' in the row's panel) and wins and losses a day; the tab prints both,
  and one leverage as "20x".
* **COVERAGE FIRST before the universe** (`python -m
  tradingagents.v3_coverage report <name>`, or `report --plan FILE` before any
  run of a plan): of the FILLED trades' entries and exits, those settled
  without their own minute's book - an exit that paid the coin's usual gap, an
  entry whose order went in with no book to check post-only against (counted
  per order placed, so a range when some of those orders never filled) - with
  the denominator named ("N of M entries and exits of T filled trades"), older
  and unseen days apart; for each of those two ranges, the coin-days the COST
  STORE ITSELF does not hold, read per coin and day from its coin-month files
  (`store_days`; a day held when all 24 hours were read when practice looks,
  the costs job's own `held_days`; an unreadable month named and counted
  missing; a day before a coin's listing not missing) - never a record keyed
  to a plan id or a run name, so a rebuilt plan never calls filled days
  missing (RCA-2026-10-29-B) - and the time to fill them at the costs job's
  own measured speed, an unknown speed said as unknown. `backfill [<name> |
  --plan FILE] [--part unseen|older]` presses the existing costs.yml for the
  coins lacking the newest missing days, dealt between every account (each
  share cut into `SLICES` = 60 slices, so a machine that finishes its slice
  takes the next: operator, Nov 04, 2026), one press at a time, never asking again for a coin-day a green press asked for
  (Gate's archive may never complete it); `settle` ends a press and removes
  this PC's cached copy of every coin-month it pressed, since `cost_store`
  keeps a month older than 35 days for ever. The operator's order is `--part
  unseen` BEFORE the full run and `--part older` AFTER it.
* **The backfill and the daily costs job EXCLUDE EACH OTHER, both ways**
  (RCA-2026-10-28-F): two runs adding to one coin-month file keep only one
  run's days. Each job writes its own record (`backfill.json`'s `flight`;
  `costs_daily.json`'s `flight` and `pressing`) and judges the other's through
  ONE function, `v3_coverage.air_of`, by the runs' own status (never a pid):
  up to `v3_coverage.STALE_S` (12 hours) a status that cannot be read counts as
  going, past it only a run GitHub still calls queued or in progress holds,
  and nothing past `AIR_MAX_S` (36 hours: GitHub cancels a job queued 24 hours
  and stops one that ran 6); a press being dispatched holds for `PRESSING_S`
  (30 minutes) from its newest step, and each side says it again before every
  account (the daily `pressing` carries the runs started so far) and looks at
  the other once more after saying it. (`costs_daily.STALE_S`, 8 hours, is how
  long the daily job waits for its OWN runs.) A backfill refuses while the
  daily job has a run in the air, or while `costs_daily.json` cannot be read
  (at most 12 hours, the same bound as the other way round); the daily press
  waits only while a backfill in the air writes a month it would also
  write. An UNREADABLE backfill record
  holds the daily press at most 12 hours - judged by the earlier of the file's
  stamp and when it was first seen unreadable, so a clock set ahead cannot
  stretch it - then the press runs and says once that it ignored the record.
  Every hold is written into `~/.tradingagents/costs_daily.json` (`held`,
  `last_error`) and said as one `[costs-daily]` line an hour in `.run/api.log`
  (the API's own log, which the error filer reads); a held press asks GitHub at
  most every 5 minutes. The daily job runs in the site's supervisor, so this
  goes live only after the API restarts.

Guards: `tests/test_v3_shard.py`, `tests/test_v3_cloud.py`,
`tests/test_v3_verdicts.py`, `tests/test_v3_results_page.py`,
`tests/test_v3_coverage.py` (the daily costs job's half of the exclusion is
pinned there; `tests/test_costs_daily.py` holds the daily job's own
behaviour), and the Part 2b tests in `tests/test_v3_engine.py`,
`tests/test_v3_measure.py`, `tests/test_v3_proof.py` and
`tests/test_v3_research.py`.

## Backtest v3 — all coins, per coin (Nov 03, 2026)

The operator: *"can you run backtest for v3 for all coins all time frame and
all strategy and tell me which are profitable? even winrate is low as long as
the win ratio is high, its ok"*, choosing: fill the older days' per-minute
costs first, each idea on its own timeframes (the 63 combinations as built),
and "profitable" = money after every fee on the 90 unseen days with 20+
trades, beside random buys on the same coin.

* **A second plan kind, "all"** (`v3_universe.build_all`, `collect(kind=
  "all")`, `python -m tradingagents.v3_research plan --kind all` →
  `research/v3/plan-all.json`): every contract the exchange trades today but
  the left-out ones (volatility indices, stablecoins, named) is in BOTH groups
  - so every family's universe, long and short where the family takes each -
  in every month it has a daily candle that opened in that month and closed by
  the plan's end; the Monday ranks run over that whole membership; BTC's mood
  is unchanged. `kind: "all"` is inside the plan's id; a plan with no `kind`
  is the universe plan, its file and id byte for byte as before.
* **One dispatch, any plan file**: `v3_cloud dispatch <name> --plan FILE`
  checks THAT file's blob on origin/main (`rel_of`) and keeps its path in the
  state (`plan_rel`); `redo` and `retry` check the same path (a state without
  it reads `research/v3/plan.json`). A machine finds the plan by the id the
  dispatch named among `research/v3/plan*.json` (`v3_universe.find_plan`,
  `v3_shard.plan_file`): v3.yml keeps its four inputs.
* **Per-coin verdicts** (`python -m tradingagents.v3_per_coin publish <name>`
  → `stores.V3.home/verdicts-per-coin.json`, kept in `verdicts-per-coin/`):
  each coin x judged group chooses on THAT coin's older walk (best profit a
  trade among settings with 10+ older trades that MADE MONEY there - older
  profit after fees above 0, ruled Nov 03, 2026 - ties to the simplest; none =
  "could not choose", with why: too few trades, or "no setting made money on
  the older days (best: <setting> <$ a trade> over N trades)") and is
  PROFITABLE when its unseen profit after every fee is above 0 with 20+
  trades; beside it the coin's own random runs' median profit, the share that
  made as much (`luck_share`) and the share profitable by the same rule
  (`luck_profitable`, added up = what luck alone gives - over the SAME
  selection: a row that could not choose adds no luck). The pooled verdict store and the tab are untouched; both stores
  share `v3_verdicts.load_family`, `unjudged` and `keep_and_swap`.
* **The page** (`python -m tradingagents.v3_per_coin_page <name>` →
  `pages/<name>-per-coin.html`): every coin x idea row with the kit, the
  judged / profitable / luck counts above the table, a "profitable only" box
  and a win ÷ loss size filter; refused when a row's trades are not the ones
  it was judged on. The payload is gzipped + base64 in the page (inflated by
  `DecompressionStream`), never trimmed: universe-2's 4,207 rows and 21,566
  trades are 2.24 MB of JSON and a 0.31 MB page.

Guards: `tests/test_v3_all_plan.py`, `tests/test_v3_all_coins_cloud.py`,
`tests/test_v3_per_coin.py`, `tests/test_v3_per_coin_page.py`.

## The daytime rule (MANDATORY — Oct 07, 2026; trial on #4FC03172)

The operator: *"so what do you think is the correct, because its seems like i
cannot rely on winrate for past 30 days"*, then *"yes"* to building the best
rule of a walk-forward test as a room rule, trial room #4FC03172. Measured over
20,604 saved Backtest v2 trade lists (picks on 16 days, Sep 17 – Oct 02, 2026,
each followed 3 days, takeable trades only): today's rule 14,010 bets, 53.4%
won, −$672.37; the daytime rule 1,655 bets, 60.1% won, +$394.82, green 16 of 16.

* **One flag, `daytime_rule: {"since": ts}` in the room's settings**, read by
  the watcher's switch-on pass (`daytime_rule.screen`: pays a loss after the
  row's own fee; stock and US ETF tokens ≥ 20 trades at the line between
  9:30am–4pm New York; the last 7 days ≥ 5 trades at the line), the runner
  (`_daytime_closed`: no stock/US-ETF token opened outside those hours; an
  hourly `market_closed` row carries every skipped candle) and Backtest a room
  (`_daytime_masks`, from `since`). No flag = byte for byte as before.
* **An UNREAD list never switches anything** (no list, or one ending a day
  before its row's last bar): never on, and a running row stays on.
* **The pass brings the coins' minutes up to now first**, waits for a disk job,
  builds with 2 workers. It runs inside the API, on the thread every room's
  watcher shares.
* Spec: `docs/superpowers/specs/2026-10-07-daytime-rule-design.md`; guard:
  `tests/test_daytime_rule.py`.

## Read the emitter, not the label (MANDATORY — 2026-08-18)

23. **Before explaining ANY log line, ledger action, counter or status string,
    open the code that writes it.** Not the name, not the docstring — the branch.
    `stale_skip` reads as "a trade signal was skipped". It is actually written when
    a bar ages past 30 minutes, and because the no-signal path never marks a bar
    seen, EVERY quiet hour emits one at HH:30. On 2026-08-18 that produced three
    confident wrong answers in a row — "94.8% of signals refused", then "your
    network is dropping", then "a crash is costing you hours" — each backed by real
    measurements resting on a premise never checked. The operator asked four times
    before the emitter was read. Counting rows is not understanding them.
24. **A percentage needs its denominator named out loud before it is spoken.**
    "94.8% refused" was skips ÷ (skips + entries), across BOTH books, of rows that
    were not refusals. Say what is being divided by what, or do not say the number.

## Pre-deploy rule (MANDATORY — bought with a live wrong deploy, 2026-08-17)

21. **Backtest the EXACT combination you are about to deploy, and paste its numbers
    before touching the config.** All six fields: coin + timeframe + signal + TP + SL +
    **sizing**. Not the row the operator pointed at, not a neighbouring row, not the
    same barriers at a different sizing — the literal thing that will run.
    On 2026-08-17 a config was taken from a FLAT-only survivor list and deployed with
    the ladder on, because the operator asked to keep the ladder. Flat it was +$141;
    laddered it was −$21 with a $339 drawdown on a $65 account. The combination had
    never been tested, because it appeared in no list. Sizing is not a dial you turn
    after choosing a strategy — it is part of the strategy.
    Verifying that the spec exists, the ladder step survived, the key is in
    STRATEGY_ORDER and the runner fetched the right candles proves the deploy WORKED.
    None of it asks whether it makes money. Run the backtest.
22. **When the operator says "deploy this", name the exact row back to them before
    writing anything** — coin, timeframe, signal, TP, SL, sizing, and its profit. Their
    "this" and yours were different rows in two different tables, and nothing in the
    deploy caught it.

## Strategy search rules (MANDATORY — operator directive)

18. **Every strategy request runs a FULL grid** — see `.claude/skills/full-grid-search`.
    All coins × timeframes **15m, 30m, 1h, 4h, 1d** × **every signal in
    `backtest_report.SIGNALS`** (75 as of 2026-08-19 — read the registry, never hardcode
    the count; it grows via the research rule in the analyze skills) × **≥3 TP/SL pairs per
    timeframe** × **both sizings (flat AND martingale)** — except Backtest v2,
    which keeps flat only since Sep 24, 2026 (rule 19). One combination =
    coin + timeframe + signal + TP + SL + sizing, and every one of those six
    fields varies.
19. **Flat sizing is always tested.** The martingale ladder is a sizing choice,
    not a measurement: an audit proved the "13/13 green months" behind six live
    strategies was produced by the ladder, not the signal (flat: 7/12–11/12).
    **BOTH ARE MEASURED (restored 2026-09-11).** The ladder was cut from the
    grid that morning on *"i only want flat so you will need to delete
    marigingalte for my backtest as well"* and put back hours later on *"i want
    the martingale back to backtest results and include the filter martingale
    again in filter"* — before the purge of the existing rows had finished, so
    712 pair files had already lost theirs and were restored from the index.
    What survives from that round trip is worth keeping: `SIZINGS` is ONE
    definition (it had been declared twice in `backtest_report`, the second
    shadowing the first) and every measuring path reads it —
    `fast_grid.combo_six`, `.github/scripts/sweep_shard.py` and
    `market_sweep.run_pair`, two of which carried `("flat", "martingale")`
    inline. So changing this dimension is now one line, and the fleet can never
    measure a sizing this PC is not asking for.
    **THE RUNNER STAKES FLAT — ALWAYS (operator directive, 2026-09-11, that
    evening):** *"From now on you will not double anything in martingale, just
    flat only, update your code to not double the margin for all martingale. No
    need to update the backtests since what matters to me is winrate not the
    profit."* The two halves fit: the BACKTEST measures both sizings (above),
    the RUNNER stakes the base margin on every trade. `auto_trader.staked_margin`
    returns the base on every rung and must never route through `sizing_for`
    or `LADDER`; `sizing_for` answers "flat" for every row, so every label
    derived from it (the grid's sizing, the next stake, a deployed row's id —
    now its FLAT twin's) tells the truth. The ladder `(1,1,2,2,4,4,8)` lives
    only in `backtest_strategy(sizing="martingale")`: a stored martingale row
    is the same trades and the same wins as its flat twin, different profit.
    `tests/test_runner_stakes_flat.py` holds all three halves; do not "fix" a
    martingale setting back into a real stake.
    **BACKTEST v2 KEEPS FLAT ONLY (operator directive, Sep 24, 2026):**
    *"okay remove the martinangale in backtest v2 since they are dup"* — said
    after seeing that 721 of the 1,473 v2 ids they deployed were a flat row and
    its martingale twin (#5JWGQZPG and #L2KBERYD: GPNSTOCK 30m keltner, the
    same 28 trades, 27 wins and +$73.53, one switch between them — the runner
    stakes by the book's Martingale mode box, never by a row's label). The one
    rule is `backtest_report.sizings_for(res)`: `"1m"` (v2) → `("flat",)`,
    anything else → `SIZINGS`. The GitHub shard (`RES`), the local sweep
    (`FINE_TF`) and the v2 index (`rows_index._kept` at filing time,
    `_sizings` for the filter) all read it, so a re-filed pair cannot bring a
    twin back; the screen hides the sizing filter and says "flat only" where a
    store keeps one. **v1 keeps both.** Every WRITE of a pair file keeps
    only what its store keeps (`backtest_report.store_keeps`, in
    `market_sweep.save_pair_rows`, RCA-2026-09-25-C): a v2 pair measured or
    merged again comes back flat only, instead of carrying martingale twins
    nothing updates any more. Pair files never written since Sep 24, 2026
    still hold their old twins, so reversing this is deleting the `"1m"`
    entry of `SIZINGS_BY_RES`, rebuilding the v2 index, and RE-MEASURING the
    pairs written since — their twins are gone, never stale.
    `tests/test_backtest_v2_keeps_flat_only.py` holds it.
20. **Never drop a dimension silently.** Pre-filter coins by the liquidity gate per
    timeframe and state how many were excluded and why. A capped grid says what it capped.

## Backtest v4 — the Claude skills' strategies, stored (Nov 10, 2026)

The operator, Nov 10, 2026: *"can you do backtest v4 i want the strategies stored there / then follow
the format like backtest v2 where i can see winrate and filter by day etc"* — after being told the
Nov 05 skill runs were only on a published page and in files, not in the app.

* **What it holds:** every strategy the skills measured on every coin x timeframe, with ALL its
  trades — `skilltaall.json` (technical-analysis + backtesting-frameworks, all 42 a coin-timeframe,
  226,380) and `skill.json` (backtesting-trading-strategies, its best 3 a coin-timeframe, 15,933) =
  **242,313 strategies, 7,145,966 trades** (built Nov 10, 2026). Its ids are the all-coins page's ids
  (`row_code(res="skill")`); a strategy in two files keeps the first.
* **One file of its own:** `stores.V4` -> `~/.tradingagents/v4/rows.db` (SQLite, 0.7 GB): `strat` (one
  row per strategy with whole-history figures and its older-70% / unseen-30% figures), `trade` (every
  trade, `trade_ex` covering index for windows), `meta`. NOT v2's index and NOT a job kind: nothing
  measures here, `python -m tradingagents.v4_store build` files finished run files and swaps the new
  database in whole (refuses to swap in an empty one). To add the backtesting skill's other strategies,
  collect a `bt_all` run (not built yet) and build again.
* **Every filter is in the QUERY** (kit item G, "filter where the data is"): `/api/v4/strategies`
  takes min win rate (percent), min trades, min profit (dollars at the base margin), min months green (a
  count), max worst dip, max TP % and max SL % (both CEILINGS, inclusive; a strategy with no target is
  left out by max TP and the page says how many), last N days / months (EVERY row re-added over the
  trades that CLOSED in the window `(end - N days, end]`, so profit, trades, wins, losses and win rate are
  the window's own), "unseen days only" (only trades that OPENED after the row's split — the judging
  clock of RCA-2026-11-05-F), made-money boxes, find by ID (overrides the rest) and base margin (the
  server scales every dollar, filters included). Sorting and paging are the server's. Worst losing run,
  worst dip and green months are worked out over the window for the rows SHOWN; the max-dip and
  min-green boxes read each row's whole history, and the page says so.
* **Measured:** an unwindowed list is ~0.01-0.1 s; a window or unseen list over all 7.1M trades 5-6 s.
* **Say what the page is:** the skills' trades are $100 of coin ($5 margin x 20x) after 0.075% fee each
  way and the coin's usual gap, a stop and a target checked on the CANDLE'S CLOSE (not minute-exact like
  Backtest v2). Chosen on older days, judged on unseen ones: on the unseen 30% they lost money
  (-$1.21 a trade over 2,039,703 trades for the 226,380); 977 of 226,380 made money on both halves with
  20+ trades in each. A strategy listed here is a measurement, never a recommendation, and nothing is
  switched on from this tab.

Guards: `tests/test_backtest_v4_store.py` (14, on a tiny built database), `tests/test_backtest_v4_tab.py`
(the tab, the menu entry, every filter and column, no client-side filter of a served list, one date
format). Page: `webapp/src/components/backtest-v4/V4Strategies.tsx`; routes `/api/v4/strategies`,
`/api/v4/facets`, `/api/v4/strategies/trades`.

## Forecast v4 — Forecast v2's questions over Backtest v4 (Nov 10, 2026)

The operator, Nov 10, 2026: *"in auto trade can you create forecast v4 but this time use my backtest
v4 data"*. Auto Trade → Forecast v4 (`/forecast-v4`, `webapp/src/components/forecast/ForecastV4.tsx`),
worked out by `tradingagents/forecast_v4.py` into `~/.tradingagents/v4/forecast.json` (one swap,
`forecast_v2.publish`), served by `/api/forecast-v4`, `/rules`, `/streaks` and - since Nov 12, 2026, when the
page's Streaks section went and its Rooms section came (see "The picker lab" below; the streaks are still
worked out and served, the page no longer shows them) - `/rooms` (every filter, sort and page
on the server, ten a page, a base margin box that scales every dollar).

* **Walked forward, never looking ahead:** every day at 12:00am UTC from the 1st of the month three
  months before the store's last candle, a rule set (days judged 7/15/30 × win rate any or 50-90% ×
  3/5/10/20+ trades × money rule × TP any / wider than SL × any stop / 1.5% or tighter × timeframe ×
  skill) switches on every
  strategy whose trades that CLOSED before that midnight pass it, and counts the trades they OPEN that
  day at their stored profit. "This month" = the average of the whole months (low to high); a rule set
  with fewer than 3 whole months is thin and sorts after the others on "best worst month first".
  Rule sets that switch on exactly the same strategies are listed once (`same_as`; finding the other
  id opens its twin and says so).
* **Money rules (Nov 11, 2026).** The operator: *"currently you are basing the room strategy according
  to winrate, can you create room strategy on your own? like profitable after x trades, or winrate = x &&
  profitable after x trades ... dont based on winrate, you can use multiple criteria"*, then *"Just
  start"*. `forecast_v4.MONEY_RULES`, judged on the SAME trades as the win rate (closed in the W days
  before the midnight, at least N of them): `made` = they made money in total after every fee; `pf15` =
  their wins paid at least $1.50 for every $1 their losses cost. Each is crossed with every win rate AND
  with "any win rate" (0; a win rate of 0 with no money rule switches on everything, so it is not
  walked, `grid()`). Added in whole ten-thousandths of a dollar (every stored profit has 4 decimals) in
  the walk and in `switched_on`'s SQL, so both add the same integers. A rule with no money rule hashes
  exactly as before: #D7EN8BNV, #RSS7CUKH and #7T3VJU82 keep their ids, and a room can follow a money
  rule by putting `money` in its `v4_rule`. The page filters by it on the server (`money`: none / made /
  pf15). **What it found (store of Nov 11, 2026 8:09pm, minute exits, 12,240 rule sets + 2,448 merged,
  the build still 134 s):** a money rule ALONE does not work: the best with 3 whole months, "made money
  over 5+ trades in its last 7 days", +$6.83 over 213 trades with a −$22.18 month. Added TO a win rate it
  changes almost nothing: #CKVS7G7Z (won 80%+ of 20+ trades in 30 days AND won $1.50 for every $1 lost)
  is first on worst month, +$377.37 over 1,207 trades, 66.1% won, months +22.67 / +148.62 / +170.43 /
  +35.65 so far, worst losing run −$29.99 over 12, beat random on 75 of 80 days (random −$1,262.58);
  its twin without the money rule, #YNSJM39T, +$389.33 over 1,312 with a +$21.79 worst month. 88 cents a
  month apart, out of 12,240 tried: say so beside any money rule recommended.
* **Luck bar:** random picks = the same trades at the average trade every strategy of the same kind
  opened that day; "beat random on A of B days", "could be luck" unless clearly over half (one-sided 95%).
* **Left out:** the backtesting-trading-strategies rows' trades opened before their split (they were
  chosen on them): 461,213 of 7,145,966. **Uncapped:** several strategies on one coin all count (a room
  holds one position per coin). **No reality check, nothing switched on:** no runner can trade a skill
  strategy. **Static:** Backtest v4 is never re-measured; `python -m tradingagents.v4_store build` now
  rebuilds the store AND the forecast (`python -m tradingagents.forecast_v4 build` alone: ~2-5 min).
* **First build (Nov 10, 2026, data to Nov 06, 2026 1:45am UTC):** 3,600 rule sets (+720 merged), 98
  days, 6,076,588 trades opened; 2,787 traded, 390 made money, 151 made money AND beat random by more
  than luck. Best worst month: #7T3VJU82 (1h, won 80%+ of 20+ trades in its last 30 days) +$498.16 over
  1,043 trades, 70.4% won, every month green (Aug +101.86, Sep +132.42, Oct +218.96, Nov so far +44.92),
  random picks −$1,279.79, beat random on 74 of 80 days — checked by a separate re-add from the
  database (Aug: 69 trades, 61 won, +57.28 on #2QZXYWP5 both ways). Streaks: 7,038 winning and 73,804
  losing runs of 3+. That first build's skill trades exited on the candle's close (since Nov 11, 2026
  the daily run settles stops and targets by the minute, see "Skill rooms") and pay the coin's usual
  gap, not each minute's book — so this is a lead to practice, never a reason for real money.
* **A calendar per rule set, and a clicked day's trades (Nov 13, 2026).** The operator: *"when i click
  and id in Best switch-on rules this month currently you are showing months only i want a calendar,
  when i click a day in calendar, show me the trades it made in that day"*. A day is the walk's own:
  12:00am to 12:00am UTC, its trades the ones OPENED that day. `build` files, beside forecast.json, a
  folder `walk-<built_s>` that the forecast names (`walk_dir`; that one and the one before it are kept,
  older ones removed): every rule set's trades, wins and profit on each walked day (`days_*.bin`, one
  row per rule in the forecast's order) and every walked trade, sorted by the day it opened, with the
  numbers the walk judged it by (`n7`..`w30`, the money flags) - raw arrays read by offset, never held
  open, so the next build can remove an old folder. `/api/forecast-v4/rules/{id}/days` serves the boxes
  (they ARE the months' trades, so they add up to them); `/api/forecast-v4/rules/{id}/day?day=` lists
  that day's trades ten a page with the WHOLE day's TOTAL PROFIT, picked by `_takes` - the walk's own
  test over the walk's own filed numbers, held equal to every box of EVERY rule set by
  `tests/test_forecast_v4_calendar.py` (a second copy of the switch-on test cannot drift unseen, and
  the reply says `agrees`). A trade's strategy is named from the Backtest v4 store only while it is
  the store this forecast was built from (each store build numbers strategies afresh); otherwise the
  trades still list and say why they are unnamed. `switched_on` (one SQL read of the store) took over
  two minutes for one day on the real store, which is why a click reads the filed walk instead.
  The panel: the calendar (Auto Trade's `DayCalendar`, told the clicked day by `onPick`) beside the
  months, the day's table under both; every dollar at the base margin box. **It opens as a POP-UP over
  the list, never a table inside the table** (operator, Nov 13, 2026: *"when clicking the id of Best
  switch-on just use a modal instead of showing the table inside the table"*): `RuleRow` is only the
  row, `RuleDetail` the pop-up's content, and the list owns one `Modal`; find by ID opens it by itself,
  and closing it by hand keeps it closed.
* **Cheap coins only — a switch on every rule set (Nov 13, 2026).** The operator asked how to profit
  more from Backtest v4 (*"use superpower on what's the best approach to fix this"*; the pick was handed
  to Claude). The check (store of Nov 12, 2026 7:33pm, judged on each strategy's UNSEEN days): +$0.08 a
  trade before costs, −$1.06 after ($1.14 of costs a trade); coins at $0.25 or less a round trip −$0.22.
  `COST_CAPS = (0.0, 0.25)`: every rule set is also walked skipping strategies whose round trip costs
  more than $0.25 per $100 ($100 x (2 x fee + 2 x slip), the store row's own numbers; an unknown fee or
  gap is never cheap, in the walk (`inf`) and in `switched_on`'s SQL (NULL) alike). An uncapped rule
  hashes and reads as before (#D7EN8BNV, #KK9SRY28, #RSS7CUKH unchanged); a capped one adds
  `|cost=0.25` and the words "only on coins costing $0.25 or less per $100 traded". `v4_picker._rule_of`
  carries `cost_cap` (so a room given a capped rule gets lists without expensive coins), the picker
  lab's kind key holds it, the calendar files carry each strategy's cost (`WALK_FORMAT` 2), and the page
  filters by it on the server ("coin cost"). 24,480 rule sets; the build took 180 s (122 before) and
  forecast.json 59 MB (37). First measure, on the store still priced from ONE book reading: the cheap
  twin earned more a trade in 91% of 6,232 rule sets with 100+ trades both ways (median −$0.31 to
  −$0.17), made money in 9% of them against 2%, a better worst month in 99% of 3,565 - BUT the rule sets
  the rooms follow make their money on EXPENSIVE coins (#KK9SRY28 +$58.16, its cheap twin #PYK4FDVQ
  +$4.13; #CKVS7G7Z +$175.74 against +$6.26). Nothing is forced: the picker chooses by its own test.
  Known simplification: the walk prices every past day with the coin's cost as the nightly run measured
  it. The first fair comparison is the build after the Nov 13, 2026 7:05pm refresh (usual gaps).
  Spec `docs/superpowers/specs/2026-11-13-cheap-coins-switch-design.md`; guard
  `tests/test_forecast_v4_cheap_coins.py` (11).

Guard: `tests/test_forecast_v4.py` (28: on one timeline; no day reads its own closes, months add up,
whole months only, worst run, the chosen skill's split, the luck bar, streaks, paging, ceilings, the
empty answer, the page's columns, boxes and routes; the money rules: dollars not win rate decide, the
$1.50-for-$1 and $0.00 edges exact, the room ids unchanged, `switched_on` equal to the walk for every
money rule, the server-side filter).

## Skill rooms — Forecast v4's three rule sets traded in practice (Nov 10, 2026)

The operator, Nov 10, 2026: *"can you deploy this 3 and remove the existing strategy in my auto
trade"*. Asked whether they wanted practice to trade the skill strategies the way their backtest did,
they answered *"okay es for this - My guess is that you want practice to trade these exactly the way
their backtest did"*, and the played-back design with *"go start use suporpower"*. Spec:
`docs/superpowers/specs/2026-11-10-skill-rooms-design.md`.

* **What it is:** three practice rooms, #D7EN8BNV (last 30 days, won 90%+ of 20+ trades), #RSS7CUKH
  (80%+, stop 1.5% or tighter) and #7T3VJU82 (80%+, 1h only), each the rule set of the same id in
  Forecast v4 (`forecast_v4.rule_id`). Practice money only, $5 x 20x = $100 of coin; **no order is
  ever placed and there is no real-money path.** They are `profiles.BUILTIN` rooms with `follows:
  "v4"` and `v4_rule`: no runner, no watcher, no deploy grid (the arming routes answer 409).
* **One engine, never a second copy.** Backtest v4's own code (`skill_bt.step`, the per-candle half of
  `walk`) is called by the follower, so practice and backtest cannot drift: buy at the signal
  candle's close plus the coin's usual gap, then at each later close the stop, the target, the
  opposite signal. Several strategies may hold one coin (the runner's one-per-coin rule does not apply).
* **The follower** (`tradingagents/v4_follow.py`, the API's `v4-follow` thread, 20 seconds after each
  15-minute close; `pass_once` ITSELF holds `follow.lock`, so a pass run by hand beside the thread
  writes nothing and says so - the writer reads the record once, and two passes at once would write
  every row twice, RCA-2026-11-11-I): for every switched-on strategy it processes EVERY closed
  candle since the last one it handled, in order, so a sleeping PC loses nothing (catch-up).
  It writes the runner's own row shapes into the room's files (strategy `v4_<id>`, $5, 20x), so
  every panel reads them unchanged. **It HOLDS at midnight UTC** until that day's list lands: no
  candle opening at or after 00:00 UTC is processed, so nothing is written and taken back; the rows
  of the hold are filled in at their candle times when the list lands. A switch-on first warms the
  strategy up over the newest candles; a trade the warm-up leaves open is CARRIED (followed to its
  exit so the strategy cannot buy early, not counted, as Forecast v4 did not count it). A strategy
  switched off takes no new trade and finishes the one it holds; an entry it skips that way makes it
  cold, so switched on again it is warmed up afresh. **A trade is closed DELISTED (at its last candle
  read) ONLY when the exchange's own contract list, read successfully, no longer has the coin**
  (final review, Nov 11, 2026): failed candle reads, however many passes running, never close a
  trade - they are named with the count and the follower waits, because the record is append-only
  and a run of "too many requests" answers must never write a false exit. Every exit pays the
  funding settled in its hold from a read made during that pass (`fx.funding_history(max_age_s=)`;
  Gate's half-hour copy is topped up, one page), read back to the shard's own 1d frame start. A
  room whose follower record cannot be read is named on its screens and left untouched (never
  overwritten); a pass that fails for a whole room saves its reason for the screen.
* **The daily chain** (`tradingagents/v4_daily.py`, the `v4-daily` thread; `start_now()` and
  `status()`/`words()`): starts 00:05 UTC every day, `skillbt.yml` on EVERY account's machines (all
  60, `split_coins`, each fork synced first) over a **pinned universe** — the 42 settings of
  technical-analysis + backtesting-frameworks on every coin-timeframe, and exactly the 15,933
  backtesting-trading-strategies picks of Nov 05, 2026 (`research/v4/bt_pinned.json`, never
  re-chosen, so ids never come and go) — then collect, `v4_store build --daily` (the store is
  REPLACED daily, never merged; the Nov 10, 2026 store is kept, and each day's forecast is kept
  gzipped under `forecast-days/`), `forecast_v4.build`, then each room's list.
  **Funding is charged** (rule 9): the shard passes each coin's funding history and `step()` charges
  every settlement inside a hold, in the backtest and in practice alike. **A trade still open at the
  end of a run (`why` END) never counts** as a finished trade, in the rooms or in Forecast v4.
  **One list per UTC day, written ONCE** (a day's list is never rewritten, the follower may have
  traded on it); a day not landed by 06:00 UTC (`GIVE_UP_AT_S`) is given up by name and yesterday's
  list applies, said — except that a store BUILT for the day writes its real lists whenever the build
  ends (up to the LATER of its own deadline and the next midnight), so a good build is exempt from the
  06:00 give-up. An account refusing twice, a green run that measured 0 coins and a share missing
  coins are named and never published. Every step and `start_now()` hold `daily.lock` (a FILE lock,
  so a start typed on the command line and the API's thread see each other); `start_now()` refuses a
  day whose list already exists; a check of yesterday still failing once the next UTC day begins is
  ended and named, never holding the next refresh; `words()` carries the stale/absent coins, refused
  or skipped redos and a failing step to every screen (RCA-2026-11-11-L..N).
  **Agreement is judged by the day a trade CLOSED** (`v4_daily.agreement`): yesterday's practice
  exits against the re-measured backtest's trades of the same strategies, "the same" = strategy,
  side, entry candle, exit candle and reason, with the dollar difference printed beside the count.
* **Costs, since Nov 13, 2026:** every buy and sell is priced from the app's own recorded order book of
  its own minute where one was recorded (see "A skill trade's fill pays the recorded order book" below);
  a fill with no recording - and every trade before Oct 17, 2026 - pays its coin's usual gap, and no
  trade is refused by the runner's cost check. Named on the rooms and Backtest v4, each with the share.
  This is a lead to practice, never a reason for real money.
  **The usual gap is the median of the coin's recorded minutes over 30 days** (`skill_bt.usual_gap`,
  Nov 12, 2026), never one reading of the book as a machine runs - see "A coin's past is priced with
  its USUAL gap" below (RCA-2026-11-12-B).
* **STOPS AND TARGETS ARE SETTLED BY THE MINUTE (Nov 11, 2026).** The operator, asked whether 1-minute
  candles would be more precise (answer: for exits yes - XPIN 1h #LG9NSU4B stopped at 7:28am in
  practice and the 1-hour backtest booked 7:00am): *"okay then change backtest and the practice
  rooms together, so they keep matching each other"*. ONE rule, `skill_bt.step(fine=)`: the signal
  still reads the CLOSED candle and an entry still fills at its close plus the gap, but once a trade is
  open each later candle's minutes are walked in order (`auto_trader.settle_in_minutes`, Backtest v2's
  own rule) and the first minute that touches the stop or target ends it, at that price plus the gap,
  funding charged up to that minute (trade `at`, the minute; `exit_ms` stays the candle). Both barriers
  in one minute = the stop, counted `unclear`. The minutes are `skill_bt.read_fine` (`fx.minutes`: the
  archive, 5-minute bars over its monthly hole, REST's last week), `MINUTE_DAYS` = 120 back from the
  run's UTC midnight (`fine_from_ms`): the daily GitHub run reads them once a coin, a follower warming
  a strategy up at that midnight reads the same stretch, so a candle is settled by the minute on one
  side exactly when it is on the other. A candle the minutes do not cover keeps the close rule and is
  COUNTED (each line's `exits`: minute / candle / unclear; `meta.exits` in the store; the Backtest v4
  page prints it from that data). The follower WAITS for a candle's last minute to be final (up to
  `FINE_WAIT_S` = 10 minutes) rather than decide on the close, and a minutes read that fails holds the
  trade - never decides it on candles. A room's exit row is written at the touch minute (`ts`) with
  its candle beside it (`v4_candle`, the agreement check's key; rows from before it read `ts - bar`).
  Measured on WLFI (Nov 11, 2026, real minutes, all 45 strategies): 30m 385 stops by the close rule,
  505 by the minute, total -$612.20 to -$624.70; 1h 478 to 680 stops, -$768.90 to -$834.50 — the
  close rule was a little optimistic. Not the same as v2's resolution on old days: a minute inside the
  exchange's monthly hole is a 5-minute bar (a stop and target in one such bar = the stop), and a
  candle read days later may be 5-minute where the follower read minutes, so the daily agreement can
  show a rare difference there. Guards: `tests/test_skill_exits_by_the_minute.py`, and the minute
  tests in `tests/test_v4_follow.py`, `test_v4_daily.py`, `test_v4_store_daily.py`,
  `test_v4_daily_shard.py`. The store built Nov 11, 2026 6:22am is close-only until the 7:05pm run.
* **What was switched off:** the watchers of #55D32617, #4FC03172, #B2404C0B, #6B08FF64, #CC94D9FB,
  #99E79CBA, #C7396286, #1D4274C1, #8F0C7926 and #BBE0A361 (`python -m tradingagents.v4_rooms
  retire_others`, one reason line each in the room's deploy history); no slot is disarmed (all held
  0 switched-on rows on Nov 10, 2026, so a slot holding "real" is never touched). **And then OFF,
  tabs and all (Nov 11, 2026 7:35am: *"i said undeploy the old existing rooms / only deploy your 3
  suggested room"*)** — switching their watchers off and leaving the tabs up was the wrong reading
  of "remove the existing strategy": the ten are `retired` (`profiles.OFF_NOV11`), out of
  `PROFILES` and the Main tab's past trades, kept in `BUILTIN` only (0 open trades then). The tabs
  are now the three skill rooms only: asked why #09439DC2 was still there, the operator said
  *"remove 09439DC2"* — it is OFF too (`profiles.MAIN_OFF`, `retired`): no tab, watcher off. Only
  the room goes; its id stays `main` and its folder `~/.tradingagents`, the base every call outside
  a room reads, and it is still printed #09439DC2 (`name_of`, `roomName`).
* **First run (Nov 11, 2026):** the 2:16am attempt was given up at its 1:00am deadline and a PC
  restart cut the next one off, so the first refresh was started by hand at 5:56am
  (`v4_daily.start_now`) and finished at 6:22am: 5,395 coin-timeframes of 1,079 coins, 242,508
  strategies and 7,199,434 trades to Nov 11, 2026 5:45am (ROKU named delisted, 2 new listings not
  added). The Nov 11 UTC lists: #D7EN8BNV 1 (JIO 30m #ZTQYNEN6, 29 of 31), #RSS7CUKH 7, #7T3VJU82 8.
  The follower's first pass (6:45am) filled in from 7:00pm: the first closed trade, WLFI 30m
  #Q75PGNXQ, bought at the 9:00pm close and closed on the opposite signal at the 11:30pm close for
  +0.8555, is the same candle, reason and dollars as the re-measured backtest. Full suite: 7,169
  passed, 30 failed - all 30 fail on the code from before this work too.

Guards: `tests/test_skill_rooms_exist.py`, `tests/test_skill_rooms_screen.py`,
`tests/test_skill_engine_steps.py`, `tests/test_v4_follow.py`, `tests/test_v4_daily.py`,
`tests/test_v4_daily_shard.py`, `tests/test_v4_store_daily.py`, `tests/test_v4_rooms.py`.

## The daily picker — the three skill rooms follow the best rule sets by themselves (Nov 12, 2026)

The operator, Nov 12, 2026: *"can i have a logic to run the best switch-on for this month? for
example logic detected CKVS7G7Z is performing well then what it will do is i will deploy it
automatically in auto trade practice ... then for example in my current deployed switch on
(D7EN8BNV RSS7CUKH 7T3VJU82) it did not performed well, then it will undeploy it ... the goal for
this is that i will not manually search for best switch on and deploy and undeploy what is not
working"*. Asked how it should show and what "performing well" means, they took the recommended
answers: **fixed rooms, rule swapped** and **worst month green + beats random**.

* **Three FIXED slots, never new rooms.** The rooms #D7EN8BNV, #RSS7CUKH and #7T3VJU82 keep their
  ids and folders (the id is now the SLOT); `~/.tradingagents/v4/picker.json` says which rule set
  each follows. `profiles.v4_rule(pid)` reads the picker's rule, else the room's BUILTIN one, so the
  daily lists, the rule words, room stats and the follower all follow it with no second copy. The
  TAB prints the rule followed (`profiles.rule_name`, `#CKVS7G7Z`), the "i" popup and the panel say
  which day it was given and why. A test never reads this PC's file (`PICKER_PATH`, and none under
  pytest).
* **One pass a day, inside the daily chain, BEFORE the day's list** (`v4_daily._pick` →
  `v4_picker.pick`, only when a list is about to be written): it reads Forecast v4's own record, so
  the list is judged by the rules just chosen. A picker that fails is named on the screen
  (`picker_error`) and every room keeps its rule; the day's list is never lost to it. The pass applies
  from the day's list on - a day's list is written ONCE, so a swap is never made in the middle of a day.
* **"Performing well" (`v4_picker.judge`):** at least 100 trades over the days walked, not luck (beat
  random picks by more than chance), at least 3 whole months, every whole month green (`rank`, the worst
  whole month, above 0), money in total, and the month so far not losing - once it holds 20 trades
  (`MONTH_MIN_TRADES`; on the 2nd of a month one loss would switch every room off). Plus PRACTICE: the
  room's own closed practice trades since the rule was given (at least 10, last 30 days) must not be
  losing in total.
* **No churn:** a slot whose rule still passes is NEVER swapped for a better one. A slot that fails takes
  the best passing rule set (best worst month first) that no other slot follows - twins with identical
  results (#CKVS7G7Z and its "technical-analysis" copy #5AUSDZ9L: +$377.37 over 1,207 trades) are one bet -
  and never its own rule back. With none left the slot goes OFF: no tab (`profiles.picker_off` →
  `retired`/`shown()`), an empty list so it opens nothing, a trade it holds finished by the follower, its
  past trades kept in the Main tab (`profiles.history_rooms`). A slot that is off takes a rule set the day
  one passes, and comes back when its own rule passes again.
* **A bell per decision**, `POST /api/v4/picker {"enabled": false}` stops the daily pass (rooms keep
  what they follow now), `GET /api/v4/picker` says what each room follows and the last 20 decisions.
* **PRACTICE ONLY.** A skill room has no runner and no real-money path; the picker only writes which rule
  set the follower reads.
* **Dry run on Nov 12, 2026 (store of Nov 11 7:33pm):** #D7EN8BNV passes, #7T3VJU82 passes, #RSS7CUKH
  fails (the month so far −7.79 over 25 trades) and would be replaced by #TKWY7PTA; the first real pass is
  the 00:05 UTC chain of Nov 13, 2026. Left out by design: the Main tab's "Room" column still prints the
  SLOT's id for trades of every rule the slot has followed (each row's strategy says which).

Guard: `tests/test_v4_picker.py` (22: each check, twins, keep/replace/off/back on, no churn, practice,
month start, the rooms and tab reading it, the chain's order, the screen).

## A coin's past is priced with its USUAL gap, never one reading of the book (MANDATORY — Nov 12, 2026)

Bought the night the picker switched two rooms off (RCA-2026-11-12-B). Until then the skill
backtest's machines looked at each coin's order book ONCE as they ran (about 7:10pm) and charged that
buy-sell gap to every trade the coin ever made: CATL read 0.21% a side on Nov 11, 2026 and 0.86% on
Nov 12, so its trade of Sep 01, 2026 10:00pm was +$1.30 one night and -$0.01 the next, rule set
#CKVS7G7Z's September went from +$148.62 to -$55.56, and the cost of a trade moved by more than $0.25
on 283 of 1,078 coins between two nights.

* **The usual gap is `skill_bt.usual_gap(sym, day_s)`:** the median of the coin's own recorded minutes
  (the costs store, the app's own recorded books laid over the exchange's record through
  `cost_store.with_app_books`) over the `GAP_DAYS` = 30 days before the run's UTC midnight. Every
  machine and every retry of a day reads the same minutes; the next night reads all but one day of
  them again. Checked on the two nights that disagreed: CATL 0.6508% and 0.6558%, SLV 0.0749% and
  0.0745%.
* **`.github/scripts/skill_shard.py:costs` is the one place that may look at the book,** and only for
  a coin with no recorded minute; every line it writes carries `gap` ({"from": "minutes" | "one
  reading", ...}) and `v4_store.build` counts the coins each way in `meta["gaps"]`. A record month that
  cannot be read fails the coin (redone alone), never a gap from half its months.
* **The rule, anywhere a history is measured:** a cost charged to a whole history may not depend on
  the minute the measurement ran. One reading is for the trade being placed now.
* **A result is only as stable as the store under it.** Before trusting a ranking built on a store
  that is re-measured nightly, measure it on two nights' stores; the picker lab keeps every night's
  run for that (`v4_picker_lab.previous`).

Guard: `tests/test_skill_usual_gap.py` (9).

## A skill trade's fill pays the recorded order book of its own minute (MANDATORY — Nov 13, 2026)

The operator, Nov 13, 2026: *"for the best swittch what enhancement would you suggest? and is my logic
correct to create a room that deploys a switch?"*, *"i switch the model to fable 5.2 now analyze and
check the best approach again use superpower"*, then *"build it, use superpower when bulding"*. Spec:
`docs/superpowers/specs/2026-11-13-real-prices-for-skill-trades-design.md`; plan:
`docs/superpowers/plans/2026-11-13-real-prices-for-skill-trades.md`.

**What was found (store of Nov 12, 2026 7:33pm, three read-only checks).** No way of choosing rule sets
carries over: chosen on 3 months and judged on the next, over 7 held-out months (May - Nov 2026), the
best method was in profit 2 of 5 and a rule set's rank carried over at about +0.04. The edge before
costs of VWAP reversion (what every leading rule set switches on) exists only on thin coins: +$0.25 to
+$0.30 a trade over all coins, about $0.00 on coins costing $0.25 or less. And the five room rule sets'
707 trades of Oct 17 - Nov 12, 2026 that have a recorded book at their own minute read **+$131 as the
backtest measured them and -$1,125 at that book** (#KK9SRY28: 305 trades, +$92 against -$488). The
engine priced a fill at the candle's last price plus the coin's usual gap; a reversion strategy buys
when that last price was a seller hitting the bid, and that price cannot be bought. Practice had the
same error, because a skill room is the engine stepping in real time, not a fill against the book: its
20 closed trades with a recorded book, -$4.99 in practice and -$12.20 at the real book. So the room
idea is sound; the price was wrong, and every "best switch" found before this was chosen by that error.

* **ONE RULE, `skill_bt.step(book=)`**, for the nightly backtest and the rooms' follower. A `skill_bt.Book`
  holds a coin's readings and answers what $100 really got at a minute: a BUY pays the middle x (1 + the
  walk up the asks), a SELL gets the middle / (1 + the walk down the bids) - the reading's own
  definition of its walk (`book_history._sample`). An entry and a close-priced exit take that price
  WHOLE, at the candle's close; a stop or target settled by the minute keeps its barrier and pays that
  minute's walk; **a stop the price had already jumped past fills from where the price was** (never from
  a barrier it could not get; Backtest v3's rule), a target keeps its barrier.
* **Only the app's OWN reading of the fill's OWN minute is a price** (`source` app, not `exhausted`, a
  real bid under a real ask, **and a $100 walk of at most `skill_bt.MAX_WALK` = 25% of the middle**):
  never the exchange's published books, which hold offers no API order can
  take (RCA-2026-10-16-A), and never a neighbouring minute. THE 25% (RCA-2026-11-17-A): on Nov 5 - 8,
  2026 the recorder saw 4,811 readings on thin stock tokens (TWUMC, NANYA, YAGEO ...) whose $100 walk was
  25% to 4,444,000,000% of the middle; they passed every structural test and one booked -$675,994,617 on
  a single $100 trade, and corrupted the "random picks" bar of 3,770 rule sets for four nights. A reading
  past it is no price (the fill pays the usual gap, estimated; `Book.too_wide` counts them) and the store
  counts every real-priced trade below -$150 (`meta.real.implausible`, a WARNING in the build). **On the
  first real data of any new money figure, read its WORST row (`MIN(pnl)`), not only its mean.** So real prices begin **Oct 17, 2026**
  (`skill_bt.REAL_FROM_S`, the first whole day the app recorded) and reach back no further than the
  minutes do (`MINUTE_DAYS`). The recorder runs on this PC: a minute it did not record is not a price.
* **No reading: the price of before, and the trade SAYS so.** Each trade carries `real` - how many of
  its two fills were real: 2 real, 1 part, 0 estimated. A trade is never dropped for it and an estimate
  is never passed off as real. "Real-priced", in every count, means 2. With `book=None` every line of
  the engine is byte for byte the rule of before (no new key anywhere).
* **A stop and a target are measured from the price really paid**, so real prices change some trades,
  not only their dollars.
* **The nightly run** (`skill_shard`, daily set) reads each coin's readings once over the stretch the
  minutes are read, PUBLISHED days only (`skill_bt.read_book`, `app_books.book_for`), so every machine
  and the PC price a strategy from the same readings. It reads STRICTLY (`strict=True`,
  `app_books.unread`): a machine that could not read the list of published days, or could not download
  a published day, FAILS the coin (redone alone) - never a coin priced by the usual gap because its
  readings did not arrive (final review: a machine with every download failing read 0 readings and
  raised nothing). A coin-day that was never recorded (404) is not a failure. A trade it writes is always seven items
  (`[.., the minute it ended in or None, its mark]`). **The dispatch waits for yesterday's readings to
  go up** (`v4_daily._books_ready`): the chain is due at 00:05 UTC, the recorder uploads from 00:20 UTC,
  so it waits at most 30 minutes past that (00:50 UTC), then goes on and every screen says yesterday
  was not published (the next night prices it). No wait on a PC that records nothing or for a day the
  recorder was off. The rooms' lists therefore land about 20 minutes later than before.
* **Fills at the 00:00 UTC close are real one night late**: their reading (00:00:03) is in the new
  day's recording, which goes up an hour after the run. So the daily agreement check also checks the
  day before yesterday once more (`rechecked_s` in that day's file).
* **The follower** (`v4_follow`) reads this PC's recording as it stands (`_books_default`,
  `published_only=False`, NEVER a download), in the warm-up and on every candle. The recorder writes
  every five minutes and a pass runs 20 s after a close, so a fill whose reading is not on disk yet
  WAITS (`skill_bt.BookNotYet`: no row, no state moved, `waiting` counts it) and another pass runs
  `RETRY_AFTER_S` (6 minutes) later - and, if it still waits, a last one 6 minutes after that, which is
  the one that writes the estimate; after `BOOK_WAIT_S` (10 minutes) with none - or at once when
  nothing is on its way (an old candle, the recorder not running) - the fill pays the usual gap, the
  row says so (`real`) and the room counts it (`fills`). A trade open before this keeps its entry.
* **The store** (`v4_store`): `trade.real`, `strat.real_trades / real_wins / real_profit`, and
  `meta.real` (of the finished trades: real and part, over everything and over the last 30 days by the
  day a trade closed). A line from a machine still on the old code, and a mark that is not 0, 1 or 2,
  are filed as estimated. A store from before the mark reads every trade as estimated.
* **Forecast v4**: each rule set also carries `real_trades`, `real_wins`, `real_profit`,
  `real_per_trade` - blank (None), never $0.00, when it has none - shown as the column "at real
  prices", sortable (`real_profit`, `real_per_trade`; a rule set with none sorts last) and filterable
  ("made money at real prices", `real_made`). The walk says what share of its trades have a real price.
* **NOT changed, on purpose:** the rule sets' own test, the list's default order and the picker read the
  store's dollars as they are - real where a fill was recorded, the estimate where it was not
  (everything before Oct 17, 2026, and about a fifth of the trades since). The estimate is what
  flattered the leaders, so until three whole months are recorded (Feb 2027) "best worst month" still
  rests partly on it: **the "at real prices" column is the truthful figure - quote it, with its trade
  count, beside any rule set recommended.** Whether a rule set should count only real-priced trades is
  decided after a week of real numbers. The picker is not paused: it may switch the last room off, and
  a room with no tab is the truthful state until a rule set makes money at real prices. The runner's
  entry checks (cost check, "the price ran away", closed market) are still not part of the skill engine.
* **Checked on real data before it shipped (Nov 13, 2026):** CATL 1h, the 42 settings, trades opened
  since Oct 17, 2026 - 618 trades (499 real-priced, 45 part, 74 estimated); 1,043 fills re-priced by a
  separate lookup of the recording, 0 differences; -$933.65 at the usual gap, -$1,076.49 at the
  recorded book. The Nov 11, 2026 7:00am buy (last price 49.34, bid 48.97, ask 49.23) fills at 49.88
  and closes on its signal at 49.79: -$0.33.

Guards: `tests/test_skill_real_prices.py` (30), and the real-price tests in `tests/test_v4_follow.py`
(a room and the engine, given the same candles, minutes and readings, write the same trade to the
cent), `tests/test_v4_daily.py`, `tests/test_v4_daily_shard.py`, `tests/test_backtest_v4_store.py`,
`tests/test_forecast_v4.py`, `tests/test_backtest_v4_tab.py`, `tests/test_skill_rooms_screen.py`.

## The picker lab — twenty picker rules, walked forward (Nov 12, 2026)

The operator, Nov 12, 2026: *"Can you create mo picker rule? As of now this is your only criteria? Could you
give me 20 picker rule then do a backtest to see which of them is most profitable and highest winrate /
Because low winrate does not mean its not profitable"*.

* **What a picker rule is:** the test a rule set must pass to be given to a room, the order the passing
  ones are taken in, and when a room drops the one it follows. `tradingagents/v4_picker_lab.py` `RULES`
  holds twenty (ids hashed from the rule, `rule_id`); the first is the live picker's own test -
  `v4_picker.judge` is CALLED, never copied - and the second is that test without its 3-month wait.
  `python -m tradingagents.v4_picker_lab run` measures them and writes the page
  (`<v4 home>/picker-lab/`: `lab.json`, `trades.pkl`, `page/index.html`, and one kept run a store day
  in `runs/`); `page` rebuilds the page; `show` prints the table.
* **No looking ahead, one engine.** A pick for a day is made at its 12:00am UTC from trades that CLOSED
  before it; what the three rooms then make is every trade their rule sets' strategies OPENED that day.
  Which trades a rule set takes is Forecast v4's own walk, read through `forecast_v4._walk(visit=)`
  (it changes nothing the walk writes); the luck test is `forecast_v4.could_be_luck`, one function for
  the forecast and the lab; a trade's side, exit kind and exit minute come from
  `forecast_v4._load(extra=True)`, the same single read. The lab stops if its sums are not the
  forecast's, or if the trades it reads back are not the ones its day-by-day totals counted.
* **The same days for every rule, and more than one first pick.** The first pick is 31 days into the
  walk; a store that ends on the stroke of midnight has no empty last day. A rule that holds what it
  picked on day one is judged on ONE decision, so every rule is also started afresh every 7 days
  (`start_days`) and the page prints how many starts made money - "Most money a trade" looked second
  best on one night's store and made money from only 4 of its 9 starts.
* **Two luck bars beside every result:** random strategies (the same number of trades at the average
  trade of the same kind that day), and 200 random pickers drawing blindly - among any rule set that
  trades, and among only those that made money over their last 30 days (the bar a rule's ORDER must
  beat).
* **It reads a private copy of the store** (`picker-lab/cache/rows-copy.db`, on the store's drive, one
  file replaced by each run) and refuses to copy while the daily refresh is collecting or building: a
  reader holding the live file when the refresh swaps it in fails that swap on Windows and the refresh
  builds the whole store again (NEVER HAPPENED YET, `refresh_in_the_way`).
* **The page** (`v4_picker_lab_page`, the standard kit): every row carries all its trades; figures are
  worked out in the page from them, so the margin box rescales every dollar and "last N days" re-adds
  each row from the trades OPENED in the window (the picker is not started again, said on the page);
  refused when a row's trades are not the ones measured. Above everything it says how the store priced
  each coin's gap and prints the kept run of the night before beside tonight's.
* **THE ROOMS SECTION OF FORECAST V4 (operator, Nov 12, 2026):** *"in v4 just remove the streak section,
  then create a section 'room' where you will list all the room that is earning this month take note i
  want to see necessary filter on this, like dates, or winrate etc. if i adjust the date filter i should,
  the winrate should adjust asw well / if i click the room, i want to see what switch-on has been deployed
  and undeployed per day"* - and, asked what a room is, **each tested picker rule is one room** (plus the
  rooms with no picker). `tradingagents/v4_picker_rooms.py` reads the lab's newest run and answers
  `/api/forecast-v4/rooms` (the list) and `/api/forecast-v4/rooms/{id}` (one room's days), everything
  on the server: the window is the picker's own UTC days (`days` = last N, or `date_from` / `date_to`,
  default this month, cut to the days measured and said); a room's figures are the trades it OPENED
  in the window, so profit, trades, wins, losses and win rate are the window's own; the floors (win
  rate, trades, profit at the base margin, "made money in these days") are applied to those figures,
  then sorted and paged ten a page; find by id overrides the floors and keeps the days; an empty list
  names what was examined. The page opens on this month with "made money in these days" ticked. A
  room's log is day by day, newest first: the switch-ons it DEPLOYED (running today, not yesterday; its
  first day deploys its first picks), UNDEPLOYED (running yesterday, not today), what kept running and
  what the day's trades made - only days with a change, or every day. A run from before the lab kept
  each room's days (`VERSION` < 2) is not shown: the section says to measure again.
* **MEASURED AGAIN EVERY NIGHT, BY ITSELF** (`v4_picker_lab.tick`, the site's `picker-lab` thread): a run
  starts, in its own process with no window (`start_run` -> `nightly`, output in `picker-lab/run.log`),
  once the live store is newer than the newest run AND the daily refresh is finished with it (`due`).
  One run at a time by a run LOCK, never a pid; its start, end and any failure are in
  `picker-lab/status.json` and on the section ("the last nightly measure did not finish - ..."); a run
  that started and never ended while nothing holds the lock is said to have died; a failed run is tried
  again an hour later (`RETRY_S`), never every tick; never from a test.
* **Not in the test:** the live picker's practice check (no practice record exists for past days); each
  room is its own account. NOTHING is switched: the live picker still runs its own test until the
  operator names a rule.
* **First runs, two nights, two answers** (https://claude.ai/artifact/9BwVguAn9WL8dkMaqcdMiW; 73 days
  from Aug 31, 2026 8:00pm, 12,240 rule sets, 3 rooms, $5 x 20x). On the store to Nov 11, 2026 7:00pm
  12 of the 20 made money (most: #UJ4MCMM5 +2,796.43, all of it in November; #935DAZVL +954.74;
  #DSYBGJ67 +885.53 with 65.7% won); on the store to Nov 12, 2026 7:00pm ONE did (#64MVRAVZ "Wins 70%+
  and makes money" +195.07 over 1,010 trades, 62.1% won; #DSYBGJ67 -476.57). The stores differ by the
  one-reading gap above, so neither night is the answer. What both nights agree on: #64MVRAVZ made
  money (+494.03, +195.07); the rooms with no picker made money (+395.44, +125.22) with the highest
  win rate (68.3%, 66.6%); every rule that chases recent total money lost (#BKL8Y74D -10,843.12 and
  -17,344.09, #AC44FNMN -29,149.20 and -37,917.10, #2HZEW2V8 -40,541.36 and -49,658.07); and the
  operator's own point, tested as #YP34WQ5B (wins under half its trades, still in profit) and #65ZRPXEJ
  (average win 2x the average loss), lost both nights (-11,375.36 / -17,344.09 and -11,860.37 /
  -17,344.09): the rule sets that fit were trend-followers that gave it back the next month. Blind
  pickers lost too (among rule sets in profit a middle -1,106.80, 7 of 200 in profit). **Run it again
  on a store priced with the usual gap (from the refresh of Nov 13, 2026) before naming a rule.**

Guard: `tests/test_v4_picker_rooms.py` (21: the window, figures that are the window's own, every floor on
the server, ten a page, find by id, the margin, the empty list, a room's days, the nightly run's rules,
the page's columns and boxes) and `tests/test_v4_picker_lab.py` (40: the twenty rules and their ids, the live test called not
copied, every pick decision, no look-ahead - a changed future changes no earlier pick -, sums equal to
Forecast v4's, trades read back equal to the totals, the start days, the luck shelves, the copy guard,
the kept runs and the night before, and the page's own script run under node against the run's
figures).

## Strategies for every coin and every timeframe (MANDATORY — Nov 05, 2026)

The operator, Nov 05, 2026: *"use all my existing data from v2 , v3 and
generate me the best strateigioes for all coins for all time frame / make i
rule for this becaues i keep on repeating to generate a strategy for all coins
all time frame example: bitcoin / 15m time frame - generate multiple
strategies / 30m ... / 1hr ... / 4hr ... / 1 day timeframe - generate multiple
strategies"*.

**Whenever they ask for strategies — "best strategy", "generate strategies",
"what should I run" — the answer is ALWAYS every coin x every timeframe
(15m, 30m, 1h, 4h, 1d) x SEVERAL strategies per coin-timeframe.** Never one
coin, never one timeframe, never one winner, unless they name one.

* **From the stores already measured, first:** Backtest v2's list
  (`stores.V2.rows_db`, all five timeframes, 30 days with the newest 15 inside
  each row) and Backtest v3's per-coin verdicts (1h/4h/1d, each year's 90
  unseen days, kept in `verdicts-per-coin/`). A new grid only when they ask.
* **Chosen on days it is then checked against — never on all of them.** A v2
  pick is chosen on its OLDER 15 days (its 30 less its `t15`/`w15`/`p15`) and
  every pick shows what it did on the newest 15, beside the pair's AVERAGE row
  over the same days (the luck bar). A v3 pick is its year's per-coin verdict,
  beside its own 200 random runs, and a group profitable in BOTH years says
  so.
* **Say whether choosing works at all, with the number, every time.** Measured
  Nov 05, 2026 over 12,527,659 v2 rows on 5,114 coin-timeframes: 8 ways of
  choosing on the older 15 days were tried and EVERY one lost money over the
  newest 15; the least bad was the lowest trading cost against the target
  (`acs.RANK`; 15m −$0.171, 30m −$0.187, 1h −$0.188, 4h −$0.202 a trade,
  against −$0.232, −$0.254, −$0.273, −$0.215 for an average row). v3: 122 coin
  x idea groups profitable in both 2025 and 2026 where luck alone gives about
  4 (understated for 4h: its random runs trade less).
* **Every coin-timeframe gets several, never none.** `acs.candidates` sends up
  to 5 per pair (the ones that made money on the older 15 days first, then the
  next by the same rank, flagged "lost on the older days") and the page shows
  the first 3 that came back; a pair still short is named with why.
* **The three skills are RUN, not only read** (operator: *"use these skills
  technical-analysis, backtesting-trading-strategies, backtesting-framework"*).
  `tradingagents/skill_bt.py` runs the backtesting-trading-strategies skill's
  OWN eight strategies (copied, MIT, `tradingagents/vendor/btstrat`) x 3
  settings x 2 stops on every coin x timeframe on GitHub (`skillbt.yml`,
  `python -m tradingagents.acs dispatch --skill`, then `collect --skill`),
  each chosen on the older 70% of the candles and judged on the newest 30%
  (backtesting-frameworks' walk-forward), a stop on every trade and 10+ older
  trades (technical-analysis). Its signals are computed over a trailing window
  and are tested equal to the skill's whole-history signals. Every row of the
  page then carries the skills' 7 checks — 30+ trades, a stop on every trade,
  money on days it was not chosen on, a win at least a loss, profit factor
  1.2+, 80%+ of 200 Monte Carlo draws in profit, the coin's next bigger
  timeframe also in profit — as "Checks passed (of 7)" with a filter, beside
  Sharpe, Sortino and max drawdown, all worked out from the row's trades.
  **The other two skills MAKE strategies too** (`tradingagents/skill_ta.py`,
  Nov 05, 2026, after "the two skills only graded"): technical-analysis'
  own setups from its `references/patterns.md` — Wyckoff spring/upthrust (its
  `detect_spring`, tested equal), RSI divergence with a structure break,
  market structure break, VWAP band fade, ADX+volume filtered average cross,
  pullback to the average, each with a target at 2x its stop — and
  backtesting-frameworks' `momentum_signal` (tested equal), x 3 settings x 2
  stops = 42 a coin-timeframe, through the same `skill_bt.pair`
  (`skillbt.yml` `set=ta`, `acs dispatch --skill --set ta`, `acs collect
  --skill --set ta` → `skillta.json`). Left out, named: Fibonacci confluence
  and the volume-profile value area (no stated entry rule). Guard:
  `tests/test_skill_ta.py`.
  **A row is judged by the clock it was chosen by** (RCA-2026-11-05-F): a
  skill row by the trades that OPENED after its split, a v2 row by the trades
  that CLOSED in its last 15 days (`isNew` in the page).
* **The tool:** `python -m tradingagents.acs pick` (writes
  `research/acs/plan.json` — commit and push it), `dispatch` (acs.yml on
  every account rebuilds each pick's trades like a Backtest v2 row,
  `.github/scripts/acs_shard.py`), `collect`, `page` (the artifact, kit
  A-H, every row opening its trades). Guard: `tests/test_acs.py`,
  `tests/test_acs_page.py`.
* **First run (Nov 05, 2026):** https://claude.ai/artifact/1CkQKpamRnvEqXQqp3vn4c
  (version 4) — 36,963 strategies on 1,078 coins and 5,318 coin-timeframes
  (5,302 with 3 or more): 12,985 v2 strategies with GitHub's re-measured
  trades, 15,933 from the skill run (5,385 of 5,395 coin-timeframes measured;
  the 10 left have no daily candle on the exchange, and 69 have fewer candles
  than any of the skill's strategies needs — all named), 5,556 v3 2026 and
  2,489 v3 2025. 548 pass all 7 checks. On the days they were not chosen on
  the v2 strategies made −$0.36 a trade (an average row −$0.43) and the
  skill's −$1.10 (an average setting −$1.37; −$0.89 until RCA-2026-11-05-F):
  choosing beats the average setting, and still loses after fees.
  **Version 6 (Nov 05, 2026 7:00pm), 52,820 strategies:** + 15,857 from the
  technical-analysis and backtesting-frameworks run (run 42131947740 and its
  two siblings, 12 minutes on 60 machines, 5,390 coin-timeframes, the same 10
  with no daily candle named): −$125,994.81 over 115,383 unseen trades
  (−$1.09 a trade, an average setting −$1.32), 4,571 of 14,254 in profit; by
  setup the least bad was the pullback to the average (−$0.55 a trade), the
  worst the filtered average cross (−$1.79).
  **EVERY one of them, not the best 3** (operator, Nov 05, 2026: *"i dont
  want top 3 show me all 226,380"*): https://claude.ai/artifact/8egaYi4Abxb9BgXDFZcQ8w
  — all 226,380 (42 on each of 5,390 coin-timeframes, the 10 with one daily
  candle named), every trade (6.4 million), one timeframe loaded at a time
  from its own data file (`acs dispatch --skill --set ta_all`, `acs collect
  --skill --set ta_all`, `acs_page.write_split()`; a data file never starts
  with "_", the artifact service refuses it). On the unseen newest 30%:
  −$2,463,746.13 over 2,039,703 trades (−$1.21 a trade), 53,329 of 188,683
  that traded made money.
* **One BEST per coin-timeframe, chosen on older days only** (page version 5):
  the row passing the most of the skills' checks on its OLDER trades, then the
  most money a trade there — never on the days it is then judged on (a first
  draft ranked by unseen profit, which would have made BEST look better than it
  is). Version 6: 5,324 BEST, one for each coin-timeframe; on their unseen
  days they made −$37,087.77 over 38,219 trades (−$0.97 a trade), 1,532 of
  4,924 in profit (version 5 said −$0.67 over 54,238 - inflated by
  RCA-2026-11-05-F).
  Say that number beside the word "best", every time.
* **THE ONE RULE THAT HELD FORWARD (Nov 05, 2026) — "forward-tested":** a v3
  strategy PROFITABLE on 2025's unseen days AND whose setting 2026's own older
  days chose again (both known before 2026's unseen days began), judged on
  2026's unseen days: 119 distinct trade lists on 67 coins, +$589.78 over
  2,684 trades (+$0.22 a trade), 75 in profit, against +$171.98 for their
  random runs; per coin +$3.86 over random, 90% range +$1.21 to +$6.50, ahead
  on 46 of 67 — the confluence research's bar (the range's low end above zero
  over 10+ coins), passed. Almost all trend on 4h (MOVR, MAGIC, THETA, RUNE,
  KAS, ORCA). Four variants were tried before it (picked in 2025 alone:
  −$0.165 a trade, ≈ random), so it is one year's forward evidence, not proof:
  practice before real money. The page's "FORWARD-TESTED" filter shows them.
* **AND THEY ARE FOLLOWED FROM TODAY (operator, Nov 05, 2026: *"go"*).** The
  practice runner trades v2 rows only (no v3 waiting order, trailing stop or
  forced exit), so `tradingagents/v3_forward.py` follows them with no second
  set of rules: once an hour, 10 minutes past (the API supervisor's
  `v3-forward` thread, under `forward.lock`), every strategy on
  `research/v3/forward.json` (148 rows = 119 trade lists, 67 coins, all 4h,
  made Nov 05, 2026) is walked to NOW by `v3_page.run_family` - the
  research's own engine, $5 risk, every cost, `plan-all.json` with BTC's mood
  worked out again from today's daily candles - and only trades OPENED after
  the list was made count; one still open is shown open, a coin that fails is
  retried alone and named, keeping the last pass's trades marked stale. It
  places no order. Backtest v3 tab → "Forward test" (`/api/v3/forward`,
  `V3Forward.tsx`); `python -m tradingagents.v3_forward pass|status`. Guard:
  `tests/test_v3_forward.py`.


## Auto trade v3 — the practice room for Backtest v3 (Dec 14, 2026)

The operator, Dec 14, 2026: *"can you cratea for backtest v3, create a new tab called Auto trade v3
use superpower"*, asked after *"does backtest, v3 and v4 has room strategy? what i mean is a criteria
to promoet and demote a certain strategy"* (v3 had none; v4's picker and the v2 watcher do). Spec:
`docs/superpowers/specs/2026-12-14-auto-trade-v3-design.md`; plan:
`docs/superpowers/plans/2026-12-14-auto-trade-v3.md`.

* **What it is:** Auto Trade -> "Auto trade v3" (`/trade-v3`), `tradingagents/v3_room.py`. A PRACTICE
  room: a daily pass switches Backtest v3 trend strategies ON and OFF by written rules, and every hour
  a follower walks the ones that are ON with the research's own engine (`v3_forward.follow`, $5 risk,
  every cost). **No order is ever placed and there is no real-money path** (a test refuses any order
  name in the module's source).
* **The rules live in constants, and the screen's words are printed from them** (`rules_words()`):
  switch ON when, over the last `WINDOW_DAYS` = 180, a strategy closed at least `MIN_TRADES` = 30 trades,
  made money after every cost, made money in at least two thirds of its whole calendar months, beat its
  random-entry runs (at most `LUCK_PROMOTE` = 10% of `LUCK_RUNS` = 100 made as much — the research's own
  bar, `v3_page.random_bar` over `v3_measure._random_runs`, never a copy) and its coin's usual one-side
  gap is at most `GAP_PROMOTE` = 5 basis points. Switch OFF when its last 30 days lose over 10+ trades,
  or its newest whole month loses, or more than 30% of the random runs made as much, or the gap passes
  8 basis points. At most `MAX_ON` = 20, best profit a trade first, one per coin; a switched-off one
  waits `COOLDOWN_S` = 14 days. Candidates: crypto coins whose gap in the research record is at most
  5 basis points x four combinations (v3_trend n20/n50 on 4h/1d, filter btc_mood).
* **One pass a day** (`run_day`, from 00:20 UTC, at once after a missed day and then in ONE pass, never
  one per missed day): every ON strategy re-judged, the first pass scores every candidate, later passes
  one seventh a day (a switched-off one is checked the day it may return). **A walk that fails is named
  and never demotes anything**; an unreadable record stops the pass and is left byte for byte
  (`RoomUnreadable`, never overwritten). State: `<v3 home>/room/state.json`, follower:
  `room/follow.json`, both written whole through `forecast_v2.publish`; `room.lock` is a file lock.
* **A switched-off strategy's open trade is finished, a new one is not counted**
  (`v3_forward.follow(until_ms=)`); a strategy with nothing open leaves the follower.
* **An empty room names what was examined** (`empty_words`: "This week N of M candidates were scored
  and none passed"), never "no strategy exists" — the scored count is a rotation, not the market.
* **Every list is paged and filtered on the server** (`/api/v3/room/trades`, `/decisions`, ten a page;
  `total_profit` over every MATCHED closed trade, open ones shown and never counted); the risk box
  rescales every dollar from the $5 measured. Routes: `/api/v3/room`, `/trades`, `/decisions`,
  `POST /switch`. The supervisor thread is `v3-room` (never under pytest).
* **Restart the back end after changing it**, and note the first pass walks ~160 coins x 4
  combinations with 100 random runs each: expect it to take a long while on a spinning disk.
* **Not decided (my calls, in the spec):** "a whole month lost" = the newest whole calendar month;
  one ON per coin; green share rounded up (4 of 5 months, not 3).

Guards: `tests/test_v3_page_prepare.py` (the tab's output unchanged by the split, golden file),
`tests/test_v3_room_rules.py`, `tests/test_v3_room_pass.py`, `tests/test_v3_room_follow.py`,
`tests/test_v3_room_api.py`, `tests/test_auto_trade_v3_tab.py`.

## Room combinations for Backtest v3 (Dec 14, 2026)

The operator, Dec 14, 2026: *"in backtest, what I want is to see the different combination of
room strategy for V3, so I know their win rate for a specific time if I filter it. For example, I
filter it for past 7 days. What's the win rate for this specific room? So I can compare all of
them"*, then *"Just follow my requirement"* (no further questions: every call below is mine).

* **What it is:** Backtest v3 -> "Room combinations" (`V3RoomLab.tsx`,
  `tradingagents/v3_room_lab.py`). Every version of the Auto trade v3 room's rules - judged on 90
  or 180 days x 10/20/30 trades x win floor none/50%/60% x made money x green months x beats
  random buys x the live room's switch-offs or "off when it fails" x 10 or 20 on x 4h/1d/both =
  1,728 versions, the live room's own rules one of them (`is_live`) - replayed day by day.
* **Built once a UTC day from 01:00 in its own process** (`v3-room-lab` thread -> `tick` ->
  `nightly`, run lock, `room-lab/status.json` with progress, a failure retried an hour later):
  each of the live room's 652 candidates is walked ONCE over 365 days by the research's own
  engine ($5 risk, every cost); "beats random buys" is checked at each month start on the 90 and
  180 days before it with 20 runs (`v3_page.slice_prep` + `random_bar`), kept in `luck.json` and
  never walked twice. Measured on BTC 4h: 27 s with its 12 checks; the first build ~1.5-2 h.
* **No look-ahead:** each 12:00am UTC a version judges on trades CLOSED by that midnight, drops
  what its switch-off rules drop (14 days before it may come back), switches on the best by
  profit a trade, one per coin, up to its limit; its trades are those OPENED while on.
* **Filtered where the data is** (`/api/v3/room-lab`, `/trades`, `/status`): last N days or two
  dates re-add every version from its trades that CLOSED in them; win rate, wins, losses, profit,
  worst losing run and green months are the window's own; floors, sort and ten a page on the
  server; the risk box scales every dollar and the dollar floors; versions with identical trades
  are one row (`same_as`); an empty list names what was checked.
* **Said on the page:** candidates are today's cheap coins; luck is monthly with 20 runs, no gap
  switch-off; every candidate judged daily (the live room rotates a seventh); one continuous walk
  per strategy; no fixed TP/SL % (trailing stop / average), so those boxes cannot cut.

Guards: `tests/test_v3_room_lab.py` (26), the slice tests in `tests/test_v3_page_prepare.py`.

## Every room version in practice — Auto trade v3 (Dec 14, 2026)

The operator, Dec 14, 2026: *"can you deploy all of them in auto trade v3 so that we can test how
much profit will it produce for each of the room strategy?"* — asked after being told that picking
the best version on past months lost money (the best-so-far version each month: −$1.90 over Aug -
Dec 14, 2026, the live rules +$297.90 over the same months).

* **What it is:** Auto trade v3 → "Every room version, in practice" (`V3RoomVersions.tsx`,
  `tradingagents/v3_room_forward.py`). All 1,728 versions of the room's rules switched on at one
  moment, `since_ms` = **Dec 14, 2026 6:05pm** (`python -m tradingagents.v3_room_forward deploy`,
  once; it refuses a second time), each holding the strategies its replay held then. Practice
  only: nothing places an order.
* **A forward record, never a look back.** Each night after the room comparison build
  (`v3_room_lab.nightly` → `after_build`), every version takes each NEW 12:00am UTC from the state
  it holds through the replay's own day loop (`v3_room_lab.advance`, shared; the replay was checked
  identical to the stored build after the split) - nothing decided before is decided again. A
  version's trades are those its strategies OPENED after `since_ms` while it held them, from the
  build's own walks; a closed trade is written once (add-only, `trades`), never changed or removed,
  and a later night's walk that lands it at another minute is the same trade, never a second
  (one trade at a time per strategy). Open trades are shown apart and never counted.
* **A strategy the build could not measure is HELD** (keeps its coin and its place, named on the
  page), never switched off - a walk that fails never demotes anything (v3_room's rule).
* **A failure here never fails the build** (`status.json` `forward_error`, said on the page); an
  unreadable `forward.json` is never written over (`ForwardUnreadable`).
* **The page:** versions holding exactly the same strategies are one row (350 at the switch-on);
  last N days / two dates re-add each version from its trades that CLOSED in them; floors, sort and
  ten a page on the server; risk box scales every dollar; find by ID opens the log (TOTAL PROFIT,
  open trades apart). **The live rules' row is this test's copy, never the room**: at the
  switch-on it held 7 of the real room's 20 strategies (monthly luck with 20 runs and daily
  judging here), and the page prints that overlap.

Guards: `tests/test_v3_room_forward.py` (20).

## Auto trade v3 watches its open trades on the LIVE price (MANDATORY — Dec 15, 2026)

The operator, Dec 15, 2026: *"i want a live websocket instead refreshing every hour, i might get
liquidated with your strategy remember t his i've been saying this million times"* (the same ask
as Sep 14, 2026's "demo and live to be realtime ... websocket"). **Every room, follower or forward
test watches its open trades on the live exchange price from its first commit - never only an
hourly or per-candle refresh.**

* `tradingagents/v3_room_live.py`, the API's `v3-room-live` thread: ONE `live_price.PriceFeed`
  subscribed to the coins the room holds a trade on. Every 2 s each open trade's new ticks are
  walked against the stop it holds (`walk_ticks`: checked first, then a trail moves behind the
  tick, never loosened - `v3_rules.trail_walk`'s order).
* **A touch is a TRIGGER, never the decision** (the runner's rule): once the touched minute has
  closed (`SETTLE_S` = 75 s) the follower runs at once and the engine, over that minute, books the
  exit. A candle close of a followed timeframe starts it `CLOSE_SETTLE_S` (90 s) later. The hourly
  pass still runs; the watcher only makes it come sooner.
* The engine's still-open trade carries `stop_now` and `trail_dist` (`v3_engine._trade`, kept by
  `v3_page._tally` and `v3_forward._slim` for END trades only), so the watcher starts from the
  stop the walk carried.
* `<room>/live.json` → `GET /api/v3/room/live` → the "Live" panel on Auto trade v3: price now,
  stop now, distance to it, liquidation price (`entry x (1 - side x (1/leverage - maintenance
  rate))`, the contract's own rate; unknown is said, never 0), distance to it, profit now (the
  walk's own figure with every cost, moved to this price). A down feed is said and shows no price;
  a watcher that stopped writing for 30 s reads as stopped.
* Practice only: no order, no key. The "every room version" forward record (1,728 versions) is
  still nightly.

Guard: `tests/test_v3_room_live.py` (12).
