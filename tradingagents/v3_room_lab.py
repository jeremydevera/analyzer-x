"""Room combinations for Backtest v3 - every version of the Auto trade v3 room, replayed day by day,
so their win rates can be compared over any stretch of days.

The operator, Dec 14, 2026: *"in backtest, what I want is to see the different combination of room
strategy for V3, so I know their win rate for a specific time if I filter it. For example, I filter
it for past 7 days. What's the win rate for this specific room? So I can compare all of them"*,
then *"Just follow my requirement"*.

* **A room version** is one set of switch-on / switch-off rules (`GRID`): the days a strategy is
  judged on, the trades it needs, a win-rate floor, "made money", green months, "beats random
  buys", which switch-off rules apply, how many may be ON and which timeframes. Every combination
  is one room; the live Auto trade v3 room's own rules are one of them (`is_live`).
* **Measured once a night, in its own process** (`nightly`, started by the site's tick): each
  candidate of the live room (`v3_room.candidates`) is walked ONCE over the last 365 days by the
  research's own engine ($5 risk, every cost), and its "beats random buys" share is checked at the
  start of every month on the 90 and 180 days before it (`v3_page.slice_prep` + `random_bar`,
  `LAB_RUNS` runs; a month already checked is kept in `luck.json` and never walked again).
* **Replayed without looking ahead** (`replay`): at 12:00am UTC of every day from `first_day`, a
  room judges each candidate on the trades that CLOSED by that midnight, switches off what its
  switch-off rules drop, then switches on the best by profit a trade that pass, one per coin, up to
  its limit, none within 14 days of being switched off. A room's trades are the ones its strategies
  OPENED while switched on (the one open at a switch-off is finished).
* **Filtered where the data is** (`query`): a stretch of days re-adds every room from its trades
  that CLOSED in those days - win rate, wins, losses, profit, the worst losing run and the green
  months are the stretch's own - then the floors, the sort and ten a page, on the server. Rooms
  whose trades are exactly the same are listed once (`same_as`).
* What it cannot know is said on the page (`notes`). Nothing here switches anything; it places no
  order.
"""
from __future__ import annotations

import base64
import calendar
import hashlib
import itertools
import json
import re
import time
from pathlib import Path

import numpy as np

DAY_MS = 86_400_000
YEAR_DAYS = 365             # each candidate is read once over this many days
LAB_RUNS = 20               # random-entry runs per monthly check
LUCK_PROMOTE = 0.10         # the live room's switch-on line (v3_room.LUCK_PROMOTE)
LUCK_DEMOTE = 0.30          # ... and its switch-off line (v3_room.LUCK_DEMOTE)
COOLDOWN_MS = 14 * DAY_MS
DEMOTE_DAYS = 30
DEMOTE_MIN_TRADES = 10
WORKERS = 3                 # candidates read side by side (reads wait on the disk and the network)
PER_PAGE = 10

GRID = {
    "judge": (90, 180),                 # days a strategy is judged on
    "min_trades": (10, 20, 30),         # closed trades needed in them
    "win": (0.0, 0.5, 0.6),             # win-rate floor (0 = none)
    "money": (True, False),             # must have made money after every cost
    "green": (True, False),             # money in two thirds of its whole months
    "luck": (True, False),              # beats random buys (10% or fewer made as much)
    "demote": ("live", "fails"),        # the live room's switch-off rules / when it fails its switch-on
    "max_on": (10, 20),
    "tfs": ("both", "4h", "1d"),
}
TF_WORDS = {"both": "4h and 1d", "4h": "4h only", "1d": "1d only"}


# ------------------------------------------------------------------------------ the room versions
def rule_key(r: dict) -> str:
    return (f"v3room|j{r['judge']}|t{r['min_trades']}|w{r['win']:g}|m{int(r['money'])}"
            f"|g{int(r['green'])}|l{int(r['luck'])}|d{r['demote']}|on{r['max_on']}|tf{r['tfs']}")


def rule_id(r: dict) -> str:
    """A room version's id: its rules hashed, 8 letters and digits (never a sequence on the page)."""
    h = hashlib.sha1(rule_key(r).encode()).digest()
    return base64.b32encode(h).decode()[:8]


def all_rules() -> list[dict]:
    keys = list(GRID)
    out = []
    for combo in itertools.product(*(GRID[k] for k in keys)):
        r = dict(zip(keys, combo))
        r["id"] = rule_id(r)
        out.append(r)
    return out


def is_live(r: dict) -> bool:
    """The live Auto trade v3 room's own rules (`v3_room`'s constants)."""
    from tradingagents import v3_room as vr

    return (r["judge"] == vr.WINDOW_DAYS and r["min_trades"] == vr.MIN_TRADES and r["win"] == 0
            and r["money"] and r["green"] and r["luck"] and r["demote"] == "live"
            and r["max_on"] == vr.MAX_ON and r["tfs"] == "both")


def rule_words(r: dict) -> str:
    parts = [f"judged on its last {r['judge']} days", f"{r['min_trades']}+ trades"]
    if r["win"]:
        parts.append(f"won {r['win'] * 100:.0f}%+")
    if r["money"]:
        parts.append("made money")
    if r["green"]:
        parts.append("money in two thirds of its whole months")
    if r["luck"]:
        parts.append(f"beat random buys ({LUCK_PROMOTE * 100:.0f}% or fewer of {LAB_RUNS} made as much)")
    if r["demote"] == "live":
        off = (f"off when its last {DEMOTE_DAYS} days lose over {DEMOTE_MIN_TRADES}+ trades or its "
               "newest whole month loses"
               + (f", or more than {LUCK_DEMOTE * 100:.0f}% of random buys made as much" if r["luck"] else ""))
    else:
        off = "off when it no longer passes"
    return f"On when {', '.join(parts)}; {off}; at most {r['max_on']} on; {TF_WORDS[r['tfs']]}."


# ------------------------------------------------------------------------------ the calendar
def month_floor(ms: int) -> int:
    g = time.gmtime(int(ms) / 1000)
    return calendar.timegm((g.tm_year, g.tm_mon, 1, 0, 0, 0)) * 1000


def month_starts(lo_ms: int, hi_ms: int) -> list[int]:
    """UTC month starts M with lo_ms <= M <= hi_ms, oldest first."""
    g = time.gmtime(int(lo_ms) / 1000)
    y, m = g.tm_year, g.tm_mon
    out = []
    while True:
        ms = calendar.timegm((y, m, 1, 0, 0, 0)) * 1000
        if ms > hi_ms:
            return out
        if ms >= lo_ms:
            out.append(ms)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def first_day(start_ms: int) -> int:
    """The first day a room is replayed: the first month start with the longest judging stretch
    of history before it (so every room has its "beats random" check from its first day)."""
    return month_starts(start_ms + max(GRID["judge"]) * DAY_MS, start_ms + 400 * DAY_MS)[0]


def days_of(first_ms: int, end_ms: int) -> list[int]:
    """Every 12:00am UTC from `first_ms` up to `end_ms`."""
    out, d = [], int(first_ms)
    while d <= end_ms:
        out.append(d)
        d += DAY_MS
    return out


# ------------------------------------------------------------------------------ one candidate
_PLAN: dict | None = None


def _init(plan: dict) -> None:
    global _PLAN
    _PLAN = plan


def measure_candidate(cand: dict, now_ms: int, need: list, *, plan: dict | None = None,
                      fx=None) -> dict:
    """One candidate: its trades over the last YEAR_DAYS ($5 risk, every cost, ONE walk) and its
    "beats random buys" share for every (judge days, month start) in `need`. A month whose
    stretch has too few candles gets no check - which never passes the luck rule."""
    from tradingagents import v3_forward as vfw, v3_page as vp, v3_room as vr

    plan = _PLAN if plan is None else plan
    body = {"sym": cand["coin"], "tf": cand["tf"], "signal": cand["family"],
            "setting": cand["setting"], "filter": cand["filter"], "days": YEAR_DAYS,
            "risk_usd": vr.RISK_USD}
    prep = vp.prepare_family(body, fx=fx, plan=plan, now_ms=now_ms)
    walked = vp.walk_prepared(prep)
    t, i0, bar_ms = prep["t"], prep["i0"], prep["bar_ms"]
    rows, _m, _s = vp._tally(walked, prep["vb"]["t"], (int(t[-1]) + bar_ms - int(t[i0])) / DAY_MS)
    trades = [[int(x["entry_ms"]), int(x["exit_ms"]), float(x["pnl"]), x["why"],
               int(x["leverage"]), 1 if x["side"] in (1, "long") else -1,
               float(x["entry"]), float(x["exit"])] for x in (vfw._slim(r) for r in rows)]
    luck = {}
    for judge, m in need:
        try:
            sl = vp.slice_prep(prep, m - judge * DAY_MS, m)
        except ValueError:
            continue
        w = vp.walk_prepared(sl)
        real = sum(float(x["pnl"]) for x in w["trades"])
        runs = vp.random_bar(sl, w, LAB_RUNS)
        luck[f"{judge}@{m}"] = (sum(1 for r in runs if float(r[1]) >= real) / len(runs)
                                if runs else None)
    return {"id": cand["id"], "trades": trades, "luck": luck, "gap": float(prep["pre"]["slip"])}


def _measure_one(job):
    cand, now_ms, need = job
    try:
        return {"ok": True, **measure_candidate(cand, now_ms, need)}
    except Exception as exc:                                       # noqa: BLE001 - named in meta
        return {"ok": False, "id": cand["id"], "coin": cand["coin"], "tf": cand["tf"],
                "error": f"{type(exc).__name__}: {exc}"[:300]}


# ------------------------------------------------------------------------------ the tables
_COLS = ("c", "en", "ex", "pnl", "end", "lev", "side", "epx", "xpx")
_TYPES = (np.int32, np.int64, np.int64, np.float64, bool, np.int32, np.int8, np.float64, np.float64)


class Book:
    """Every candidate's trades as flat arrays (one row a trade), ordered by candidate then entry."""

    def __init__(self, cands: list[dict], trades_by_id: dict):
        cols = {k: [] for k in _COLS}
        for ci, c in enumerate(cands):
            for tr in sorted(trades_by_id.get(c["id"], []), key=lambda x: x[0]):
                en, ex, pnl, why, lev, side, epx, xpx = tr
                for k, v in zip(_COLS, (ci, en, ex, pnl, why == "END", lev, side, epx, xpx)):
                    cols[k].append(v)
        for k, typ in zip(_COLS, _TYPES):
            setattr(self, k, np.array(cols[k], dtype=typ))
        self._index(cands)

    def _index(self, cands: list[dict]) -> None:
        self.cands = cands
        coins = {c: i for i, c in enumerate(sorted({c["coin"] for c in cands}))}
        self.coin_ix = np.array([coins[c["coin"]] for c in cands], dtype=np.int32)
        n = len(cands)
        self.lo = np.searchsorted(self.c, np.arange(n), "left")
        self.hi = np.searchsorted(self.c, np.arange(n), "right")

    def save(self, path: Path) -> None:
        np.savez(path, **{k: getattr(self, k) for k in _COLS})

    @classmethod
    def load(cls, path: Path, cands: list[dict]) -> "Book":
        z = np.load(path)
        b = cls.__new__(cls)
        for k in _COLS:
            setattr(b, k, z[k])
        b._index(cands)
        return b


def stats(book: Book, days: list[int], luck: dict, judge: int) -> dict:
    """What a room knows of every candidate at 12:00am UTC of every day: (candidates x days)
    arrays over the trades that CLOSED in the `judge` days up to that midnight - never one that
    closed after it (a close AT 12:00am is known then: the live room judges at 12:20am) - and the
    "beats random" share of the newest monthly check."""
    nc, nd = len(book.cands), len(days)
    D = np.array(days, dtype=np.int64)
    out = {k: np.zeros((nc, nd)) for k in ("n", "prof", "wins", "n30", "p30", "green", "wm")}
    out["lastm"] = np.full((nc, nd), np.nan)
    out["luck"] = np.full((nc, nd), np.nan)
    months = month_starts(min(days) - (judge + 62) * DAY_MS, max(days) + 31 * DAY_MS)
    M = np.array(months, dtype=np.int64)
    m_end = months[1:] + [months[-1] + 31 * DAY_MS]
    whole = [[i for i, (a, b) in enumerate(zip(months, m_end)) if a >= d - judge * DAY_MS and b <= d]
             for d in days]
    check = [max(m for m in months if m <= d) for d in days]
    mon = np.zeros((nc, len(months)))
    for ci in range(nc):
        sl = slice(book.lo[ci], book.hi[ci])
        keep = ~book.end[sl]
        ex, pnl = book.ex[sl][keep], book.pnl[sl][keep]
        o = np.argsort(ex, kind="stable")
        ex, pnl = ex[o], pnl[o]
        cp = np.concatenate([[0.0], np.cumsum(pnl)])
        cw = np.concatenate([[0], np.cumsum(pnl > 0)])
        lo = np.searchsorted(ex, D - judge * DAY_MS, "right")
        hi = np.searchsorted(ex, D, "right")
        out["n"][ci] = hi - lo
        out["prof"][ci] = cp[hi] - cp[lo]
        out["wins"][ci] = cw[hi] - cw[lo]
        lo30 = np.searchsorted(ex, D - DEMOTE_DAYS * DAY_MS, "right")
        out["n30"][ci] = hi - lo30
        out["p30"][ci] = cp[hi] - cp[lo30]
        mi = np.searchsorted(M, ex - 1, "right") - 1     # a close at 12:00am ends the day before
        ok = mi >= 0
        np.add.at(mon[ci], mi[ok], pnl[ok])
        mine = luck.get(book.cands[ci]["id"], {})
        for k, ck in enumerate(check):
            v = mine.get(f"{judge}@{ck}")
            if v is not None:
                out["luck"][ci, k] = v
    for k, w in enumerate(whole):
        if w:
            out["wm"][:, k] = len(w)
            out["green"][:, k] = (mon[:, w] > 0).sum(1)
            out["lastm"][:, k] = mon[:, w[-1]]
    per = np.where(out["n"] > 0, out["prof"] / np.maximum(out["n"], 1), -np.inf)
    rank = np.argsort(np.argsort([c["id"] for c in book.cands], kind="stable"), kind="stable")
    # the order a room takes passing strategies in, each day: best profit a trade, then by id
    out["order"] = [np.lexsort((rank, -per[:, k])) for k in range(nd)]
    return out


def masks(r: dict, s: dict, tf_of: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(may switch on, must switch off) for every candidate and day under room version `r`."""
    n = s["n"]
    ok = n >= r["min_trades"]
    if r["money"]:
        ok &= s["prof"] > 0
    if r["win"]:
        ok &= s["wins"] >= r["win"] * np.maximum(n, 1) - 1e-9
    if r["green"]:
        need = np.ceil(2 / 3 * s["wm"] - 1e-9)
        ok &= (s["wm"] > 0) & (s["green"] >= need)
    luck = s["luck"]
    if r["luck"]:
        ok &= np.nan_to_num(luck, nan=9.0) <= LUCK_PROMOTE
    if r["tfs"] != "both":
        ok &= (tf_of == r["tfs"])[:, None]
    if r["demote"] == "live":
        drop = ((s["n30"] >= DEMOTE_MIN_TRADES) & (s["p30"] < 0)) | (np.nan_to_num(s["lastm"]) < 0)
        if r["luck"]:
            drop |= np.nan_to_num(luck, nan=0.0) > LUCK_DEMOTE
        ok &= ~drop                    # never switch on what the same check drops at once
    else:
        drop = ~ok
    return ok, drop


def advance(r: dict, ok: np.ndarray, drop: np.ndarray, order: list, book: Book, days: list[int],
            on: dict[int, int], cool: np.ndarray, stints: list,
            held_coins: frozenset = frozenset()) -> None:
    """A room's midnights, in order, from the state it holds (`on`: candidate -> switched on at,
    `cool`: candidate -> may come back at; both changed in place). Each midnight it switches off
    what its rules drop (into `stints` as (candidate, on, off), back no sooner than 14 days),
    then switches on the best that pass, one a coin, up to its limit. ONE loop for the replay and
    for the forward record (v3_room_forward), so the two can never decide differently.
    `held_coins`: coins of switched-on strategies this build could not measure - each keeps its
    coin and its place, never judged (a walk that fails never switches anything off)."""
    cap = r["max_on"] - len(held_coins)
    held_ix = {i for i, c in enumerate(book.cands) if c["coin"] in held_coins} if held_coins else set()
    for k, d in enumerate(days):
        if on:
            for ci in [c for c in on if drop[c, k]]:
                stints.append((ci, on.pop(ci), d))
                cool[ci] = d + COOLDOWN_MS
        if len(on) >= cap:
            continue
        o = order[k]
        o = o[ok[o, k] & (cool[o] <= d)]
        if not len(o):
            continue
        coins = {int(book.coin_ix[c]) for c in on} | {int(book.coin_ix[c]) for c in held_ix}
        for ci in o.tolist():
            if ci in on or int(book.coin_ix[ci]) in coins:
                continue
            on[ci] = d
            coins.add(int(book.coin_ix[ci]))
            if len(on) >= cap:
                break


def replay(r: dict, s: dict, book: Book, days: list[int], tf_of: np.ndarray) -> dict:
    """One room version over every day: its stints (candidate, on, off) and the trades its
    strategies OPENED while on (indexes into the book)."""
    ok, drop = masks(r, s, tf_of)
    on: dict[int, int] = {}
    cool = np.zeros(len(book.cands), dtype=np.int64)
    stints = []
    advance(r, ok, drop, s["order"], book, days, on, cool, stints)
    stints += [(ci, since, None) for ci, since in on.items()]
    parts = []
    for ci, a, b in stints:
        lo, hi = int(book.lo[ci]), int(book.hi[ci])
        en = book.en[lo:hi]
        i = lo + int(np.searchsorted(en, a, "left"))
        j = lo + int(np.searchsorted(en, b, "left")) if b is not None else hi
        if j > i:
            parts.append(np.arange(i, j, dtype=np.int64))
    idx = np.unique(np.concatenate(parts)) if parts else np.zeros(0, dtype=np.int64)
    return {"idx": idx, "stints": stints, "strategies": len({ci for ci, _a, _b in stints}),
            "on_now": len(on)}


def replay_all(book: Book, days: list[int], luck: dict, rules: list[dict] | None = None,
               log=print) -> dict:
    """Every room version replayed; versions with exactly the same trades are kept once, the
    others named in `same_as`."""
    rules = all_rules() if rules is None else rules
    tf_of = np.array([c["tf"] for c in book.cands])
    S = {j: stats(book, days, luck, j) for j in sorted({r["judge"] for r in rules})}
    ptr, idx, meta, seen = [0], [], [], {}
    for r in rules:
        got = replay(r, S[r["judge"]], book, days, tf_of)
        key = hashlib.sha1(got["idx"].tobytes()).hexdigest()
        if key in seen:
            first = meta[seen[key]]
            first["same_as"].append(r["id"])
            first["live"] = first["live"] or is_live(r)
            continue
        seen[key] = len(meta)
        idx.append(got["idx"])
        ptr.append(ptr[-1] + len(got["idx"]))
        meta.append({**r, "words": rule_words(r), "live": is_live(r), "same_as": [],
                     "strategies": got["strategies"], "on_now": got["on_now"]})
    log(f"[v3 room lab] {len(rules)} room versions replayed, {len(meta)} different")
    return {"ptr": np.array(ptr, dtype=np.int64),
            "idx": np.concatenate(idx) if idx else np.zeros(0, dtype=np.int64), "rooms": meta}


# ------------------------------------------------------------------------------ the store
def home() -> Path:
    from tradingagents import stores

    p = Path(stores.V3.home) / "room-lab"
    p.mkdir(parents=True, exist_ok=True)
    return p


def current_dir() -> Path | None:
    try:
        name = json.loads((home() / "current.json").read_text(encoding="utf-8"))["dir"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    d = home() / name
    return d if (d / "meta.json").exists() else None


_CACHE: dict = {}


def load_current() -> dict | None:
    """The newest finished build, held in memory until a newer one is swapped in."""
    d = current_dir()
    if d is None:
        return None
    if _CACHE.get("dir") == str(d):
        return _CACHE["doc"]
    doc = read_build(d)
    _CACHE.clear()
    _CACHE.update(dir=str(d), doc=doc)
    return doc


def read_build(d: Path) -> dict:
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    cands = json.loads((d / "cands.json").read_text(encoding="utf-8"))
    rooms = json.loads((d / "rooms.json").read_text(encoding="utf-8"))
    z = np.load(d / "rooms.npz")
    return {"meta": meta, "cands": cands, "rooms": rooms, "ptr": z["ptr"], "idx": z["idx"],
            "book": Book.load(d / "trades.npz", cands), "figs": {}}


def _measure_all(jobs: list, workers: int, progress) -> list:
    """Every candidate measured, `workers` at a time; a candidate whose worker died is measured
    again in this process, and every failure once more alone - then it is named."""
    from concurrent.futures import ProcessPoolExecutor, as_completed

    got, redo = [], []
    if workers > 1 and jobs:
        try:
            with ProcessPoolExecutor(max_workers=workers, initializer=_init,
                                     initargs=(_PLAN,)) as ex:
                futs = {ex.submit(_measure_one, j): j for j in jobs}
                for f in as_completed(futs):
                    try:
                        got.append(f.result())
                    except Exception:                          # noqa: BLE001 - a dead worker
                        redo.append(futs[f])
                    progress(len(got), len(jobs))
        except Exception:                                      # noqa: BLE001 - the pool itself
            done = {g["id"] for g in got}
            redo = [j for j in jobs if j[0]["id"] not in done]
    else:
        redo = list(jobs)
    for j in redo:
        got.append(_measure_one(j))
        progress(len(got), len(jobs))
    again = {g["id"] for g in got if not g["ok"]}
    if again:
        got = [g for g in got if g["ok"]] + [_measure_one(j) for j in jobs if j[0]["id"] in again]
    return got


def build(now_ms: int | None = None, *, cands=None, plan=None, measure=None, workers: int = WORKERS,
          progress=None, log=print) -> dict:
    """Read every candidate, check "beats random" for the months not checked before, replay every
    room version and swap the new build in whole. A candidate that fails is tried again alone,
    then NAMED in the build; the rooms are replayed without it."""
    import shutil

    from tradingagents import forecast_v2, v3_forward as vfw, v3_room as vr

    global _PLAN
    t0 = time.time()
    progress = progress or (lambda done, total: None)
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    cands = vr.candidates() if cands is None else cands
    _PLAN = vfw.plan_now(now_ms) if plan is None else plan
    start = now_ms - YEAR_DAYS * DAY_MS
    fday = first_day(start)
    checks = month_starts(fday, now_ms)
    luck_path = home() / "luck.json"
    try:
        luck = json.loads(luck_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        luck = {}
    jobs = [(c, now_ms, [(j, m) for j in GRID["judge"] for m in checks
                         if f"{j}@{m}" not in luck.get(c["id"], {})]) for c in cands]
    if measure is not None:
        got = []
        for job in jobs:
            try:
                got.append({"ok": True, **measure(*job)})
            except Exception as exc:                           # noqa: BLE001
                got.append({"ok": False, "id": job[0]["id"], "coin": job[0]["coin"],
                            "tf": job[0]["tf"], "error": f"{type(exc).__name__}: {exc}"})
            progress(len(got), len(jobs))
    else:
        got = _measure_all(jobs, workers, progress)
    results = {g["id"]: g for g in got if g["ok"]}
    failed = [g for g in got if not g["ok"]]
    for cid, g in results.items():
        luck.setdefault(cid, {}).update(g["luck"])
    forecast_v2.publish(luck_path, json.dumps(luck))
    used = [c for c in cands if c["id"] in results]
    book = Book(used, {cid: g["trades"] for cid, g in results.items()})
    days = days_of(fday, now_ms)
    rooms = replay_all(book, days, luck, log=log)
    name = f"build-{now_ms // 1000}"
    d = home() / name
    d.mkdir(parents=True, exist_ok=True)
    book.save(d / "trades.npz")
    np.savez(d / "rooms.npz", ptr=rooms["ptr"], idx=rooms["idx"])
    (d / "rooms.json").write_text(json.dumps(rooms["rooms"]), encoding="utf-8")
    (d / "cands.json").write_text(json.dumps(used), encoding="utf-8")
    exits = sorted({_exit_words(c) for c in used})
    meta = {"built_s": int(time.time()), "now_ms": now_ms, "first_day_ms": fday,
            "days": len(days), "candidates": len(cands), "measured": len(used),
            "coins": len({c["coin"] for c in used}),
            "failed": [f"{f['coin']} {f['tf']}: {f['error']}" for f in failed],
            "versions": sum(1 + len(r["same_as"]) for r in rooms["rooms"]),
            "different": len(rooms["rooms"]), "luck_runs": LAB_RUNS, "checks": checks,
            "risk_usd": vr.RISK_USD, "targets": sorted({e[0] for e in exits}),
            "stops": sorted({e[1] for e in exits}), "took_s": round(time.time() - t0, 1)}
    (d / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    old = current_dir()
    forecast_v2.publish(home() / "current.json", json.dumps({"dir": name}))
    for p in sorted(home().glob("build-*")):           # keep the new build and the one before it
        if p.name not in (name, old.name if old else None):
            shutil.rmtree(p, ignore_errors=True)
    log(f"[v3 room lab] built {name}: {meta['measured']} of {meta['candidates']} candidates, "
        f"{meta['versions']} room versions ({meta['different']} different), {len(failed)} failed, "
        f"{meta['took_s']} s")
    return meta


def _exit_words(c: dict) -> tuple[str, str]:
    from tradingagents import v3_research as vrs

    return tuple(vrs.exit_words(c["family"], c["setting"], c["tf"]))


# ------------------------------------------------------------------------------ what the page asks
def _utc_day(s: str) -> int:
    return calendar.timegm(time.strptime(s, "%Y-%m-%d")) * 1000


def window(doc: dict, days: int | None = None, date_from: str | None = None,
           date_to: str | None = None) -> tuple[int, int]:
    """(lo, hi]: a trade counts when it CLOSED after lo and by hi. Cut to the replayed days."""
    meta = doc["meta"]
    first, end = int(meta["first_day_ms"]), int(meta["now_ms"])
    if date_from or date_to:
        lo = _utc_day(date_from) if date_from else first
        hi = _utc_day(date_to) + DAY_MS if date_to else end
    elif days:
        hi, lo = end, end - int(days) * DAY_MS
    else:
        lo, hi = first, end
    lo, hi = max(lo, first), min(hi, end)
    return lo, max(lo, hi)


def worst_run(p) -> tuple[float, int]:
    """`v3_page.worst_run` over an array (pnl in closing order): the sum of the worst unbroken run
    of losing trades and how many trades it took to get there."""
    from tradingagents import v3_page as vp

    p = np.asarray(p, dtype=np.float64)
    loss = p <= 0
    if not loss.any():
        return 0.0, 0
    pos = np.arange(len(p))
    g = np.cumsum(~loss)[loss]
    pl, ps = p[loss], pos[loss]
    _, g = np.unique(g, return_inverse=True)
    sums = np.bincount(g, weights=pl)
    first = np.full(len(sums), len(p))
    np.minimum.at(first, g, ps)
    neg = pl < 0
    last = np.full(len(sums), -1)
    np.maximum.at(last, g[neg], ps[neg])
    i = int(np.argmin(sums))
    if not sums[i] < 0:
        return 0.0, 0
    return vp.cents(float(sums[i])), int(last[i] - first[i] + 1)


def _sorted_trades(doc: dict, ri: int, lo: int, hi: int) -> np.ndarray:
    """One room version's closed trades that closed in (lo, hi], in closing order."""
    book, ptr, idx = doc["book"], doc["ptr"], doc["idx"]
    mine = idx[ptr[ri]:ptr[ri + 1]]
    t = mine[(~book.end[mine]) & (book.ex[mine] > lo) & (book.ex[mine] <= hi)]
    return t[np.argsort(book.ex[t], kind="stable")]


def figures(doc: dict, lo: int, hi: int) -> list[dict]:
    """Every room version's figures over (lo, hi] at the measured risk, kept per window."""
    key = (lo, hi)
    cache = doc.setdefault("figs", {})
    if key in cache:
        return cache[key]
    book = doc["book"]
    months = month_starts(month_floor(lo), max(lo, hi - 1)) or [month_floor(lo)]
    if months[0] > lo:
        months = [month_floor(lo)] + months
    M = np.array(months, dtype=np.int64)
    out = []
    for ri in range(len(doc["rooms"])):
        t = _sorted_trades(doc, ri, lo, hi)
        p = book.pnl[t]
        mon = (np.bincount(np.searchsorted(M, book.ex[t] - 1, "right") - 1, weights=p,
                           minlength=len(months)) if len(t) else np.zeros(len(months)))
        wr, wn = worst_run(p)
        lev = book.lev[t]
        out.append({"n": int(len(t)), "wins": int((p > 0).sum()), "profit": float(p.sum()),
                    "worst": wr, "worst_n": wn, "green": int((mon > 0).sum()),
                    "months": len(months),
                    "lev": [int(lev.min()), int(lev.max())] if len(lev) else None})
    if len(cache) > 16:
        cache.clear()
    cache[key] = out
    return out


SORTS = ("win_rate", "profit", "trades", "per_trade", "worst_run", "per_day", "id")


def query(days: int | None = None, date_from: str | None = None, date_to: str | None = None,
          min_win: float | None = None, min_trades: int | None = None,
          min_profit: float | None = None, made_money: bool = False, min_green: int | None = None,
          max_dip: float | None = None, tfs: str | None = None, live_only: bool = False,
          sort: str = "win_rate", desc: bool = True, page: int = 1, per_page: int = PER_PAGE,
          find: str | None = None, risk: float | None = None, doc: dict | None = None) -> dict:
    """The room versions over a stretch of days, filtered, sorted and paged HERE. `min_win` is a
    percent, `min_profit` and `max_dip` dollars at `risk` (the measured $5 when not given),
    `min_green` a count of the stretch's months that made money."""
    from tradingagents import v3_page as vp

    doc = load_current() if doc is None else doc
    if doc is None:
        return {"ready": False, "why": "the first comparison has not been built yet"}
    meta = doc["meta"]
    base = float(meta["risk_usd"])
    scale = (float(risk) / base) if risk is not None and float(risk) > 0 else 1.0
    lo, hi = window(doc, days, date_from, date_to)
    figs = figures(doc, lo, hi)
    rooms = doc["rooms"]
    span = (hi - lo) / DAY_MS
    rows = []
    for i, f in enumerate(figs):
        n = f["n"]
        rows.append({"i": i, "id": rooms[i]["id"], "n": n, "wins": f["wins"],
                     "profit": f["profit"] * scale, "worst": f["worst"] * scale,
                     "win_rate": f["wins"] / n if n else None,
                     "per_trade": f["profit"] * scale / n if n else None,
                     "per_day": n / span if span > 0 else None})
    named = []
    if find and find.strip():
        key = find.strip().upper().lstrip("#")
        keep = [x for x in rows if x["id"] == key or key in rooms[x["i"]]["same_as"]]
        named.append(f"id #{key} (the other filters are set aside)")
    else:
        keep = rows
        if tfs in TF_WORDS:
            keep = [x for x in keep if rooms[x["i"]]["tfs"] == tfs]
            named.append(TF_WORDS[tfs])
        if live_only:
            keep = [x for x in keep if rooms[x["i"]]["live"]]
            named.append("the live room's rules")
        if min_trades:
            keep = [x for x in keep if x["n"] >= int(min_trades)]
            named.append(f"{int(min_trades)}+ trades")
        if min_win is not None:
            keep = [x for x in keep if x["win_rate"] is not None
                    and x["win_rate"] * 100 >= float(min_win) - 1e-9]
            named.append(f"win rate {float(min_win):g}% or better")
        if min_profit is not None:
            keep = [x for x in keep if x["n"] and x["profit"] >= float(min_profit)]
            named.append(f"profit ${float(min_profit):g} or more")
        if made_money:
            keep = [x for x in keep if x["n"] and x["profit"] > 0]
            named.append("made money")
        if min_green:
            keep = [x for x in keep if figs[x["i"]]["green"] >= int(min_green)]
            named.append(f"{int(min_green)}+ green months")
        if max_dip is not None:
            keep = [x for x in keep if x["n"] and -x["worst"] <= abs(float(max_dip)) + 1e-9]
            named.append(f"worst losing run ${abs(float(max_dip)):g} or less")
    traded = sum(1 for x in rows if x["n"])
    sort = sort if sort in SORTS else "win_rate"
    if sort == "id":
        keep = sorted(keep, key=lambda x: x["id"], reverse=desc)
    else:
        val = {"win_rate": "win_rate", "profit": "profit", "trades": "n", "per_trade": "per_trade",
               "worst_run": "worst", "per_day": "per_day"}[sort]
        has = [x for x in keep if x["n"] and x[val] is not None]
        none = [x for x in keep if not (x["n"] and x[val] is not None)]   # no trade: last
        has.sort(key=lambda x: (x[val], x["n"], x["profit"]), reverse=desc)
        keep = has + sorted(none, key=lambda x: x["id"])
    per_page = max(1, min(int(per_page or PER_PAGE), 100))
    pages = max(1, -(-len(keep) // per_page))
    page = max(1, min(int(page or 1), pages))
    out = []
    for x in keep[(page - 1) * per_page:page * per_page]:
        r, f = rooms[x["i"]], figs[x["i"]]
        out.append({"id": r["id"], "words": r["words"], "live": r["live"], "same_as": r["same_as"],
                    "rules": {k: r[k] for k in GRID}, "trades": x["n"], "wins": x["wins"],
                    "losses": x["n"] - x["wins"], "win_rate": x["win_rate"],
                    "profit": vp.cents(x["profit"]), "per_trade": x["per_trade"],
                    "worst_run_usd": vp.cents(x["worst"]), "worst_run_trades": f["worst_n"],
                    "per_day": x["per_day"], "green": f["green"], "months": f["months"],
                    "leverage": f["lev"], "strategies": r["strategies"], "on_now": r["on_now"]})
    empty = None
    if not keep:
        empty = (f"No room version matches {', '.join(named) or 'these days'} between "
                 f"{_when(lo)} and {_when(hi)}. All {len(rows)} different versions were checked "
                 f"({meta['versions']} counting their twins); {traded} of them closed a trade "
                 f"in these days.")
    return {"ready": True, "rows": out, "page": page, "pages": pages, "per_page": per_page,
            "matched": len(keep), "different": len(rows), "versions": meta["versions"],
            "traded": traded, "filters": named, "empty_words": empty, "sort": sort, "desc": desc,
            "window": {"lo_ms": lo, "hi_ms": hi, "days": round(span, 2)},
            "tp_rule": " / ".join(meta.get("targets", [])),
            "sl_rule": " / ".join(meta.get("stops", [])),
            "risk_usd": base * scale, "base_risk_usd": base,
            "meta": {k: meta.get(k) for k in ("built_s", "now_ms", "first_day_ms", "candidates",
                                              "measured", "coins", "failed", "luck_runs",
                                              "different", "versions", "days")},
            "failed_words": failed_words(meta.get("failed") or []),
            "grid": {k: list(v) for k, v in GRID.items()}, "notes": notes()}


def notes() -> list[str]:
    from tradingagents import v3_room as vr

    return [
        f"The candidates are TODAY's cheap coins (a usual gap of {vr.GAP_PROMOTE * 10000:.0f} "
        "basis points or less): a coin's gap is only known now, so a coin that was dear in the "
        "past may be in and one that got dear may be out.",
        f"'Beats random buys' is checked at the start of each month with {LAB_RUNS} random runs, "
        f"not every day with {vr.LUCK_RUNS}, and the gap switch-off is not replayed.",
        "Every candidate is judged every day here; the live room scores one seventh of them a "
        "day after its first pass.",
        "Each strategy is one continuous walk: a room judges it on the trades of that walk that "
        "closed in its judging days, and its trades are the ones opened while it was switched on.",
        "Every strategy closes by its own trailing stop or average, with no fixed target or stop "
        "%, so a max TP % or max SL % box cannot cut anything here.",
    ]


def _when(ms: int) -> str:
    from tradingagents.positions_view import fmt_when

    return fmt_when(ms / 1000)


def _px(x) -> float:
    """A price as the page prints it: 6 significant digits, never the float noise of a stop
    worked out as a fraction of the entry (0.08186000000000002)."""
    return float(f"{float(x):.6g}")


_FAIL = re.compile(r"^(\S+) (\S+): (?:[A-Za-z_]+(?:Error|Exception): )?(.*)$")


def failed_words(failed: list[str]) -> list[str]:
    """The build's failures as one plain line a reason: "EDGEX_USDT is not a coin the exchange
    lists (4 strategies, 4h and 1d)" — a coin has two settings on each timeframe, so one cause
    was printed four times, each behind its Python error name."""
    groups: dict[tuple[str, str], list[str]] = {}
    for f in failed:
        m = _FAIL.match(f)
        coin, tf, why = (m.group(1), m.group(2), m.group(3)) if m else ("", "", f)
        groups.setdefault((coin, why), []).append(tf)
    out = []
    for (coin, why), tfs in groups.items():
        n = len(tfs)
        frames = [t for t in ("15m", "30m", "1h", "4h", "1d") if t in tfs] + \
            sorted({t for t in tfs if t and t not in ("15m", "30m", "1h", "4h", "1d")})
        head = why if (not coin or coin in why) else f"{coin}: {why}"
        tail = f"{n} strateg{'y' if n == 1 else 'ies'}"
        if frames:
            tail += ", " + (" and ".join(frames) if len(frames) <= 2
                            else ", ".join(frames[:-1]) + " and " + frames[-1])
        out.append(f"{head} ({tail})")
    return out


def room_trades(room: str, days: int | None = None, date_from: str | None = None,
                date_to: str | None = None, page: int = 1, per_page: int = PER_PAGE,
                risk: float | None = None, doc: dict | None = None) -> dict:
    """One room version's trades that closed in the stretch, newest first, paged, with the
    stretch's TOTAL PROFIT over every one of them (not just the page)."""
    from tradingagents import v3_page as vp

    doc = load_current() if doc is None else doc
    if doc is None:
        return {"ready": False, "why": "the first comparison has not been built yet"}
    key = (room or "").strip().upper().lstrip("#")
    ri = next((i for i, r in enumerate(doc["rooms"]) if r["id"] == key or key in r["same_as"]), None)
    if ri is None:
        return {"ready": True, "found": False, "why": f"no room version has the id #{key}"}
    base = float(doc["meta"]["risk_usd"])
    scale = (float(risk) / base) if risk is not None and float(risk) > 0 else 1.0
    lo, hi = window(doc, days, date_from, date_to)
    t = _sorted_trades(doc, ri, lo, hi)[::-1]
    book = doc["book"]
    per_page = max(1, min(int(per_page or PER_PAGE), 100))
    pages = max(1, -(-len(t) // per_page))
    page = max(1, min(int(page or 1), pages))
    rows = []
    for j in t[(page - 1) * per_page:page * per_page]:
        c = book.cands[int(book.c[j])]
        rows.append({"coin": c["coin"], "tf": c["tf"], "setting": c["setting"], "strategy": c["id"],
                     "side": int(book.side[j]), "entry_ms": int(book.en[j]),
                     "entry": _px(book.epx[j]), "exit_ms": int(book.ex[j]),
                     "exit": _px(book.xpx[j]), "pnl": vp.cents(float(book.pnl[j]) * scale),
                     "leverage": int(book.lev[j])})
    pnl = book.pnl[t] * scale
    return {"ready": True, "found": True, "id": doc["rooms"][ri]["id"], "trades": rows,
            "page": page, "pages": pages, "per_page": per_page, "matched": int(len(t)),
            "wins": int((pnl > 0).sum()), "total_profit": vp.cents(float(pnl.sum())),
            "window": {"lo_ms": lo, "hi_ms": hi}}


# ------------------------------------------------------------------------------ once a night
DUE_AFTER_S = 60 * 60       # from 01:00 UTC, after the live room's 00:20 pass
RETRY_S = 3600


def status_path() -> Path:
    return home() / "status.json"


def _status() -> dict:
    try:
        st = json.loads(status_path().read_text(encoding="utf-8"))
        return st if isinstance(st, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_status(st: dict) -> None:
    from tradingagents.forecast_v2 import publish

    publish(status_path(), json.dumps(st))


def running() -> bool:
    """A build is going when something HOLDS the run lock - never a pid."""
    from tradingagents import portable

    try:
        fh = open(home() / "run.lock", "a+", encoding="utf-8")   # noqa: SIM115
    except OSError:
        return False
    try:
        portable.lock_exclusive(fh, blocking=False)
    except OSError:
        fh.close()
        return True
    portable.unlock(fh)
    fh.close()
    return False


def _today(now_s: float) -> str:
    g = time.gmtime(now_s)
    return f"{g.tm_year:04d}-{g.tm_mon:02d}-{g.tm_mday:02d}"


def due(now_s: float | None = None) -> str | None:
    """Why a build should start now, or None: once a UTC day from 01:00 UTC (at once when none
    was ever built), never while one runs, a failed or dead one tried again an hour later."""
    now_s = time.time() if now_s is None else now_s
    if running():
        return None
    st = _status()
    today = _today(now_s)
    if st.get("built_day") == today:
        return None
    if current_dir() is not None and (int(now_s) % 86400) < DUE_AFTER_S:
        return None
    if st.get("tried_day") == today:
        since = float(st.get("ended_s") or st.get("started_s") or 0)
        if now_s - since < RETRY_S:
            return None
    return "no comparison built yet" if current_dir() is None else f"today's ({today}) is not built"


def nightly(log=print) -> int:
    """`python -m tradingagents.v3_room_lab nightly`: one build under the run lock; its start,
    progress, end and any failure are written to status.json, where the page reads them."""
    from tradingagents import portable

    fh = open(home() / "run.lock", "a+", encoding="utf-8")   # noqa: SIM115
    try:
        portable.lock_exclusive(fh, blocking=False)
    except OSError:
        fh.close()
        log("v3 room lab: a build is already going")
        return 0
    now_s = time.time()
    st = {"started_s": int(now_s), "ended_s": None, "ok": None, "error": "",
          "tried_day": _today(now_s), "built_day": _status().get("built_day"),
          "done": 0, "total": None}
    last = [0.0]

    def progress(done, total):
        if time.time() - last[0] >= 30 or done == total:
            last[0] = time.time()
            st.update(done=done, total=total)
            try:
                _write_status(st)
            except OSError:
                pass                     # a progress line is never worth the build

    try:
        _write_status(st)
        build(progress=progress, log=log)
        st.update(ok=True, built_day=_today(now_s), forward_error="")
        try:                                   # every version's practice, carried to tonight
            from tradingagents import v3_room_forward

            v3_room_forward.after_build()
        except Exception as exc:                               # noqa: BLE001 - named, never the build's
            st["forward_error"] = f"{type(exc).__name__}: {exc}"[:500]
            log(f"v3 room lab: the practice record was NOT carried forward - {st['forward_error']}")
    except Exception as exc:                                   # noqa: BLE001 - the reason is the product
        st.update(ok=False, error=f"{type(exc).__name__}: {exc}"[:500])
        log(f"v3 room lab: the build FAILED - {st['error']}")
    finally:
        st["ended_s"] = int(time.time())
        _write_status(st)
        portable.unlock(fh)
        fh.close()
    return 0 if st["ok"] else 1


def start_run() -> int:
    """Start `nightly` as a background program with no window; its output goes to run.log."""
    import os
    import subprocess
    import sys

    from tradingagents import portable

    with (home() / "run.log").open("a", encoding="utf-8") as logf:
        proc = subprocess.Popen(
            [sys.executable, "-m", "tradingagents.v3_room_lab", "nightly"],
            stdout=logf, stderr=subprocess.STDOUT, **portable.DETACHED,
            cwd=str(Path(__file__).resolve().parent.parent),
            env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"})
    return proc.pid


def tick(now_s: float | None = None) -> dict:
    """The site's tick: start a build when one is due. Never from a test."""
    import os

    if os.environ.get("PYTEST_CURRENT_TEST"):
        return {"started": False, "why": "never from a test"}
    try:
        why = due(now_s)
        if not why:
            return {"started": False}
        pid = start_run()
        print(f"[v3 room lab] building (pid {pid}): {why}", flush=True)
        return {"started": True, "why": why}
    except Exception as exc:                                   # noqa: BLE001
        print(f"[v3 room lab] could not start: {type(exc).__name__}: {exc}", flush=True)
        return {"started": False, "why": str(exc)}


def status() -> dict:
    st = _status()
    going = running()
    died = bool(st.get("started_s") and not st.get("ended_s") and not going)
    return {"running": going, "started_s": st.get("started_s"), "ended_s": st.get("ended_s"),
            "ok": st.get("ok"), "done": st.get("done"), "total": st.get("total"),
            "error": st.get("error") or ("the build that started never finished" if died else "")}


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(prog="python -m tradingagents.v3_room_lab")
    ap.add_argument("what", choices=("nightly", "status"))
    a = ap.parse_args(argv)
    if a.what == "nightly":
        return nightly()
    print(json.dumps({**status(), "due": due()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
