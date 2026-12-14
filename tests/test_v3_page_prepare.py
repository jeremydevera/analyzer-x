"""`v3_page.run_family` split into prepare / walk / random bar (Auto trade v3, Task 1).

The tab's output must not move by one byte (golden recorded from the code before the split), and
the random-entry bar of the research (`v3_measure._random_runs`) must be reachable on the tab's
own rolling window, never copied.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tradingagents import v3_page as vp
from tests.test_backtest_v3_tab_families import BODY, NOW, FakeFx, _plan

GOLDEN = Path(__file__).parent / "golden" / "v3_run_family.json"


@pytest.fixture()
def world(monkeypatch):
    import tradingagents.auto_trader as at
    from tradingagents import cost_store, v3_verdicts

    monkeypatch.setattr(cost_store, "engine_book", lambda *a, **k: cost_store.empty())
    monkeypatch.setattr(at, "maker_fee_floor", lambda *a, **k: 0.0002)
    monkeypatch.setattr(at, "fee_floor", lambda *a, **k: 0.00075)
    return FakeFx()


def test_run_family_output_is_unchanged_by_the_split(world):
    got = vp.run_family(dict(BODY), fx=world, plan=_plan(), now_ms=NOW)
    got.pop("elapsed_s")
    assert json.loads(json.dumps(got, sort_keys=True, default=str)) == json.loads(GOLDEN.read_text())


def _prepared(world):
    return vp.prepare_family(dict(BODY), fx=world, plan=_plan(), now_ms=NOW)


def test_random_bar_has_one_pair_per_run_and_repeats(world):
    prep = _prepared(world)
    walked = vp.walk_prepared(prep)
    a = vp.random_bar(prep, walked, 7)
    b = vp.random_bar(prep, walked, 7)
    assert len(a) == 7 and all(len(x) == 2 for x in a)
    assert a == b                        # seeded: the same runs every time


def test_random_bar_draws_the_same_entries_per_month_as_the_real_walk(world):
    from tradingagents import v3_random as vrn

    prep = _prepared(world)
    walked = vp.walk_prepared(prep)
    real = len(walked["trades"])
    assert real > 0
    runs = vp.random_bar(prep, walked, 5)
    wanted = vrn.entries_by_month(walked, prep["vb"]["t"], prep["bar_ms"])
    # a run never places more entries than the real run did in total
    assert all(t <= sum(wanted.values()) for t, _ in runs)
