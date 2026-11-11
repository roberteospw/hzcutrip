import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import create_token, get_current_user, hash_password, verify_password
from ..database import get_db
from ..models import Post, Review, TeamMember, User
from ..schemas import LoginIn, ProfileIn, RegisterIn
from ..utils import dumps, loads, reputation, user_brief

router = APIRouter(prefix="/api/auth", tags=["auth"])

STUDENT_NO_RE = re.compile(r"^[A-Za-z0-9]{6,16}$")
APPROVED_EMAIL_DOMAIN = None  # 预留：如后续接入学校邮箱可在此校验


def _me_payload(db: Session, user: User) -> dict:
    data = user_brief(user)
    data.update(
        {
            "student_no": user.student_no,
            "role": user.role,
            "status": user.status,
            "reputation": reputation(db, user.id),
            "stats": {
                "teams": db.query(TeamMember).filter(TeamMember.user_id == user.id).count(),
                "posts": db.query(Post).filter(Post.author_id == user.id).count(),
                "reviews": db.query(Review).filter(Review.target_id == user.id).count(),
            },
        }
    )
    return data


@router.post("/register")
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    student_no = payload.student_no.strip()
    name = payload.name.strip()
    if not STUDENT_NO_RE.match(student_no):
        raise HTTPException(status_code=400, detail="学号格式不正确（6-16 位字母或数字）")
    if len(name) < 2:
        raise HTTPException(status_code=400, detail="请填写真实姓名")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少 6 位")
    if db.query(User).filter(User.student_no == student_no).first():
        raise HTTPException(status_code=400, detail="该学号已注册")

    profile = {
        "travel_types": payload.profile.get("travel_types", []),
        "interests": payload.profile.get("interests", []),
        "pace": payload.profile.get("pace", "适中"),
        "budget": payload.profile.get("budget", "适中"),
    }
    user = User(
        student_no=student_no,
        name=name,
        password_hash=hash_password(payload.password),
        profile_json=dumps(profile),
        status="pending",
    )
    db.add(user)
    db.commit()
    return {"message": "注册成功，学籍信息已提交，等待管理员审核通过后即可登录"}


@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.student_no == payload.student_no.strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=400, detail="学号或密码错误")
    if user.status == "pending":
        raise HTTPException(status_code=403, detail="学籍审核中，请等待管理员审核通过")
    if user.status == "rejected":
        raise HTTPException(status_code=403, detail="学籍审核未通过，请联系管理员")
    if user.status == "banned":
        raise HTTPException(status_code=403, detail="账号已被限制使用")
    return {"token": create_token(user.id), "user": _me_payload(db, user)}


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _me_payload(db, user)


@router.put("/profile")
def update_profile(
    payload: ProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = loads(user.profile_json, {})
    if payload.name is not None:
        name = payload.name.strip()
        if len(name) < 2:
            raise HTTPException(status_code=400, detail="姓名至少 2 个字符")
        user.name = name
    if payload.avatar is not None:
        user.avatar = payload.avatar.strip()[:300]
    if payload.bio is not None:
        user.bio = payload.bio.strip()[:300]
    if payload.travel_types is not None:
        profile["travel_types"] = [t for t in payload.travel_types if t][:6]
    if payload.interests is not None:
        profile["interests"] = [t for t in payload.interests if t][:8]
    if payload.pace is not None:
        profile["pace"] = payload.pace
    if payload.budget is not None:
        profile["budget"] = payload.budget
    user.profile_json = dumps(profile)
    db.commit()
    db.refresh(user)
    return _me_payload(db, user)
