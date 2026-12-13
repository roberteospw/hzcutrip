from app.auth import hash_password
from app.models import User


def _make_user(db_session, student_no, name, status="approved", role="student"):
    user = User(
        student_no=student_no,
        name=name,
        password_hash=hash_password("123456"),
        status=status,
        role=role,
        profile_json='{"travel_types": ["徒步"], "interests": ["摄影"], "pace": "悠闲", "budget": "适中"}',
    )
    db_session.add(user)
    db_session.commit()
    return user


def _login(client, student_no):
    resp = client.post("/api/auth/login", json={"student_no": student_no, "password": "123456"})
    return resp.json()["token"]


def test_full_trip_flow(client, db_session):
    a = _make_user(db_session, "20234001", "发起人甲")
    b = _make_user(db_session, "20234002", "同行乙")
    pending = _make_user(db_session, "20234003", "待审丙", status="pending")

    token_a = _login(client, "20234001")
    token_b = _login(client, "20234002")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    resp = client.post(
        "/api/posts",
        headers=headers_a,
        json={
            "type": "team",
            "title": "周末西湖徒步结伴",
            "content": "周六出发",
            "destination": "西湖",
            "days": 1,
            "max_members": 4,
            "tags": ["徒步"],
        },
    )
    assert resp.status_code == 200
    post_id = resp.json()["id"]
    team_id = resp.json()["team_id"]

    resp = client.post(f"/api/posts/{post_id}/apply", headers=headers_b, json={"message": "想去"})
    assert resp.status_code == 200

    applicants = client.get("/api/posts/mine/applications", headers=headers_a).json()["items"]
    assert len(applicants) == 1
    request_id = applicants[0]["id"]

    resp = client.post(
        f"/api/requests/{request_id}/handle",
        headers=headers_a,
        json={"action": "approve"},
    )
    assert resp.status_code == 200

    detail = client.get(f"/api/teams/{team_id}", headers=headers_b)
    assert detail.status_code == 200
    member_ids = [m["id"] for m in detail.json()["members"]]
    assert b.id in member_ids

    resp = client.post(
        f"/api/teams/{team_id}/expenses",
        headers=headers_a,
        json={"description": "门票", "amount": 100.0, "participants": [a.id, b.id]},
    )
    assert resp.status_code == 200
    detail = client.get(f"/api/teams/{team_id}", headers=headers_a).json()
    assert detail["total_expense"] == 100.0
    assert detail["settlement"]

    resp = client.post(f"/api/teams/{team_id}/finish", headers=headers_a)
    assert resp.status_code == 200

    resp = client.post(
        f"/api/teams/{team_id}/reviews",
        headers=headers_b,
        json={"target_id": a.id, "positive": True, "tags": ["守时"], "comment": "靠谱"},
    )
    assert resp.status_code == 200

    profile = client.get("/api/auth/me", headers=headers_a).json()
    assert profile["reputation"]["count"] == 1


def test_admin_review_pending_user(client, db_session):
    _make_user(db_session, "20234004", "管理员", role="admin")
    pending = _make_user(db_session, "20234005", "待审丁", status="pending")
    token_admin = _login(client, "20234004")
    headers_admin = {"Authorization": f"Bearer {token_admin}"}

    resp = client.post(f"/api/admin/users/{pending.id}/review", headers=headers_admin, json={"action": "approve"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"

    resp = client.post("/api/auth/login", json={"student_no": "20234005", "password": "123456"})
    assert resp.status_code == 200
