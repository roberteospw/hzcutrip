import time

import pytest
from fastapi import HTTPException

from app import auth as auth_mod
from app.auth import (
    create_token,
    decode_token,
    hash_password,
    verify_password,
    _user_from_token,
)
from app.models import User


def test_password_hash_and_verify():
    stored = hash_password("secret123")
    assert "$" in stored
    assert verify_password("secret123", stored) is True
    assert verify_password("wrong-pass", stored) is False


def test_verify_malformed_stored():
    assert verify_password("any", "no-dollar-sign") is False


def test_token_roundtrip():
    token = create_token(42)
    assert decode_token(token) == 42


def test_token_tampered_signature():
    token = create_token(7)
    body, _ = token.split(".")
    forged = f"{body}.deadbeef"
    assert decode_token(forged) is None


def test_token_malformed():
    assert decode_token("only-part") is None
    assert decode_token("") is None


def test_expired_token():
    auth_mod.TOKEN_TTL = -1
    try:
        token = create_token(9)
        time.sleep(1)
        assert decode_token(token) is None
    finally:
        auth_mod.TOKEN_TTL = 72 * 3600


def test_user_from_token_ok(db_session):
    user = User(student_no="20232001", name="丁", password_hash="x", status="approved", role="student")
    db_session.add(user)
    db_session.commit()
    token = create_token(user.id)
    found = _user_from_token(token, db_session)
    assert found.id == user.id


def test_user_from_token_invalid(db_session):
    with pytest.raises(HTTPException) as exc:
        _user_from_token("bad.token", db_session)
    assert exc.value.status_code == 401


def test_user_from_token_missing(db_session):
    token = create_token(9999)
    with pytest.raises(HTTPException) as exc:
        _user_from_token(token, db_session)
    assert exc.value.status_code == 401


def test_user_from_token_banned(db_session):
    user = User(student_no="20232002", name="戊", password_hash="x", status="banned")
    db_session.add(user)
    db_session.commit()
    token = create_token(user.id)
    with pytest.raises(HTTPException) as exc:
        _user_from_token(token, db_session)
    assert exc.value.status_code == 403


def test_user_from_token_pending(db_session):
    user = User(student_no="20232003", name="己", password_hash="x", status="pending")
    db_session.add(user)
    db_session.commit()
    token = create_token(user.id)
    with pytest.raises(HTTPException) as exc:
        _user_from_token(token, db_session)
    assert exc.value.status_code == 403
