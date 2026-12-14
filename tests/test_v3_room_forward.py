"""Every room version in practice (tradingagents/v3_room_forward.py).

The operator, Dec 14, 2026: "can you deploy all of them in auto trade v3 so that we can test how
much profit will it produce for each of the room strategy?"

ON ONE TIMELINE: day N is `FIRST + N * DAY` (FIRST = Jul 01, 2026 12:00am UTC); every build's
`now_ms`, the deploy moment and every trade are stamped on it - the timeline a nightly build walks.
"""
from __future__ import annotations

import calendar
import json
import re
from pathlib import Path

import numpy as np
import pytest

from tradingagents import v3_room_forward as fw, v3_room_lab as lab

DAY = 86_400_000
H = 3_600_000
FIRST = calendar.timegm((2026, 7, 1, 0, 0, 0)) * 1000
ROOT = Path(__file__).resolve().parent.parent


def day(n: float) -> int:
    return FIRST + int(n * DAY)


@pytest.fixture(autouse=True)
def _home(monkeypatch, tmp_path):
    monkeypatch.setattr(lab, "home", lambda: tmp_path)
    lab._CACHE.clear()
    return tmp_path


def cand(i, coin=None, tf="1d"):
    return {"id": f"#C{i:04d}", "coin": coin or f"K{i:03d}_USDT", "family": "v3_trend", "tf": tf,
            "setting": "n50", "filter": "btc_mood"}


def tr(en, ex, pnl, why="TRAIL"):
    """[entry ms, exit ms, profit, why, leverage, side, entry price, exit price]"""
    return [int(en), int(ex), float(pnl), why, 10, 1, 1.0, 1.0 + pnl / 100]


def history(per_trade, n=30, start=-95):
    """n closed trades every 3 days, the last closing on day -7: 14+ of them stay inside a 90-day
    judging window through day 44, so nothing drops out by age alone."""
    return [tr(day(start + 3 * k), day(start + 3 * k + 1), per_trade) for k in range(n)]


def rule(**over):
    r = {"judge": 90, "min_trades": 10, "win": 0.0, "money": True, "green": False, "luck": False,
         "demote": "fails", "max_on": 3, "tfs": "both"}
    r.update(over)
    r["id"] = lab.rule_id(r)
    return r


def doc(cands, trades, now, first=day(0)):
    return {"meta": {"now_ms": int(now), "first_day_ms": first, "risk_usd": 5.0, "built_s": now // 1000,
                     "targets": ["none; out on a close past its 50-day average"],
                     "stops": ["a trailing stop 3 x ATR(20), never loosened"]},
            "cands": cands, "book": lab.Book(cands, trades), "rooms": []}


A, B, C = cand(1), cand(2), cand(3, tf="4h")
R3 = rule()                        # all three on from day 0
R1 = rule(max_on=1)                # only the best one
SINCE = day(40) + 20 * H


def build1():
    return doc([A, B, C], {A["id"]: history(1.0), B["id"]: history(2.0), C["id"]: history(3.0)},
               day(40) + 11 * H)


def build2(**trades_over):
    t = {A["id"]: history(1.0) + [tr(day(40) + 12 * H, day(41), 9.0),      # opened before deploy
                                  tr(day(41) + H, day(42), 3.0)],
         B["id"]: history(2.0) + [tr(day(42), day(42) + 5 * H, -2.0)],
         C["id"]: history(3.0) + [tr(day(42) + 3 * H, day(43) + 2 * H, 0.7, "END")]}
    t.update(trades_over)
    return doc([A, B, C], t, day(43) + 2 * H)


def deployed(rules=(R3, R1)):
    fw.deploy(build1(), luck={}, now_ms=SINCE, rules=list(rules))


# ----------------------------------------------------------------------------- deploy
def test_deploy_holds_each_version_s_strategies_as_they_stand_and_counts_nothing_before_it():
    deployed()
    st = fw.load()
    assert st["since_ms"] == SINCE and st["day_ms"] == day(40)
    assert sorted(st["rooms"][R3["id"]]["on"]) == [A["id"], B["id"], C["id"]]
    assert list(st["rooms"][R1["id"]]["on"]) == [C["id"]]            # best profit a trade
    assert st["trades"] == [] and st["open"] == []
    with pytest.raises(fw.AlreadyDeployed):
        fw.deploy(build1(), luck={}, now_ms=SINCE + H, rules=[R3])


def test_a_trade_counts_only_when_opened_after_the_deploy_by_a_strategy_that_was_on():
    deployed()
    fw.after_build(build2(), luck={})
    got = fw.query(st=fw.load())
    rows = {r["id"]: r for r in got["rows"]}
    three = rows[R3["id"]]
    assert three["trades"] == 2 and three["wins"] == 1 and three["losses"] == 1
    assert three["profit"] == pytest.approx(1.0)                    # +3 and -2; not the +9 before
    assert three["open_now"] == 1 and three["open_marked"] == pytest.approx(0.7)
    one = rows[R1["id"]]
    assert one["trades"] == 0 and one["open_now"] == 1               # only C, which is still open


def test_the_record_is_add_only_and_a_build_twice_adds_nothing():
    deployed()
    fw.after_build(build2(), luck={})
    fw.after_build(build2(), luck={})
    assert len(fw.load()["trades"]) == 2
    later = build2(**{A["id"]: history(1.0) + [tr(day(41) + H, day(42), 99.0)], B["id"]: history(2.0)})
    later["meta"]["now_ms"] = day(44)
    fw.after_build(later, luck={})
    t = {(x[0], x[4]): x[6] for x in fw.load()["trades"]}
    assert t[(A["id"], day(41) + H)] == 3.0                         # never rewritten
    assert (B["id"], day(42)) in t                                  # never taken away


def test_a_strategy_holds_one_trade_at_a_time_in_the_record():
    """A later night's walk starts a day later; if it lands A's trade at another entry minute, the
    record must not hold two overlapping trades of one strategy."""
    deployed()
    fw.after_build(build2(), luck={})
    later = build2(**{A["id"]: history(1.0) + [tr(day(41) + 5 * H, day(42) + 3 * H, 4.0)]})
    later["meta"]["now_ms"] = day(44)
    fw.after_build(later, luck={})
    mine = [t for t in fw.load()["trades"] if t[0] == A["id"]]
    assert [(t[4], t[6]) for t in mine] == [(day(41) + H, 3.0)]


def test_the_page_says_how_much_the_live_rules_copy_shares_with_the_real_room(monkeypatch, tmp_path):
    """On the first real switch-on the live rules' copy held 7 of the real room's 20 strategies:
    the row may never pass for the room itself."""
    monkeypatch.setattr(fw, "_live_room_on", lambda: {A["id"], "#OTHER001"})
    live = rule(judge=180, min_trades=30, money=True, green=True, luck=True, demote="live",
                max_on=20, tfs="both")
    assert lab.is_live(live)
    fw.deploy(build1(), luck={}, now_ms=SINCE, rules=[live, R3])
    got = fw.query(st=fw.load())
    assert got["live_room"] == {"id": live["id"], "same": 0, "of": 2, "holds": 0}
    ui = (ROOT / "webapp/src/components/trade-v3/V3RoomVersions.tsx").read_text(encoding="utf-8")
    assert '" (live room)"' not in ui and "the live room's rules" in ui


def test_the_record_is_read_once_until_it_changes(monkeypatch):
    deployed()
    reads = []
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: reads.append(self.name) or real(self, *a, **k))
    fw.query()
    fw.query()
    assert reads.count("forward.json") == 1


def test_a_decision_is_carried_forward_never_made_again_from_the_start():
    """C was switched on before the deploy; a later build whose history would never have switched
    it on does not take it back - only a new midnight's switch-off can."""
    deployed([rule(demote="live")])
    r = rule(demote="live")
    short = history(3.0, n=5) + [tr(day(41) + H, day(41) + 9 * H, 4.0)]
    fw.after_build(build2(**{C["id"]: short}), luck={})
    st = fw.load()
    assert C["id"] in st["rooms"][r["id"]]["on"]
    mine = fw.room_trades(r["id"], st=st)
    assert (C["id"], day(41) + H) in {(t["strategy"], t["entry_ms"]) for t in mine["trades"]}


def test_a_new_midnight_switches_off_by_the_rules_and_the_open_trade_is_finished():
    deployed([R3])
    losing = history(1.0) + [tr(day(40) + 21 * H, day(41) - H, -30.0),     # the 90 days now lose
                             tr(day(41) + 2 * H, day(41) + 6 * H, 5.0)]      # opened after the off
    fw.after_build(build2(**{A["id"]: losing}), luck={})
    st = fw.load()
    room = st["rooms"][R3["id"]]
    assert A["id"] not in room["on"] and room["cool"][A["id"]] == day(41) + lab.COOLDOWN_MS
    assert [A["id"], day(0), day(41)] in room["stints"]
    mine = fw.room_trades(R3["id"], st=st)
    keys = {(t["strategy"], t["entry_ms"]) for t in mine["trades"]}
    assert (A["id"], day(40) + 21 * H) in keys                       # opened while on: counted
    assert (A["id"], day(41) + 2 * H) not in keys                    # opened after the off: not


def test_a_strategy_tonight_s_build_could_not_measure_is_held_and_named_never_dropped():
    deployed([R3])
    d = build2()
    d["cands"] = [A, B]
    d["book"] = lab.Book([A, B], {A["id"]: history(1.0), B["id"]: history(2.0)})
    out = fw.after_build(d, luck={})
    st = fw.load()
    assert C["id"] in st["rooms"][R3["id"]]["on"]
    assert out["held"] == [C["id"]] and C["id"] in st["held"]


def test_a_held_strategy_keeps_its_coin_and_its_place():
    deployed([R1])                                       # R1 holds C, the only place
    d = build2()
    d["cands"] = [A, B]
    d["book"] = lab.Book([A, B], {A["id"]: history(1.0), B["id"]: history(2.0)})
    fw.after_build(d, luck={})
    assert list(fw.load()["rooms"][R1["id"]]["on"]) == [C["id"]]    # A and B do not take its place


def test_an_unreadable_record_is_never_written_over(tmp_path):
    deployed()
    (tmp_path / "forward.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(fw.ForwardUnreadable):
        fw.after_build(build2(), luck={})
    assert (tmp_path / "forward.json").read_text(encoding="utf-8") == "{not json"
    got = fw.query()
    assert got["ready"] is False and "cannot be read" in got["why"]


def test_not_deployed_says_so_and_a_build_does_nothing():
    assert fw.query()["ready"] is False
    assert "not been switched on" in fw.query()["why"]
    assert fw.after_build(build2(), luck={})["deployed"] is False


# ----------------------------------------------------------------------------- the page
def _two_rooms_traded():
    deployed()
    fw.after_build(build2(), luck={})
    return fw.load()


def test_versions_holding_the_same_strategies_are_one_row():
    a, b = rule(), rule(judge=180)             # the same three on, the same days
    fw.deploy(build1(), luck={}, now_ms=SINCE, rules=[a, b, R1])
    fw.after_build(build2(), luck={})
    got = fw.query(st=fw.load())
    assert got["versions"] == 3 and got["different"] == 2
    first = next(r for r in got["rows"] if r["id"] in (a["id"], b["id"]))
    assert len(first["same_as"]) == 1


def test_every_floor_is_applied_on_the_server_and_named():
    st = _two_rooms_traded()
    got = fw.query(min_trades=1, st=st)
    assert [r["id"] for r in got["rows"]] == [R3["id"]] and got["filters"] == ["1+ trades"]
    assert fw.query(min_profit=2, st=st)["matched"] == 0
    none = fw.query(min_win=90, st=st)
    assert none["matched"] == 0 and "checked" in none["empty_words"]
    assert fw.query(made_money=True, st=st)["matched"] == 1
    assert fw.query(max_dip=1, st=st)["matched"] == 0               # -$2.00 run; a 0-trade row never passes
    assert [r["id"] for r in fw.query(max_dip=3, st=st)["rows"]] == [R3["id"]]


def test_the_days_box_counts_trades_that_closed_in_them():
    st = _two_rooms_traded()
    got = fw.query(days=1, st=st)                                   # (day 42 2:00am, day 43 2:00am]
    three = next(r for r in got["rows"] if r["id"] == R3["id"])
    assert three["trades"] == 1 and three["profit"] == pytest.approx(-2.0)


def test_find_by_id_overrides_the_floors_and_risk_scales_every_dollar():
    st = _two_rooms_traded()
    got = fw.query(find=f"#{R1['id']}", min_trades=5, st=st)
    assert [r["id"] for r in got["rows"]] == [R1["id"]]
    big = fw.query(risk=10, st=st)
    three = next(r for r in big["rows"] if r["id"] == R3["id"])
    assert three["profit"] == pytest.approx(2.0) and big["risk_usd"] == 10
    log = fw.room_trades(R3["id"], risk=10, st=st)
    assert log["total_profit"] == pytest.approx(2.0) and log["matched"] == 2


def test_a_room_s_log_is_newest_first_with_the_whole_total():
    st = _two_rooms_traded()
    log = fw.room_trades(R3["id"], per_page=1, st=st)
    assert log["pages"] == 2 and len(log["trades"]) == 1 and log["total_profit"] == pytest.approx(1.0)
    assert log["trades"][0]["exit_ms"] == day(42) + 5 * H
    assert fw.room_trades("#NOPE1234", st=st)["found"] is False


def test_ten_a_page():
    rules = [rule(min_trades=10 + k) for k in range(3)] + [rule(max_on=1, judge=j) for j in (90, 180)]
    rules += [rule(tfs="1d", max_on=m) for m in (1, 2, 3)] + [rule(tfs="4h"), rule(win=0.5),
                                                             rule(win=0.6), rule(money=False)]
    fw.deploy(build1(), luck={}, now_ms=SINCE, rules=rules)
    got = fw.query(st=fw.load())
    assert got["per_page"] == 10 and len(got["rows"]) <= 10


# ----------------------------------------------------------------------------- the nightly build
def test_the_nightly_build_records_the_practice_and_a_failure_there_never_fails_the_build(monkeypatch):
    seen = []
    monkeypatch.setattr(lab, "build", lambda **k: {"ok": 1})
    monkeypatch.setattr(fw, "after_build", lambda **k: seen.append(1) or (_ for _ in ()).throw(RuntimeError("boom")))
    assert lab.nightly(log=lambda *a: None) == 0
    assert seen == [1]
    st = json.loads((lab.home() / "status.json").read_text(encoding="utf-8"))
    assert st["ok"] is True and "boom" in st["forward_error"]


def test_the_routes_and_the_section_exist():
    src = (ROOT / "tradingagents" / "api.py").read_text(encoding="utf-8")
    for route in ('"/api/v3/room/versions"', '"/api/v3/room/versions/trades"'):
        assert route in src
    page = (ROOT / "webapp/src/components/trade-v3/AutoTradeV3.tsx").read_text(encoding="utf-8")
    assert "V3RoomVersions" in page
    ui = (ROOT / "webapp/src/components/trade-v3/V3RoomVersions.tsx").read_text(encoding="utf-8")
    for q in ("days", "date_from", "date_to", "min_win", "min_trades", "min_profit", "made_money",
              "max_dip", "find", "risk", "sort", "page"):
        assert f'"{q}"' in ui, q
    for col in ("ID", "Win rate", "Wins / losses", "Trades", "PROFIT / TOTAL $", "A trade",
                "Worst losing run", "TP", "SL", "Leverage", "Open now", "TOTAL PROFIT"):
        assert col in ui, col
    assert "fmtWhenMs" in ui and "toLocale" not in ui
    assert not re.search(r"rows\??\.filter\(", ui)
