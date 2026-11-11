from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    student_no = Column(String(32), unique=True, index=True, nullable=False)
    name = Column(String(50), nullable=False)
    password_hash = Column(String(200), nullable=False)
    avatar = Column(String(300), default="")
    bio = Column(String(300), default="")
    profile_json = Column(Text, default="{}")
    status = Column(String(20), default="pending")  # pending / approved / rejected / banned
    role = Column(String(20), default="student")  # student / admin
    created_at = Column(DateTime, default=datetime.now)


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(String(10), default="team")  # team / note / chat
    title = Column(String(120), nullable=False)
    content = Column(Text, default="")
    destination = Column(String(80), default="")
    start_date = Column(String(20), default="")
    days = Column(Integer, default=1)
    budget = Column(Integer, default=0)
    tags_json = Column(Text, default="[]")
    circle = Column(String(30), default="")
    max_members = Column(Integer, default=4)
    status = Column(String(20), default="open")  # open / closed
    created_at = Column(DateTime, default=datetime.now)

    author = relationship("User")


class JoinRequest(Base):
    __tablename__ = "join_requests"
    __table_args__ = (UniqueConstraint("post_id", "applicant_id", name="uq_post_applicant"),)

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False, index=True)
    applicant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(String(300), default="")
    status = Column(String(20), default="pending")  # pending / approved / rejected
    created_at = Column(DateTime, default=datetime.now)

    post = relationship("Post")
    applicant = relationship("User")


class Team(Base):
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    name = Column(String(120), default="")
    leader_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    destination = Column(String(80), default="")
    start_date = Column(String(20), default="")
    days = Column(Integer, default=1)
    budget = Column(Integer, default=0)
    status = Column(String(20), default="active")  # active / finished
    created_at = Column(DateTime, default=datetime.now)

    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base):
    __tablename__ = "team_members"
    __table_args__ = (UniqueConstraint("team_id", "user_id", name="uq_team_user"),)

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    joined_at = Column(DateTime, default=datetime.now)

    team = relationship("Team", back_populates="members")
    user = relationship("User")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(String(1000), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    user = relationship("User")


class ItineraryItem(Base):
    __tablename__ = "itinerary_items"

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    day = Column(Integer, default=1)
    time = Column(String(20), default="")
    title = Column(String(120), nullable=False)
    note = Column(String(300), default="")
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    payer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(String(120), default="")
    participants_json = Column(Text, default="[]")
    created_at = Column(DateTime, default=datetime.now)


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    text = Column(String(120), nullable=False)
    done = Column(Boolean, default=False)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)


class Photo(Base):
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    url = Column(String(300), nullable=False)
    caption = Column(String(120), default="")
    created_at = Column(DateTime, default=datetime.now)


class Poll(Base):
    __tablename__ = "polls"

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    question = Column(String(200), nullable=False)
    options_json = Column(Text, default="[]")
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.now)


class PollVote(Base):
    __tablename__ = "poll_votes"
    __table_args__ = (UniqueConstraint("poll_id", "user_id", name="uq_poll_user"),)

    id = Column(Integer, primary_key=True)
    poll_id = Column(Integer, ForeignKey("polls.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    option_index = Column(Integer, nullable=False)


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (UniqueConstraint("team_id", "reviewer_id", "target_id", name="uq_team_review"),)

    id = Column(Integer, primary_key=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    positive = Column(Boolean, default=True)
    tags_json = Column(Text, default="[]")
    comment = Column(String(300), default="")
    created_at = Column(DateTime, default=datetime.now)

    reviewer = relationship("User", foreign_keys=[reviewer_id])


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True)
    reporter_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_type = Column(String(20), default="user")  # user / post / message
    target_id = Column(Integer, nullable=False)
    reason = Column(String(300), default="")
    status = Column(String(20), default="pending")  # pending / handled
    created_at = Column(DateTime, default=datetime.now)
