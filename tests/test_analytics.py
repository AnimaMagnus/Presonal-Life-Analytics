from datetime import date, timedelta
from decimal import Decimal

import pytest

from src.analytics import current_streak, longest_streak, progress_ratio, trophy_for
from src.finance import summarize_transactions

TODAY = date(2026, 11, 29)


def days_ago(*numbers):
    return [TODAY - timedelta(days=n) for n in numbers]


def test_current_streak_counts_back_from_today():
    assert current_streak(days_ago(0, 1, 2), TODAY) == 3


def test_current_streak_still_alive_when_today_is_missing():
    assert current_streak(days_ago(1, 2, 3), TODAY) == 3


def test_current_streak_stops_at_a_gap():
    assert current_streak(days_ago(0, 1, 3, 4), TODAY) == 2


def test_current_streak_is_zero_when_last_entry_is_too_old():
    assert current_streak(days_ago(2, 3), TODAY) == 0


def test_current_streak_empty():
    assert current_streak([], TODAY) == 0


def test_current_streak_ignores_duplicates():
    assert current_streak(days_ago(0, 0, 1), TODAY) == 2


def test_longest_streak_finds_the_best_run():
    assert longest_streak(days_ago(0, 1, 2, 10, 11, 12, 13, 14)) == 5


def test_longest_streak_single_day():
    assert longest_streak(days_ago(3)) == 1


def test_longest_streak_empty():
    assert longest_streak([]) == 0


def test_longest_streak_does_not_need_sorted_input():
    assert longest_streak(days_ago(5, 3, 4)) == 3


def test_progress_ratio_half():
    assert progress_ratio(50, 100) == 0.5


def test_progress_ratio_is_capped_at_one():
    assert progress_ratio(150, 100) == 1.0


def test_progress_ratio_zero_target_is_zero():
    assert progress_ratio(10, 0) == 0.0


def test_progress_ratio_accepts_decimals():
    assert progress_ratio(Decimal("25"), Decimal("100")) == 0.25


@pytest.mark.parametrize(
    "current, target, expected",
    [
        (0, 100, None),
        (49, 100, None),
        (50, 100, "bronze"),
        (79, 100, "bronze"),
        (80, 100, "silver"),
        (99, 100, "silver"),
        (100, 100, "gold"),
        (120, 100, "gold"),
        (5, 0, None),
    ],
)
def test_trophy_tiers(current, target, expected):
    assert trophy_for(current, target) == expected


def test_summarize_transactions_separates_finance_types():
    transactions = [
        {"type": "income", "amount": "2500.00"},
        {"type": "expense", "amount": "40.50"},
        {"type": "expense", "amount": "19.50"},
        {"type": "savings", "amount": "300.00"},
    ]

    assert summarize_transactions(transactions) == {
        "income": 2500.0,
        "expense": 60.0,
        "savings": 300.0,
    }
