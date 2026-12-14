"""Auto trade v3 - a PRACTICE room for Backtest v3's trend strategies, with written
promote and demote rules (operator, Dec 14, 2026: "create a new tab called Auto trade v3
use superpower"). Spec: docs/superpowers/specs/2026-12-14-auto-trade-v3-design.md.

Practice only. This module places no order, holds no key and has no real-money path: it only
decides which strategies the follower walks and reports what that walk made. The rules live
here, as constants, and `rules_words()` prints the screen's words FROM those constants, so the
words can never differ from what runs.
"""
from __future__ import annotations

import calendar
import math
import time
import zlib

DAY_MS = 86_400_000

# --- the rules (spec values) -----------------------------------------------------------------
GAP_PROMOTE = 0.0005        # a coin's usual one-side gap, at most (5 basis points) to be promoted
GAP_DEMOTE = 0.0008         # above this (8 basis points) a strategy is demoted
WINDOW_DAYS = 180           # the days every strategy is judged over
MIN_TRADES = 30             # closed trades needed in those days
GREEN_SHARE = 2 / 3         # share of whole months that must make money
DEMOTE_DAYS = 30            # the recent stretch a demotion looks at
DEMOTE_MIN_TRADES = 10      # trades needed inside it before it can demote
LUCK_RUNS = 100             # random-entry runs per strategy
LUCK_PROMOTE = 0.10         # at most this share of random runs may have made as much
LUCK_DEMOTE = 0.30          # above this share a strategy is demoted
MAX_ON = 20                 # strategies ON at once
COOLDOWN_S = 14 * 86400     # a demoted strategy waits this long before it can come back
RISK_USD = 5.0              # dollars risked per trade (the research's own)
FILTER = "btc_mood"
COMBOS = (("v3_trend", "n20", "4h"), ("v3_trend", "n20", "1d"),
          ("v3_trend", "n50", "1d"), ("v3_trend", "n50", "4h"))


def _month_start_ms(y: int, m: int) -> int:
    return calendar.timegm((y, m, 1, 0, 0, 0)) * 1000


def _next_month(y: int, m: int) -> tuple[int, int]:
    return (y + 1, 1) if m == 12 else (y, m + 1)


def whole_months(now_ms: int, window_days: int = WINDOW_DAYS) -> list[tuple[int, int]]:
    """The calendar months (UTC) that lie fully inside [now - window, now], oldest first."""
    start = int(now_ms) - int(window_days) * DAY_MS
    g = time.gmtime(start / 1000)
    y, m = g.tm_year, g.tm_mon
    if _month_start_ms(y, m) < start:
        y, m = _next_month(y, m)
    out = []
    while True:
        ny, nm = _next_month(y, m)
        if _month_start_ms(ny, nm) > now_ms:
            return out
        out.append((y, m))
        y, m = ny, nm


def _month_of(ms: int) -> tuple[int, int]:
    g = time.gmtime(int(ms) / 1000)
    return g.tm_year, g.tm_mon


def score(trades: list[dict], random_runs: list, gap: float | None, now_ms: int,
          window_days: int = WINDOW_DAYS) -> dict:
    """One strategy judged over the last `window_days`: only its CLOSED trades count (an open
    one, why END, never does), a trade belongs to the month it closed in, and `luck_share` is
    the share of random-entry runs that made at least as much money as the strategy did."""
    start = int(now_ms) - int(window_days) * DAY_MS
    done = [t for t in trades if t.get("why") != "END" and start <= int(t["exit_ms"]) <= now_ms]
    profit = sum(float(t["pnl"]) for t in done)
    months = whole_months(now_ms, window_days)
    by_month = {mo: 0.0 for mo in months}
    for t in done:
        mo = _month_of(t["exit_ms"])
        if mo in by_month:
            by_month[mo] += float(t["pnl"])
    recent_from = int(now_ms) - DEMOTE_DAYS * DAY_MS
    recent = [t for t in done if int(t["exit_ms"]) >= recent_from]
    luck = None
    if random_runs:
        luck = sum(1 for r in random_runs if float(r[1]) >= profit) / len(random_runs)
    return {"trades": len(done), "profit": profit,
            "per_trade": (profit / len(done)) if done else None,
            "whole_months": len(months),
            "green": sum(1 for v in by_month.values() if v > 0),
            "last_month": by_month[months[-1]] if months else None,
            "last30_trades": len(recent),
            "last30_profit": sum(float(t["pnl"]) for t in recent),
            "luck_share": luck, "gap": gap}


def _bp(x: float) -> str:
    return f"{x * 10000:.1f} basis points"


def green_needed(whole: int) -> int:
    return math.ceil(GREEN_SHARE * whole - 1e-9)


def promote_verdict(sc: dict) -> tuple[bool, str]:
    """(True, the figures that passed) or (False, the first rule it failed, in words)."""
    if sc["trades"] < MIN_TRADES:
        return False, f"{sc['trades']} trades in {WINDOW_DAYS} days, {MIN_TRADES} needed"
    if not sc["profit"] > 0:
        return False, f"profit {sc['profit']:+.2f} after every cost, above zero needed"
    need = green_needed(sc["whole_months"])
    if sc["whole_months"] == 0 or sc["green"] < need:
        return False, (f"{sc['green']} of {sc['whole_months']} whole months made money, "
                       f"{need} needed")
    if sc["luck_share"] is None:
        return False, "no random-entry runs to compare with"
    if sc["luck_share"] > LUCK_PROMOTE:
        return False, (f"{sc['luck_share'] * 100:.0f}% of random-entry runs made as much, "
                       f"at most {LUCK_PROMOTE * 100:.0f}% allowed")
    if sc["gap"] is None:
        return False, "gap unknown: the coin's cost per trade could not be read"
    if sc["gap"] > GAP_PROMOTE:
        return False, f"gap {_bp(sc['gap'])}, at most {_bp(GAP_PROMOTE)} allowed"
    drop = demote_reason(sc)
    if drop:
        return False, f"it would be switched off at once: {drop}"
    return True, (f"{sc['trades']} trades, {sc['profit']:+.2f} after every cost, "
                  f"{sc['green']} of {sc['whole_months']} whole months green, "
                  f"{sc['luck_share'] * 100:.0f}% of random runs made as much, "
                  f"gap {_bp(sc['gap'])}")


def demote_reason(sc: dict) -> str | None:
    """Why a strategy that is ON must be switched off now, or None. A figure that could not be
    read never demotes (a failed read is not a bad strategy)."""
    if sc["last30_trades"] >= DEMOTE_MIN_TRADES and sc["last30_profit"] < 0:
        return (f"the last {DEMOTE_DAYS} days lost {sc['last30_profit']:+.2f} over "
                f"{sc['last30_trades']} trades")
    if sc["last_month"] is not None and sc["last_month"] < 0:
        return f"the newest whole month lost {sc['last_month']:+.2f}"
    if sc["luck_share"] is not None and sc["luck_share"] > LUCK_DEMOTE:
        return (f"{sc['luck_share'] * 100:.0f}% of random-entry runs made as much, "
                f"more than {LUCK_DEMOTE * 100:.0f}% allowed")
    if sc["gap"] is not None and sc["gap"] > GAP_DEMOTE:
        return f"the coin's gap grew to {_bp(sc['gap'])}, more than {_bp(GAP_DEMOTE)} allowed"
    return None


def rules_words() -> list[str]:
    """The rules as the screen prints them - every number read from the constants above."""
    return [
        "Practice only: no order is placed and no real money is used.",
        f"A strategy is switched ON when, over the last {WINDOW_DAYS} days, it closed at least "
        f"{MIN_TRADES} trades, made money after every cost, made money in at least "
        f"{GREEN_SHARE * 100:.0f}% of its whole months (rounded up: {green_needed(5)} of 5, "
        f"{green_needed(6)} of 6), beat its random-entry runs "
        f"({LUCK_PROMOTE * 100:.0f}% or fewer of {LUCK_RUNS} made as much) and its coin's usual "
        f"gap is at most {_bp(GAP_PROMOTE)}.",
        f"It is switched OFF when its last {DEMOTE_DAYS} days lose over at least "
        f"{DEMOTE_MIN_TRADES} trades, or its newest whole month loses, or more than "
        f"{LUCK_DEMOTE * 100:.0f}% of random runs made as much, or the gap passes "
        f"{_bp(GAP_DEMOTE)}. A trade already open is finished; no new one is taken.",
        f"At most {MAX_ON} are ON at once, best profit a trade first, one per coin; a switched-off "
        f"strategy waits {COOLDOWN_S // 86400} days before it can come back.",
    ]


# --- state -----------------------------------------------------------------------------------
class RoomUnreadable(Exception):
    """The room's record exists but cannot be read. The room stops and says why; the file is
    never overwritten (a half-written record is evidence, not scratch)."""


def home():
    from pathlib import Path

    from tradingagents import stores

    p = Path(stores.V3.home) / "room"
    p.mkdir(parents=True, exist_ok=True)
    return p


def state_path():
    return home() / "state.json"


def _empty_state() -> dict:
    return {"version": 1, "enabled": True, "day": None, "cand_count": 0, "on": {}, "off": {},
            "past": [], "log": [], "scored": {}, "errors": []}


def load_state() -> dict:
    import json

    p = state_path()
    if not p.exists():
        return _empty_state()
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(st, dict) or not isinstance(st.get("on"), dict):
            raise ValueError("not a room record")
    except (OSError, ValueError) as e:
        raise RoomUnreadable(f"{p}: {e}") from e
    base = _empty_state()
    base.update(st)
    return base


def save_state(st: dict) -> None:
    import json

    from tradingagents import forecast_v2

    forecast_v2.publish(state_path(), json.dumps(st))


# --- the candidates and the walk -------------------------------------------------------------
def research_dir():
    from pathlib import Path

    from tradingagents import stores

    return Path(stores.V3.home) / "research" / "all-coins"


def candidates(records_dir=None) -> list[dict]:
    """Crypto coins whose usual one-side gap in the research's record is at most GAP_PROMOTE,
    times the four combinations; the id is Backtest v3's own (`v3_page.family_id`)."""
    import gzip
    import json
    from pathlib import Path

    from tradingagents import v3_page as vp

    d = Path(records_dir) if records_dir else research_dir()
    out = []
    for f in sorted(d.glob("*.json.gz")):
        try:
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                rec = json.loads(fh.read())
            slip = rec["pre"]["flat_slip"]
        except (OSError, ValueError, KeyError):
            continue                 # a record that cannot be read is not a candidate
        if rec.get("kind") != "crypto" or slip is None or slip > GAP_PROMOTE:
            continue
        for fam, setting, tf in COMBOS:
            c = {"coin": rec["coin"], "family": fam, "tf": tf, "setting": setting, "filter": FILTER}
            c["id"] = vp.family_id({"sym": c["coin"], "tf": tf, "family": fam, "setting": setting,
                                    "filter": FILTER})
            out.append(c)
    return out


def walk_score(cand: dict, now_ms: int, *, fx=None, plan=None) -> dict:
    """One candidate walked over the last WINDOW_DAYS with the research's own engine, $5 risk,
    every cost, and its random-entry runs; returned as `score`."""
    from tradingagents import v3_forward as vfw, v3_page as vp

    plan = vfw.plan_now(now_ms, fx=fx) if plan is None else plan
    body = {"sym": cand["coin"], "tf": cand["tf"], "signal": cand["family"],
            "setting": cand["setting"], "filter": cand["filter"], "days": WINDOW_DAYS,
            "risk_usd": RISK_USD}
    prep = vp.prepare_family(body, fx=fx, plan=plan, now_ms=now_ms)
    walked = vp.walk_prepared(prep)
    t, i0, bar_ms = prep["t"], prep["i0"], prep["bar_ms"]
    rows, _missed, _sum = vp._tally(walked, prep["vb"]["t"],
                                    (int(t[-1]) + bar_ms - int(t[i0])) / DAY_MS)
    runs = vp.random_bar(prep, walked, LUCK_RUNS)
    return score([vfw._slim(r) for r in rows], runs, prep["pre"]["slip"], now_ms)


# --- the daily picker ------------------------------------------------------------------------
LOG_KEEP = 500
ERR_KEEP = 100


def _day_of(now_ms: int) -> str:
    g = time.gmtime(int(now_ms) / 1000)
    return f"{g.tm_year:04d}-{g.tm_mon:02d}-{g.tm_mday:02d}"


def _day_ms(day: str | None) -> int | None:
    if not day:
        return None
    return calendar.timegm(time.strptime(day, "%Y-%m-%d")) * 1000


def _figures(sc: dict) -> str:
    pt = "n/a" if sc["per_trade"] is None else f"{sc['per_trade']:+.2f}"
    return f"{sc['trades']} trades, {sc['profit']:+.2f} total, {pt} a trade"


def empty_words(st: dict, now_ms: int) -> str:
    """What the room examined, never what exists: this week's scored count against the whole
    candidate list."""
    week = sum(1 for v in st["scored"].values()
               if v["ok"] is not None and int(v["at_ms"]) >= int(now_ms) - 7 * DAY_MS)
    return (f"Nothing is switched on. This week {week} of {st['cand_count']} candidates were "
            f"scored and none passed; the others are scored on a rotation of one seventh a day.")


def run_day(now_ms: int, *, walk=None, cands=None, log=print) -> dict:
    """The daily pass: re-judge every ON strategy (demote what fails), score the first pass's
    every candidate - later, one seventh of the rest a day - and promote the best that pass,
    up to MAX_ON, one per coin, none still cooling. A walk that fails is named and never
    demotes anything. An unreadable record stops the pass, untouched."""
    try:
        st = load_state()
    except RoomUnreadable as e:
        return {"error": f"the room's record cannot be read, nothing was changed: {e}"}
    day = _day_of(now_ms)
    if not st["enabled"]:
        return {"skipped": "the room is switched off"}
    if st["day"] == day:
        return {"skipped": f"already judged on {day}"}
    if walk is None:
        from tradingagents import v3_forward as vfw

        plan = vfw.plan_now(now_ms)

        def walk(c, n):
            return walk_score(c, n, plan=plan)
    cands = candidates() if cands is None else cands
    st["cand_count"] = len(cands)
    errors, promoted, demoted = 0, [], []

    def note(action, cid, coin, text):
        st["log"].append({"at_ms": int(now_ms), "id": cid, "coin": coin, "action": action,
                          "text": text})
        log(f"[v3-room] {action} {cid} {coin}: {text}")

    def failed(cand, e):
        nonlocal errors
        errors += 1
        st["errors"].append({"at_ms": int(now_ms), "id": cand["id"],
                             "text": f"{cand['coin']} {cand['tf']}: {type(e).__name__}: {e}"})

    judged_on = list(st["on"].items())
    for cid, x in judged_on:
        try:
            sc = walk(x, now_ms)
        except Exception as e:                                # noqa: BLE001 - named, never demotes
            failed({**x, "id": cid}, e)
            continue
        why = demote_reason(sc)
        if why:
            st["off"][cid] = {**x, "off_ms": int(now_ms),
                              "until_ms": int(now_ms) + COOLDOWN_S * 1000, "why": why}
            del st["on"][cid]
            demoted.append(cid)
            note("off", cid, x["coin"], why)
        else:
            x["checked_ms"], x["figures"] = int(now_ms), _figures(sc)

    on_coins = {x["coin"] for x in st["on"].values()}
    pool = sorted((c for c in cands if c["id"] not in st["on"]
                   and int(st["off"].get(c["id"], {}).get("until_ms", 0)) <= int(now_ms)),
                  key=lambda c: c["id"])
    first = not any(v["ok"] is not None for v in st["scored"].values())
    n_day = int(now_ms) // DAY_MS
    # a stable one-seventh: an id's slot never moves when the pool changes; a demoted one is
    # re-checked the day it may return
    todo = [c for c in pool
            if first or zlib.crc32(c["id"].encode()) % 7 == n_day % 7 or c["id"] in st["off"]]
    passers = []
    for c in todo:
        try:
            sc = walk(c, now_ms)
        except Exception as e:                                # noqa: BLE001
            failed(c, e)                      # named; an unread candidate is not a scored one
            continue
        ok, text = promote_verdict(sc)
        st["scored"][c["id"]] = {"at_ms": int(now_ms), "ok": ok, "text": text}
        if ok:
            passers.append((sc["per_trade"], c, sc, text))
    for _pt, c, sc, text in sorted(passers, key=lambda r: -r[0]):
        if len(st["on"]) >= MAX_ON:
            st["scored"][c["id"]]["text"] = f"passed, but the room is full ({MAX_ON} ON): {text}"
            continue
        if c["coin"] in on_coins:
            st["scored"][c["id"]]["text"] = f"passed, but {c['coin']} already has one ON: {text}"
            continue
        st["on"][c["id"]] = {**c, "since_ms": int(now_ms), "why": text}
        if c["id"] in st["off"]:                      # its earlier stint stays in the follower
            st["past"].append(st["off"].pop(c["id"]))
        on_coins.add(c["coin"])
        promoted.append(c["id"])
        note("on", c["id"], c["coin"], text)
    st["errors"] = st["errors"][-ERR_KEEP:]
    st["log"] = st["log"][-LOG_KEEP:]
    attempted = len(todo) + len(judged_on)
    if not (attempted and errors == attempted):
        st["day"] = day                               # every walk failing is not a finished day
    try:                                              # a switch made while this pass ran is kept
        st["enabled"] = load_state()["enabled"]
    except RoomUnreadable:
        pass
    save_state(st)
    return {"promoted": promoted, "demoted": demoted, "scored": len(todo), "errors": errors}


# --- the follower ----------------------------------------------------------------------------
def follow_path():
    return home() / "follow.json"


def skey(x: dict) -> str:
    """One stint of one strategy: its id and the day it was switched on (a strategy switched off
    and on again has two, and the first one's trades stay in the follower)."""
    return f"{x['id']}@{int(x['since_ms'])}"


def error_path():
    return home() / "last_error.json"


def _set_error(text: str, now_ms: int) -> None:
    import json

    from tradingagents import forecast_v2

    try:
        forecast_v2.publish(error_path(), json.dumps({"at_ms": int(now_ms), "text": text}))
    except OSError:
        pass


def _clear_error() -> None:
    try:
        error_path().unlink()
    except OSError:
        pass


def last_error() -> dict | None:
    import json

    try:
        return json.loads(error_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_follow() -> dict | None:
    """The follower's last record, or None when there is none or it cannot be read."""
    import json

    try:
        return json.loads(follow_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def follow_pass(now_ms: int | None = None, *, run=None, fx=None, plan=None, log=print) -> dict:
    """Walk every ON strategy to now (trades opened since it was promoted) and every OFF
    strategy that still holds a trade or was never walked since (trades opened before it was
    switched off; the one open at that moment is finished, no new one is counted). A walk that
    fails keeps that strategy's last rows, marked stale, and is named. Places no order."""
    import json

    from tradingagents import forecast_v2, v3_forward as vfw

    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    try:
        st = load_state()
    except RoomUnreadable as e:
        return {"error": f"the room's record cannot be read, nothing was changed: {e}"}
    prev = {r["key"]: r for r in (read_follow() or {}).get("rows", []) if "key" in r}
    targets = [(x, "on", None) for x in st["on"].values()]
    stints = list(st["off"].values()) + list(st["past"])
    for x in stints:
        if prev.get(skey(x), {}).get("finished"):
            continue
        targets.append((x, "off", int(x["off_ms"])))
    if plan is None and targets:
        plan = vfw.plan_now(now_ms, fx=fx)
    rows, failed = [], []
    for x in stints:
        if prev.get(skey(x), {}).get("finished"):
            rows.append(prev[skey(x)])                # done: its result stays, it is not walked
    for x, status, until in targets:
        try:
            r = vfw.follow(x, plan, int(x["since_ms"]), now_ms, fx=fx, run=run, until_ms=until)
        except Exception as e:                        # noqa: BLE001 - named, never ends the pass
            failed.append({"id": x["id"], "text": f"{x['coin']} {x['tf']}: {type(e).__name__}: {e}"})
            if skey(x) in prev:
                rows.append({**prev[skey(x)], "stale": True})
            continue
        r.update({"status": status, "since_ms": int(x["since_ms"]), "off_ms": until,
                  "key": skey(x), "finished": status == "off" and not r["open"]})
        rows.append(r)
    rows.sort(key=lambda r: (r["status"] != "on", r["id"], r["since_ms"]))
    out = {"ticked": now_ms, "ticked_s": now_ms // 1000, "rows": rows, "failed": failed,
           "summary": vfw.summary(rows)}
    forecast_v2.publish(follow_path(), json.dumps(out))
    log(f"[v3-room] followed {len(targets)} strategies, {len(failed)} failed")
    return {"followed": len(targets), "failed": failed}


# --- the loop --------------------------------------------------------------------------------
DAY_PASS_AFTER_S = 20 * 60      # the daily pass is due from 00:20 UTC
RETRY_S = 600                   # a tick that found work waits this long before trying again
_LAST_TRY = 0.0


def due_day(now_ms: int, st: dict) -> bool:
    """True when today's (UTC) pass has not been made and it is 00:20 UTC or later - or no pass
    was ever made, or a whole day was missed (the PC was off): then at once, in ONE pass."""
    if not st["enabled"]:
        return False
    if st["day"] is None:
        return True
    today = _day_of(now_ms)
    if st["day"] >= today:
        return False
    last = calendar.timegm(time.strptime(st["day"], "%Y-%m-%d")) // 86400
    if int(now_ms) // DAY_MS - last >= 2:
        return True                    # a whole day was missed: at once, in one pass
    return (int(now_ms) // 1000) % 86400 >= DAY_PASS_AFTER_S


def locked(fn, now_s: float | None = None):
    """Run `fn` under `room.lock` (an exclusive file lock, never a pid); None when another pass
    holds it. Used by the tick and by a pass run by hand."""
    from tradingagents import portable

    with open(home() / "room.lock", "a+b") as fh:
        try:
            portable.lock_exclusive(fh, blocking=False)
        except OSError:
            return None
        try:
            return fn()
        finally:
            portable.unlock(fh)


def tick(now_s: float | None = None) -> dict | None:
    """The supervisor's call: the daily pass when due, then the follower when due or when the
    daily pass ran; None when nothing is due or another pass holds the lock. Never raises and
    never runs under pytest."""
    import os

    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    global _LAST_TRY
    now_s = time.time() if now_s is None else now_s
    if now_s - _LAST_TRY < RETRY_S:
        return None
    _LAST_TRY = now_s                  # whatever follows, a failure waits RETRY_S - never every tick
    now_ms = int(now_s * 1000)
    try:
        from tradingagents import v3_forward as vfw

        st = load_state()
        day_due = due_day(now_ms, st)              # False for a switched-off room
        fol_due = vfw.due(now_s, (read_follow() or {}).get("ticked_s"))
        if not (day_due or fol_due):
            _LAST_TRY = 0.0
            return None

        def passes():
            out = {}
            if day_due:
                out["day"] = run_day(now_ms)
                if "error" in out["day"]:
                    raise RoomUnreadable(out["day"]["error"])
            out["follow"] = follow_pass(now_ms)    # a switched-off room still ends what is open
            if "error" in out["follow"]:
                raise RoomUnreadable(out["follow"]["error"])
            return out
        got = locked(passes, now_s)
        if got is not None:
            _clear_error()
        return got
    except RoomUnreadable as e:
        msg = f"the room's record cannot be read, nothing was changed: {e}"
        print(f"[v3-room] {msg}", flush=True)
        _set_error(msg, now_ms)
        return None
    except Exception as exc:                                       # noqa: BLE001
        msg = f"the pass failed: {type(exc).__name__}: {exc}"
        print(f"[v3-room] {msg}", flush=True)
        _set_error(msg, now_ms)
        return None


# --- what the screen reads -------------------------------------------------------------------
def switch(enabled: bool) -> dict:
    st = load_state()
    st["enabled"] = bool(enabled)
    save_state(st)
    return {"enabled": st["enabled"]}


def _row(x: dict, state: str, f: dict | None) -> dict:
    from tradingagents import v3_research as vrs

    target, stop = vrs.exit_words(x["family"], x["setting"], x["tf"])
    closed = (f or {}).get("closed", [])
    opened = (f or {}).get("open", [])
    every = sorted(closed + opened, key=lambda t: t["entry_ms"])
    wins = (f or {}).get("wins", 0)
    losses = (f or {}).get("losses", 0)
    n = wins + losses
    return {"id": x["id"], "coin": x["coin"], "family": x["family"], "tf": x["tf"],
            "setting": x["setting"], "filter": x["filter"], "target": target, "stop": stop,
            "leverage": every[-1]["leverage"] if every else None,
            "profit": (f or {}).get("profit", 0.0), "wins": wins, "losses": losses,
            "trades": n, "win_rate": (wins / n) if n else None,
            "worst_run_usd": (f or {}).get("worst_run_usd", 0.0),
            "worst_run_trades": (f or {}).get("worst_run_trades", 0),
            "open": len(opened), "since_ms": int(x["since_ms"]),
            "off_ms": x.get("off_ms"), "until_ms": x.get("until_ms"),
            "why": x.get("why", ""), "figures": x.get("figures"), "state": state,
            "stale": bool((f or {}).get("stale")), "followed": f is not None,
            "last_candle_ms": (f or {}).get("last_candle_ms")}


def view(now_ms: int | None = None) -> dict:
    """GET /api/v3/room: the rules in words, the status, every strategy with its figures."""
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    base = {"rules": rules_words(), "on": [], "off": []}
    try:
        st = load_state()
    except RoomUnreadable as e:
        return {**base, "ready": False, "enabled": None,
                "error": f"the room's record cannot be read, nothing was changed: {e}"}
    fol = read_follow() or {}
    by_id = {r["key"]: r for r in fol.get("rows", []) if "key" in r}
    on = [_row(x, "on", by_id.get(skey(x))) for x in st["on"].values()]
    off = [_row(x, "off", by_id.get(skey(x))) for x in [*st["off"].values(), *st["past"]]]
    on.sort(key=lambda r: -r["profit"])
    off.sort(key=lambda r: -(r["off_ms"] or 0))
    week = sum(1 for v in st["scored"].values()
               if v["ok"] is not None and int(v["at_ms"]) >= now_ms - 7 * DAY_MS)
    summary = fol.get("summary") or {"trades": 0, "wins": 0, "losses": 0, "profit": 0.0,
                                     "worst_run_usd": 0.0, "worst_run_trades": 0, "open": 0}
    return {**base, "ready": st["day"] is not None or bool(st["on"]), "enabled": st["enabled"],
            "why": "the first pass has not finished yet",
            "last_error": (last_error() or {}).get("text"),
            "status": {"day": st["day"], "day_ms": _day_ms(st["day"]), "ticked_s": fol.get("ticked_s"), "on": len(on),
                       "off": len(off), "candidates": st["cand_count"], "scored_this_week": week,
                       "empty_words": empty_words(st, now_ms), "errors": st["errors"][-10:],
                       "failed": fol.get("failed", [])},
            "on": on, "off": off, "summary": summary}


def _page(items: list, page: int, per_page: int) -> tuple[list, int, int, int]:
    per_page = max(1, min(int(per_page or 10), 100))
    pages = max(1, -(-len(items) // per_page))
    page = max(1, min(int(page or 1), pages))
    return items[(page - 1) * per_page:page * per_page], page, pages, per_page


def trades_page(page: int = 1, per_page: int = 10, strategy: str | None = None,
                coin: str | None = None, sort: str = "exit") -> dict:
    """Every trade the follower holds, filtered, sorted and paged HERE (never in the browser);
    `total` is every trade, `matched` the ones the filters keep, `total_profit` the closed
    matched ones added up (open ones are shown, never counted)."""
    from tradingagents import v3_page as vp

    fol = read_follow() or {}
    allt = []
    for r in fol.get("rows", []):
        for t, is_open in [(t, False) for t in r["closed"]] + [(t, True) for t in r["open"]]:
            allt.append({"strategy": r["id"], "coin": r["coin"], "tf": r["tf"], "state": r["status"],
                         "side": t["side"], "entry_ms": t["entry_ms"], "entry": t["entry"],
                         "exit_ms": t["exit_ms"], "exit": t["exit"], "why": t["why"],
                         "pnl": t["pnl"], "leverage": t["leverage"], "notional": t["notional"],
                         "open": is_open})
    hit = [t for t in allt if (not strategy or t["strategy"] == strategy)
           and (not coin or coin.strip().upper() in t["coin"])]
    keys = {"exit": (lambda t: t["entry_ms"] if t["open"] else t["exit_ms"], True),
            "entry": (lambda t: t["entry_ms"], True),
            "profit": (lambda t: t["pnl"], True), "loss": (lambda t: t["pnl"], False)}
    key, rev = keys.get(sort, keys["exit"])
    hit.sort(key=key, reverse=rev)
    rows, page, pages, per_page = _page(hit, page, per_page)
    return {"trades": rows, "page": page, "pages": pages, "per_page": per_page,
            "total": len(allt), "matched": len(hit),
            "matched_closed": sum(1 for t in hit if not t["open"]),
            "total_profit": vp.cents(sum(t["pnl"] for t in hit if not t["open"])),
            "open_pnl": vp.cents(sum(t["pnl"] for t in hit if t["open"]))}


def decisions_page(page: int = 1, per_page: int = 10) -> dict:
    """The log of switch-ons and switch-offs, newest first, paged."""
    try:
        log = load_state()["log"]
    except RoomUnreadable as e:
        return {"decisions": [], "page": 1, "pages": 1, "per_page": per_page, "total": 0,
                "error": str(e)}
    items = list(reversed(log))
    rows, page, pages, per_page = _page(items, page, per_page)
    return {"decisions": rows, "page": page, "pages": pages, "per_page": per_page,
            "total": len(items)}
