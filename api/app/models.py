from datetime import date, datetime
from sqlalchemy import (
    Boolean, Column, Date, DateTime, Float, ForeignKey,
    Integer, Text, UniqueConstraint, func,
)
from app.database import Base


class Group(Base):
    __tablename__ = "groups"
    id = Column(Text, primary_key=True)
    client_id = Column(Text)
    group_name = Column(Text)
    pt_zalo_id = Column(Text)          # Zalo ID của PT trong nhóm này
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Client(Base):
    __tablename__ = "clients"
    id = Column(Text, primary_key=True)
    name = Column(Text, nullable=False)
    zalo_id = Column(Text, unique=True)
    group_id = Column(Text, ForeignKey("groups.id"))
    goal = Column(Text)
    personality = Column(Text)
    psychological_state = Column(Text)
    is_active = Column(Boolean, default=True)
    joined_at = Column(Date, server_default=func.current_date())


class Measurement(Base):
    __tablename__ = "measurements"
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Text, ForeignKey("clients.id", ondelete="CASCADE"))
    recorded_at = Column(Date, nullable=False)
    weight_kg = Column(Float)
    chest_cm = Column(Float)
    waist_cm = Column(Float)
    hip_cm = Column(Float)
    thigh_cm = Column(Float)
    notes = Column(Text)


class Workout(Base):
    __tablename__ = "workouts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Text, ForeignKey("clients.id", ondelete="CASCADE"))
    week_start = Column(Date, nullable=False)
    plan_text = Column(Text)
    nutrition_text = Column(Text)
    created_by = Column(Text, default="ai")


class Meal(Base):
    __tablename__ = "meals"
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Text, ForeignKey("clients.id", ondelete="CASCADE"))
    meal_time = Column(DateTime(timezone=True), nullable=False)
    image_url = Column(Text)
    ai_feedback = Column(Text)
    sent_to_client = Column(Boolean, default=False)


class Media(Base):
    __tablename__ = "media"
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Text, ForeignKey("clients.id", ondelete="CASCADE"))
    session_date = Column(Date)
    media_type = Column(Text)
    file_url = Column(Text)
    notes = Column(Text)


class Checklist(Base):
    __tablename__ = "checklist"
    __table_args__ = (UniqueConstraint("client_id", "check_date"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(Text, ForeignKey("clients.id", ondelete="CASCADE"))
    check_date = Column(Date, nullable=False)
    before_after = Column(Boolean, default=False)
    workout_plan = Column(Boolean, default=False)
    daily_care = Column(Boolean, default=False)
    good_clip = Column(Boolean, default=False)
    improve_clip = Column(Boolean, default=False)
    meal_reaction = Column(Boolean, default=False)


class Message(Base):
    __tablename__ = "messages"
    id = Column(Text, primary_key=True)
    group_id = Column(Text, ForeignKey("groups.id"))
    sender_id = Column(Text)
    content = Column(Text)
    media_url = Column(Text)
    media_type = Column(Text)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())


class CronLog(Base):
    __tablename__ = "cron_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_type = Column(Text, nullable=False)
    client_id = Column(Text, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    group_id = Column(Text)
    message_sent = Column(Text)
    status = Column(Text, nullable=False, default="pending")
    error_msg = Column(Text)
    executed_at = Column(DateTime(timezone=True), server_default=func.now())


class MessageTemplate(Base):
    __tablename__ = "message_templates"
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_type = Column(Text, nullable=False)
    name = Column(Text, nullable=False)
    content = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
