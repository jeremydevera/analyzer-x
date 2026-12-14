"""Defects the final whole-branch review of Auto trade v3 found (Dec 14, 2026), each pinned.

Each test failed on the code as first committed (0eed136).
"""
from __future__ import annotations

import calendar
import zlib

import pytest

from tradingagents import v3_forward as vfw, v3_room as vr

H = 3_600_000
DAY = 86_400_000
BASE = calendar.timegm((2026, 12, 14, 0, 30, 0)) * 1000


def day(n):
    return BASE + n * DAY


@pytest.fixture(autouse=True)
def _home(monkeypatch, tmp_path):
    monkeypatch.setattr(vr, "home", lambda: tmp_path)
    monkeypatch.setattr(vfw, "plan_now", lambda now_ms, **k: {"id": "plan"})
    return tmp_path


def _cand(i, coin=None):
    return {"id": f"ID{i:05d}", "coin": coin or f"C{i:03d}_USDT", "family": "v3_trend", "tf": "1d",
            "setting": "n50", "filter": "btc_mood"}


def _sc(per_trade=0.5, **over):
    sc = {"trades": 40, "profit": per_trade * 40, "per_trade": per_trade, "whole_months": 5,
          "green": 5, "last_month": 1.0, "last30_trades": 0, "last30_profit": 0.0,
          "luck_share": 0.0, "gap": 0.0003}
    sc.update(over)
    return sc


def _walker(table, seen=None):
    def walk(cand, now_ms):
        if seen is not None:
            seen.append(cand["id"])
        v = table.get(cand["id"], _sc(per_trade=-0.1, profit=-4.0))
        if isinstance(v, Exception):
            raise v
        return v
    return walk


def test_a_switched_off_room_still_follows_what_is_open(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    st = vr.load_state()
    st["enabled"] = False
    vr.save_state(st)
    order = []
    monkeypatch.setattr(vr, "run_day", lambda now_ms, **k: order.append("day") or {})
    monkeypatch.setattr(vr, "follow_pass", lambda now_ms=None, **k: order.append("follow") or {})
    monkeypatch.setattr(vr, "_LAST_TRY", 0.0)
    vr.tick(day(3) / 1000)
    assert order == ["follow"]                       # no new decisions, the open trades still end


def test_a_first_pass_where_every_walk_fails_is_not_a_finished_day():
    cands = [_cand(i) for i in range(6)]
    table = {c["id"]: RuntimeError("exchange down") for c in cands}
    out = vr.run_day(day(0), walk=_walker(table), cands=cands, log=lambda *a: None)
    st = vr.load_state()
    assert out["errors"] == 6
    assert st["day"] is None                          # the day is not done: the next tick tries again
    assert st["scored"] == {}                         # an unread candidate is not a scored one
    seen = []
    ok = {c["id"]: _sc() for c in cands}
    vr.run_day(day(0) + H, walk=_walker(ok, seen), cands=cands, log=lambda *a: None)
    assert sorted(seen) == sorted(c["id"] for c in cands)     # still the FIRST pass: everyone scored


def test_promote_refuses_what_the_demote_rule_would_drop_the_next_day():
    sc = _sc(last_month=-3.1)                         # the newest whole month lost
    ok, why = vr.promote_verdict(sc)
    assert not ok and "switched off at once" in why and "newest whole month" in why
    ok, why = vr.promote_verdict(_sc(last30_trades=12, last30_profit=-2.0))
    assert not ok and "switched off at once" in why


def test_a_switch_made_during_a_long_pass_is_not_lost():
    c = _cand(1)

    def walk(cand, now_ms):
        vr.switch(False)                              # the operator unticks the box mid-pass
        return _sc()
    vr.run_day(day(0), walk=walk, cands=[c], log=lambda *a: None)
    assert vr.load_state()["enabled"] is False


def test_re_promotion_keeps_the_first_stint_in_the_follower():
    x = _cand(1)
    off_ms = day(3)
    st = vr.load_state()
    st["past"] = [{**x, "since_ms": day(0), "off_ms": off_ms, "until_ms": off_ms + 14 * DAY,
                   "why": "lost"}]
    st["on"][x["id"]] = {**x, "since_ms": day(20), "why": "again"}
    vr.save_state(st)

    def run(body, fx=None, plan=None, now_ms=None):
        t1 = {"side": 1, "entry_ms": day(1), "entry": 1.0, "exit_ms": day(2), "exit": 1.0,
              "why": "TRAIL", "pnl": -11.0, "leverage": 10, "notional": 100.0, "measured_exit": True}
        t2 = {**t1, "entry_ms": day(21), "exit_ms": day(22), "pnl": 3.0}
        return {"trades": [t1, t2], "provenance": {"end_ms": now_ms}}
    vr.follow_pass(day(25), run=run, log=lambda *a: None)
    fol = vr.read_follow()
    assert len(fol["rows"]) == 2                      # the old stint and the new one
    assert fol["summary"]["profit"] == pytest.approx(-8.0)
    assert sorted(r["status"] for r in fol["rows"]) == ["off", "on"]
    v = vr.view(day(25))
    assert [r["state"] for r in v["on"]] == ["on"] and len(v["off"]) == 1
    assert v["off"][0]["profit"] == pytest.approx(-11.0)


def test_the_rotation_does_not_move_when_the_pool_changes():
    cands = [_cand(i) for i in range(30)]
    ids = sorted(c["id"] for c in cands)
    n = int(day(1)) // DAY
    mine = {i for i in ids if zlib.crc32(i.encode()) % 7 == n % 7}
    table = {c["id"]: _sc(per_trade=-0.1, profit=-4.0) for c in cands}
    vr.run_day(day(0), walk=_walker(table), cands=cands, log=lambda *a: None)
    seen = []
    # a different pool (three candidates gone) scores the SAME candidates today that it would have
    vr.run_day(day(1), walk=_walker(table, seen), cands=cands[3:], log=lambda *a: None)
    assert set(seen) == mine - {c["id"] for c in cands[:3]}


def test_an_unreadable_record_is_said_once_per_retry_window_not_every_tick(monkeypatch, _home, capsys):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    (_home / "state.json").write_bytes(b"{ no")
    monkeypatch.setattr(vr, "_LAST_TRY", 0.0)
    vr.tick(1000.0)
    vr.tick(1030.0)
    vr.tick(1060.0)
    assert capsys.readouterr().out.count("cannot be read") == 1


def test_a_pass_that_fails_before_its_loops_is_kept_where_the_screen_reads_it(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)

    def boom(now_ms, **k):
        raise RuntimeError("plan could not be read")
    monkeypatch.setattr(vr, "run_day", boom)
    monkeypatch.setattr(vr, "_LAST_TRY", 0.0)
    vr.tick(day(1) / 1000)
    v = vr.view(day(1))
    assert "plan could not be read" in v["last_error"]
    monkeypatch.setattr(vr, "run_day", lambda now_ms, **k: {})
    monkeypatch.setattr(vr, "follow_pass", lambda now_ms=None, **k: {})
    monkeypatch.setattr(vr, "_LAST_TRY", 0.0)
    vr.tick(day(1) / 1000 + 5000)
    assert vr.view(day(1))["last_error"] is None      # a good pass clears it


def test_the_status_carries_the_judged_day_as_an_instant_and_errors_carry_their_time():
    st = vr.load_state()
    st["day"] = "2026-12-14"
    st["errors"] = [{"at_ms": day(0), "id": "X", "text": "C001 1d: boom"}]
    vr.save_state(st)
    v = vr.view(day(1))
    assert v["status"]["day_ms"] == calendar.timegm((2026, 12, 14, 0, 0, 0)) * 1000
    assert v["status"]["errors"][0]["at_ms"] == day(0)


def test_the_trades_page_counts_the_closed_matched_trades_separately():
    from tradingagents import forecast_v2
    import json

    row = {"id": "ID00001", "coin": "C001_USDT", "tf": "1d", "status": "on", "closed": [
        {"side": 1, "entry_ms": 1, "entry": 1.0, "exit_ms": 2, "exit": 1.0, "why": "TRAIL",
         "pnl": 1.0, "leverage": 5, "notional": 100.0}],
        "open": [{"side": 1, "entry_ms": 3, "entry": 1.0, "exit_ms": 4, "exit": 1.0, "why": "END",
                  "pnl": 0.2, "leverage": 5, "notional": 100.0}]}
    forecast_v2.publish(vr.follow_path(), json.dumps({"ticked": 1, "ticked_s": 1, "rows": [row],
                                                       "failed": [], "summary": {}}))
    r = vr.trades_page()
    assert r["matched"] == 2 and r["matched_closed"] == 1
