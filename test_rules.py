"""単体テスト: 業務ルールの関数。"""
from datetime import date

import pytest

import rules

HELD = date(2027, 6, 18)


def test_3日前までは申し込める():
    rules.check_deadline(date(2027, 6, 15), HELD)


@pytest.mark.parametrize("day", [16, 18, 19])
def test_締め切りを過ぎると申し込めない(day):
    with pytest.raises(rules.ClosedError):
        rules.check_deadline(date(2027, 6, day), HELD)


def test_残り1席なら申し込める():
    rules.check_seats(2, 3)


def test_定員に達したら申し込めない():
    with pytest.raises(rules.FullError):
        rules.check_seats(3, 3)


def test_開催日当日まで取り消せる():
    rules.check_cancel(rules.APPLIED, HELD, HELD)


def test_開催日を過ぎると取り消せない():
    with pytest.raises(rules.StatusError):
        rules.check_cancel(rules.APPLIED, date(2027, 6, 19), HELD)


def test_取り消し済みは取り消せない():
    with pytest.raises(rules.StatusError):
        rules.check_cancel(rules.CANCELED, HELD, HELD)
