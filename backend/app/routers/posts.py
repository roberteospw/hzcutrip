from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import JoinRequest, Post, Team, TeamMember, User
from ..schemas import HandleIn, PostIn, ApplyIn
from ..utils import dumps, loads, user_brief

router = APIRouter(prefix="/api", tags=["posts"])


def _post_payload(db: Session, post: Post, me: User) -> dict:
    team = db.query(Team).filter(Team.post_id == post.id).first()
    member_count = (
        db.query(TeamMember).filter(TeamMember.team_id == team.id).count() if team else 0
    )
    return {
        "id": post.id,
        "type": post.type,
        "title": post.title,
        "content": post.content,
        "destination": post.destination,
        "start_date": post.start_date,
        "days": post.days,
        "budget": post.budget,
        "tags": loads(post.tags_json, []),
        "circle": post.circle,
        "max_members": post.max_members,
        "status": post.status,
        "created_at": post.created_at.isoformat(),
        "author": user_brief(post.author),
        "team_id": team.id if team else None,
        "member_count": member_count,
    }


@router.get("/posts")
def list_posts(
    type: str | None = None,
    circle: str | None = None,
    keyword: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    query = db.query(Post).filter(Post.status != "removed")
    if type:
        query = query.filter(Post.type == type)
    if circle:
        query = query.filter(Post.circle == circle)
    if keyword:
        like = f"%{keyword.strip()}%"
        query = query.filter(
            (Post.title.like(like)) | (Post.content.like(like)) | (Post.destination.like(like))
        )
    total = query.count()
    posts = query.order_by(Post.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [_post_payload(db, p, me) for p in posts],
        "total": total,
        "page": page,
    }


@router.get("/posts/mine/applications")
def my_received_applications(
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    rows = (
        db.query(JoinRequest)
        .join(Post, JoinRequest.post_id == Post.id)
        .filter(Post.author_id == me.id)
        .order_by(JoinRequest.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": r.id,
                "status": r.status,
                "message": r.message,
                "created_at": r.created_at.isoformat(),
                "applicant": user_brief(r.applicant),
                "post_id": r.post_id,
                "post_title": r.post.title,
                "post_type": r.post.type,
            }
            for r in rows
        ]
    }


@router.post("/posts")
def create_post(
    payload: PostIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    if payload.type not in ("team", "note", "chat"):
        raise HTTPException(status_code=400, detail="帖子类型不正确")
    title = payload.title.strip()
    if len(title) < 4:
        raise HTTPException(status_code=400, detail="标题至少 4 个字")
    if payload.type == "team":
        if not payload.destination.strip():
            raise HTTPException(status_code=400, detail="组队帖需要填写目的地")
        if not 2 <= payload.max_members <= 10:
            raise HTTPException(status_code=400, detail="队伍人数需在 2-10 人之间")

    post = Post(
        author_id=me.id,
        type=payload.type,
        title=title[:120],
        content=payload.content.strip(),
        destination=payload.destination.strip()[:80],
        start_date=payload.start_date.strip()[:20],
        days=max(payload.days, 1),
        budget=max(payload.budget, 0),
        tags_json=dumps([t for t in payload.tags if t][:6]),
        circle=payload.circle.strip()[:30],
        max_members=payload.max_members,
    )
    db.add(post)
    db.flush()

    team_id = None
    if payload.type == "team":
        team = Team(
            post_id=post.id,
            name=title[:120],
            leader_id=me.id,
            destination=post.destination,
            start_date=post.start_date,
            days=post.days,
            budget=post.budget,
        )
        db.add(team)
        db.flush()
        db.add(TeamMember(team_id=team.id, user_id=me.id))
        team_id = team.id

    db.commit()
    return {"message": "发布成功", "id": post.id, "team_id": team_id}


@router.get("/posts/{post_id}")
def get_post(
    post_id: int,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    data = _post_payload(db, post, me)
    team = db.query(Team).filter(Team.post_id == post.id).first()
    is_member = bool(
        team and db.query(TeamMember).filter(TeamMember.team_id == team.id, TeamMember.user_id == me.id).first()
    )
    data["is_member"] = is_member
    data["is_author"] = post.author_id == me.id
    if team:
        members = (
            db.query(TeamMember)
            .filter(TeamMember.team_id == team.id)
            .order_by(TeamMember.joined_at.asc())
            .all()
        )
        data["members"] = [user_brief(m.user) for m in members if m.user]

    request = db.query(JoinRequest).filter(
        JoinRequest.post_id == post.id, JoinRequest.applicant_id == me.id
    ).first()
    data["my_request"] = (
        {"id": request.id, "status": request.status, "message": request.message} if request else None
    )
    if post.author_id == me.id:
        applicants = (
            db.query(JoinRequest)
            .filter(JoinRequest.post_id == post.id)
            .order_by(JoinRequest.created_at.desc())
            .all()
        )
        data["applicants"] = [
            {
                "id": r.id,
                "status": r.status,
                "message": r.message,
                "created_at": r.created_at.isoformat(),
                "applicant": user_brief(r.applicant),
            }
            for r in applicants
        ]
    return data


@router.post("/posts/{post_id}/apply")
def apply_post(
    post_id: int,
    payload: ApplyIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    post = db.get(Post, post_id)
    if not post or post.type != "team":
        raise HTTPException(status_code=404, detail="组队帖不存在")
    if post.status != "open":
        raise HTTPException(status_code=400, detail="该队伍已停止招募")
    if post.author_id == me.id:
        raise HTTPException(status_code=400, detail="不能申请自己发布的队伍")
    team = db.query(Team).filter(Team.post_id == post.id).first()
    if not team:
        raise HTTPException(status_code=400, detail="队伍不存在")
    if db.query(TeamMember).filter(TeamMember.team_id == team.id, TeamMember.user_id == me.id).first():
        raise HTTPException(status_code=400, detail="你已在该队伍中")

    request = db.query(JoinRequest).filter(
        JoinRequest.post_id == post.id, JoinRequest.applicant_id == me.id
    ).first()
    if request and request.status == "pending":
        raise HTTPException(status_code=400, detail="申请已提交，等待发起人审核")
    if request and request.status == "approved":
        raise HTTPException(status_code=400, detail="申请已通过")
    if request:
        request.status = "pending"
        request.message = payload.message.strip()[:300]
    else:
        request = JoinRequest(post_id=post.id, applicant_id=me.id, message=payload.message.strip()[:300])
        db.add(request)
    db.commit()
    return {"message": "申请已发送，等待发起人审核"}


@router.post("/posts/{post_id}/close")
def close_post(
    post_id: int,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if post.author_id != me.id and me.role != "admin":
        raise HTTPException(status_code=403, detail="只有发起人可以操作")
    post.status = "closed"
    db.commit()
    return {"message": "已停止招募"}


@router.post("/requests/{request_id}/handle")
def handle_request(
    request_id: int,
    payload: HandleIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    req = db.get(JoinRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="申请不存在")
    post = db.get(Post, req.post_id)
    if not post or post.author_id != me.id:
        raise HTTPException(status_code=403, detail="只有发起人可以处理申请")
    if req.status != "pending":
        raise HTTPException(status_code=400, detail="该申请已处理")
    if payload.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="操作不正确")

    if payload.action == "reject":
        req.status = "rejected"
        db.commit()
        return {"message": "已拒绝该申请", "status": req.status}

    if post.status != "open":
        raise HTTPException(status_code=400, detail="队伍已停止招募")
    team = db.query(Team).filter(Team.post_id == post.id).first()
    if not team:
        raise HTTPException(status_code=400, detail="队伍不存在")
    members = db.query(TeamMember).filter(TeamMember.team_id == team.id).all()
    if len(members) >= post.max_members:
        raise HTTPException(status_code=400, detail="队伍人数已满")
    if not any(m.user_id == req.applicant_id for m in members):
        db.add(TeamMember(team_id=team.id, user_id=req.applicant_id))
        db.flush()
    req.status = "approved"
    if len(members) + 1 >= post.max_members:
        post.status = "closed"
    db.commit()
    return {"message": "已通过申请", "status": req.status}
