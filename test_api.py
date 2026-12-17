"""結合テスト: 窓口 → 業務ルール → データベースが、API 設計書のとおりにつながるか。"""


def apply(client, course, employee):
    return client.post("/api/applications", json={"course_code": course, "employee_code": employee})


def course(client, code):
    return {c["code"]: c for c in client.get("/api/courses").json()}[code]


def statuses(client, code):
    return {a["employee_code"]: a["status"] for a in client.get(f"/api/courses/{code}/applications").json()}


def test_申し込むと人数が増える(client):
    response = apply(client, "K04", "E01")
    assert response.status_code == 201
    assert response.json()["status"] == "申し込み済み"
    assert course(client, "K04")["applied"] == 1


def test_締め切りを過ぎた研修には申し込めない(make_client):
    response = apply(make_client("2027-06-02"), "K03", "E01")
    assert response.status_code == 409


def test_同じ研修に2回申し込めない(client):
    apply(client, "K04", "E01")
    assert apply(client, "K04", "E01").status_code == 409


def test_同じ日の別の研修に申し込めない(client):
    # E01 は、同じ 6月18日の K01 に申し込み済み
    assert apply(client, "K02", "E01").status_code == 409


def test_取り消すと人数が減る(client):
    response = client.post("/api/applications/1/cancel")
    assert response.status_code == 200
    assert statuses(client, "K01")["E01"] == "取り消し済み"
    assert course(client, "K01")["applied"] == 2


def test_無い研修には申し込めない(client):
    assert apply(client, "K99", "E01").status_code == 404


def test_画面が開く(client):
    assert client.get("/").status_code == 200


def test_満席なら申し込めない(client):
    response = apply(client, "K01", "E04")
    assert response.status_code == 409
