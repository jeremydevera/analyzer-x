"""The follower of the Auto trade v3 room (Task 4): ON strategies walked to now, a demoted one
finished but not extended, a failed walk keeping the last rows stale. The walk is injected.
"""
from __future__ import annotations

import calendar

import pytest

from tradingagents import v3_forward as vfw, v3_room as vr

H = 3_600_000
DAY = 86_400_000
NOW = calendar.timegm((2026, 12, 20, 12, 0, 0)) * 1000
SINCE = NOW - 10 * DAY


@pytest.fixture(autouse=True)
def _home(monkeypatch, tmp_path):
    monkeypatch.setattr(vr, "home", lambda: tmp_path)
    monkeypatch.setattr(vfw, "plan_now", lambda now_ms, **k: {"id": "plan"})
    return tmp_path


def _trade(entry_ms, why="TRAIL", pnl=1.0, exit_ms=None):
    return {"side": "long", "entry_ms": entry_ms, "entry": 1.0, "exit_ms": exit_ms or entry_ms + H,
            "exit": 1.01, "why": why, "pnl": pnl, "leverage": 20, "notional": 100.0,
            "measured_exit": True}


def _x(i):
    return {"id": f"#ID{i:05d}", "coin": f"C{i:03d}_USDT", "family": "v3_trend", "tf": "1d",
            "setting": "n50", "filter": "btc_mood"}


def _runner(by_coin, calls=None):
    def run(body, fx=None, plan=None, now_ms=None):
        if calls is not None:
            calls.append(body["sym"])
        v = by_coin[body["sym"]]
        if isinstance(v, Exception):
            raise v
        return {"trades": v, "provenance": {"end_ms": now_ms}}
    return run


def _room(on=(), off=()):
    st = vr.load_state()
    for x in on:
        st["on"][x["id"]] = {**x, "since_ms": SINCE, "why": "test"}
    for x, off_ms in off:
        st["off"][x["id"]] = {**x, "since_ms": SINCE, "off_ms": off_ms,
                              "until_ms": off_ms + 14 * DAY, "why": "lost"}
    vr.save_state(st)


def test_a_trade_opened_after_the_demotion_is_not_counted_and_the_one_open_at_it_is_finished():
    x = _x(1)
    off_ms = NOW - 3 * DAY
    _room(off=[(x, off_ms)])
    trades = [_trade(SINCE + DAY, pnl=1.5),                                  # before the demotion
              _trade(off_ms - H, pnl=-2.0, exit_ms=off_ms + DAY),            # open AT it: finished
              _trade(off_ms + DAY, pnl=9.0),                                 # opened after: dropped
              _trade(off_ms + 2 * DAY, why="END", pnl=4.0)]                  # opened after, open
    out = vr.follow_pass(NOW, run=_runner({x["coin"]: trades}), log=lambda *a: None)
    row = vr.read_follow()["rows"][0]
    assert row["status"] == "off"
    assert [t["pnl"] for t in row["closed"]] == [1.5, -2.0]
    assert row["open"] == []
    assert row["profit"] == pytest.approx(-0.5)
    assert out["followed"] == 1


def test_an_off_strategy_with_no_open_trade_leaves_the_follower():
    x = _x(1)
    off_ms = NOW - 3 * DAY
    _room(off=[(x, off_ms)])
    run1 = _runner({x["coin"]: [_trade(SINCE + DAY, pnl=1.0)]})
    vr.follow_pass(NOW, run=run1, log=lambda *a: None)
    assert vr.read_follow()["rows"][0]["finished"] is True
    calls = []
    vr.follow_pass(NOW + H, run=_runner({x["coin"]: []}, calls), log=lambda *a: None)
    assert calls == []                                    # not walked again
    assert vr.read_follow()["rows"][0]["closed"][0]["pnl"] == 1.0   # its result is kept


def test_an_off_strategy_still_holding_a_trade_is_walked_again_until_it_ends():
    x = _x(1)
    off_ms = NOW - 3 * DAY
    _room(off=[(x, off_ms)])
    open_trade = _trade(off_ms - H, why="END", pnl=0.7)
    vr.follow_pass(NOW, run=_runner({x["coin"]: [open_trade]}), log=lambda *a: None)
    row = vr.read_follow()["rows"][0]
    assert row["finished"] is False and len(row["open"]) == 1
    calls = []
    closed = _trade(off_ms - H, pnl=0.9, exit_ms=NOW + H)
    vr.follow_pass(NOW + 2 * H, run=_runner({x["coin"]: [closed]}, calls), log=lambda *a: None)
    assert calls == [x["coin"]]
    row = vr.read_follow()["rows"][0]
    assert row["finished"] is True and row["profit"] == pytest.approx(0.9)


def test_a_failed_walk_keeps_the_last_rows_stale_and_names_the_coin():
    a, b = _x(1), _x(2)
    _room(on=[a, b])
    ok = {a["coin"]: [_trade(SINCE + DAY, pnl=2.0)], b["coin"]: [_trade(SINCE + DAY, pnl=3.0)]}
    vr.follow_pass(NOW, run=_runner(ok), log=lambda *a_: None)
    bad = {a["coin"]: [_trade(SINCE + DAY, pnl=2.0)], b["coin"]: RuntimeError("klines returned 0 bars")}
    out = vr.follow_pass(NOW + H, run=_runner(bad), log=lambda *a_: None)
    rows = {r["id"]: r for r in vr.read_follow()["rows"]}
    assert rows[b["id"]]["stale"] is True and rows[b["id"]]["profit"] == pytest.approx(3.0)
    assert not rows[a["id"]].get("stale")
    assert out["failed"] and b["coin"] in out["failed"][0]["text"]
    assert "klines returned 0 bars" in out["failed"][0]["text"]


def test_the_summary_adds_up_every_row():
    a, b = _x(1), _x(2)
    _room(on=[a, b])
    got = {a["coin"]: [_trade(SINCE + DAY, pnl=2.0), _trade(SINCE + 2 * DAY, pnl=-1.0)],
           b["coin"]: [_trade(SINCE + DAY, pnl=3.0)]}
    vr.follow_pass(NOW, run=_runner(got), log=lambda *a_: None)
    s = vr.read_follow()["summary"]
    assert s["trades"] == 3 and s["wins"] == 2 and s["profit"] == pytest.approx(4.0)


def test_an_unreadable_record_stops_the_follower_untouched(_home):
    (_home / "state.json").write_bytes(b"not json")
    out = vr.follow_pass(NOW, run=_runner({}), log=lambda *a: None)
    assert "error" in out
    assert (_home / "state.json").read_bytes() == b"not json"


def test_until_ms_default_changes_nothing():
    since = 100 * H
    trades = [_trade(since + H, pnl=2.0), _trade(since + 50 * H, pnl=3.0)]

    def run(body, fx=None, plan=None, now_ms=None):
        return {"trades": trades, "provenance": {"end_ms": now_ms}}
    got = vfw.follow(_x(1), {}, since, since + 200 * H, run=run)
    assert [t["pnl"] for t in got["closed"]] == [2.0, 3.0]
    cut = vfw.follow(_x(1), {}, since, since + 200 * H, run=run, until_ms=since + 10 * H)
    assert [t["pnl"] for t in cut["closed"]] == [2.0]
