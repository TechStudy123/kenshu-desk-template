"""データベースの部品（SQLite）。接続は引数で受け取る。"""
import sqlite3
from contextlib import contextmanager

import rules

SCHEMA = """
CREATE TABLE IF NOT EXISTS employees (
    code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    dept TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS courses (
    code     TEXT PRIMARY KEY,
    name     TEXT NOT NULL,
    held_on  TEXT NOT NULL,
    format   TEXT NOT NULL CHECK (format IN ('集合', 'オンライン')),
    fee      INTEGER NOT NULL CHECK (fee >= 0),
    capacity INTEGER NOT NULL CHECK (capacity >= 1)
);
CREATE TABLE IF NOT EXISTS applications (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code   TEXT NOT NULL REFERENCES courses(code),
    employee_code TEXT NOT NULL REFERENCES employees(code),
    status        TEXT NOT NULL,
    applied_on    TEXT NOT NULL,
    canceled_on   TEXT
);
"""

EMPLOYEES = [
    ("E01", "青木", "D10"),
    ("E02", "石井", "D10"),
    ("E03", "上田", "D20"),
    ("E04", "遠藤", "D20"),
    ("E05", "大野", "D20"),
    ("E06", "加藤", "D30"),
    ("E07", "木村", "D30"),
    ("E08", "工藤", "D90"),
    ("E09", "小林", "D10"),
    ("E10", "斎藤", "D30"),
]
COURSES = [
    ("K01", "文章の書き方", "2027-06-18", "集合", 10000, 3),
    ("K02", "プレゼンテーションの基本", "2027-06-18", "オンライン", 8000, 5),
    ("K03", "数値の読み方", "2027-06-04", "集合", 12000, 4),
    ("K04", "会議の進め方", "2027-07-09", "オンライン", 6000, 2),
]
# 最初から入っている申し込み（文章の書き方は満席）
APPLICATIONS = [
    ("K01", "E01", "2027-05-20"),
    ("K01", "E03", "2027-05-21"),
    ("K01", "E06", "2027-05-24"),
    ("K02", "E02", "2027-05-25"),
]


def connect(db_path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def open_db(db_path):
    """with db.open_db(パス) as conn: の形で使う。抜けるときに接続を閉じる。"""
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(conn: sqlite3.Connection) -> None:
    """テーブルを作り、空なら最初のデータを入れる。"""
    with conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0] == 0:
            conn.executemany("INSERT INTO employees VALUES (?, ?, ?)", EMPLOYEES)
            conn.executemany("INSERT INTO courses VALUES (?, ?, ?, ?, ?, ?)", COURSES)
            conn.executemany(
                "INSERT INTO applications (course_code, employee_code, status, applied_on) VALUES (?, ?, ?, ?)",
                [(c, e, rules.APPLIED, day) for c, e, day in APPLICATIONS],
            )


def list_employees(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("SELECT code, name, dept FROM employees ORDER BY code")
    return [dict(row) for row in rows]


def get_employee(conn: sqlite3.Connection, code: str) -> dict | None:
    row = conn.execute("SELECT code, name, dept FROM employees WHERE code = ?", (code,)).fetchone()
    return dict(row) if row else None


def list_courses(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        """
        SELECT c.code, c.name, c.held_on, c.format, c.fee, c.capacity,
               (SELECT COUNT(*) FROM applications AS a
                WHERE a.course_code = c.code AND a.status = ?) AS applied
        FROM courses AS c
        ORDER BY c.held_on, c.code
        """,
        (rules.APPLIED,),
    )
    return [dict(row) for row in rows]


def get_course(conn: sqlite3.Connection, code: str) -> dict | None:
    for course in list_courses(conn):
        if course["code"] == code:
            return course
    return None


def list_applications(conn: sqlite3.Connection, course_code: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT a.id, a.course_code, a.employee_code, e.name, e.dept,
               a.status, a.applied_on, a.canceled_on
        FROM applications AS a
        JOIN employees AS e ON e.code = a.employee_code
        WHERE a.course_code = ?
        ORDER BY a.id
        """,
        (course_code,),
    )
    return [dict(row) for row in rows]


def get_application(conn: sqlite3.Connection, application_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, course_code, employee_code, status FROM applications WHERE id = ?", (application_id,)
    ).fetchone()
    return dict(row) if row else None


def has_application(conn: sqlite3.Connection, employee_code: str, course: dict) -> bool:
    """同じ研修、または同じ日の別の研修に申し込み済みか（R-04・R-05）。"""
    count = conn.execute(
        """
        SELECT COUNT(*) FROM applications AS a
        JOIN courses AS c ON c.code = a.course_code
        WHERE a.employee_code = ? AND a.status = ? AND c.held_on = ?
        """,
        (employee_code, rules.APPLIED, course["held_on"]),
    ).fetchone()[0]
    return count > 0


def add_application(conn: sqlite3.Connection, course_code: str, employee_code: str, applied_on: str) -> int:
    with conn:
        cursor = conn.execute(
            "INSERT INTO applications (course_code, employee_code, status, applied_on) VALUES (?, ?, ?, ?)",
            (course_code, employee_code, rules.APPLIED, applied_on),
        )
    return cursor.lastrowid


def cancel_application(conn: sqlite3.Connection, application_id: int, canceled_on: str) -> None:
    with conn:
        conn.execute(
            "UPDATE applications SET status = ?, canceled_on = ? WHERE id = ?",
            (rules.CANCELED, canceled_on, application_id),
        )
