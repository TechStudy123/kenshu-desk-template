"""テストの準備（fixture）。テストごとに新しいテスト用のデータベースを使う。"""
from datetime import date

import pytest
from fastapi.testclient import TestClient

import db
from api import create_app


@pytest.fixture
def make_client(tmp_path):
    """「今日」を決めてアプリを作る関数を返す。同じテストの中では、同じデータベースを使う。"""
    def make(today: str = "2027-06-01") -> TestClient:
        return TestClient(create_app(tmp_path / "test.db", today=date.fromisoformat(today)))
    return make


@pytest.fixture
def client(make_client):
    return make_client()


@pytest.fixture
def conn(tmp_path):
    with db.open_db(tmp_path / "test.db") as conn:
        db.init_db(conn)
        yield conn
