"""Auto trade v3 watches its open trades on the LIVE price (operator, Dec 15, 2026: "i want a
live websocket instead refreshing every hour, i might get liquidated with your strategy").

One websocket (`live_price.PriceFeed`, the exchange's public ticker and trades) in the API's own
thread, `v3-room-live`, subscribed to the coins the room holds a trade on. Every couple of
seconds it:

* walks the new ticks of each open trade against the stop the trade holds - a trailing stop is
  checked FIRST and then moved behind the tick, never loosened (`v3_rules.trail_walk`'s order);
* when a tick touches the stop, starts the follower AT ONCE, as soon as the minute of the touch
  has closed (`SETTLE_S`), so the exit is booked minutes after it happened instead of up to an
  hour later. The feed is a TRIGGER, exactly as in the runner (CLAUDE.md "the feed's barrier
  check is a trigger, not a decision"): the engine, over that minute, still decides the exit;
* when a candle of a strategy's timeframe closes, starts the follower `CLOSE_SETTLE_S` later,
  so a new entry or a close past the average shows within two minutes, not ten;
* writes `<room>/live.json` for the screen: each open trade's price now, the stop it holds,
  how far away that is, its liquidation price (`1/leverage - maintenance rate`, the contract's
  own rate; unknown is said, never 0) and its profit if closed at this price.

Practice only: it places no order and holds no key. A feed that is down is SAID, and no price
is shown from it (label-must-match-data); the hourly follower keeps running either way.
"""
from __future__ import annotations

import json
import os
import threading
import time

POLL_S = 2.0                # how often the watcher looks at the feed
SETTLE_S = 75               # after a touched minute closes, before the follower is asked
CLOSE_SETTLE_S = 90         # after a candle closes, before the follower is asked
RETRY_S = 120               # a pass that could not start (lock held) is asked again after this
TF_S = {"15m": 900, "30m": 1800, "1h": 3600, "4h": 14400, "1d": 86400}
MMR_RETRY_S = 600


def home():
    from tradingagents import v3_room

    return v3_room.home()


def _side(t: dict) -> int:
    return 1 if t["side"] in ("long", 1) else -1


def walk_ticks(t: dict, stop: float, ticks) -> tuple[float, tuple | None]:
    """The trade's stop walked over `ticks` [(ts, price)], oldest first: each tick is checked
    against the stop first (a touch stops), then a trail moves `trail_dist` behind it, never
    loosened. Returns (the stop now, (touch ts, stop touched) or None)."""
    s, d = _side(t), t.get("trail_dist")
    for ts, p in ticks:
        if (s == 1 and p <= stop) or (s == -1 and p >= stop):
            return stop, (ts, stop)
        if d:
            stop = max(stop, p - d) if s == 1 else min(stop, p + d)
    return stop, None


def assess(t: dict, price: float | None, stop: float | None, mmr: float | None) -> dict:
    """What the screen prints for one open trade at `price` (None: no live price)."""
    s, entry, lev = _side(t), float(t["entry"]), int(t["leverage"] or 0)
    liq = entry * (1 - s * (1.0 / lev - mmr)) if (mmr is not None and lev > 0) else None
    out = {"price": price, "stop": stop, "liq_px": liq, "to_stop_pct": None,
           "to_liq_pct": None, "pnl_now": None}
    if price:
        if stop is not None:
            out["to_stop_pct"] = s * (price - stop) / price * 100
        if liq is not None:
            out["to_liq_pct"] = s * (price - liq) / price * 100
        # the walk's own figure (every cost charged at its last price) moved to this price
        out["pnl_now"] = round(float(t["pnl"]) + float(t["notional"]) * s
                               * (price - float(t["exit"])) / entry, 4)
    return out


class Watcher:
    def __init__(self, feed=None, read=None, mmr_of=None):
        if feed is None:
            from tradingagents import live_price

            feed = live_price.PriceFeed()
        if read is None:
            from tradingagents import v3_room

            read = v3_room.read_follow
        self.feed, self.read = feed, read
        self.mmr_of = mmr_of or self._mmr
        self.state: dict = {}
        self.asked_close: dict = {}
        self._mmr_cache: dict = {}
        self._pass: threading.Thread | None = None

    # -- the contract's maintenance rate, read once a coin
    def _mmr(self, coin: str):
        got = self._mmr_cache.get(coin)
        if got and (got[0] is not None or time.time() - got[1] < MMR_RETRY_S):
            return got[0]
        try:
            from tradingagents import v3_engine
            from tradingagents.dataflows import exchange as fx

            v = float(v3_engine.contract_of(fx.contract_spec(coin))["mmr"])
        except Exception:                                      # noqa: BLE001 - said as unknown
            v = None
        self._mmr_cache[coin] = (v, time.time())
        return v

    def start_pass(self, why: str) -> None:
        """The follower, now, in its own thread (one at a time; the room's lock decides)."""
        if self._pass and self._pass.is_alive():
            return
        from tradingagents import v3_room

        def go():
            print(f"[v3-room live] {why}: following now", flush=True)
            got = v3_room.locked(lambda: v3_room.follow_pass())
            if got is None:
                print("[v3-room live] another pass holds the room; asked again soon", flush=True)
        self._pass = threading.Thread(target=go, name="v3-room-live-pass", daemon=True)
        self._pass.start()

    def step(self, now_s: float | None = None) -> dict:
        from tradingagents import forecast_v2
        from tradingagents.positions_view import fmt_when

        now_s = time.time() if now_s is None else float(now_s)
        rec = self.read() or {}
        rows_in = rec.get("rows", [])
        opens = [(r, t) for r in rows_in for t in r.get("open", [])]
        self.feed.start()
        self.feed.track({r["coin"] for r, _t in opens})
        connected = not self.feed.stale()
        ticked = int(rec.get("ticked_s") or 0)
        out, seen = [], set()
        for r, t in opens:
            key = (r["id"], int(t["entry_ms"]))
            seen.add(key)
            base = (ticked, int(t["exit_ms"]), t.get("stop_now"))
            st = self.state.get(key)
            if st is None or st["base"] != base:
                last = int(t["exit_ms"]) / 1000
                if st is not None:               # ticks already looked at are not walked again
                    last = max(last, st["last"])
                st = {"base": base, "stop": t.get("stop_now"), "last": last, "hit": None,
                      "fired": False}
                self.state[key] = st
            ticks = self.feed.ticks_since(r["coin"], st["last"]) if connected else None
            if ticks:
                if st["hit"] is None and st["stop"] is not None:
                    st["stop"], st["hit"] = walk_ticks(t, float(st["stop"]), ticks)
                st["last"] = ticks[-1][0]
            lp = self.feed.last(r["coin"]) if connected else None
            price = float(lp[0]) if lp else None
            row = {"strategy": r["id"], "coin": r["coin"], "tf": r["tf"], "side": t["side"],
                   "entry": t["entry"], "entry_ms": t["entry_ms"], "leverage": t["leverage"],
                   "notional": t["notional"],
                   **assess(t, price, st["stop"], self.mmr_of(r["coin"])),
                   "price_s": float(lp[1]) if lp else None,
                   "touched": None if st["hit"] is None else fmt_when(st["hit"][0])}
            out.append(row)
            hit = st["hit"]
            if hit and not st["fired"] and now_s >= hit[0] - hit[0] % 60 + 60 + SETTLE_S:
                st["fired"] = True
                self.start_pass(f"{r['coin']} {r['tf']} touched its stop {hit[1]:g} at "
                                f"{fmt_when(hit[0])}")
        for k in [k for k in self.state if k not in seen]:
            self.state.pop(k)
        # a candle of a followed strategy's timeframe closed since the last pass
        for tf in sorted({r["tf"] for r in rows_in if r.get("status") == "on"}):
            span = TF_S.get(tf)
            if not span:
                continue
            b = now_s - now_s % span
            asked_b, asked_at = self.asked_close.get(tf, (None, 0.0))
            if ticked < b and now_s >= b + CLOSE_SETTLE_S \
                    and (asked_b != b or now_s - asked_at >= RETRY_S):
                self.asked_close[tf] = (b, now_s)
                self.start_pass(f"a {tf} candle closed at {fmt_when(b)}")
                break
        body = {"connected": connected, "written_s": now_s, "followed_s": ticked or None,
                "coins": sorted({r["coin"] for r, _t in opens}), "rows": out}
        forecast_v2.publish(home() / "live.json", json.dumps(body))
        return body


def read() -> dict:
    """The screen's view: the watcher's last file and how old it is (a watcher that stopped
    writing reads as stopped, never as its last price)."""
    p = home() / "live.json"
    try:
        body = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"running": False, "connected": False, "rows": [],
                "why": "the live watcher has not written yet"}
    age = time.time() - float(body.get("written_s") or 0)
    body["age_s"] = round(age, 1)
    body["running"] = age < 30
    if not body["running"]:
        body["connected"] = False
        for r in body["rows"]:
            r.update(price=None, pnl_now=None, to_stop_pct=None, to_liq_pct=None)
        body["why"] = f"the live watcher stopped writing {int(age)} s ago"
    return body


def run_forever() -> None:
    """The API's thread. Never under pytest; a failing step is said once a minute."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    w, said = Watcher(), 0.0
    while True:
        try:
            w.step()
        except Exception as exc:                               # noqa: BLE001
            if time.time() - said > 60:
                said = time.time()
                print(f"[v3-room live] a step failed: {type(exc).__name__}: {exc}", flush=True)
        time.sleep(POLL_S)
