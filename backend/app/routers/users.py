from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Review, TeamMember, User
from ..utils import dumps, loads, personality, reputation, shared_reasons, user_brief

router = APIRouter(prefix="/api", tags=["users"])


@router.get("/users/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    target = db.get(User, user_id)
    if not target or target.status != "approved":
        raise HTTPException(status_code=404, detail="用户不存在")
    data = user_brief(target)
    data["reputation"] = reputation(db, target.id)
    data["joined_at"] = target.created_at.isoformat()
    data["teams_count"] = db.query(TeamMember).filter(TeamMember.user_id == target.id).count()

    reviews = (
        db.query(Review)
        .filter(Review.target_id == target.id)
        .order_by(Review.created_at.desc())
        .limit(8)
        .all()
    )
    data["reviews"] = [
        {
            "id": r.id,
            "positive": r.positive,
            "tags": loads(r.tags_json, []),
            "comment": r.comment,
            "reviewer": {"name": "匿名队友"},
            "created_at": r.created_at.isoformat(),
        }
        for r in reviews
        if r.reviewer
    ]
    return data


@router.get("/match/recommend")
def recommend(me: User = Depends(get_current_user), db: Session = Depends(get_db)):
    my_profile = loads(me.profile_json, {})
    candidates = db.query(User).filter(User.status == "approved", User.id != me.id).all()
    items = []
    for candidate in candidates:
        if candidate.role == "admin":
            continue
        other = loads(candidate.profile_json, {})
        score, reasons = shared_reasons(my_profile, other)
        item = user_brief(candidate)
        item["score"] = score
        item["reasons"] = reasons
        item["reputation"] = reputation(db, candidate.id)
        items.append(item)
    items.sort(key=lambda x: x["score"], reverse=True)
    return {"items": items, "profile": my_profile}


@router.post("/reports")
def create_report(
    payload: dict,
    me: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from ..models import Report

    target_type = payload.get("target_type", "user")
    target_id = int(payload.get("target_id", 0))
    reason = (payload.get("reason") or "").strip()
    if target_type not in ("user", "post", "message"):
        raise HTTPException(status_code=400, detail="举报类型不正确")
    if not reason:
        raise HTTPException(status_code=400, detail="请填写举报原因")
    report = Report(reporter_id=me.id, target_type=target_type, target_id=target_id, reason=reason[:300])
    db.add(report)
    db.commit()
    return {"message": "举报已提交，管理员会尽快处理"}
