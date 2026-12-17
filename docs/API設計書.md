# API 設計書

| 窓口 | 受け取るもの | 返すもの | エラー |
|---|---|---|---|
| `GET /api/today` | なし | 今日の日付 | なし |
| `GET /api/employees` | なし | 社員の一覧 | なし |
| `GET /api/courses` | なし | 研修の一覧（申し込んだ人数つき） | なし |
| `GET /api/courses/{研修コード}/applications` | なし | 申し込みの一覧 | 404: 研修が無い |
| `POST /api/applications` | 研修コード・社員コード | 201: 申し込みの番号と状態 | 404: 研修か社員が無い ／ 409: 締め切り後・満席・重なり |
| `POST /api/applications/{番号}/cancel` | なし | 番号と状態 | 404: 申し込みが無い ／ 409: 取り消せない状態 |
