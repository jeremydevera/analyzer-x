"""Auto trade v3 watches its open trades on the LIVE price (operator, Dec 15, 2026: "i want a
live websocket instead refreshing every hour, i might get liquidated with your strategy").

Every tick is checked against the stop the trade holds (a trail moved on by each tick, never
loosened); a touch starts the follower at once (the engine, over the minutes, still decides the
exit - the feed is a trigger, as in the runner); a candle close starts it too; and the screen
gets the price, the stop, the liquidation price and the profit now, every couple of seconds.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tradingagents import v3_room_live as live

H = 3_600_000
T0 = 1_797_336_000_000          # a 4h candle close (Dec 15, 2026, 12:00pm UTC)


def _short(**kw):
    t = {"side": "short", "entry_ms": T0 - 20 * H, "entry": 0.12117, "exit_ms": T0,
         "exit": 0.11859, "why": "END", "pnl": 1.64, "leverage": 11, "notional": 81.18,
         "stop_now": 0.12300, "trail_dist": 0.0040, "target_px": None}
    t.update(kw)
    return t


def _long(**kw):
    t = {"side": "long", "entry_ms": T0 - 8 * H, "entry": 100.0, "exit_ms": T0, "exit": 102.0,
         "why": "END", "pnl": 1.0, "leverage": 10, "notional": 50.0,
         "stop_now": 98.0, "trail_dist": 3.0, "target_px": None}
    t.update(kw)
    return t


def _record(*trades, ticked_s=T0 // 1000 + 600):
    return {"ticked_s": ticked_s, "rows": [
        {"id": f"S{i}", "coin": c, "tf": "4h", "status": "on", "open": [t], "closed": []}
        for i, (c, t) in enumerate(trades)]}


class FakeFeed:
    def __init__(self, ticks=None, connected=True):
        self.ticks = ticks or {}
        self.connected = connected
        self.tracked = set()

    def start(self):
        return True

    def track(self, syms):
        self.tracked = set(syms)

    def stale(self):
        return not self.connected

    def ticks_since(self, sym, since_s):
        rows = [(ts, p) for ts, p in self.ticks.get(sym, []) if ts > since_s]
        return rows or None

    def last(self, sym):
        rows = self.ticks.get(sym)
        return (rows[-1][1], rows[-1][0]) if rows else None


# --- the trail, tick by tick -----------------------------------------------------------------
def test_a_long_trail_follows_the_ticks_and_is_never_loosened():
    stop, hit = live.walk_ticks(_long(), 98.0, [(1, 103.0), (2, 102.0), (3, 104.5)])
    assert hit is None and stop == pytest.approx(101.5)      # 104.5 - 3, never back to 99


def test_a_tick_is_checked_against_the_stop_before_it_moves():
    stop, hit = live.walk_ticks(_long(), 98.0, [(1, 103.0), (2, 99.9)])
    assert hit == (2, 100.0)                                 # 103 - 3 = 100: 99.9 touches it


def test_a_short_stop_is_touched_from_below():
    stop, hit = live.walk_ticks(_short(), 0.12300, [(1, 0.1180), (2, 0.1222)])
    assert hit == (2, pytest.approx(0.1220))                 # 0.1180 + 0.0040


def test_a_fixed_stop_does_not_move():
    stop, hit = live.walk_ticks(_long(trail_dist=None), 98.0, [(1, 120.0), (2, 99.0)])
    assert hit is None and stop == 98.0


# --- what the screen shows -------------------------------------------------------------------
def test_the_liquidation_price_and_the_distances():
    a = live.assess(_short(), 0.1200, 0.1230, mmr=0.01)
    assert a["liq_px"] == pytest.approx(0.12117 * (1 + (1 / 11 - 0.01)))
    assert a["to_stop_pct"] == pytest.approx((0.1230 - 0.1200) / 0.1200 * 100)
    assert a["to_liq_pct"] == pytest.approx((a["liq_px"] - 0.1200) / 0.1200 * 100)


def test_profit_now_starts_from_the_walks_own_figure_with_its_costs():
    a = live.assess(_short(), 0.11759, 0.1230, mmr=0.01)
    # the walk's +1.64 was at 0.11859; 0.001 lower on a short of 81.18 notional entered at 0.12117
    assert a["pnl_now"] == pytest.approx(1.64 + 81.18 * (0.11859 - 0.11759) / 0.12117, abs=1e-4)


def test_an_unknown_maintenance_rate_is_said_never_zero():
    a = live.assess(_short(), 0.12, 0.123, mmr=None)
    assert a["liq_px"] is None and a["to_liq_pct"] is None


# --- when the follower runs at once ----------------------------------------------------------
def test_a_touch_starts_the_follower_once_its_minute_has_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "home", lambda: tmp_path)
    touch = T0 / 1000 + 1500.5
    feed = FakeFeed({"XLM_USDT": [(T0 / 1000 + 900, 0.1185), (touch, 0.1230)]})
    w = live.Watcher(feed=feed, read=lambda: _record(("XLM_USDT", _short())),
                     mmr_of=lambda c: 0.01)
    started = []
    w.start_pass = lambda why: started.append(why)
    w.step(touch + 10)                      # the minute is still forming: wait
    assert started == []
    w.step(touch - touch % 60 + 60 + live.SETTLE_S)
    assert len(started) == 1 and "XLM_USDT" in started[0]
    w.step(touch - touch % 60 + 60 + live.SETTLE_S + 5)
    assert len(started) == 1                # never twice for one touch


def test_a_candle_close_starts_the_follower(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "home", lambda: tmp_path)
    rec = _record(("XLM_USDT", _short()), ticked_s=T0 // 1000 + 600)
    w = live.Watcher(feed=FakeFeed(), read=lambda: rec, mmr_of=lambda c: 0.01)
    started = []
    w.start_pass = lambda why: started.append(why)
    nxt = T0 / 1000 + 4 * 3600
    w.step(nxt + 10)
    assert started == []
    w.step(nxt + live.CLOSE_SETTLE_S)
    assert started and "candle" in started[0]
    rec["ticked_s"] = int(nxt + live.CLOSE_SETTLE_S + 30)
    w.step(nxt + live.CLOSE_SETTLE_S + 40)
    assert len(started) == 1


def test_the_screen_file_names_every_open_trade_and_the_connection(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "home", lambda: tmp_path)
    feed = FakeFeed({"XLM_USDT": [(T0 / 1000 + 900, 0.1190)]})
    w = live.Watcher(feed=feed, read=lambda: _record(("XLM_USDT", _short())),
                     mmr_of=lambda c: 0.01)
    w.start_pass = lambda why: None
    w.step(T0 / 1000 + 901)
    got = json.loads((tmp_path / "live.json").read_text())
    assert got["connected"] is True and feed.tracked == {"XLM_USDT"}
    (r,) = got["rows"]
    assert r["strategy"] == "S0" and r["price"] == 0.1190 and r["stop"] == pytest.approx(0.1230)
    assert r["liq_px"] and r["pnl_now"] is not None


def test_a_down_feed_is_said_and_never_shown_as_a_price(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "home", lambda: tmp_path)
    feed = FakeFeed({"XLM_USDT": [(T0 / 1000 + 900, 0.1190)]}, connected=False)
    w = live.Watcher(feed=feed, read=lambda: _record(("XLM_USDT", _short())),
                     mmr_of=lambda c: 0.01)
    w.start_pass = lambda why: None
    w.step(T0 / 1000 + 901)
    got = json.loads((tmp_path / "live.json").read_text())
    assert got["connected"] is False
    assert got["rows"][0]["price"] is None


def test_the_route_and_the_tab_show_it():
    api = Path("tradingagents/api.py").read_text(encoding="utf-8")
    assert '"/api/v3/room/live"' in api and 'name="v3-room-live"' in api
    tab = Path("webapp/src/components/trade-v3/AutoTradeV3.tsx").read_text(encoding="utf-8")
    assert "/api/v3/room/live" in tab and "Liquidation" in tab
