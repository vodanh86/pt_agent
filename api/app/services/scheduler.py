from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select, desc
from app.database import AsyncSessionLocal
from app.models import Client, Checklist, CronLog, Workout, Meal, Message
from app.services import gemini, zalo
from datetime import date, datetime, timedelta, timezone
import logging

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="Asia/Ho_Chi_Minh")


async def _log(session, job_type, client_id, group_id, message, status, error=None):
    session.add(CronLog(
        job_type=job_type, client_id=client_id, group_id=group_id,
        message_sent=message, status=status, error_msg=error,
    ))
    await session.commit()


# ── Job 1: Chăm sóc buổi sáng 7h ─────────────────────────────────────────────
async def job_morning_care():
    async with AsyncSessionLocal() as db:
        clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()
        for client in clients:
            try:
                msg = await gemini.generate_care_messages(
                    client.name,
                    client.personality or "thân thiện",
                    client.psychological_state or "bình thường",
                    streak=0,
                )
                first_msg = msg.split("\n")[0].lstrip("123. ")
                if client.group_id:
                    await zalo.send_zalo_message(client.group_id, first_msg)
                await _log(db, "morning_care", client.id, client.group_id, first_msg, "success")
            except Exception as e:
                logger.error(f"morning_care failed for {client.id}: {e}")
                await _log(db, "morning_care", client.id, client.group_id, None, "failed", str(e))


# ── Job 2: Theo dõi tương tác — chạy mỗi 30 phút ─────────────────────────────
async def job_monitor_interaction():
    """
    Phát hiện khách nhắn tin mà PT chưa trả lời sau 30 phút.
    Gợi ý cách phản hồi phù hợp tính cách khách.
    """
    async with AsyncSessionLocal() as db:
        clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()
        threshold = datetime.now(timezone.utc) - timedelta(minutes=30)

        for client in clients:
            if not client.group_id or not client.zalo_id:
                continue
            try:
                # Lấy 20 tin nhắn gần nhất trong nhóm
                msgs = (await db.execute(
                    select(Message)
                    .where(Message.group_id == client.group_id)
                    .order_by(desc(Message.timestamp))
                    .limit(20)
                )).scalars().all()

                if not msgs:
                    continue

                # Tin nhắn mới nhất có phải của khách không?
                latest = msgs[0]
                if latest.sender_id != client.zalo_id:
                    continue  # PT đã reply hoặc PT nhắn sau cùng

                # Khách nhắn đã quá 30 phút chưa được trả lời
                if latest.timestamp.replace(tzinfo=timezone.utc) > threshold:
                    continue  # Chưa đến ngưỡng

                # Lấy ngữ cảnh 5 tin trước
                context = "\n".join(
                    f"{'Khách' if m.sender_id == client.zalo_id else 'PT'}: {m.content}"
                    for m in reversed(msgs[:5]) if m.content
                )
                suggestion = await gemini.suggest_pt_reply(
                    client_name=client.name,
                    personality=client.personality or "thân thiện",
                    psychological_state=client.psychological_state or "bình thường",
                    unanswered_message=latest.content or "",
                    context_messages=context,
                )
                note = f"💬 Khách {client.name} chưa được trả lời. Gợi ý:\n{suggestion}"
                await zalo.send_zalo_message(client.group_id, note)
                await _log(db, "interaction_monitor", client.id, client.group_id, note, "success")

            except Exception as e:
                logger.error(f"monitor_interaction failed for {client.id}: {e}")
                await _log(db, "interaction_monitor", client.id, client.group_id, None, "failed", str(e))


# ── Job 3: Phân tích hội thoại tuần — Chủ nhật sáng 8h ──────────────────────
async def job_weekly_conversation_analysis():
    """Phân tích tin nhắn tuần → cập nhật tính cách và trạng thái tâm lý khách."""
    async with AsyncSessionLocal() as db:
        clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)

        for client in clients:
            if not client.group_id:
                continue
            try:
                msgs = (await db.execute(
                    select(Message)
                    .where(Message.group_id == client.group_id, Message.timestamp >= week_ago)
                    .order_by(Message.timestamp)
                )).scalars().all()

                if len(msgs) < 3:
                    continue  # Quá ít tin nhắn để phân tích

                conversation = "\n".join(
                    f"{'Khách' if m.sender_id == client.zalo_id else 'PT'}: {m.content}"
                    for m in msgs if m.content
                )
                analysis = await gemini.analyze_conversation(
                    conversation_text=conversation,
                    client_name=client.name,
                    current_personality=client.personality or "",
                    current_state=client.psychological_state or "",
                )
                client.personality = analysis["personality"]
                client.psychological_state = analysis["psychological_state"]
                await db.commit()
                await _log(db, "conversation_analysis", client.id, client.group_id,
                           analysis.get("week_summary"), "success")
            except Exception as e:
                logger.error(f"conversation_analysis failed for {client.id}: {e}")
                await _log(db, "conversation_analysis", client.id, client.group_id, None, "failed", str(e))


# ── Job 4: Nhắc PT thiếu clip — 20h mỗi ngày ─────────────────────────────────
async def job_checklist_reminder():
    async with AsyncSessionLocal() as db:
        today = date.today()
        clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()
        for client in clients:
            row = (await db.execute(
                select(Checklist).where(Checklist.client_id == client.id, Checklist.check_date == today)
            )).scalar_one_or_none()
            if row and not row.good_clip:
                msg = f"⚠️ Nhắc: chưa có clip động tác tốt cho {client.name} hôm nay!"
                try:
                    if client.group_id:
                        await zalo.send_zalo_message(client.group_id, msg)
                    await _log(db, "pt_reminder", client.id, client.group_id, msg, "success")
                except Exception as e:
                    await _log(db, "pt_reminder", client.id, client.group_id, msg, "failed", str(e))


# ── Job 5: Sinh giáo án thủ công (fallback nếu PT không gửi ảnh) ─────────────
async def job_weekly_workout():
    async with AsyncSessionLocal() as db:
        clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()
        week_start = date.today() - timedelta(days=date.today().weekday())
        for client in clients:
            # Bỏ qua nếu đã có giáo án tuần này (do ảnh PT trigger)
            existing = (await db.execute(
                select(Workout).where(Workout.client_id == client.id, Workout.week_start == week_start)
            )).scalar_one_or_none()
            if existing:
                continue
            try:
                plan = await gemini.generate_workout_plan(
                    client.name,
                    client.goal or "tăng cơ giảm mỡ",
                    last_week_summary="(chưa có ảnh tờ tập tuần này)",
                    latest_measurements="(chưa có số đo)",
                )
                db.add(Workout(client_id=client.id, week_start=week_start, plan_text=plan, created_by="ai_fallback"))
                await db.commit()
                if client.group_id:
                    await zalo.send_zalo_message(client.group_id, plan)
                await _log(db, "workout_plan_fallback", client.id, client.group_id, plan, "success")
            except Exception as e:
                logger.error(f"workout_plan_fallback failed for {client.id}: {e}")
                await _log(db, "workout_plan_fallback", client.id, client.group_id, None, "failed", str(e))


def setup_scheduler():
    scheduler.add_job(job_morning_care, CronTrigger(hour=7, minute=0), id="morning_care", replace_existing=True)
    scheduler.add_job(job_monitor_interaction, IntervalTrigger(minutes=30), id="monitor_interaction", replace_existing=True)
    scheduler.add_job(job_weekly_conversation_analysis, CronTrigger(day_of_week="sun", hour=8, minute=0), id="conversation_analysis", replace_existing=True)
    scheduler.add_job(job_weekly_workout, CronTrigger(day_of_week="sun", hour=21, minute=0), id="weekly_workout_fallback", replace_existing=True)
    scheduler.add_job(job_checklist_reminder, CronTrigger(hour=20, minute=0), id="checklist_reminder", replace_existing=True)
    scheduler.start()
    logger.info("Scheduler started with 5 jobs.")
