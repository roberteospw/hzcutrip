import json
from typing import Any

from sqlalchemy.orm import Session

from .models import Review, User


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def loads(value: str, default: Any):
    if not value:
        return default
    try:
        return json.loads(value)
    except (ValueError, TypeError):
        return default


PERSONALITY_RULES = [
    (("摄影",), "镜头漫游者", "用取景器收集沿途的光"),
    (("徒步", "露营", "登山"), "山野探险家", "把周末交给山脊和帐篷"),
    (("美食", "探店"), "寻味旅人", "为一顿饭也值得出发"),
    (("音乐", "演出"), "城市游吟者", "走到哪，歌单就响到哪"),
    (("骑行",), "追风骑手", "两轮丈量城市与海岸"),
    (("潜水", "海岛"), "蓝色漫游者", "向海风与浪花报到"),
]

PACE_TITLES = {
    "悠闲": "慢生活旅行家",
    "适中": "同频漫游者",
    "紧凑": "效率打卡王",
}


def personality(profile: dict) -> dict:
    interests = list(profile.get("interests") or [])
    for keywords, title, slogan in PERSONALITY_RULES:
        if any(k in interests for k in keywords):
            return {"title": title, "slogan": slogan}
    fallback = PACE_TITLES.get(profile.get("pace", ""), "同频漫游者")
    return {"title": fallback, "slogan": "先遇见同频的人，再一起出发"}


def user_brief(user: User) -> dict:
    profile = loads(user.profile_json, {})
    return {
        "id": user.id,
        "name": user.name,
        "avatar": user.avatar or "",
        "bio": user.bio or "",
        "personality": personality(profile),
        "profile": profile,
        "verified": user.status == "approved",
    }


def reputation(db: Session, user_id: int) -> dict:
    reviews = db.query(Review).filter(Review.target_id == user_id).all()
    total = len(reviews)
    positives = sum(1 for r in reviews if r.positive)
    if total == 0:
        score = 80
        level = "新旅伴"
    else:
        score = round(60 + (positives / total) * 40)
        level = "金牌旅伴" if score >= 92 else "可靠旅伴" if score >= 82 else "成长中"
    return {"score": score, "count": total, "level": level, "positive": positives}


def shared_reasons(me: dict, other: dict) -> tuple[int, list[str]]:
    my_interests = set(me.get("interests") or [])
    my_types = set(me.get("travel_types") or [])
    their_interests = set(other.get("interests") or [])
    their_types = set(other.get("travel_types") or [])

    shared_interests = sorted(my_interests & their_interests)
    shared_types = sorted(my_types & their_types)

    score = 30
    reasons = []
    if shared_interests:
        score += min(len(shared_interests) * 8, 32)
        reasons.append("共同兴趣：" + "、".join(shared_interests))
    if shared_types:
        score += min(len(shared_types) * 6, 18)
        reasons.append("都喜欢：" + "、".join(shared_types))
    if me.get("pace") and me.get("pace") == other.get("pace"):
        score += 10
        reasons.append(f"节奏一致：{me['pace']}")
    if me.get("budget") and me.get("budget") == other.get("budget"):
        score += 10
        reasons.append(f"预算一致：{me['budget']}")
    if not reasons:
        reasons.append("新的同频可能，值得认识")
    return min(score, 99), reasons


def settlement(expenses, names: dict) -> list[dict]:
    paid: dict[int, float] = {}
    share: dict[int, float] = {}
    for e in expenses:
        paid[e.payer_id] = paid.get(e.payer_id, 0) + e.amount
        participants = loads(e.participants_json, [])
        if not participants:
            continue
        per = e.amount / len(participants)
        for uid in participants:
            share[uid] = share.get(uid, 0) + per

    balances = {uid: round(paid.get(uid, 0) - share.get(uid, 0), 2) for uid in set(paid) | set(share)}
    debtors = [[uid, -v] for uid, v in balances.items() if v < -0.01]
    creditors = [[uid, v] for uid, v in balances.items() if v > 0.01]
    debtors.sort(key=lambda x: x[1], reverse=True)
    creditors.sort(key=lambda x: x[1], reverse=True)

    result = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        amount = min(debtors[i][1], creditors[j][1])
        if amount > 0.01:
            result.append(
                {
                    "from": names.get(debtors[i][0], f"用户{debtors[i][0]}"),
                    "to": names.get(creditors[j][0], f"用户{creditors[j][0]}"),
                    "amount": round(amount, 2),
                }
            )
        debtors[i][1] -= amount
        creditors[j][1] -= amount
        if debtors[i][1] <= 0.01:
            i += 1
        if creditors[j][1] <= 0.01:
            j += 1
    return result
