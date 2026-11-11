from typing import List, Optional

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    student_no: str
    name: str
    password: str
    profile: dict = Field(default_factory=dict)


class LoginIn(BaseModel):
    student_no: str
    password: str


class ProfileIn(BaseModel):
    name: Optional[str] = None
    avatar: Optional[str] = None
    bio: Optional[str] = None
    travel_types: Optional[List[str]] = None
    interests: Optional[List[str]] = None
    pace: Optional[str] = None
    budget: Optional[str] = None


class PostIn(BaseModel):
    type: str = "team"
    title: str
    content: str = ""
    destination: str = ""
    start_date: str = ""
    days: int = 1
    budget: int = 0
    tags: List[str] = Field(default_factory=list)
    circle: str = ""
    max_members: int = 4


class ApplyIn(BaseModel):
    message: str = ""


class HandleIn(BaseModel):
    action: str


class MessageIn(BaseModel):
    content: str


class ItineraryIn(BaseModel):
    day: int = 1
    time: str = ""
    title: str
    note: str = ""


class ExpenseIn(BaseModel):
    description: str
    amount: float
    participants: List[int] = Field(default_factory=list)


class ChecklistIn(BaseModel):
    text: str


class ChecklistToggleIn(BaseModel):
    done: bool


class PhotoIn(BaseModel):
    caption: str = ""


class PollIn(BaseModel):
    question: str
    options: List[str]


class VoteIn(BaseModel):
    option_index: int


class ReviewIn(BaseModel):
    target_id: int
    positive: bool = True
    tags: List[str] = Field(default_factory=list)
    comment: str = ""


class ReportIn(BaseModel):
    target_type: str = "user"
    target_id: int
    reason: str


class AdminReviewIn(BaseModel):
    action: str  # approve / reject / ban / unban


class AdminReportIn(BaseModel):
    action: str  # dismiss / remove_post / ban_user


class FinishIn(BaseModel):
    pass
