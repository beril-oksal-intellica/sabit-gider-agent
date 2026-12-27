"""Çekirdek kurallar; API anahtarı gerektirmez."""
from datetime import date

import pytest

from src.config import load_config, parse_row
from src.db import Database, period_dates, seed_demo
from src.notifier import build_message
from src.tools import ExpenseTools

TODAY = date(2026, 12, 16)


@pytest.fixture
def tools(tmp_path):
    cfg = load_config(demo=True)
    t = ExpenseTools(cfg, Database(), tmp_path / "r.xlsx", TODAY)
    seed_demo(t.db, cfg, TODAY, ["internet"])
    t.new_turn()
    return t


def test_overdue_comes_first(tools):
    message = build_message(tools.get_status_for_date("2026-12-16")["items"])
    assert message.index("İnternet") < message.index("Elektrik")


def test_missing_amount_is_not_saved(tools):
    assert tools.record_payment("su", "2026-12")["needs"] == "amount"
    assert tools.db.get("su", "2026-12") is None


def test_anomaly_needs_confirmation_in_a_later_turn(tools):
    assert tools.record_payment("elektrik", "2026-12", 1500)["needs"] == "confirmation"
    assert not tools.record_payment("elektrik", "2026-12", 1500, force=True)["saved"]
    tools.new_turn()
    assert tools.record_payment("elektrik", "2026-12", 1500, force=True)["saved"]


def test_duplicate_is_not_overwritten(tools):
    assert tools.record_payment("kira", "2026-12", 21000)["needs"] == "confirmation"
    assert tools.db.get("kira", "2026-12")["amount"] == 20000


def test_snooze_limits(tools):
    assert tools.snooze_expense("elektrik", "2026-12", "2026-12-18")["saved"]
    for expense, day in (("internet", "2026-12-17"), ("su", "2026-12-30")):
        with pytest.raises(ValueError):
            tools.snooze_expense(expense, "2026-12", day)


def test_undo(tools):
    tools.record_payment("su", "2026-12", 320)
    tools.undo_record("su", "2026-12")
    assert tools.db.get("su", "2026-12") is None


def test_month_end_and_next_month():
    expense = {"start_day": 28, "due_day": 31, "due_next_month": False}
    assert period_dates(expense, "2027-02")[1] == date(2027, 2, 28)
    expense = {"start_day": 25, "due_day": 5, "due_next_month": True}
    assert period_dates(expense, "2026-12")[1] == date(2027, 1, 5)


def test_invalid_row_is_rejected():
    row = {"ad": "X", "kategori": "Y", "tip": "Sabit", "tutar": 10, "baslangic_gunu": "10.12.2026",
           "son_gun": "05.12.2026", "odeme_kanali": "Hesap 1"}
    with pytest.raises(ValueError):
        parse_row(row)
