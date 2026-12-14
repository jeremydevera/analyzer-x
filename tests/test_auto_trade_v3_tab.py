"""The Auto trade v3 tab (Task 6): where it sits, what it reads, and the repo's screen rules."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "webapp" / "src"
COMP = (WEB / "components" / "trade-v3" / "AutoTradeV3.tsx").read_text(encoding="utf-8")
PAGE = (WEB / "app" / "(admin)" / "trade-v3" / "page.tsx").read_text(encoding="utf-8")
SIDE = (WEB / "layout" / "AppSidebar.tsx").read_text(encoding="utf-8")


def test_the_sidebar_entry_sits_inside_the_auto_trade_group():
    i = SIDE.index('name: "Auto trade v3"')
    group = SIDE.rfind('name: "Auto Trade"', 0, i)
    assert group != -1, "the entry must come after the Auto Trade group opens"
    between = SIDE[group:i]
    assert 'path: "/forecast-v4"' in between                      # the same list as Forecast v4
    assert 'path: "/trade-v3"' in SIDE[i:i + 80]
    # no other top-level group opens between the group and the entry
    assert not re.search(r'\n  \{\s*\n?\s*icon', between.split('path: "/forecast-v4"')[-1])


def test_the_page_renders_the_component():
    assert "AutoTradeV3" in PAGE and "@/components/trade-v3/AutoTradeV3" in PAGE


def test_the_component_reads_the_three_routes_and_the_switch():
    for route in ("/api/v3/room\"", "/api/v3/room/trades", "/api/v3/room/decisions",
                  "/api/v3/room/switch"):
        assert route in COMP, route


def test_dates_use_the_one_formatter_and_never_a_hand_built_date():
    assert "fmtWhenMs" in COMP
    for bad in ("toLocale", "new Date(", ".toISOString", "Date.now"):
        assert bad not in COMP, bad


def test_the_required_columns_and_boxes_are_there():
    for needle in ("PROFIT / TOTAL $", "TP (target rule)", "SL (stop rule)", "Leverage",
                   "Wins / losses", "Worst losing run", "TOTAL PROFIT", "find by ID",
                   "risk a trade $", "Practice only", "no order is placed"):
        assert needle in COMP, needle
    assert COMP.index("<TableCell isHeader className={th}>Timeframe") > COMP.index('head("id", "ID")')


def test_the_id_is_the_first_column():
    head = COMP[COMP.index("<TableHeader"):]
    assert head.index('head("id", "ID")') < head.index('head("coin", "Coin")')


def test_the_trades_and_decisions_are_never_filtered_in_the_browser():
    assert not re.search(r"trades\.trades\.filter\(|decisions\.decisions\.filter\(", COMP)
    assert "strategy" in COMP and "URLSearchParams" in COMP       # the predicate travels to the query


def test_the_empty_room_prints_the_servers_words():
    assert "empty_words" in COMP


def test_money_is_scaled_from_the_measured_risk_only_in_one_place():
    assert "MEASURED_RISK = 5" in COMP
    assert "scale" in COMP and "riskNum / MEASURED_RISK" in COMP


def test_the_review_fixes_reach_the_screen():
    assert "last_error" in COMP                                    # a pass that failed says so
    assert "matched_closed" in COMP                                # the total names what it adds
    assert "riskOk" in COMP                                        # a bad risk box is said, not hidden
    assert "day_ms" in COMP and "at_ms" in COMP                    # no ISO date, errors carry a time
    assert "{r.id}-{r.since_ms}" in COMP.replace("`${r.id}-${r.since_ms}`", "{r.id}-{r.since_ms}")
