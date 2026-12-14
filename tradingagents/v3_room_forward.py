"""Every room version in practice, from the day it was switched on (Auto trade v3).

The operator, Dec 14, 2026: "can you deploy all of them in auto trade v3 so that we can test how
much profit will it produce for each of the room strategy?"

What it is: every version of the Auto trade v3 room's rules (`v3_room_lab.all_rules()`, 1,728)
switched on at one moment (`since_ms`), each holding the strategies its replay had switched on by
then. From then on it is a FORWARD record, never a look back:

* each night, after the comparison build (`v3_room_lab.nightly`), every version takes each NEW
  12:00am UTC in turn from the state it holds - the same day loop as the replay
  (`v3_room_lab.advance`), judging on the trades that closed by that midnight - and nothing it
  decided before is ever decided again;
* a version's trades are the ones its strategies OPENED after `since_ms` while it held them, read
  from the build's own walks (the research's engine, $5 risk, every cost); a trade is written once,
  when it has closed, and never changed or taken away (`trades`, add-only). Trades still open are
  shown apart (`open`, replaced each night) and never counted;
* a switched-on strategy the build could not measure is HELD: it keeps its coin and its place and
  is named, never switched off (a walk that fails never demotes anything - v3_room's rule).

Practice only: nothing here places an order. Store: `<v3 home>/room-lab/forward.json`, written
whole through `forecast_v2.publish`; an unreadable one is never written over.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from tradingagents import v3_room_lab as lab

VERSION = 1
PER_PAGE = 10
# a recorded trade: [strategy id, coin, tf, setting, entry ms, exit ms, profit, leverage, side,
#                    entry price, exit price, recorded s]
T_CID, T_COIN, T_TF, T_SET, T_EN, T_EX, T_PNL, T_LEV, T_SIDE, T_EPX, T_XPX = range(11)


class AlreadyDeployed(RuntimeError):
    pass


class ForwardUnreadable(RuntimeError):
    pass


def path() -> Path:
    return lab.home() / "forward.json"


def load() -> dict | None:
    """The record, or None when nothing was switched on yet; ForwardUnreadable when the file is
    there and cannot be read (it is then never written over)."""
    p = path()
    if not p.exists():
        return None
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(st, dict) or st.get("version") != VERSION:
            raise ValueError(f"version {st.get('version') if isinstance(st, dict) else '?'}")
        return st
    except (OSError, ValueError) as exc:
        raise ForwardUnreadable(f"{p} cannot be read: {exc}") from exc


_VIEW: dict = {}


def _view() -> dict | None:
    """The record for READING, parsed once until the file changes (the page asks every two
    minutes and on every key typed). Writers use `load()`, never this shared copy."""
    p = path()
    try:
        s = p.stat()
    except OSError:
        return load()
    key = (str(p), s.st_mtime_ns, s.st_size)
    if _VIEW.get("key") != key:
        _VIEW.clear()
        _VIEW.update(key=key, st=load())
    return _VIEW["st"]


def _save(st: dict) -> None:
    from tradingagents import forecast_v2

    forecast_v2.publish(path(), json.dumps(st))


def _luck() -> dict:
    try:
        return json.loads((lab.home() / "luck.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _cents(x: float) -> float:
    from tradingagents import v3_page as vp

    return vp.cents(float(x))


def _rule_fields(r: dict) -> dict:
    return {k: r[k] for k in lab.GRID} | {"id": r["id"]}


# ------------------------------------------------------------------------------ deploy
def deploy(doc: dict | None = None, luck: dict | None = None, now_ms: int | None = None,
           rules: list[dict] | None = None) -> dict:
    """Switch every version on now, each holding what its replay holds in the newest build."""
    if path().exists():
        raise AlreadyDeployed(f"every room version was already switched on ({path()})")
    doc = lab.load_current() if doc is None else doc
    if doc is None:
        raise RuntimeError("the room comparison has not been built yet: nothing to switch on")
    luck = _luck() if luck is None else luck
    rules = lab.all_rules() if rules is None else rules
    rules = list({r["id"]: r for r in rules}.values())
    book, meta = doc["book"], doc["meta"]
    now_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    days = lab.days_of(int(meta["first_day_ms"]), int(meta["now_ms"]))
    tf_of = np.array([c["tf"] for c in book.cands])
    S = {j: lab.stats(book, days, luck, j) for j in sorted({r["judge"] for r in rules})}
    rooms = {}
    for r in rules:
        got = lab.replay(r, S[r["judge"]], book, days, tf_of)
        on, cool = {}, {}
        for ci, a, b in got["stints"]:
            cid = book.cands[ci]["id"]
            if b is None:
                on[cid] = int(a)
            elif b + lab.COOLDOWN_MS > days[-1]:
                cool[cid] = max(cool.get(cid, 0), int(b + lab.COOLDOWN_MS))
        rooms[r["id"]] = {"on": on, "cool": cool, "stints": [[cid, a, None] for cid, a in on.items()]}
    st = {"version": VERSION, "deployed_s": int(time.time()), "since_ms": now_ms,
          "day_ms": int(days[-1]), "through_ms": int(meta["now_ms"]),
          "built_s": int(meta.get("built_s") or 0), "nights": 0,
          "rules": [_rule_fields(r) for r in rules], "rooms": rooms, "trades": [], "open": [],
          "held": [], "targets": meta.get("targets", []), "stops": meta.get("stops", []),
          "risk_usd": float(meta.get("risk_usd") or 5.0), "last_error": "",
          "coins": {c["id"]: c["coin"] for c in book.cands}}
    _record(st, book)
    _save(st)
    return {"deployed": True, "versions": len(rules), "since_ms": now_ms}


# ------------------------------------------------------------------------------ each night
def after_build(doc: dict | None = None, luck: dict | None = None) -> dict:
    """Carry every version through the build's new midnights, then write the trades that closed."""
    st = load()                                   # ForwardUnreadable: left as it is
    if st is None:
        return {"deployed": False}
    doc = lab.load_current() if doc is None else doc
    if doc is None:
        return {"deployed": True, "days": 0, "why": "no build to read"}
    luck = _luck() if luck is None else luck
    book, meta = doc["book"], doc["meta"]
    ids = {c["id"]: i for i, c in enumerate(book.cands)}
    days = [d for d in lab.days_of(int(meta["first_day_ms"]), int(meta["now_ms"])) if d > st["day_ms"]]
    held_all: set[str] = set()
    coin_of = {t[T_CID]: t[T_COIN] for t in st["trades"] + st["open"]}
    coin_of.update({c["id"]: c["coin"] for c in book.cands})
    coin_of.update(st.get("coins", {}))
    if days:
        tf_of = np.array([c["tf"] for c in book.cands])
        S = {j: lab.stats(book, days, luck, j) for j in sorted({r["judge"] for r in st["rules"]})}
        for r in st["rules"]:
            room = st["rooms"][r["id"]]
            held = {cid for cid in room["on"] if cid not in ids}
            held_all |= held
            on = {ids[cid]: a for cid, a in room["on"].items() if cid in ids}
            cool = np.zeros(len(book.cands), dtype=np.int64)
            for cid, u in room["cool"].items():
                if cid in ids:
                    cool[ids[cid]] = u
            ok, drop = lab.masks(r, S[r["judge"]], tf_of)
            ended: list = []
            lab.advance(r, ok, drop, S[r["judge"]]["order"], book, days, on, cool, ended,
                        held_coins=frozenset(coin_of.get(cid, cid) for cid in held))
            was_on = dict(room["on"])
            off = {(book.cands[ci]["id"], int(a)): int(b) for ci, a, b in ended}
            for s in room["stints"]:
                if s[2] is None and (s[0], s[1]) in off:
                    s[2] = off.pop((s[0], s[1]))
            room["stints"] += [[cid, a, b] for (cid, a), b in off.items()]
            now_on = {book.cands[ci]["id"]: int(a) for ci, a in on.items()}
            room["stints"] += [[cid, a, None] for cid, a in now_on.items() if was_on.get(cid) != a]
            room["on"] = {**{cid: room["on"][cid] for cid in held}, **now_on}
            room["cool"] = {**{cid: u for cid, u in room["cool"].items() if cid not in ids},
                            **{book.cands[i]["id"]: int(cool[i]) for i in np.flatnonzero(cool > days[-1])}}
        st["day_ms"] = int(days[-1])
        st["nights"] = int(st.get("nights", 0)) + 1
    else:
        held_all = {cid for room in st["rooms"].values() for cid in room["on"] if cid not in ids}
    st["held"] = sorted(held_all)
    st.setdefault("coins", {}).update({c["id"]: c["coin"] for c in book.cands})
    added = _record(st, book)
    st["through_ms"] = max(int(st["through_ms"]), int(meta["now_ms"]))
    st["built_s"] = int(meta.get("built_s") or 0)
    st["targets"] = sorted(set(st.get("targets", [])) | set(meta.get("targets", [])))
    st["stops"] = sorted(set(st.get("stops", [])) | set(meta.get("stops", [])))
    st["last_error"] = ""
    _save(st)
    return {"deployed": True, "days": len(days), "added": added, "held": sorted(held_all)}


def _record(st: dict, book) -> int:
    """Every trade opened after the deploy: closed ones written once (never changed), open ones
    replaced. Kept for every strategy measured; a version's own are picked by its stints."""
    since = int(st["since_ms"])
    have = {(t[T_CID], t[T_EN]) for t in st["trades"]}
    spans: dict[str, list] = {}
    for t in st["trades"]:
        spans.setdefault(t[T_CID], []).append((t[T_EN], t[T_EX]))

    def overlaps(cid: str, en: int, ex: int) -> bool:
        """A strategy holds one trade at a time: a later night's walk (it starts a day later) that
        lands a written trade at another minute is the same trade, never a second one."""
        return any(en < b and ex > a for a, b in spans.get(cid, ()))
    opened = []
    added = 0
    now_s = int(time.time())
    for ci, c in enumerate(book.cands):
        for j in range(int(book.lo[ci]), int(book.hi[ci])):
            en = int(book.en[j])
            if en <= since:
                continue
            row = [c["id"], c["coin"], c["tf"], c.get("setting", ""), en, int(book.ex[j]),
                   float(book.pnl[j]), int(book.lev[j]), int(book.side[j]),
                   float(book.epx[j]), float(book.xpx[j])]
            if bool(book.end[j]):
                if not overlaps(c["id"], en, int(book.ex[j])):
                    opened.append(row)
            elif (c["id"], en) not in have and not overlaps(c["id"], en, int(book.ex[j])):
                st["trades"].append(row + [now_s])
                have.add((c["id"], en))
                spans.setdefault(c["id"], []).append((en, int(book.ex[j])))
                added += 1
    # a strategy this build could not read keeps the open trades it was last seen holding
    measured = {c["id"] for c in book.cands}
    st["open"] = opened + [t for t in st.get("open", []) if t[T_CID] not in measured
                           and (t[T_CID], t[T_EN]) not in have]
    return added


# ------------------------------------------------------------------------------ what the page asks
def _index(rows: list) -> dict:
    ix: dict[str, list] = {}
    for t in rows:
        ix.setdefault(t[T_CID], []).append(t)
    return ix


def _mine(st: dict, room: dict, ix: dict) -> list:
    """A version's trades: those its strategies OPENED after the deploy while it held them."""
    since = int(st["since_ms"])
    out = []
    for cid, a, b in room["stints"]:
        out += [t for t in ix.get(cid, ()) if t[T_EN] > since and t[T_EN] >= a and (b is None or t[T_EN] < b)]
    return out


def _window(st: dict, days: int | None, date_from: str | None, date_to: str | None) -> tuple[int, int]:
    lo, hi = int(st["since_ms"]), int(st["through_ms"])
    if date_from or date_to:
        a = lab._utc_day(date_from) if date_from else lo
        b = lab._utc_day(date_to) + lab.DAY_MS if date_to else hi
    elif days:
        b, a = hi, hi - int(days) * lab.DAY_MS
    else:
        a, b = lo, hi
    a, b = max(a, lo), min(b, hi)
    return a, max(a, b)


def _groups(st: dict) -> list[dict]:
    """Versions holding exactly the same strategies over exactly the same days are one row."""
    seen: dict[str, dict] = {}
    for r in st["rules"]:
        room = st["rooms"][r["id"]]
        key = json.dumps(sorted(room["stints"], key=lambda s: (s[0], s[1])))
        if key in seen:
            seen[key]["same_as"].append(r["id"])
            seen[key]["live"] = seen[key]["live"] or lab.is_live(r)
            continue
        seen[key] = {"rule": r, "room": room, "same_as": [], "live": lab.is_live(r)}
    return list(seen.values())


def _unready(why: str) -> dict:
    return {"ready": False, "why": why, "rows": [], "page": 1, "pages": 1, "matched": 0}


def _read(st):
    if st is not None:
        return st, None
    try:
        st = _view()
    except ForwardUnreadable as exc:
        return None, _unready(f"the practice record cannot be read, so nothing is shown: {exc}")
    if st is None:
        return None, _unready("every room version has not been switched on in practice yet")
    return st, None


def _live_room_on() -> set | None:
    """The strategies the real Auto trade v3 room holds now (read only), or None."""
    from tradingagents import v3_room as vr

    try:
        on = json.loads(vr.state_path().read_text(encoding="utf-8")).get("on") or {}
        return set(on)
    except (OSError, ValueError, AttributeError):
        return None


def _live_copy(st: dict) -> dict | None:
    """How much the version with the live room's rules shares with the real room: this test checks
    "beats random buys" monthly with 20 runs and judges every strategy daily, so the two differ."""
    rule = next((r for r in st["rules"] if lab.is_live(r)), None)
    real = _live_room_on()
    if rule is None or real is None:
        return None
    mine = set(st["rooms"][rule["id"]]["on"])
    return {"id": rule["id"], "same": len(mine & real), "of": len(real), "holds": len(mine)}


SORTS = ("win_rate", "profit", "trades", "per_trade", "worst_run", "open_now", "id")


def query(days: int | None = None, date_from: str | None = None, date_to: str | None = None,
          min_win: float | None = None, min_trades: int | None = None,
          min_profit: float | None = None, made_money: bool = False, max_dip: float | None = None,
          tfs: str | None = None, live_only: bool = False, sort: str = "profit", desc: bool = True,
          page: int = 1, per_page: int = PER_PAGE, find: str | None = None,
          risk: float | None = None, st: dict | None = None) -> dict:
    """Every room version's practice since it was switched on, over the days asked (trades that
    CLOSED in them), filtered, sorted and paged HERE. `min_win` is a percent, the dollar boxes are
    at `risk` (the measured $5 when not given)."""
    st, bad = _read(st)
    if bad:
        return bad
    base = float(st.get("risk_usd") or 5.0)
    scale = (float(risk) / base) if risk is not None and float(risk) > 0 else 1.0
    lo, hi = _window(st, days, date_from, date_to)
    span = max((hi - lo) / lab.DAY_MS, 0.0)
    rows = []
    tix, oix = _index(st["trades"]), _index(st["open"])
    for g in _groups(st):
        r, room = g["rule"], g["room"]
        t = sorted((x for x in _mine(st, room, tix) if lo < x[T_EX] <= hi), key=lambda x: x[T_EX])
        p = np.array([x[T_PNL] for x in t], dtype=np.float64) * scale
        n = len(t)
        wr, wn = lab.worst_run(p) if n else (0.0, 0)
        op = _mine(st, room, oix)
        lev = [x[T_LEV] for x in t]
        rows.append({"id": r["id"], "words": lab.rule_words(r), "live": g["live"],
                     "same_as": g["same_as"], "rules": {k: r[k] for k in lab.GRID},
                     "trades": n, "wins": int((p > 0).sum()), "losses": int(n - (p > 0).sum()),
                     "win_rate": float((p > 0).mean()) if n else None,
                     "profit": float(p.sum()), "per_trade": float(p.mean()) if n else None,
                     "worst_run_usd": float(wr), "worst_run_trades": int(wn),
                     "per_day": n / span if span > 0 else None,
                     "leverage": [min(lev), max(lev)] if lev else None,
                     "on_now": len(room["on"]), "strategies": len({s[0] for s in room["stints"]}),
                     "open_now": len(op), "open_marked": float(sum(x[T_PNL] for x in op) * scale),
                     "tfs": r["tfs"]})
    named = []
    keep = rows
    key = (find or "").strip().upper().lstrip("#")
    if key:
        keep = [x for x in rows if x["id"] == key or key in x["same_as"]]
        named.append(f"ID #{key}")
    else:
        if min_win is not None:
            keep = [x for x in keep if x["trades"] and x["win_rate"] * 100 >= float(min_win) - 1e-9]
            named.append(f"win rate {float(min_win):g}%+")
        if min_trades is not None:
            keep = [x for x in keep if x["trades"] >= int(min_trades)]
            named.append(f"{int(min_trades)}+ trades")
        if min_profit is not None:
            keep = [x for x in keep if x["trades"] and x["profit"] >= float(min_profit) - 1e-9]
            named.append(f"profit ${float(min_profit):g}+")
        if made_money:
            keep = [x for x in keep if x["trades"] and x["profit"] > 0]
            named.append("made money")
        if max_dip is not None:
            keep = [x for x in keep if x["trades"] and -x["worst_run_usd"] <= float(max_dip) + 1e-9]
            named.append(f"worst losing run ${float(max_dip):g} or less")
        if tfs:
            keep = [x for x in keep if x["tfs"] == tfs]
            named.append({"both": "4h and 1d", "4h": "4h only", "1d": "1d only"}.get(tfs, tfs))
        if live_only:
            keep = [x for x in keep if x["live"]]
            named.append("the live room's rules")
    sort = sort if sort in SORTS else "profit"
    field = {"worst_run": "worst_run_usd"}.get(sort, sort)
    keep = sorted(keep, key=lambda x: x["id"])
    if sort in ("id", "open_now"):
        keep = sorted(keep, key=lambda x: x[field], reverse=desc)
    else:                                          # a version with no trade sorts last, both ways
        has = [x for x in keep if x["trades"] and x[field] is not None]
        keep = sorted(has, key=lambda x: x[field], reverse=desc) + [x for x in keep if x not in has]
    per_page = max(1, min(int(per_page or PER_PAGE), 100))
    pages = max(1, -(-len(keep) // per_page))
    page = max(1, min(int(page or 1), pages))
    out = []
    for x in keep[(page - 1) * per_page:page * per_page]:
        out.append({**{k2: v for k2, v in x.items() if k2 != "tfs"},
                    "profit": _cents(x["profit"]), "worst_run_usd": _cents(x["worst_run_usd"]),
                    "open_marked": _cents(x["open_marked"])})
    traded = sum(1 for x in rows if x["trades"])
    empty = None
    if not keep:
        empty = (f"No room version matches {', '.join(named) or 'these days'} between "
                 f"{lab._when(lo)} and {lab._when(hi)}. All {len(rows)} different versions were "
                 f"checked ({len(st['rules'])} counting their twins); {traded} of them closed a "
                 f"trade in these days.")
    return {"ready": True, "rows": out, "page": page, "pages": pages, "per_page": per_page,
            "matched": len(keep), "different": len(rows), "versions": len(st["rules"]),
            "traded": traded, "filters": named, "empty_words": empty, "sort": sort, "desc": desc,
            "window": {"lo_ms": lo, "hi_ms": hi, "days": round(span, 2)},
            "since_ms": int(st["since_ms"]), "through_ms": int(st["through_ms"]),
            "day_ms": int(st["day_ms"]), "nights": int(st.get("nights", 0)),
            "built_s": int(st.get("built_s") or 0), "held": st.get("held", []),
            "recorded": len(st["trades"]), "open_total": len(st["open"]), "live_room": _live_copy(st),
            "tp_rule": " / ".join(st.get("targets", [])), "sl_rule": " / ".join(st.get("stops", [])),
            "risk_usd": base * scale, "base_risk_usd": base}


def room_trades(room: str, days: int | None = None, date_from: str | None = None,
                date_to: str | None = None, page: int = 1, per_page: int = PER_PAGE,
                risk: float | None = None, st: dict | None = None) -> dict:
    """One version's practice trades that closed in the days asked, newest first, paged, with the
    TOTAL PROFIT of every one of them; its open trades listed apart, never counted."""
    st, bad = _read(st)
    if bad:
        return {**bad, "found": False}
    key = (room or "").strip().upper().lstrip("#")
    g = next((g for g in _groups(st) if g["rule"]["id"] == key or key in g["same_as"]), None)
    if g is None:
        return {"ready": True, "found": False, "why": f"no room version has the id #{key}"}
    base = float(st.get("risk_usd") or 5.0)
    scale = (float(risk) / base) if risk is not None and float(risk) > 0 else 1.0
    lo, hi = _window(st, days, date_from, date_to)
    t = sorted((x for x in _mine(st, g["room"], _index(st["trades"])) if lo < x[T_EX] <= hi),
               key=lambda x: x[T_EX], reverse=True)
    per_page = max(1, min(int(per_page or PER_PAGE), 100))
    pages = max(1, -(-len(t) // per_page))
    page = max(1, min(int(page or 1), pages))

    def one(x):
        return {"coin": x[T_COIN], "tf": x[T_TF], "setting": x[T_SET], "strategy": x[T_CID],
                "side": x[T_SIDE], "entry_ms": x[T_EN], "entry": lab._px(x[T_EPX]),
                "exit_ms": x[T_EX], "exit": lab._px(x[T_XPX]),
                "pnl": _cents(x[T_PNL] * scale), "leverage": x[T_LEV]}
    pnl = [x[T_PNL] * scale for x in t]
    op = sorted(_mine(st, g["room"], _index(st["open"])), key=lambda x: x[T_EN], reverse=True)
    return {"ready": True, "found": True, "id": g["rule"]["id"],
            "trades": [one(x) for x in t[(page - 1) * per_page:page * per_page]],
            "page": page, "pages": pages, "per_page": per_page, "matched": len(t),
            "wins": sum(1 for v in pnl if v > 0), "total_profit": _cents(sum(pnl)),
            "open": [one(x) for x in op], "window": {"lo_ms": lo, "hi_ms": hi}}


def status() -> dict:
    try:
        st = load()
    except ForwardUnreadable as exc:
        return {"deployed": None, "error": str(exc)}
    if st is None:
        return {"deployed": False}
    return {"deployed": True, "since_ms": st["since_ms"], "day_ms": st["day_ms"],
            "through_ms": st["through_ms"], "nights": st.get("nights", 0),
            "versions": len(st["rules"]), "recorded": len(st["trades"]), "open": len(st["open"]),
            "held": st.get("held", [])}


def main(argv: list[str] | None = None) -> int:
    import sys

    args = sys.argv[1:] if argv is None else argv
    cmd = args[0] if args else "status"
    if cmd == "deploy":
        if lab.running():
            print("the room comparison is building now; switch on after it ends")
            return 1
        out = deploy()
        print(f"switched on {out['versions']} room versions in practice from {lab._when(out['since_ms'])}")
        return 0
    if cmd == "advance":
        print(after_build())
        return 0
    print(status())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
