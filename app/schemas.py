from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from .ai import Analysis

class Register(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)

class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    created_at: datetime

class UserOut(Out):
    email: str
    name: str

class SessionIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)

class SessionOut(Out):
    title: str
    status: str

class FeedbackOut(Analysis):
    session_id: str
    created_at: datetime

class Point(BaseModel):
    session_id: str
    date: datetime
    overall_score: float

class Progress(BaseModel):
    total_sessions: int
    completed_sessions: int
    average_score: float | None
    trend: list[Point]
