"""The promote and demote rules of the Auto trade v3 room, pure (Task 2).

Every edge is tested exactly at its constant: 30 trades, 4 of 5 whole months green, luck 0.10,
gap 5 basis points; demote at 10 trades in 30 days, 0.30 luck, 8 basis points.
"""
from __future__ import annotations

import calendar

import pytest

from tradingagents import v3_room as vr

DAY = 86_400_000
NOW = calendar.timegm((2026, 12, 14, 12, 0, 0)) * 1000


def _t(exit_ms, pnl, why="TRAIL"):
    return {"side": 1, "entry_ms": exit_ms - DAY, "entry": 1.0, "exit_ms": exit_ms, "exit": 1.0,
            "why": why, "pnl": pnl, "leverage": 10, "notional": 100.0, "measured_exit": True}


def _month_mid(y, m):
    """The 5th of the month: the trades of a month sit well before the last 30 days."""
    return calendar.timegm((y, m, 5, 0, 0, 0)) * 1000


def _good_trades():
    """Five whole months (Jul..Nov 2026, the window starts Jun 17) of 7 trades each: 35 trades,
    every month green, none in the last 30 days."""
    out = []
    for m in range(7, 12):
        for k in range(7):
            out.append(_t(_month_mid(2026, m) + k * DAY // 2, 0.50))
    return out


def _score(trades=None, runs=None, gap=0.0004):
    runs = [[10, -5.0]] * 100 if runs is None else runs
    return vr.score(_good_trades() if trades is None else trades, runs, gap, NOW)


def test_a_good_strategy_is_promoted():
    ok, why = vr.promote_verdict(_score())
    assert ok, why
    assert "35 trades" in why


def test_the_score_counts_trades_and_whole_months():
    sc = _score()
    assert sc["trades"] == 35 and sc["whole_months"] == 5 and sc["green"] == 5
    assert sc["profit"] == pytest.approx(17.5)


def test_an_open_end_trade_is_not_counted():
    sc = _score(_good_trades() + [_t(NOW - DAY, -9.0, why="END")])
    assert sc["trades"] == 35 and sc["profit"] == pytest.approx(17.5)


def test_29_trades_is_not_enough_and_30_is():
    tr = _good_trades()
    assert not vr.promote_verdict(_score(tr[:29]))[0]
    assert vr.promote_verdict(_score(tr[:30]))[0]


def test_profit_must_be_above_zero():
    tr = [_t(x["exit_ms"], 0.0) for x in _good_trades()]
    ok, why = vr.promote_verdict(_score(tr))
    assert not ok and "profit" in why


def test_four_of_five_whole_months_green_is_the_line():
    def months(green):
        out = []
        for i, m in enumerate(range(7, 12)):
            for k in range(7):
                out.append(_t(_month_mid(2026, m) + k * DAY // 2, 1.0 if i >= 5 - green else -0.1))
        return out
    ok3, why3 = vr.promote_verdict(_score(months(3)))     # 3 of 5 = 60%: under two thirds
    assert not ok3 and "month" in why3
    assert vr.promote_verdict(_score(months(4)))[0]       # 4 of 5 = 80%


def test_luck_share_ten_percent_passes_eleven_does_not():
    real = _score()["profit"]
    ten = [[10, real]] * 10 + [[10, -1.0]] * 90      # 10 of 100 made as much
    eleven = [[10, real]] * 11 + [[10, -1.0]] * 89
    assert vr.promote_verdict(_score(runs=ten))[0]
    ok, why = vr.promote_verdict(_score(runs=eleven))
    assert not ok and "random" in why


def test_gap_five_basis_points_passes_six_does_not_and_unknown_is_refused():
    assert vr.promote_verdict(_score(gap=0.0005))[0]
    assert not vr.promote_verdict(_score(gap=0.0006))[0]
    ok, why = vr.promote_verdict(_score(gap=None))
    assert not ok and "gap unknown" in why


def test_no_random_runs_means_no_promotion():
    ok, why = vr.promote_verdict(_score(runs=[]))
    assert not ok and "random" in why


def test_demote_when_the_last_30_days_lost_over_10_trades_and_not_over_9():
    base = _good_trades()

    def with_tail(n):
        return base + [_t(NOW - (i + 1) * DAY, -0.01) for i in range(n)]
    assert vr.demote_reason(_score(with_tail(10))) is not None
    assert vr.demote_reason(_score(with_tail(9))) is None


def test_demote_when_the_newest_whole_month_lost():
    tr = [x for x in _good_trades() if not (x["exit_ms"] >= _month_mid(2026, 11))]
    tr += [_t(_month_mid(2026, 11) + k * DAY // 2, -0.5) for k in range(7)]
    tr += [_t(_month_mid(2026, 10) + 20 * DAY, 30.0)]    # keep the 180 days in profit
    why = vr.demote_reason(_score(tr))
    assert why and "month" in why


def test_demote_on_luck_above_30_percent_not_at_30():
    real = _score()["profit"]
    at30 = [[10, real]] * 30 + [[10, -1.0]] * 70
    over = [[10, real]] * 31 + [[10, -1.0]] * 69
    assert vr.demote_reason(_score(runs=at30)) is None
    assert "random" in vr.demote_reason(_score(runs=over))


def test_demote_on_gap_above_8_basis_points_not_at_8():
    assert vr.demote_reason(_score(gap=0.0008)) is None
    assert "gap" in vr.demote_reason(_score(gap=0.0009))


def test_a_good_strategy_is_not_demoted():
    assert vr.demote_reason(_score()) is None


def test_the_rule_words_come_from_the_constants(monkeypatch):
    text = " ".join(vr.rules_words())
    for needle in ("30 trades", "180 days", "20", "14 days"):
        assert needle in text
    monkeypatch.setattr(vr, "MIN_TRADES", 45)
    monkeypatch.setattr(vr, "WINDOW_DAYS", 90)
    monkeypatch.setattr(vr, "MAX_ON", 7)
    text = " ".join(vr.rules_words())
    assert "45 trades" in text and "90 days" in text and "7" in text
    assert "30 trades" not in text
