"""窓口（API）。画面から呼ばれ、業務ルールの関数とデータベースの部品を使う。"""
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

import db
import rules

HERE = Path(__file__).parent


class ApplicationIn(BaseModel):
    """申し込みで受け取るデータの形。"""
    course_code: str
    employee_code: str


def create_app(db_path=HERE / "kenshu.db", today: date | None = None) -> FastAPI:
    """アプリを作る。today を渡すと、その日を「今日」として動く。"""
    app = FastAPI()
    with db.open_db(db_path) as conn:
        db.init_db(conn)

    def now() -> date:
        return today or date.today()

    @app.get("/")
    def screen():
        return FileResponse(HERE / "static" / "index.html")

    @app.get("/api/today")
    def get_today() -> dict:
        return {"today": now().isoformat()}

    @app.get("/api/employees")
    def employees() -> list[dict]:
        with db.open_db(db_path) as conn:
            return db.list_employees(conn)

    @app.get("/api/courses")
    def courses() -> list[dict]:
        with db.open_db(db_path) as conn:
            return db.list_courses(conn)

    @app.get("/api/courses/{course_code}/applications")
    def applications(course_code: str) -> list[dict]:
        with db.open_db(db_path) as conn:
            if db.get_course(conn, course_code) is None:
                raise HTTPException(404, "研修が見つかりません。")
            return db.list_applications(conn, course_code)

    @app.post("/api/applications", status_code=201)
    def apply(body: ApplicationIn) -> dict:
        with db.open_db(db_path) as conn:
            course = db.get_course(conn, body.course_code)
            if course is None or db.get_employee(conn, body.employee_code) is None:
                raise HTTPException(404, "研修または社員が見つかりません。")
            try:
                rules.check_deadline(now(), date.fromisoformat(course["held_on"]))
                if db.has_application(conn, body.employee_code, course):
                    raise rules.DuplicateError("この研修、または同じ日の別の研修に申し込み済みです。")
                rules.check_seats(course["applied"], course["capacity"])
            except (rules.ClosedError, rules.DuplicateError, rules.FullError) as e:
                raise HTTPException(409, str(e))
            new_id = db.add_application(conn, body.course_code, body.employee_code, now().isoformat())
            return {"id": new_id, "status": rules.APPLIED}

    @app.post("/api/applications/{application_id}/cancel")
    def cancel(application_id: int) -> dict:
        with db.open_db(db_path) as conn:
            application = db.get_application(conn, application_id)
            if application is None:
                raise HTTPException(404, "申し込みが見つかりません。")
            course = db.get_course(conn, application["course_code"])
            try:
                rules.check_cancel(application["status"], now(), date.fromisoformat(course["held_on"]))
            except rules.StatusError as e:
                raise HTTPException(409, str(e))
            db.cancel_application(conn, application_id, now().isoformat())
            return {"id": application_id, "status": rules.CANCELED}

    return app


# 練習用: いつ動かしても同じ結果になるように、「今日」を 2027年6月1日に固定している
app = create_app(today=date(2027, 6, 1))
