"""The loop, the lock and the routes of the Auto trade v3 room (Task 5)."""
from __future__ import annotations

import calendar
import json

import pytest
from fastapi.testclient import TestClient

from tradingagents import v3_forward as vfw, v3_room as vr

H = 3_600_000
DAY = 86_400_000
NOW = calendar.timegm((2026, 12, 20, 12, 0, 0)) * 1000
SINCE = NOW - 10 * DAY


@pytest.fixture(autouse=True)
def _home(monkeypatch, tmp_path):
    monkeypatch.setattr(vr, "home", lambda: tmp_path)
    return tmp_path


@pytest.fixture()
def client():
    from tradingagents.api import app

    return TestClient(app)


def _x(i, coin=None):
    return {"id": f"#ID{i:05d}", "coin": coin or f"C{i:03d}_USDT", "family": "v3_trend",
            "tf": "1d", "setting": "n50", "filter": "btc_mood"}


def _trade(entry_ms, pnl, why="TRAIL", lev=11):
    return {"side": 1, "entry_ms": entry_ms, "entry": 1.0, "exit_ms": entry_ms + H, "exit": 1.01,
            "why": why, "pnl": pnl, "leverage": lev, "notional": 100.0, "measured_exit": True}


def _seed(n=3, trades_each=12):
    """n strategies ON, each with `trades_each` closed trades and one open one, in the follower."""
    st = vr.load_state()
    rows = []
    for i in range(1, n + 1):
        x = _x(i)
        st["on"][x["id"]] = {**x, "since_ms": SINCE, "why": "seeded"}
        closed = [_trade(SINCE + k * H * 5, 1.0 if k % 3 else -2.0) for k in range(trades_each)]
        rows.append({"id": x["id"], "coin": x["coin"], "family": x["family"], "tf": x["tf"],
                     "filter": x["filter"], "setting": x["setting"], "target": "the rule's exit",
                     "stop": "3 x ATR", "profit": sum(t["pnl"] for t in closed),
                     "wins": sum(1 for t in closed if t["pnl"] > 0),
                     "losses": sum(1 for t in closed if t["pnl"] <= 0), "worst_run_usd": -2.0,
                     "worst_run_trades": 1, "closed": closed,
                     "open": [_trade(NOW - H, 0.4, why="END")], "carried": 0,
                     "last_candle_ms": NOW, "status": "on", "since_ms": SINCE, "off_ms": None,
                     "key": f"{x['id']}@{SINCE}",
                     "finished": False})
    st["cand_count"] = 40
    vr.save_state(st)
    from tradingagents import forecast_v2

    forecast_v2.publish(vr.follow_path(), json.dumps(
        {"ticked": NOW, "ticked_s": NOW // 1000, "rows": rows, "failed": [],
         "summary": vfw.summary(rows)}))
    return rows


def test_the_room_route_has_every_field_the_screen_prints(client):
    _seed()
    r = client.get("/api/v3/room").json()
    assert r["ready"] and r["enabled"] is True
    assert any("Practice only" in w for w in r["rules"])
    assert r["status"]["on"] == 3 and r["status"]["off"] == 0 and r["status"]["candidates"] == 40
    row = r["on"][0]
    for k in ("id", "coin", "tf", "family", "setting", "filter", "target", "stop", "leverage",
              "profit", "wins", "losses", "win_rate", "worst_run_usd", "worst_run_trades",
              "trades", "open", "since_ms", "why", "state"):
        assert k in row, k
    assert row["leverage"] == 11 and row["trades"] == row["wins"] + row["losses"] == 12
    assert row["win_rate"] == pytest.approx(row["wins"] / 12)
    s = r["summary"]
    assert s["trades"] == 36 and s["profit"] == pytest.approx(sum(x["profit"] for x in r["on"]))


def test_the_room_route_before_any_pass_says_so(client):
    r = client.get("/api/v3/room").json()
    assert r["ready"] is False and r["on"] == [] and "first pass" in r["why"]
    assert any("Practice only" in w for w in r["rules"])


def test_the_room_route_names_an_unreadable_record_and_leaves_it(client, _home):
    (_home / "state.json").write_bytes(b"{ not json")
    r = client.get("/api/v3/room").json()
    assert r["ready"] is False and "cannot be read" in r["error"]
    assert (_home / "state.json").read_bytes() == b"{ not json"


def test_trades_are_paged_ten_at_a_time_and_filtered_in_the_query(client):
    _seed()
    a = client.get("/api/v3/room/trades").json()
    assert a["per_page"] == 10 and len(a["trades"]) == 10
    assert a["total"] == 3 * 12 + 3 and a["matched"] == a["total"] and a["pages"] == 4
    one = client.get("/api/v3/room/trades", params={"strategy": "#ID00002", "per_page": 50}).json()
    assert one["matched"] == 13 and all(t["strategy"] == "#ID00002" for t in one["trades"])
    assert one["total"] == a["total"]                              # total is the whole, matched the filter
    assert one["total_profit"] == pytest.approx(
        sum(t["pnl"] for t in one["trades"] if not t["open"]))
    coin = client.get("/api/v3/room/trades", params={"coin": "C003"}).json()
    assert coin["matched"] == 13
    last = client.get("/api/v3/room/trades", params={"page": 4}).json()
    assert len(last["trades"]) == 9


def test_the_total_profit_covers_every_matched_trade_not_just_the_page(client):
    rows = _seed()
    r = client.get("/api/v3/room/trades").json()
    assert len(r["trades"]) == 10
    assert r["total_profit"] == pytest.approx(sum(x["profit"] for x in rows))


def test_the_decisions_are_paged_newest_first(client):
    _seed()
    st = vr.load_state()
    st["log"] = [{"at_ms": NOW + i, "id": f"#ID{i:05d}", "coin": f"C{i}_USDT", "action": "on",
                  "text": f"t{i}"} for i in range(23)]
    vr.save_state(st)
    r = client.get("/api/v3/room/decisions").json()
    assert r["total"] == 23 and r["pages"] == 3 and len(r["decisions"]) == 10
    assert r["decisions"][0]["text"] == "t22"


def test_an_empty_room_says_what_was_examined(client):
    st = vr.load_state()
    st["cand_count"] = 160
    st["scored"] = {f"#S{i}": {"at_ms": NOW - DAY, "ok": False, "text": "x"} for i in range(30)}
    st["day"] = "2026-12-20"
    vr.save_state(st)
    r = client.get("/api/v3/room").json()
    assert "30 of 160" in r["status"]["empty_words"] and "none passed" in r["status"]["empty_words"]


def test_the_switch_route_turns_the_room_off_and_on(client):
    _seed()
    assert client.post("/api/v3/room/switch", json={"enabled": False}).json()["enabled"] is False
    assert client.get("/api/v3/room").json()["enabled"] is False
    assert vr.due_day(NOW + 5 * DAY, vr.load_state()) is False
    assert client.post("/api/v3/room/switch", json={"enabled": True}).json()["enabled"] is True


def test_the_day_pass_is_due_from_0020_utc_and_at_once_after_a_missed_day():
    st = vr.load_state()
    d0 = calendar.timegm((2026, 12, 20, 0, 0, 0)) * 1000
    assert vr.due_day(d0 + 5 * 60_000, st) is True                  # never run: at once
    st["day"] = "2026-12-19"
    assert vr.due_day(d0 + 10 * 60_000, st) is False                # 00:10 UTC: not yet
    assert vr.due_day(d0 + 21 * 60_000, st) is True                 # 00:21 UTC
    assert vr.due_day(d0 + 6 * DAY, st) is True                     # the PC was off for days
    st["day"] = "2026-12-20"
    assert vr.due_day(d0 + 5 * H, st) is False                      # done today


def test_a_missed_day_catches_up_in_one_pass_and_logs_each_decision_once():
    c = _x(1)
    calls = []

    def walk(cand, now_ms):
        calls.append(now_ms)
        return {"trades": 40, "profit": 20.0, "per_trade": 0.5, "whole_months": 5, "green": 5,
                "last_month": 1.0, "last30_trades": 0, "last30_profit": 0.0, "luck_share": 0.0,
                "gap": 0.0003}
    vr.run_day(NOW - 6 * DAY, walk=walk, cands=[c], log=lambda *a: None)
    out = vr.run_day(NOW, walk=walk, cands=[c], log=lambda *a: None)   # six days later, one pass
    assert out.get("errors") == 0
    log = vr.load_state()["log"]
    assert [r["action"] for r in log] == ["on"]                    # logged once, never per missed day
    assert vr.load_state()["day"] == "2026-12-20"


def test_the_tick_never_runs_under_pytest():
    assert vr.tick(NOW / 1000) is None


def test_the_tick_runs_the_day_pass_then_the_follower(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    order = []
    monkeypatch.setattr(vr, "run_day", lambda now_ms, **k: order.append("day") or {})
    monkeypatch.setattr(vr, "follow_pass", lambda now_ms=None, **k: order.append("follow") or {})
    monkeypatch.setattr(vr, "_LAST_TRY", 0.0)
    vr.tick(NOW / 1000)
    assert order == ["day", "follow"]


def test_a_second_pass_while_one_runs_is_refused_by_the_lock(monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    inner = []

    def slow(now_ms, **k):
        inner.append(vr.locked(lambda: "inner", NOW / 1000))        # the lock is held right now
        return {}
    monkeypatch.setattr(vr, "run_day", slow)
    monkeypatch.setattr(vr, "follow_pass", lambda now_ms=None, **k: {})
    monkeypatch.setattr(vr, "_LAST_TRY", 0.0)
    vr.tick(NOW / 1000)
    assert inner == [None]


def test_the_supervisor_starts_the_room_thread():
    from pathlib import Path

    src = (Path(__file__).resolve().parent.parent / "tradingagents" / "api.py").read_text(encoding="utf-8")
    assert 'name="v3-room"' in src and "v3_room" in src
