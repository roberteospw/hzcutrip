import os
import uuid

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from sqlalchemy.orm import Session

from ..auth import decode_token, get_current_user
from ..database import UPLOAD_DIR, SessionLocal, get_db
from ..models import (
    ChecklistItem,
    Expense,
    ItineraryItem,
    Message,
    Photo,
    Poll,
    Post,
    PollVote,
    Review,
    Team,
    TeamMember,
    User,
)
from ..schemas import (
    ChecklistIn,
    ChecklistToggleIn,
    ExpenseIn,
    ItineraryIn,
    PollIn,
    ReviewIn,
    VoteIn,
    MessageIn,
)
from ..utils import dumps, loads, reputation, settlement, user_brief

router = APIRouter(prefix="/api", tags=["teams"])


class ConnectionManager:
    def __init__(self):
        self.rooms: dict[int, list[WebSocket]] = {}

    async def connect(self, team_id: int, websocket: WebSocket):
        await websocket.accept()
        self.rooms.setdefault(team_id, []).append(websocket)

    def disconnect(self, team_id: int, websocket: WebSocket):
        room = self.rooms.get(team_id, [])
        if websocket in room:
            room.remove(websocket)
        if not room:
            self.rooms.pop(team_id, None)

    async def broadcast(self, team_id: int, payload: dict):
        for ws in list(self.rooms.get(team_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(team_id, ws)


manager = ConnectionManager()


def _member(team_id: int, user_id: int, db: Session) -> TeamMember | None:
    return (
        db.query(TeamMember)
        .filter(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
        .first()
    )


def _require_member(team_id: int, user: User, db: Session) -> Team:
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(status_code=404, detail="小队不存在")
    if not _member(team_id, user.id, db):
        raise HTTPException(status_code=403, detail="你不在该小队中")
    return team


def _message_payload(message: Message) -> dict:
    return {
        "id": message.id,
        "content": message.content,
        "created_at": message.created_at.isoformat(),
        "user": user_brief(message.user),
    }


@router.get("/teams/mine")
def my_teams(db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    rows = (
        db.query(Team, TeamMember)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .filter(TeamMember.user_id == me.id)
        .order_by(Team.created_at.desc())
        .all()
    )
    items = []
    for team, _ in rows:
        member_count = db.query(TeamMember).filter(TeamMember.team_id == team.id).count()
        last = (
            db.query(Message)
            .filter(Message.team_id == team.id)
            .order_by(Message.id.desc())
            .first()
        )
        leader = db.get(User, team.leader_id)
        items.append(
            {
                "id": team.id,
                "name": team.name,
                "destination": team.destination,
                "start_date": team.start_date,
                "days": team.days,
                "budget": team.budget,
                "status": team.status,
                "leader": user_brief(leader) if leader else None,
                "is_leader": team.leader_id == me.id,
                "member_count": member_count,
                "last_message": last.content if last else "",
            }
        )
    return {"items": items}


@router.get("/teams/{team_id}")
def team_detail(team_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    team = _require_member(team_id, me, db)
    members = (
        db.query(TeamMember)
        .filter(TeamMember.team_id == team_id)
        .order_by(TeamMember.joined_at.asc())
        .all()
    )
    member_users = [m.user for m in members if m.user]
    names = {u.id: u.name for u in member_users}

    itinerary = (
        db.query(ItineraryItem)
        .filter(ItineraryItem.team_id == team_id)
        .order_by(ItineraryItem.day.asc(), ItineraryItem.time.asc(), ItineraryItem.id.asc())
        .all()
    )
    expenses = (
        db.query(Expense)
        .filter(Expense.team_id == team_id)
        .order_by(Expense.created_at.desc())
        .all()
    )
    checklist = (
        db.query(ChecklistItem)
        .filter(ChecklistItem.team_id == team_id)
        .order_by(ChecklistItem.created_at.asc())
        .all()
    )
    photos = (
        db.query(Photo)
        .filter(Photo.team_id == team_id)
        .order_by(Photo.created_at.desc())
        .all()
    )
    polls = db.query(Poll).filter(Poll.team_id == team_id).order_by(Poll.created_at.desc()).all()
    reviews = (
        db.query(Review)
        .filter(Review.team_id == team_id)
        .order_by(Review.created_at.desc())
        .all()
    )
    messages = (
        db.query(Message)
        .filter(Message.team_id == team_id)
        .order_by(Message.id.desc())
        .limit(100)
        .all()
    )

    poll_payload = []
    for poll in polls:
        options = loads(poll.options_json, [])
        votes = db.query(PollVote).filter(PollVote.poll_id == poll.id).all()
        counts = [0] * len(options)
        my_vote = None
        for vote in votes:
            if 0 <= vote.option_index < len(counts):
                counts[vote.option_index] += 1
            if vote.user_id == me.id:
                my_vote = vote.option_index
        poll_payload.append(
            {
                "id": poll.id,
                "question": poll.question,
                "options": options,
                "counts": counts,
                "total_votes": len(votes),
                "my_vote": my_vote,
                "created_at": poll.created_at.isoformat(),
            }
        )

    post = db.get(Post, team.post_id) if team.post_id else None
    return {
        "team": {
            "id": team.id,
            "name": team.name,
            "destination": team.destination,
            "start_date": team.start_date,
            "days": team.days,
            "budget": team.budget,
            "status": team.status,
            "leader_id": team.leader_id,
            "is_leader": team.leader_id == me.id,
            "post_id": team.post_id,
            "post_title": post.title if post else team.name,
        },
        "members": [
            {**user_brief(u), "reputation": reputation(db, u.id)} for u in member_users
        ],
        "itinerary": [
            {
                "id": i.id,
                "day": i.day,
                "time": i.time,
                "title": i.title,
                "note": i.note,
                "creator": names.get(i.created_by, ""),
            }
            for i in itinerary
        ],
        "expenses": [
            {
                "id": e.id,
                "amount": e.amount,
                "description": e.description,
                "payer_id": e.payer_id,
                "payer_name": names.get(e.payer_id, ""),
                "participants": loads(e.participants_json, []),
                "created_at": e.created_at.isoformat(),
            }
            for e in expenses
        ],
        "settlement": settlement(expenses, names),
        "total_expense": round(sum(e.amount for e in expenses), 2),
        "checklist": [
            {"id": c.id, "text": c.text, "done": c.done, "creator": names.get(c.created_by, "")}
            for c in checklist
        ],
        "photos": [
            {
                "id": p.id,
                "url": p.url,
                "caption": p.caption,
                "uploader": names.get(p.uploader_id, ""),
                "created_at": p.created_at.isoformat(),
            }
            for p in photos
        ],
        "polls": poll_payload,
        "reviews": [
            {
                "id": r.id,
                "positive": r.positive,
                "tags": loads(r.tags_json, []),
                "comment": r.comment,
                "reviewer": {"name": "匿名队友"},
                "target_id": r.target_id,
                "target_name": names.get(r.target_id, ""),
                "created_at": r.created_at.isoformat(),
            }
            for r in reviews
        ],
        "my_reviewed": [r.target_id for r in reviews if r.reviewer_id == me.id],
        "messages": [_message_payload(m) for m in reversed(messages)],
    }


@router.get("/teams/{team_id}/messages")
def list_messages(
    team_id: int,
    after_id: int = 0,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    query = db.query(Message).filter(Message.team_id == team_id)
    if after_id:
        query = query.filter(Message.id > after_id)
    rows = query.order_by(Message.id.asc()).limit(300).all()
    return {"items": [_message_payload(m) for m in rows]}


@router.post("/teams/{team_id}/messages")
def send_message(
    team_id: int,
    payload: MessageIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="消息不能为空")
    message = Message(team_id=team_id, user_id=me.id, content=content[:1000])
    db.add(message)
    db.commit()
    db.refresh(message)
    return _message_payload(message)


@router.post("/teams/{team_id}/finish")
def finish_team(team_id: int, db: Session = Depends(get_db), me: User = Depends(get_current_user)):
    team = _require_member(team_id, me, db)
    if team.leader_id != me.id:
        raise HTTPException(status_code=403, detail="只有发起人可以结束行程")
    team.status = "finished"
    db.commit()
    return {"message": "行程已标记完成，可以开始匿名互评"}


@router.post("/teams/{team_id}/itinerary")
def add_itinerary(
    team_id: int,
    payload: ItineraryIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="请填写行程标题")
    item = ItineraryItem(
        team_id=team_id,
        day=max(payload.day, 1),
        time=payload.time.strip()[:20],
        title=title[:120],
        note=payload.note.strip()[:300],
        created_by=me.id,
    )
    db.add(item)
    db.commit()
    return {"message": "已添加行程", "id": item.id}


@router.delete("/teams/{team_id}/itinerary/{item_id}")
def delete_itinerary(
    team_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    item = db.get(ItineraryItem, item_id)
    if not item or item.team_id != team_id:
        raise HTTPException(status_code=404, detail="行程不存在")
    if item.created_by != me.id and not _is_leader(team_id, me.id, db):
        raise HTTPException(status_code=403, detail="只能删除自己创建的行程")
    db.delete(item)
    db.commit()
    return {"message": "已删除"}


def _is_leader(team_id: int, user_id: int, db: Session) -> bool:
    team = db.get(Team, team_id)
    return bool(team and team.leader_id == user_id)


@router.post("/teams/{team_id}/expenses")
def add_expense(
    team_id: int,
    payload: ExpenseIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="金额需大于 0")
    members = [m.user_id for m in db.query(TeamMember).filter(TeamMember.team_id == team_id).all()]
    participants = payload.participants or members
    if any(uid not in members for uid in participants):
        raise HTTPException(status_code=400, detail="分摊成员必须都在小队中")
    expense = Expense(
        team_id=team_id,
        payer_id=me.id,
        amount=round(payload.amount, 2),
        description=payload.description.strip()[:120] or "未命名支出",
        participants_json=dumps(participants),
    )
    db.add(expense)
    db.commit()
    return {"message": "已记录支出", "id": expense.id}


@router.delete("/teams/{team_id}/expenses/{expense_id}")
def delete_expense(
    team_id: int,
    expense_id: int,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    expense = db.get(Expense, expense_id)
    if not expense or expense.team_id != team_id:
        raise HTTPException(status_code=404, detail="记录不存在")
    if expense.payer_id != me.id and not _is_leader(team_id, me.id, db):
        raise HTTPException(status_code=403, detail="只能删除自己记录的支出")
    db.delete(expense)
    db.commit()
    return {"message": "已删除"}


@router.post("/teams/{team_id}/checklist")
def add_checklist(
    team_id: int,
    payload: ChecklistIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="请填写物品名称")
    item = ChecklistItem(team_id=team_id, text=text[:120], created_by=me.id)
    db.add(item)
    db.commit()
    return {"message": "已添加", "id": item.id}


@router.patch("/teams/{team_id}/checklist/{item_id}")
def toggle_checklist(
    team_id: int,
    item_id: int,
    payload: ChecklistToggleIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    item = db.get(ChecklistItem, item_id)
    if not item or item.team_id != team_id:
        raise HTTPException(status_code=404, detail="清单项不存在")
    item.done = payload.done
    db.commit()
    return {"message": "已更新"}


@router.delete("/teams/{team_id}/checklist/{item_id}")
def delete_checklist(
    team_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    item = db.get(ChecklistItem, item_id)
    if not item or item.team_id != team_id:
        raise HTTPException(status_code=404, detail="清单项不存在")
    db.delete(item)
    db.commit()
    return {"message": "已删除"}


@router.post("/teams/{team_id}/photos")
def upload_photo(
    team_id: int,
    file: UploadFile = File(...),
    caption: str = Form(""),
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="仅支持上传图片")
    ext = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }.get(file.content_type, ".jpg")
    content = file.file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片不能超过 5MB")
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOAD_DIR, filename), "wb") as f:
        f.write(content)
    photo = Photo(
        team_id=team_id,
        uploader_id=me.id,
        url=f"/uploads/{filename}",
        caption=caption.strip()[:120],
    )
    db.add(photo)
    db.commit()
    return {"message": "上传成功", "url": photo.url}


@router.delete("/teams/{team_id}/photos/{photo_id}")
def delete_photo(
    team_id: int,
    photo_id: int,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    photo = db.get(Photo, photo_id)
    if not photo or photo.team_id != team_id:
        raise HTTPException(status_code=404, detail="照片不存在")
    if photo.uploader_id != me.id and not _is_leader(team_id, me.id, db):
        raise HTTPException(status_code=403, detail="只能删除自己上传的照片")
    db.delete(photo)
    db.commit()
    return {"message": "已删除"}


@router.post("/teams/{team_id}/polls")
def create_poll(
    team_id: int,
    payload: PollIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    question = payload.question.strip()
    options = [o.strip() for o in payload.options if o.strip()]
    if not question:
        raise HTTPException(status_code=400, detail="请填写投票问题")
    if len(options) < 2:
        raise HTTPException(status_code=400, detail="至少需要两个选项")
    if len(options) > 8:
        raise HTTPException(status_code=400, detail="最多 8 个选项")
    poll = Poll(team_id=team_id, question=question[:200], options_json=dumps(options), created_by=me.id)
    db.add(poll)
    db.commit()
    return {"message": "投票已创建", "id": poll.id}


@router.post("/teams/{team_id}/polls/{poll_id}/vote")
def vote_poll(
    team_id: int,
    poll_id: int,
    payload: VoteIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    _require_member(team_id, me, db)
    poll = db.get(Poll, poll_id)
    if not poll or poll.team_id != team_id:
        raise HTTPException(status_code=404, detail="投票不存在")
    options = loads(poll.options_json, [])
    if not 0 <= payload.option_index < len(options):
        raise HTTPException(status_code=400, detail="选项不正确")
    vote = db.query(PollVote).filter(PollVote.poll_id == poll_id, PollVote.user_id == me.id).first()
    if vote:
        vote.option_index = payload.option_index
    else:
        db.add(PollVote(poll_id=poll_id, user_id=me.id, option_index=payload.option_index))
    db.commit()
    return {"message": "已投票"}


@router.post("/teams/{team_id}/reviews")
def create_review(
    team_id: int,
    payload: ReviewIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
):
    team = _require_member(team_id, me, db)
    if team.status != "finished":
        raise HTTPException(status_code=400, detail="行程结束后才能评价队友")
    if payload.target_id == me.id:
        raise HTTPException(status_code=400, detail="不能评价自己")
    if not _member(team_id, payload.target_id, db):
        raise HTTPException(status_code=400, detail="对方不在该小队中")
    exists = (
        db.query(Review)
        .filter(
            Review.team_id == team_id,
            Review.reviewer_id == me.id,
            Review.target_id == payload.target_id,
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail="你已评价过该队友")
    review = Review(
        team_id=team_id,
        reviewer_id=me.id,
        target_id=payload.target_id,
        positive=payload.positive,
        tags_json=dumps([t for t in payload.tags if t][:5]),
        comment=payload.comment.strip()[:300],
    )
    db.add(review)
    db.commit()
    return {"message": "评价已提交，将匿名展示给其他同学"}


@router.websocket("/ws/teams/{team_id}")
async def team_websocket(websocket: WebSocket, team_id: int, token: str = Query("")):
    uid = decode_token(token)
    if not uid:
        await websocket.close(code=4401)
        return
    db = SessionLocal()
    try:
        user = db.get(User, uid)
        if not user or user.status == "banned":
            await websocket.close(code=4403)
            return
        member = _member(team_id, uid, db)
        if not member:
            await websocket.close(code=4403)
            return
    finally:
        db.close()

    await manager.connect(team_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            content = (data.get("content") or "").strip()
            if not content:
                continue
            db = SessionLocal()
            try:
                message = Message(team_id=team_id, user_id=uid, content=content[:1000])
                db.add(message)
                db.commit()
                db.refresh(message)
                payload = _message_payload(message)
            finally:
                db.close()
            await manager.broadcast(team_id, {"type": "message", "data": payload})
    except WebSocketDisconnect:
        manager.disconnect(team_id, websocket)
    except Exception:
        manager.disconnect(team_id, websocket)
