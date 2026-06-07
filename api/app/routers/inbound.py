from datetime import datetime, timedelta, date
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models import Client, Group, Message, Meal, Checklist, Measurement, Workout, Media
from app.schemas import InboundMessage
from app.services import gemini, zalo
from app.config import settings
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/inbound", tags=["inbound"])

MEAL_HOURS = [(6, 8), (11, 13), (17, 19)]

# Từ khoá nhận dạng loại ảnh PT gửi
WORKOUT_SHEET_KEYWORDS = ["tờ tập", "buổi tập", "tập tuần", "log tập", "nhật ký tập"]
INBODY_KEYWORDS = ["inbody", "in body", "đo người", "kết quả đo", "body fat", "cân đo"]


def _is_meal_time(dt: datetime) -> bool:
    h = dt.hour
    return any(start <= h < end for start, end in MEAL_HOURS)


def _contains(text: str, keywords: list[str]) -> bool:
    t = text.lower()
    return any(kw in t for kw in keywords)


def _is_pt_sender(sender_id: str, client: Client) -> bool:
    """PT là người gửi nếu sender_id khác zalo_id của khách."""
    return sender_id != client.zalo_id


async def _get_week_messages_text(db: AsyncSession, group_id: str) -> str:
    week_ago = datetime.utcnow() - timedelta(days=7)
    msgs = (await db.execute(
        select(Message)
        .where(Message.group_id == group_id, Message.timestamp >= week_ago)
        .order_by(Message.timestamp)
    )).scalars().all()
    return "\n".join(f"[{m.timestamp.strftime('%d/%m %H:%M')}] {m.sender_id}: {m.content}" for m in msgs if m.content)


async def _get_latest_measurements_text(db: AsyncSession, client_id: str) -> str:
    m = (await db.execute(
        select(Measurement).where(Measurement.client_id == client_id).order_by(desc(Measurement.recorded_at))
    )).scalar_one_or_none()
    if not m:
        return "Chưa có số đo"
    parts = []
    if m.weight_kg: parts.append(f"Cân nặng: {m.weight_kg}kg")
    if m.waist_cm: parts.append(f"Eo: {m.waist_cm}cm")
    if m.chest_cm: parts.append(f"Ngực: {m.chest_cm}cm")
    if m.hip_cm: parts.append(f"Hông: {m.hip_cm}cm")
    return ", ".join(parts) or "Chưa có số đo"


async def _upsert_checklist(db: AsyncSession, client_id: str, check_date: date, **fields):
    existing = (await db.execute(
        select(Checklist).where(Checklist.client_id == client_id, Checklist.check_date == check_date)
    )).scalar_one_or_none()
    if existing:
        for k, v in fields.items():
            setattr(existing, k, v)
    else:
        db.add(Checklist(client_id=client_id, check_date=check_date, **fields))


@router.post("/message")
async def receive_message(body: InboundMessage, request: Request, db: AsyncSession = Depends(get_db)):
    if request.headers.get("x-gateway-secret") != settings.gateway_secret:
        raise HTTPException(401)

    # Tìm group và client
    group = (await db.execute(select(Group).where(Group.id == body.thread_id))).scalar_one_or_none()
    client = None
    if group and group.client_id:
        client = await db.get(Client, group.client_id)

    # Lưu tin nhắn thô
    msg = Message(
        id=body.id,
        group_id=body.thread_id if body.is_group else None,
        sender_id=body.sender_id,
        content=body.content,
        media_url=body.media_url,
        media_type=body.media_type,
        timestamp=body.timestamp,
    )
    db.add(msg)
    await db.flush()

    if not client:
        await db.commit()
        return {"ok": True}

    today = body.timestamp.date()
    is_pt = _is_pt_sender(body.sender_id, client)
    has_image = bool(body.media_url)
    content = body.content or ""

    # ── Luồng 1: PT gửi ảnh tờ tập cuối tuần ────────────────────────────────
    if is_pt and has_image and _contains(content, WORKOUT_SHEET_KEYWORDS):
        try:
            week_msgs = await _get_week_messages_text(db, body.thread_id)
            measurements = await _get_latest_measurements_text(db, client.id)
            plan = await gemini.generate_workout_plan_from_photo(
                image_url=body.media_url,
                client_name=client.name,
                goal=client.goal or "tăng cơ giảm mỡ",
                personality=client.personality or "thân thiện",
                week_messages=week_msgs,
                latest_measurements=measurements,
            )
            week_start = today - timedelta(days=today.weekday())
            db.add(Workout(client_id=client.id, week_start=week_start, plan_text=plan, created_by="ai"))
            await db.flush()
            await zalo.send_zalo_message(body.thread_id, plan)
            await _upsert_checklist(db, client.id, today, workout_plan=True)
            # Lưu media
            db.add(Media(client_id=client.id, session_date=today, media_type="workout_sheet", file_url=body.media_url, notes=content))
        except Exception as e:
            logger.error(f"Workout plan from photo failed for {client.id}: {e}")

    # ── Luồng 2: PT gửi ảnh inbody ───────────────────────────────────────────
    elif is_pt and has_image and _contains(content, INBODY_KEYWORDS):
        try:
            result = await gemini.analyze_inbody_photo(body.media_url, client.name)
            m = Measurement(
                client_id=client.id,
                recorded_at=today,
                weight_kg=result.get("weight_kg"),
                notes=result.get("comment"),
            )
            db.add(m)
            db.add(Media(client_id=client.id, session_date=today, media_type="inbody", file_url=body.media_url))
            if result.get("comment"):
                await zalo.send_zalo_message(body.thread_id, f"📊 Kết quả inbody {client.name}:\n{result['comment']}")
        except Exception as e:
            logger.error(f"Inbody analysis failed for {client.id}: {e}")

    # ── Luồng 3: Khách gửi ảnh bữa ăn ───────────────────────────────────────
    elif not is_pt and has_image and _is_meal_time(body.timestamp):
        meal = Meal(client_id=client.id, meal_time=body.timestamp, image_url=body.media_url)
        db.add(meal)
        await db.flush()
        try:
            feedback = await gemini.analyze_meal_image(
                image_url=body.media_url,
                meal_history="(xem lịch sử DB)",
                client_name=client.name,
                personality=client.personality or "thân thiện",
            )
            meal.ai_feedback = feedback
            meal.sent_to_client = True
            await zalo.send_zalo_message(body.thread_id, feedback)
            await _upsert_checklist(db, client.id, today, meal_reaction=True)
        except Exception as e:
            logger.error(f"Meal analysis failed for {client.id}: {e}")

    # ── Luồng 4: PT gửi clip ─────────────────────────────────────────────────
    elif is_pt and body.media_type and "video" in str(body.media_type).lower():
        media_type = "good_move" if _contains(content, ["tốt", "good", "đẹp"]) else "improve_move"
        db.add(Media(client_id=client.id, session_date=today, media_type=media_type, file_url=body.media_url, notes=content))
        if media_type == "good_move":
            await _upsert_checklist(db, client.id, today, good_clip=True)
        else:
            await _upsert_checklist(db, client.id, today, improve_clip=True)

    await db.commit()
    return {"ok": True}
