from app.auth import hash_password
from app.models import User


def _register(client, student_no="20233001", name="王小乐", password="123456", profile=None):
    return client.post(
        "/api/auth/register",
        json={
            "student_no": student_no,
            "name": name,
            "password": password,
            "profile": profile or {"travel_types": [], "interests": [], "pace": "适中", "budget": "适中"},
        },
    )


def test_register_success(client):
    resp = _register(client)
    assert resp.status_code == 200
    assert "等待管理员审核" in resp.json()["message"]


def test_register_duplicate_student_no(client):
    _register(client, student_no="20233002")
    resp = _register(client, student_no="20233002", name="重复号")
    assert resp.status_code == 400
    assert "已注册" in resp.json()["detail"]


def test_register_invalid_student_no(client):
    resp = _register(client, student_no="ab!")
    assert resp.status_code == 400
    assert "学号格式" in resp.json()["detail"]


def test_register_short_name(client):
    resp = _register(client, name="丁")
    assert resp.status_code == 400


def test_register_short_password(client):
    resp = _register(client, password="123")
    assert resp.status_code == 400
    assert "密码至少 6 位" in resp.json()["detail"]


def test_login_pending_blocked(client, db_session):
    _register(client, student_no="20233003")
    resp = client.post("/api/auth/login", json={"student_no": "20233003", "password": "123456"})
    assert resp.status_code == 403
    assert "审核" in resp.json()["detail"]


def test_login_wrong_password(client, db_session):
    db_session.add(User(student_no="20233004", name="赵八", password_hash=hash_password("123456"), status="approved"))
    db_session.commit()
    resp = client.post("/api/auth/login", json={"student_no": "20233004", "password": "000000"})
    assert resp.status_code == 400


def test_login_approved_ok(client, db_session):
    db_session.add(User(student_no="20233005", name="钱九", password_hash=hash_password("123456"), status="approved"))
    db_session.commit()
    resp = client.post("/api/auth/login", json={"student_no": "20233005", "password": "123456"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token"]
    assert body["user"]["student_no"] == "20233005"


def test_me_no_token(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_forged_token(client):
    resp = client.get("/api/auth/me", headers={"Authorization": "Bearer x.y"})
    assert resp.status_code == 401


def test_update_profile_short_name(client, db_session):
    db_session.add(User(student_no="20233006", name="孙十", password_hash=hash_password("123456"), status="approved"))
    db_session.commit()
    token = client.post("/api/auth/login", json={"student_no": "20233006", "password": "123456"}).json()["token"]
    resp = client.put("/api/auth/profile", json={"name": "李"}, headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 400


def test_update_profile_ok(client, db_session):
    db_session.add(User(student_no="20233007", name="周零", password_hash=hash_password("123456"), status="approved"))
    db_session.commit()
    token = client.post("/api/auth/login", json={"student_no": "20233007", "password": "123456"}).json()["token"]
    resp = client.put(
        "/api/auth/profile",
        json={"bio": "喜欢周末出行", "interests": ["摄影", "徒步"]},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["bio"] == "喜欢周末出行"
    assert "摄影" in body["profile"]["interests"]
