# Auto trade v3 — a practice room for Backtest v3 with promote and demote rules (Dec 14, 2026)

The operator, Dec 14, 2026: *"does backtest, v3 and v4 has room strategy? what i mean is a criteria to promote and
demote a certain strategy"*, then *"can you cratea for backtest v3, create a new tab called Auto trade v3 use
superpower"*, and *"yes"* to the short design below (approved in chat before this file was written).

## Why

Backtest v2 has the watcher and Backtest v4 has the daily picker; Backtest v3 has only a one-time proof and a fixed
live list (`v3_forward`, 148 strategies, never added to or dropped). The Nov 17, 2026 research
(`docs/research/2026-11-17-best-strategy-from-v2-v3-v4.md`) found one repeatable edge: trend following with a
trailing stop on the coins that are cheapest to trade. It needs a room that picks and drops its own strategies by
rules and shows its own practice results, so the operator does not search by hand.

## Goals

* A sidebar tab "Auto trade v3" (path `/trade-v3`, under Auto Trade beside Forecast v4).
* A daily picker that PROMOTES and DEMOTES v3 strategies by written rules; each decision is kept with its reason.
* A follower that walks every ON strategy with the research's own engine (`v3_page.run_family`, via
  `v3_forward.follow`) and keeps only the trades opened after its promotion: practice results, never a backtest.
* One screen with status, the ON and OFF strategies (reason each), open and closed trades with a TOTAL PROFIT, a
  calendar of daily profit, and an on/off box.

## Non-goals and anti-goals

* No order, no real money, no key: the room only follows (`v3_forward`'s own rule). Nothing here may call an order path.
* No change to the practice runner, Backtest v3's engine or its rules, Backtest v2's watcher or v4's picker.
* Not a promise: the research's 90% range touches zero. The tab must say it is a practice test, and the picker's
  rules must be printed from the constants that run them (label-must-match-data).

## Approaches

1. **Follow with the research engine (chosen).** Same walk as `v3_forward`; a picker over a candidate list. No second
   set of rules, and it works today with no key. Cost: results are simulated fills, not exchange fills.
2. Teach the practice runner post-only entries and trailing stops, then run v3 as a normal room. Real fills, but a
   large change to the runner that every room depends on, for a strategy not yet shown to hold.
3. Real orders on Gate. Shut: no key, and the edge is unproven.

## The design

* **Candidates** (`tradingagents/v3_room.py`): every crypto coin in `research/v3/plan-all.json` whose usual one-side gap
  (`cost_store.usual_slip`, the number the research used) is 5 basis points or less, times four combinations: v3_trend
  n20 or n50 on 4h or 1d, filter `btc_mood` (the four the research found positive in all its windows). About 160 coins,
  about 640 candidates.
* **Promote** (judged on the same walk over the last 180 days, `v3_page.DAYS`): at least 30 closed trades; net profit above
  0 after every cost; green in at least two of every three whole months; beats its random-entry runs
  (`v3_random` through the research's own random bar, never a second copy); the coin's gap is 5 bp or less.
* **Demote**: its last 30 days are down over at least 10 trades; a whole month lost; it stops beating random; or its
  coin's gap is above 8 bp. A demoted strategy takes no new trade; the one it holds is finished and shown.
* **Limits**: at most 20 ON; best first by the 180-day profit a trade; a demoted strategy waits 14 days before it can
  return (my call, against churn); the first pass promotes up to 20 at once.
* **When**: once a day at 00:20 UTC (after the daily candle closes), or at once when the PC was off through it. The
  follower runs hourly like `v3_forward`. Scoring all ~640 candidates takes about an hour on this PC, so each daily pass
  re-judges every ON strategy and one seventh of the others in turn (my call; every candidate is looked at each week).
* **State**: `<v3 home>/room/state.json` (ON list with `since_ms`, `off_ms`, reason; decision log; scores), swapped whole
  through `forecast_v2.publish`; a record that cannot be read stops the room by name and is never overwritten.
* **API**: `GET /api/v3/room` (status, rules as words, ON/OFF with reasons, paged trades, ten a page, filters and sort
  in the query), `POST /api/v3/room/switch {enabled}`. The supervisor thread `v3-room` never runs under pytest.
* **Screen**: dates by `fmtWhen`; every figure derived from the data; the strategy table carries PROFIT / TOTAL $, TP,
  SL, leverage, wins and losses, worst losing run (sum and trades), trades, id first (`family_id`); a risk box rescales
  dollars from the $5 measured; find by ID; every row carries every column.

## Left to the builder

The exact call into the random bar for a rolling window (factor a shared function out of `v3_measure`, never copy);
the page layout within Auto Trade's existing look; tests as named in the plan.

## Calls made while building (Dec 14, 2026)

- Beats random = at most 10% of 100 random-entry runs made as much (promote); more than 30% demotes.
- One ON strategy per coin; a whole month lost = the newest whole calendar month in the 180 days.
- Green share is rounded up: 4 of 5 whole months, not 3.
- Candidates are screened on the research record's gap (5 basis points); the verdict reads the fresh gap from the walk.
- A strategy that fails to be read is named and never demoted by the failure; a demoted one is re-checked the day it may return.
- A missed day runs once at once; it never replays the missed days one by one.
