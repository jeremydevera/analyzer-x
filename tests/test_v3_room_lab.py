"""Room combinations for Backtest v3 (tradingagents/v3_room_lab.py).

The operator, Dec 14, 2026: "I filter it for past 7 days. What's the win rate for this specific
room? So I can compare all of them".

ON ONE TIMELINE: the replay's first day is Jul 01, 2026 12:00am UTC (`FIRST`), day N is
`FIRST + N * DAY`; every trade below is stamped on that same timeline, the one the replay walks.
"""
from __future__ import annotations

import calendar
import json
import random
import re
from pathlib import Path

import numpy as np
import pytest

from tradingagents import v3_page as vp, v3_room_lab as lab

DAY = 86_400_000
H = 3_600_000
FIRST = calendar.timegm((2026, 7, 1, 0, 0, 0)) * 1000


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


def history(per_trade, n=12, start=-80):
    """n closed trades before day 0, each making `per_trade`."""
    return [tr(day(start + 5 * k), day(start + 5 * k + 1), per_trade) for k in range(n)]


def rule(**over):
    r = {"judge": 90, "min_trades": 10, "win": 0.0, "money": True, "green": False, "luck": False,
         "demote": "fails", "max_on": 3, "tfs": "both"}
    r.update(over)
    r["id"] = lab.rule_id(r)
    return r


def run(r, cands, trades, days, luck=None):
    book = lab.Book(cands, trades)
    s = lab.stats(book, days, luck or {}, r["judge"])
    tf_of = np.array([c["tf"] for c in cands])
    return book, lab.replay(r, s, book, days, tf_of)


def on_days(book, got):
    return {book.cands[ci]["id"]: (on, off) for ci, on, off in got["stints"]}


# ----------------------------------------------------------------------------- the room versions
def test_every_combination_is_one_room_with_its_own_stable_id_and_the_live_room_is_one_of_them():
    rules = lab.all_rules()
    n = 1
    for v in lab.GRID.values():
        n *= len(v)
    assert len(rules) == n == 1728
    assert len({r["id"] for r in rules}) == n
    assert all(re.fullmatch(r"[A-Z2-7]{8}", r["id"]) for r in rules)
    assert lab.rule_id(dict(rules[5])) == rules[5]["id"]          # hashed from the rules, stable
    assert sum(lab.is_live(r) for r in rules) == 1


def test_the_rule_words_come_from_the_rule():
    w = lab.rule_words(rule(win=0.6, green=True, luck=True, demote="live", max_on=20, tfs="4h",
                            judge=180, min_trades=30))
    assert "last 180 days" in w and "30+ trades" in w and "won 60%+" in w
    assert f"{lab.LAB_RUNS} made as much" in w and "at most 20 on" in w and "4h only" in w
    assert "newest whole month loses" in w
    assert "no longer passes" in lab.rule_words(rule())


# ----------------------------------------------------------------------------- the replay
def test_a_room_judges_only_trades_closed_by_that_midnight():
    c = [cand(1)]
    base = history(1.0, n=9)
    at = base + [tr(day(-2), day(0), 1.0)]                       # closes AT 12:00am of day 0
    late = base + [tr(day(-2), day(0) + 1, 1.0)]                 # one millisecond after it
    days = [day(0), day(1)]
    s_at = lab.stats(lab.Book(c, {"#C0001": at}), days, {}, 90)
    s_late = lab.stats(lab.Book(c, {"#C0001": late}), days, {}, 90)
    assert s_at["n"][0, 0] == 10 and s_late["n"][0, 0] == 9      # known at 12:00am, not after
    assert s_late["n"][0, 1] == 10
    # a future that changes does not change an earlier day
    worse = base + [tr(day(-2), day(0) + 1, -500.0)]
    s_worse = lab.stats(lab.Book(c, {"#C0001": worse}), days, {}, 90)
    for k in ("n", "prof", "wins"):
        assert s_worse[k][0, 0] == s_late[k][0, 0]


def test_the_best_by_profit_a_trade_go_on_first_one_a_coin_up_to_the_limit():
    cs = [cand(1, "AAA_USDT", "4h"), cand(2, "AAA_USDT", "1d"), cand(3), cand(4), cand(5)]
    per = {"#C0001": 1.0, "#C0002": 0.9, "#C0003": 0.8, "#C0004": 0.7, "#C0005": 0.1}
    trades = {k: history(v) for k, v in per.items()}
    book, got = run(rule(max_on=3), cs, trades, [day(0)])
    assert set(on_days(book, got)) == {"#C0001", "#C0003", "#C0004"}   # #C0002 shares AAA
    assert got["on_now"] == 3


def test_a_strategy_switched_off_stays_off_for_fourteen_days():
    c = [cand(1)]
    trades = history(1.0) + [tr(day(3), day(4.5), -100.0),         # its 90 days now lose
                             tr(day(5), day(6.5), 300.0)]          # and make money again
    book, got = run(rule(), c, {"#C0001": trades}, [day(n) for n in range(30)])
    stints = sorted((on, off) for ci, on, off in got["stints"])
    assert stints[0] == (day(0), day(5))                          # off at the first midnight after
    assert stints[1][0] == day(5) + lab.COOLDOWN_MS               # back only after 14 days
    assert stints[1][1] is None


def test_a_room_counts_the_trades_opened_while_on_and_finishes_the_one_open_at_switch_off():
    c = [cand(1)]
    before = tr(day(-3), day(1), 50.0)                             # opened before switch-on
    during = tr(day(2), day(8.5), -100.0)                          # open when it is switched off
    after = tr(day(10), day(11), 7.0)                              # opened while off
    trades = history(1.0) + [before, during, after]
    book, got = run(rule(), c, {"#C0001": trades}, [day(n) for n in range(12)])
    assert on_days(book, got)["#C0001"] == (day(0), day(9))        # the loss closed on day 8.5
    taken = {(int(book.en[i]), int(book.ex[i])) for i in got["idx"]}
    assert taken == {(day(2), day(8.5))}


def test_the_live_switch_off_drops_a_cold_month_and_never_switches_on_what_it_would_drop():
    c = [cand(1), cand(2)]
    hot = history(5.0, n=16, start=-85)
    cold = hot + [tr(day(-28 + k), day(-27 + k), -3.0) for k in range(11)]   # 11 losses in 30 days
    trades = {"#C0001": hot, "#C0002": cold}
    book, got = run(rule(demote="live"), c, trades, [day(0)])
    assert set(on_days(book, got)) == {"#C0001"}                  # the 90 days still pass for both
    book, got = run(rule(demote="fails"), c, trades, [day(0)])
    assert set(on_days(book, got)) == {"#C0001", "#C0002"}


def test_beats_random_reads_the_newest_monthly_check():
    c = [cand(1), cand(2)]
    trades = {"#C0001": history(1.0), "#C0002": history(1.0)}
    jul = day(0)
    luck = {"#C0001": {f"90@{jul}": 0.05}, "#C0002": {f"90@{jul}": 0.5}}
    book, got = run(rule(luck=True), c, trades, [day(0)], luck)
    assert set(on_days(book, got)) == {"#C0001"}
    book, got = run(rule(luck=True), c, trades, [day(0)], {})      # no check: never a pass
    assert got["stints"] == []


def test_rooms_with_the_same_trades_are_listed_once():
    c = [cand(1), cand(2)]
    trades = {"#C0001": history(1.0) + [tr(day(1), day(2), 3.0)],
              "#C0002": history(-1.0) + [tr(day(2), day(3), -2.0)]}
    rules = [rule(max_on=3), rule(max_on=4), rule(money=False, min_trades=10)]
    got = lab.replay_all(lab.Book(c, trades), [day(n) for n in range(5)], {}, rules,
                         log=lambda *a: None)
    ids = [r["id"] for r in got["rooms"]]
    assert ids[0] == rules[0]["id"] and got["rooms"][0]["same_as"] == [rules[1]["id"]]
    assert rules[2]["id"] in ids                                   # takes the loser too: different
    assert len(got["ptr"]) == len(got["rooms"]) + 1


# ----------------------------------------------------------------------------- what the page asks
def _doc(rules=None):
    """Two rooms: #4h takes A (4h, wins), #1d takes B (1d, loses, then wins), over Jul 01 - Jul 31."""
    cs = [cand(1, "AAA_USDT", "4h"), cand(2, "BBB_USDT", "1d")]
    a = history(1.0) + [tr(day(k), day(k + 0.5), 2.0 if k % 3 else -1.0) for k in range(1, 30)]
    b = history(1.0) + [tr(day(k), day(k + 0.5), -1.5) for k in range(1, 20)] + \
        [tr(day(k), day(k + 0.5), 4.0) for k in range(20, 30)]
    rules = rules or [rule(tfs="4h", money=False), rule(tfs="1d", money=False)]
    book = lab.Book(cs, {"#C0001": a, "#C0002": b})
    got = lab.replay_all(book, [day(n) for n in range(31)], {}, rules, log=lambda *x: None)
    meta = {"now_ms": day(30), "first_day_ms": day(0), "risk_usd": 5.0, "versions": len(rules),
            "targets": ["none; out on a close past its 50-day average"],
            "stops": ["a trailing stop 3 x ATR(20), never loosened"]}
    return {"meta": meta, "cands": cs, "rooms": got["rooms"], "ptr": got["ptr"], "idx": got["idx"],
            "book": book, "figs": {}}, rules


def test_the_last_7_days_are_the_windows_own_win_rate_and_profit():
    doc, rules = _doc()
    got = lab.query(days=7, sort="id", desc=False, doc=doc)
    rows = {r["id"]: r for r in got["rows"]}
    a, b = rows[rules[0]["id"]], rows[rules[1]["id"]]
    # closes in (Jul 24, Jul 31]: days 23.5..29.5 -> 7 trades each
    ka = [k for k in range(1, 30) if day(23) < day(k + 0.5) <= day(30)]
    assert a["trades"] == len(ka) == 7
    assert a["wins"] == sum(1 for k in ka if k % 3)
    assert a["win_rate"] == pytest.approx(a["wins"] / 7)
    assert a["profit"] == vp.cents(sum(2.0 if k % 3 else -1.0 for k in ka))
    assert b["trades"] == 7 and b["wins"] == 7 and b["profit"] == 28.0
    whole = {r["id"]: r for r in lab.query(sort="id", desc=False, doc=doc)["rows"]}
    assert whole[rules[1]["id"]]["profit"] == vp.cents(-1.5 * 19 + 4.0 * 10)
    assert got["window"] == {"lo_ms": day(23), "hi_ms": day(30), "days": 7.0}


def test_every_floor_is_applied_on_the_server_and_named():
    doc, rules = _doc()
    got = lab.query(min_win=80, doc=doc)
    assert [r["id"] for r in got["rows"]] == []
    assert got["filters"] == ["win rate 80% or better"]
    assert "No room version matches win rate 80% or better" in got["empty_words"]
    assert "All 2 different versions were checked" in got["empty_words"]
    got = lab.query(days=7, min_win=80, doc=doc)
    assert [r["id"] for r in got["rows"]] == [rules[1]["id"]]
    got = lab.query(made_money=True, min_trades=20, tfs="4h", doc=doc)
    assert [r["id"] for r in got["rows"]] == [rules[0]["id"]]
    assert got["filters"] == ["4h only", "20+ trades", "made money"]
    got = lab.query(max_dip=2, doc=doc)                            # B's run of 19 losses: -28.50
    assert [r["id"] for r in got["rows"]] == [rules[0]["id"]]


def test_find_by_id_overrides_the_floors_and_keeps_the_days():
    doc, rules = _doc()
    got = lab.query(days=7, min_win=99, find=f"#{rules[0]['id'].lower()}", doc=doc)
    assert [r["id"] for r in got["rows"]] == [rules[0]["id"]]
    assert got["rows"][0]["trades"] == 7


def test_the_risk_box_scales_every_dollar_and_the_dollar_floors():
    doc, rules = _doc()
    five = {r["id"]: r for r in lab.query(sort="id", doc=doc)["rows"]}
    ten = {r["id"]: r for r in lab.query(sort="id", risk=10, doc=doc)["rows"]}
    for k in five:
        assert ten[k]["profit"] == vp.cents(five[k]["profit"] * 2)
        assert ten[k]["worst_run_usd"] == vp.cents(five[k]["worst_run_usd"] * 2)
    assert five[rules[0]["id"]]["profit"] == 31.0                   # A: 20 wins of 2.00, 9 of -1.00
    assert [r["id"] for r in lab.query(min_profit=40, risk=10, doc=doc)["rows"]] == [rules[0]["id"]]
    assert lab.query(min_profit=40, doc=doc)["rows"] == []        # the floor is read at the risk


def test_the_worst_losing_run_is_the_pages_own_rule():
    rng = random.Random(7)
    for _ in range(300):
        p = [rng.choice([-2.0, -1.0, 0.0, 1.5, 3.0]) * rng.random() for _ in range(rng.randint(0, 25))]
        p += [0.0] * rng.randint(0, 2)
        assert lab.worst_run(np.array(p)) == vp.worst_run(p)


def test_a_room_with_no_trade_in_the_days_sorts_last_both_ways():
    doc, rules = _doc()
    one = rule(tfs="4h", money=False, max_on=1, min_trades=500)    # never switches anything on
    doc, rules = _doc(rules=[rules[0], rules[1], one])
    for desc in (True, False):
        got = lab.query(sort="profit", desc=desc, doc=doc)
        assert got["rows"][-1]["id"] == one["id"] and got["rows"][-1]["trades"] == 0
        assert got["rows"][-1]["win_rate"] is None


def test_ten_a_page():
    doc, rules = _doc(rules=[rule(tfs="4h", money=False, max_on=k) for k in range(1, 3)]
                      + [rule(tfs="1d", money=False, max_on=1, min_trades=10 + k) for k in range(12)])
    got = lab.query(doc=doc)
    assert got["different"] == 11                                  # 10 for 1d, the 4h pair are twins
    assert got["per_page"] == 10 and len(got["rows"]) == 10 and got["pages"] == 2
    two = lab.query(doc=doc, page=2)
    assert len(two["rows"]) == 1
    assert not {r["id"] for r in two["rows"]} & {r["id"] for r in got["rows"]}


def test_a_rooms_trades_are_paged_newest_first_with_the_whole_total():
    doc, rules = _doc()
    got = lab.room_trades(rules[1]["id"], days=7, per_page=3, doc=doc)
    assert got["matched"] == 7 and got["pages"] == 3 and len(got["trades"]) == 3
    assert got["total_profit"] == 28.0                            # all 7, not the page's 3
    ex = [t["exit_ms"] for t in got["trades"]]
    assert ex == sorted(ex, reverse=True)
    assert lab.room_trades("#NOPE1234", doc=doc)["found"] is False


def test_a_trade_s_prices_print_without_float_noise():
    """Found on the first real build, Dec 14, 2026: 0G 4h #CUMCEURG closed at
    0.08186000000000002 and BIO #U57J3JWP at 0.013124499999999996 in the trade log."""
    doc, rules = _doc()
    book = doc["book"]
    book.epx[:] = 0.08186000000000002
    book.xpx[:] = 0.013124499999999996
    got = lab.room_trades(rules[1]["id"], days=7, doc=doc)
    assert got["trades"]
    for t in got["trades"]:
        assert t["entry"] == 0.08186 and t["exit"] == 0.0131245


def test_failures_are_one_plain_line_a_reason():
    """Found on the first real build: EDGEX_USDT was listed four times (n20 and n50 on 4h and
    1d), each with 'ValueError:' in front."""
    failed = ["EDGEX_USDT 4h: ValueError: EDGEX_USDT is not a coin the exchange lists",
              "EDGEX_USDT 1d: ValueError: EDGEX_USDT is not a coin the exchange lists",
              "EDGEX_USDT 1d: ValueError: EDGEX_USDT is not a coin the exchange lists",
              "EDGEX_USDT 4h: ValueError: EDGEX_USDT is not a coin the exchange lists",
              "K003_USDT 1d: RuntimeError: no candles"]
    assert lab.failed_words(failed) == [
        "EDGEX_USDT is not a coin the exchange lists (4 strategies, 4h and 1d)",
        "K003_USDT: no candles (1 strategy, 1d)"]
    assert lab.failed_words([]) == []
    assert lab.failed_words(["something odd"]) == ["something odd (1 strategy)"]


def test_the_page_prints_the_plain_failure_lines():
    src = (ROOT / "webapp/src/components/backtest-v3/V3RoomLab.tsx").read_text(encoding="utf-8")
    assert "failed_words" in src and "m.failed.join" not in src


def test_nothing_is_built_yet_says_so():
    assert lab.query()["ready"] is False
    assert "not been built" in lab.query()["why"]


# ----------------------------------------------------------------------------- the build
def _fake_measure(seen):
    def measure(c, now_ms, need):
        seen.append((c["id"], list(need)))
        if c["id"] == "#C0003":
            raise RuntimeError("no candles")
        return {"id": c["id"], "trades": history(1.0, start=-60) + [tr(day(5), day(6), 2.0)],
                "luck": {f"{j}@{m}": 0.0 for j, m in need}, "gap": 0.0003}
    return measure


def test_a_build_swaps_in_whole_names_a_failure_and_never_checks_a_month_twice(tmp_path):
    cs = [cand(1), cand(2, tf="4h"), cand(3)]
    now = day(40)
    seen = []
    meta = lab.build(now, cands=cs, plan={}, measure=_fake_measure(seen), log=lambda *a: None)
    assert meta["measured"] == 2 and meta["candidates"] == 3
    assert meta["failed"] == ["K003_USDT 1d: RuntimeError: no candles"]
    assert meta["versions"] == 1728
    first = {cid: need for cid, need in seen}
    assert len(first["#C0001"]) == 2 * len(lab.month_starts(meta["first_day_ms"], now))
    doc = lab.load_current()
    assert [c["id"] for c in doc["cands"]] == ["#C0001", "#C0002"]
    assert lab.query(doc=doc)["ready"] is True
    seen.clear()
    lab.build(now + 1000, cands=cs, plan={}, measure=_fake_measure(seen), log=lambda *a: None)
    again = {cid: need for cid, need in seen}
    assert again["#C0001"] == [] and len(again["#C0003"]) > 0     # the failed one is asked again
    lab.build(now + 2000, cands=cs, plan={}, measure=_fake_measure([]), log=lambda *a: None)
    builds = sorted(p.name for p in tmp_path.glob("build-*"))
    assert len(builds) == 2                                       # the new one and the one before
    assert json.loads((tmp_path / "current.json").read_text())["dir"] == builds[-1]


def test_the_build_s_exit_words_are_the_research_s_own(tmp_path):
    from tradingagents import v3_research as vrs

    meta = lab.build(day(40), cands=[cand(1)], plan={}, measure=_fake_measure([]),
                     log=lambda *a: None)
    target, stop = vrs.exit_words("v3_trend", "n50", "1d")
    assert meta["targets"] == [target] and meta["stops"] == [stop]
    got = lab.query()
    assert got["tp_rule"] == target and got["sl_rule"] == stop


# ----------------------------------------------------------------------------- once a night
def test_a_build_is_due_once_a_utc_day_from_1am(tmp_path, monkeypatch):
    t = calendar.timegm((2026, 12, 15, 0, 30, 0))
    assert lab.due(t) == "no comparison built yet"                # never built: at once
    lab.build(day(40), cands=[cand(1)], plan={}, measure=_fake_measure([]), log=lambda *a: None)
    assert lab.due(t) is None                                     # built before, wait for 01:00
    assert lab.due(t + 3600) == "today's (2026-12-15) is not built"
    (tmp_path / "status.json").write_text(json.dumps({"built_day": "2026-12-15"}))
    assert lab.due(t + 3600) is None
    (tmp_path / "status.json").write_text(json.dumps(
        {"tried_day": "2026-12-15", "started_s": t + 3600, "ended_s": t + 4000, "ok": False}))
    assert lab.due(t + 5000) is None                              # a failure: an hour later
    assert lab.due(t + 4000 + lab.RETRY_S) is not None


def test_a_held_run_lock_means_a_build_is_going(tmp_path):
    from tradingagents import portable

    fh = open(tmp_path / "run.lock", "a+", encoding="utf-8")
    portable.lock_exclusive(fh, blocking=False)
    try:
        assert lab.running() is True and lab.due() is None
    finally:
        portable.unlock(fh)
        fh.close()
    assert lab.running() is False


def test_the_tick_never_starts_a_build_from_a_test(monkeypatch):
    monkeypatch.setattr(lab, "start_run", lambda: pytest.fail("started a build"))
    assert lab.tick()["started"] is False


def test_a_build_that_died_is_said(tmp_path):
    (tmp_path / "status.json").write_text(json.dumps({"started_s": 1, "ended_s": None}))
    assert lab.status()["error"] == "the build that started never finished"


# ----------------------------------------------------------------------------- the site
ROOT = Path(__file__).resolve().parent.parent


def test_the_routes_and_the_supervisor_thread_exist():
    src = (ROOT / "tradingagents" / "api.py").read_text(encoding="utf-8")
    for route in ('"/api/v3/room-lab"', '"/api/v3/room-lab/trades"', '"/api/v3/room-lab/status"'):
        assert route in src
    assert 'name="v3-room-lab"' in src


def test_the_section_is_on_the_backtest_v3_page_and_asks_the_server():
    page = (ROOT / "webapp/src/app/(admin)/backtest-v3/page.tsx").read_text(encoding="utf-8")
    assert "V3RoomLab" in page
    src = (ROOT / "webapp/src/components/backtest-v3/V3RoomLab.tsx").read_text(encoding="utf-8")
    for q in ("days", "date_from", "date_to", "min_win", "min_trades", "min_profit", "made_money",
              "min_green", "max_dip", "find", "risk", "sort", "page"):
        assert f'"{q}"' in src, q
    for col in ("ID", "Win rate", "PROFIT / TOTAL $", "TP", "SL", "Leverage", "Wins / losses",
                "Worst losing run", "Trades", "A day", "TOTAL PROFIT"):
        assert col in src, col
    assert "fmtWhenMs" in src and "toLocale" not in src
    assert not re.search(r"rows\??\.filter\(", src)               # never filtered in the browser
