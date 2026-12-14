"""State and the daily picker of the Auto trade v3 room (Task 3), with the walk injected.

ON ONE TIMELINE: day N of the room is `BASE + N * DAY`, a pass is made at 00:30 UTC of that day.
"""
from __future__ import annotations

import calendar
import json
import re
from pathlib import Path

import pytest

from tradingagents import v3_room as vr

DAY = 86_400_000
BASE = calendar.timegm((2026, 12, 14, 0, 30, 0)) * 1000


def day(n):
    return BASE + n * DAY


@pytest.fixture(autouse=True)
def _home(monkeypatch, tmp_path):
    monkeypatch.setattr(vr, "home", lambda: tmp_path)
    return tmp_path


def _cand(i, coin=None):
    coin = coin or f"C{i:03d}_USDT"
    return {"id": f"#ID{i:05d}", "coin": coin, "family": "v3_trend", "tf": "1d",
            "setting": "n50", "filter": "btc_mood"}


def _sc(per_trade=0.5, *, ok=True, **over):
    sc = {"trades": 40, "profit": per_trade * 40, "per_trade": per_trade, "whole_months": 5,
          "green": 5, "last_month": 1.0, "last30_trades": 0, "last30_profit": 0.0,
          "luck_share": 0.0, "gap": 0.0003}
    if not ok:
        sc["profit"], sc["per_trade"] = -5.0, -0.1
    sc.update(over)
    return sc


def _walker(table, seen=None):
    def walk(cand, now_ms):
        if seen is not None:
            seen.append(cand["id"])
        v = table.get(cand["id"], _sc(ok=False))
        if isinstance(v, Exception):
            raise v
        return v
    return walk


def test_the_first_pass_scores_every_candidate_and_promotes_the_best_twenty_by_profit_a_trade():
    cands = [_cand(i) for i in range(30)]
    table = {c["id"]: _sc(per_trade=0.1 + i * 0.01) for i, c in enumerate(cands)}
    seen = []
    out = vr.run_day(day(0), walk=_walker(table, seen), cands=cands, log=lambda *a: None)
    st = vr.load_state()
    assert sorted(seen) == sorted(c["id"] for c in cands)        # all 30 scored on the first pass
    assert len(st["on"]) == vr.MAX_ON == 20
    assert set(st["on"]) == {c["id"] for c in cands[10:]}         # the 20 best per trade
    assert out["promoted"] and len(out["promoted"]) == 20
    assert st["day"] == "2026-12-14"
    full = [v for k, v in st["scored"].items() if k not in st["on"] and v["ok"]]
    assert all("full" in v["text"] for v in full)                 # passed, but the room was full


def test_a_later_pass_re_judges_every_on_strategy_and_one_seventh_of_the_rest():
    cands = [_cand(i) for i in range(21)]
    table = {c["id"]: _sc(ok=False) for c in cands}
    table[cands[0]["id"]] = _sc()
    vr.run_day(day(0), walk=_walker(table), cands=cands, log=lambda *a: None)
    seen = []
    vr.run_day(day(1), walk=_walker(table, seen), cands=cands, log=lambda *a: None)
    assert cands[0]["id"] in seen                                   # an ON strategy: every pass
    others = [i for i in seen if i != cands[0]["id"]]
    assert 2 <= len(others) <= 3                                    # one seventh of the 20 others
    seen2 = list(seen)
    for n in range(2, 8):
        vr.run_day(day(n), walk=_walker(table, seen2), cands=cands, log=lambda *a: None)
    # over seven consecutive days every candidate is looked at
    assert {c["id"] for c in cands} <= set(seen2)


def test_a_strategy_is_demoted_with_its_reason_and_waits_fourteen_days():
    c = _cand(1)
    table = {c["id"]: _sc()}
    vr.run_day(day(0), walk=_walker(table), cands=[c], log=lambda *a: None)
    assert c["id"] in vr.load_state()["on"]
    table[c["id"]] = _sc(last30_trades=12, last30_profit=-2.0)
    out = vr.run_day(day(1), walk=_walker(table), cands=[c], log=lambda *a: None)
    st = vr.load_state()
    assert c["id"] not in st["on"] and c["id"] in st["off"]
    assert "lost" in st["off"][c["id"]]["why"]
    assert out["demoted"] == [c["id"]]
    table[c["id"]] = _sc()                                          # good again at once
    for n in range(2, 15):                                          # days 2..14: cooling
        vr.run_day(day(n), walk=_walker(table), cands=[c], log=lambda *a: None)
        assert c["id"] not in vr.load_state()["on"], f"back on day {n}, before 14 days"
    vr.run_day(day(15), walk=_walker(table), cands=[c], log=lambda *a: None)
    st = vr.load_state()
    assert c["id"] in st["on"] and c["id"] not in st["off"]


def test_one_on_strategy_per_coin():
    a, b = _cand(1, "SAME_USDT"), _cand(2, "SAME_USDT")
    table = {a["id"]: _sc(per_trade=0.3), b["id"]: _sc(per_trade=0.9)}
    vr.run_day(day(0), walk=_walker(table), cands=[a, b], log=lambda *a_: None)
    assert list(vr.load_state()["on"]) == [b["id"]]


def test_a_walk_that_raises_names_the_candidate_and_never_demotes_an_on_strategy():
    on, new = _cand(1), _cand(2)
    first = {on["id"]: _sc(), new["id"]: RuntimeError("boom")}   # the first pass scores everyone
    out0 = vr.run_day(day(0), walk=_walker(first), cands=[on, new], log=lambda *a: None)
    assert out0["errors"] == 1 and list(vr.load_state()["on"]) == [on["id"]]
    table = {on["id"]: RuntimeError("klines returned 0 bars")}
    out = vr.run_day(day(1), walk=_walker(table), cands=[on, new], log=lambda *a: None)
    st = vr.load_state()
    assert on["id"] in st["on"]                                  # a failed read is not a bad strategy
    named = " ".join(e["text"] for e in st["errors"])
    assert on["coin"] in named and "klines returned 0 bars" in named
    assert new["coin"] in named and "boom" in named
    assert out["errors"] == 1
    assert st["day"] == "2026-12-14"          # every walk of day 1 failed: not a finished day, tried again


def test_an_unreadable_record_stops_the_pass_and_is_never_overwritten(_home):
    p = _home / "state.json"
    p.write_bytes(b"{ this is not json")
    before = p.read_bytes()
    out = vr.run_day(day(0), walk=_walker({}), cands=[_cand(1)], log=lambda *a: None)
    assert "error" in out and "state.json" in out["error"]
    assert p.read_bytes() == before
    with pytest.raises(vr.RoomUnreadable):
        vr.load_state()


def test_the_empty_room_says_what_was_examined():
    cands = [_cand(i) for i in range(10)]
    vr.run_day(day(0), walk=_walker({}), cands=cands, log=lambda *a: None)
    st = vr.load_state()
    assert not st["on"]
    assert st["cand_count"] == 10
    assert len(st["scored"]) == 10
    words = vr.empty_words(st, day(0))
    assert "10 of 10" in words and "none passed" in words.lower()


def test_a_pass_the_same_day_does_nothing():
    c = _cand(1)
    vr.run_day(day(0), walk=_walker({c["id"]: _sc()}), cands=[c], log=lambda *a: None)
    seen = []
    out = vr.run_day(day(0) + 3600_000, walk=_walker({}, seen), cands=[c], log=lambda *a: None)
    assert seen == [] and out.get("skipped")


def test_a_room_switched_off_does_nothing():
    st = vr.load_state()
    st["enabled"] = False
    vr.save_state(st)
    seen = []
    out = vr.run_day(day(0), walk=_walker({}, seen), cands=[_cand(1)], log=lambda *a: None)
    assert seen == [] and out.get("skipped")


def test_every_decision_is_logged_once_with_its_words():
    c = _cand(1)
    vr.run_day(day(0), walk=_walker({c["id"]: _sc()}), cands=[c], log=lambda *a: None)
    rows = vr.load_state()["log"]
    assert [r["action"] for r in rows] == ["on"]
    assert rows[0]["id"] == c["id"] and rows[0]["coin"] == c["coin"] and rows[0]["text"]


def test_candidates_are_cheap_crypto_coins_times_the_four_combinations(tmp_path):
    import gzip

    def rec(coin, kind, slip):
        d = {"coin": coin, "kind": kind, "pre": {"flat_slip": slip}}
        with gzip.open(tmp_path / f"{coin}.json.gz", "wt", encoding="utf-8") as f:
            f.write(json.dumps(d))
    rec("CHEAP_USDT", "crypto", 0.0004)
    rec("EDGE_USDT", "crypto", 0.0005)
    rec("DEAR_USDT", "crypto", 0.0006)
    rec("GOLD_USDT", "metals", 0.0001)
    got = vr.candidates(tmp_path)
    assert {c["coin"] for c in got} == {"CHEAP_USDT", "EDGE_USDT"}
    assert len(got) == 2 * len(vr.COMBOS)
    assert len({c["id"] for c in got}) == len(got)
    assert all(c["filter"] == vr.FILTER for c in got)
    assert all(re.match(r"^#?[A-Z0-9]{6,}$", c["id"]) for c in got)


def test_the_module_has_no_order_path():
    src = Path(vr.__file__).read_text(encoding="utf-8")
    for name in ("mexc_futures", "gate_futures", "place_order", "submit_order", "create_order",
                 "auto_trader"):
        assert name not in src, name
