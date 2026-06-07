from datetime import date, datetime
from typing import Optional, List
from pydantic import BaseModel


class ClientCreate(BaseModel):
    name: str
    zalo_id: Optional[str] = None
    group_id: Optional[str] = None
    goal: Optional[str] = None
    personality: Optional[str] = None
    psychological_state: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    goal: Optional[str] = None
    personality: Optional[str] = None
    psychological_state: Optional[str] = None
    is_active: Optional[bool] = None


class ClientOut(BaseModel):
    id: str
    name: str
    zalo_id: Optional[str]
    group_id: Optional[str]
    goal: Optional[str]
    personality: Optional[str]
    psychological_state: Optional[str]
    is_active: bool
    joined_at: Optional[date]

    class Config:
        from_attributes = True


class MeasurementCreate(BaseModel):
    recorded_at: date
    weight_kg: Optional[float] = None
    chest_cm: Optional[float] = None
    waist_cm: Optional[float] = None
    hip_cm: Optional[float] = None
    thigh_cm: Optional[float] = None
    notes: Optional[str] = None


class MeasurementOut(MeasurementCreate):
    id: int
    client_id: str

    class Config:
        from_attributes = True


class ChecklistOut(BaseModel):
    id: int
    client_id: str
    check_date: date
    before_after: bool
    workout_plan: bool
    daily_care: bool
    good_clip: bool
    improve_clip: bool
    meal_reaction: bool

    class Config:
        from_attributes = True


class CronLogOut(BaseModel):
    id: int
    job_type: str
    client_id: Optional[str]
    group_id: Optional[str]
    message_sent: Optional[str]
    status: str
    error_msg: Optional[str]
    executed_at: datetime

    class Config:
        from_attributes = True


class SendMessageRequest(BaseModel):
    client_id: str
    message: str


class RunJobRequest(BaseModel):
    job_type: str
    client_id: Optional[str] = None


class InboundMessage(BaseModel):
    id: str
    thread_id: str
    sender_id: str
    content: str
    media_url: Optional[str] = None
    media_type: Optional[str] = None
    timestamp: datetime
    is_group: bool


class TemplateCreate(BaseModel):
    job_type: str
    name: str
    content: str


class TemplateOut(TemplateCreate):
    id: int
    is_active: bool
    updated_at: datetime

    class Config:
        from_attributes = True


class SatisfactionScore(BaseModel):
    client_id: str
    client_name: str
    score: float
    meal_response_rate: float
    workout_streak: float
    checklist_completion: float
    response_speed: float
