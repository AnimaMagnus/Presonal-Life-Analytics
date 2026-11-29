import pytest

from src.utils import ask_choice, ask_number, ask_yes_no


def feed(monkeypatch, answers):
    """Make input() return the given answers, one per call."""
    remaining = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(remaining))


# ---------- ask_number ----------

def test_ask_number_returns_valid_number(monkeypatch):
    feed(monkeypatch, ["7.5"])
    assert ask_number("Sleep: ", 0, 24) == 7.5


def test_ask_number_whole_returns_int(monkeypatch):
    feed(monkeypatch, ["4"])
    result = ask_number("Mood: ", 1, 5, whole=True)
    assert result == 4
    assert isinstance(result, int)


def test_ask_number_asks_again_when_out_of_range(monkeypatch, capsys):
    feed(monkeypatch, ["9", "3"])
    assert ask_number("Mood: ", 1, 5) == 3
    assert "between 1 and 5" in capsys.readouterr().out


def test_ask_number_asks_again_on_text(monkeypatch, capsys):
    feed(monkeypatch, ["abc", "2"])
    assert ask_number("Mood: ", 1, 5) == 2
    assert "valid number" in capsys.readouterr().out


def test_ask_number_rejects_nan(monkeypatch):
    feed(monkeypatch, ["nan", "3"])
    assert ask_number("Mood: ", 1, 5) == 3


def test_ask_number_whole_rejects_decimals(monkeypatch, capsys):
    feed(monkeypatch, ["2.5", "3"])
    assert ask_number("Mood: ", 1, 5, whole=True) == 3
    assert "whole number" in capsys.readouterr().out


def test_ask_number_default_on_enter(monkeypatch):
    feed(monkeypatch, [""])
    assert ask_number("Count: ", 1, 100, whole=True, default=1) == 1


def test_ask_number_empty_without_default_asks_again(monkeypatch, capsys):
    feed(monkeypatch, ["", "5"])
    assert ask_number("Mood: ", 1, 5) == 5
    assert "valid number" in capsys.readouterr().out


# ---------- ask_choice ----------

def test_ask_choice_is_case_insensitive(monkeypatch):
    feed(monkeypatch, ["WEEK"])
    assert ask_choice("Period: ", ("day", "week", "month")) == "week"


def test_ask_choice_asks_again_on_invalid(monkeypatch, capsys):
    feed(monkeypatch, ["year", "month"])
    assert ask_choice("Period: ", ("day", "week", "month")) == "month"
    assert "day, week, month" in capsys.readouterr().out


def test_ask_choice_default_on_enter(monkeypatch):
    feed(monkeypatch, [""])
    assert ask_choice("Period: ", ("day", "week"), default="day") == "day"


# ---------- ask_yes_no ----------

@pytest.mark.parametrize(
    "answer, expected",
    [("y", True), ("YES", True), ("n", False), ("No", False)],
)
def test_ask_yes_no_understands_answers(monkeypatch, answer, expected):
    feed(monkeypatch, [answer])
    assert ask_yes_no("Sure? ") is expected


def test_ask_yes_no_default_on_enter(monkeypatch):
    feed(monkeypatch, [""])
    assert ask_yes_no("Sure? ", default=True) is True


def test_ask_yes_no_asks_again_on_invalid(monkeypatch, capsys):
    feed(monkeypatch, ["maybe", "y"])
    assert ask_yes_no("Sure? ") is True
    assert "y or n" in capsys.readouterr().out
