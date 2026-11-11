from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_admin_user
from ..database import get_db
from ..models import Post, Report, Team, TeamMember, User
from ..schemas import AdminReportIn, AdminReviewIn
from ..utils import loads, reputation, user_brief

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _admin_user(user: User, db: Session) -> dict:
    data = user_brief(user)
    data.update(
        {
            "student_no": user.student_no,
            "status": user.status,
            "role": user.role,
            "created_at": user.created_at.isoformat(),
            "reputation": reputation(db, user.id),
        }
    )
    return data


@router.get("/overview")
def overview(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    pending_users = (
        db.query(User).filter(User.status == "pending").order_by(User.created_at.asc()).all()
    )
    reports = (
        db.query(Report)
        .filter(Report.status == "pending")
        .order_by(Report.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "stats": {
            "users": db.query(User).filter(User.role != "admin").count(),
            "pending": len(pending_users),
            "teams": db.query(Team).count(),
            "posts": db.query(Post).filter(Post.status != "removed").count(),
            "reports": len(reports),
            "members": db.query(TeamMember).count(),
        },
        "pending_users": [_admin_user(u, db) for u in pending_users],
        "reports": [_report_payload(db, r) for r in reports],
    }


def _report_payload(db: Session, report: Report) -> dict:
    reporter = db.get(User, report.reporter_id)
    target_name = ""
    if report.target_type == "user":
        target = db.get(User, report.target_id)
        target_name = target.name if target else "已删除用户"
    elif report.target_type == "post":
        post = db.get(Post, report.target_id)
        target_name = post.title if post else "已删除帖子"
    else:
        target_name = f"消息 #{report.target_id}"
    return {
        "id": report.id,
        "target_type": report.target_type,
        "target_id": report.target_id,
        "target_name": target_name,
        "reason": report.reason,
        "status": report.status,
        "created_at": report.created_at.isoformat(),
        "reporter": user_brief(reporter) if reporter else None,
    }


@router.get("/users")
def list_users(
    status: str | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    query = db.query(User).filter(User.role != "admin")
    if status:
        query = query.filter(User.status == status)
    users = query.order_by(User.created_at.desc()).limit(200).all()
    return {"items": [_admin_user(u, db) for u in users]}


@router.post("/users/{user_id}/review")
def review_user(
    user_id: int,
    payload: AdminReviewIn,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    mapping = {"approve": "approved", "reject": "rejected", "ban": "banned", "unban": "approved"}
    if payload.action not in mapping:
        raise HTTPException(status_code=400, detail="操作不正确")
    user.status = mapping[payload.action]
    db.commit()
    return {"message": "操作成功", "status": user.status}


@router.get("/reports")
def list_reports(
    status: str = "pending",
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    query = db.query(Report)
    if status != "all":
        query = query.filter(Report.status == status)
    reports = query.order_by(Report.created_at.desc()).limit(100).all()
    return {"items": [_report_payload(db, r) for r in reports]}


@router.post("/reports/{report_id}/handle")
def handle_report(
    report_id: int,
    payload: AdminReportIn,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="举报不存在")
    if report.status != "pending":
        raise HTTPException(status_code=400, detail="该举报已处理")
    if payload.action == "remove_post":
        post = db.get(Post, report.target_id)
        if post and report.target_type == "post":
            post.status = "removed"
    elif payload.action == "ban_user":
        target_id = report.target_id
        if report.target_type == "post":
            post = db.get(Post, target_id)
            target_id = post.author_id if post else 0
        target = db.get(User, target_id)
        if target and target.role != "admin":
            target.status = "banned"
    elif payload.action != "dismiss":
        raise HTTPException(status_code=400, detail="操作不正确")
    report.status = "handled"
    db.commit()
    return {"message": "举报已处理"}
