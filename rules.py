"""業務ルールの関数（要件定義書の業務ルール）。

データベースも画面も使わない。必要な値（日付・人数）は、すべて引数で受け取る。
"""
from datetime import date

APPLIED = "申し込み済み"
CANCELED = "取り消し済み"


class ClosedError(Exception):
    """申し込みの締め切りを過ぎている（R-02）。"""


class FullError(Exception):
    """満席（R-03）。"""


class DuplicateError(Exception):
    """同じ研修、または同じ日の別の研修に申し込み済み（R-04・R-05）。"""


class StatusError(Exception):
    """今の状態では、その操作ができない（R-06）。"""


def days_left(today: date, held_on: date) -> int:
    """開催日まであと何日か。開催日を過ぎていれば負の値。"""
    return (held_on - today).days


def check_deadline(today: date, held_on: date) -> None:
    """R-02: 申し込みは開催日の3日前まで。"""
    if days_left(today, held_on) < 3:
        raise ClosedError("申し込みの締め切り（開催日の3日前）を過ぎています。")


def check_seats(applied: int, capacity: int) -> None:
    """R-03: 定員に達していれば申し込めない。"""
    if applied >= capacity:
        raise FullError("満席のため申し込めません。")


def check_cancel(status: str, today: date, held_on: date) -> None:
    """R-06: 取り消せるのは、申し込み済みのものだけ。開催日当日まで。"""
    if status != APPLIED:
        raise StatusError(f"この申し込み（{status}）は取り消せません。")
    if days_left(today, held_on) < 0:
        raise StatusError("開催日を過ぎた申し込みは取り消せません。")
