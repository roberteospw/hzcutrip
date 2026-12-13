from types import SimpleNamespace

from app.utils import dumps, loads, personality, reputation, shared_reasons, settlement


def test_dumps_roundtrip():
    assert dumps({"a": 1, "中文": "旅伴"})
    assert loads(dumps({"a": 1}), {}) == {"a": 1}


def test_loads_empty_returns_default():
    assert loads("", {}) == {}
    assert loads(None, []) == []


def test_loads_invalid_json_returns_default():
    assert loads("{not-json", {"x": 1}) == {"x": 1}
    assert loads("[1, 2", []) == []


def test_personality_photography():
    profile = {"interests": ["摄影", "美食"], "pace": "适中"}
    result = personality(profile)
    assert result["title"] == "镜头漫游者"


def test_personality_hiking():
    profile = {"interests": ["徒步", "露营"]}
    assert personality(profile)["title"] == "山野探险家"


def test_personality_food():
    profile = {"interests": ["美食", "探店"]}
    assert personality(profile)["title"] == "寻味旅人"


def test_personality_fallback_by_pace():
    assert personality({"interests": [], "pace": "悠闲"})["title"] == "慢生活旅行家"
    assert personality({"interests": [], "pace": "适中"})["title"] == "同频漫游者"


def test_personality_empty_profile():
    result = personality({})
    assert result["title"] == "同频漫游者"


def test_reputation_no_reviews(db_session):
    from app.models import User

    user = User(student_no="20231001", name="甲", password_hash="x", status="approved")
    db_session.add(user)
    db_session.commit()
    rep = reputation(db_session, user.id)
    assert rep["count"] == 0
    assert rep["score"] == 80
    assert rep["level"] == "新旅伴"


def test_reputation_all_positive(db_session):
    from app.models import Review, User

    user = User(student_no="20231002", name="乙", password_hash="x", status="approved")
    db_session.add(user)
    db_session.commit()
    for i in range(3):
        db_session.add(Review(team_id=1, reviewer_id=i + 1, target_id=user.id, positive=True))
    db_session.commit()
    rep = reputation(db_session, user.id)
    assert rep["count"] == 3
    assert rep["positive"] == 3
    assert rep["score"] == 100
    assert rep["level"] == "金牌旅伴"


def test_reputation_mixed_reviews(db_session):
    from app.models import Review, User

    user = User(student_no="20231003", name="丙", password_hash="x", status="approved")
    db_session.add(user)
    db_session.commit()
    db_session.add(Review(team_id=1, reviewer_id=1, target_id=user.id, positive=True))
    db_session.add(Review(team_id=1, reviewer_id=2, target_id=user.id, positive=False))
    db_session.commit()
    rep = reputation(db_session, user.id)
    assert rep["count"] == 2
    assert rep["positive"] == 1
    assert 60 <= rep["score"] <= 100


def test_shared_reasons_full_match():
    me = {"interests": ["摄影", "徒步"], "travel_types": ["徒步"], "pace": "悠闲", "budget": "适中"}
    other = {"interests": ["徒步", "摄影"], "travel_types": ["徒步"], "pace": "悠闲", "budget": "适中"}
    score, reasons = shared_reasons(me, other)
    assert score >= 50
    assert any("共同兴趣" in r for r in reasons)
    assert any("节奏一致" in r for r in reasons)
    assert any("预算一致" in r for r in reasons)


def test_shared_reasons_nothing_common():
    me = {"interests": ["美食"], "travel_types": ["海岛"], "pace": "紧凑", "budget": "经济"}
    other = {"interests": ["音乐"], "travel_types": ["骑行"], "pace": "悠闲", "budget": "品质"}
    score, reasons = shared_reasons(me, other)
    assert score == 30
    assert reasons == ["新的同频可能，值得认识"]


def test_shared_reasons_score_cap():
    me = {"interests": ["a", "b", "c", "d", "e"], "travel_types": ["x", "y"]}
    other = {"interests": ["a", "b", "c", "d", "e"], "travel_types": ["x", "y"]}
    score, _ = shared_reasons(me, other)
    assert score <= 99


def _expense(payer_id, amount, participants):
    return SimpleNamespace(
        payer_id=payer_id,
        amount=amount,
        participants_json=dumps(participants),
    )


def test_settlement_balanced_split():
    expenses = [_expense(1, 100.0, [1, 2])]
    names = {1: "甲", 2: "乙"}
    result = settlement(expenses, names)
    assert any(r["from"] == "乙" and r["to"] == "甲" and r["amount"] == 50.0 for r in result)


def test_settlement_no_balance():
    expenses = [_expense(1, 0.0, [1])]
    assert settlement(expenses, {1: "甲"}) == []


def test_settlement_multi_party():
    expenses = [_expense(1, 90.0, [1, 2, 3]), _expense(2, 30.0, [1, 2, 3])]
    names = {1: "甲", 2: "乙", 3: "丙"}
    result = settlement(expenses, names)
    total = round(sum(r["amount"] for r in result), 2)
    assert total > 0
    for r in result:
        assert r["from"] in names.values()
        assert r["to"] in names.values()
