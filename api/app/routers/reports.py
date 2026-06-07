from datetime import date, timedelta
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import Client, Checklist, Meal, CronLog
from app.schemas import SatisfactionScore
from app.services.excel import build_report

router = APIRouter(prefix="/reports", tags=["reports"])


async def _calc_score(db: AsyncSession, client: Client, ref_date: date) -> dict:
    week_ago = ref_date - timedelta(days=7)

    # Meal response rate (last 7 days)
    total_meals = (await db.execute(
        select(func.count()).where(Meal.client_id == client.id, Meal.meal_time >= week_ago)
    )).scalar_one() or 1
    responded_meals = (await db.execute(
        select(func.count()).where(Meal.client_id == client.id, Meal.meal_time >= week_ago, Meal.sent_to_client == True)
    )).scalar_one()
    meal_rate = min(responded_meals / total_meals * 100, 100)

    # Checklist completion (last 7 days)
    rows = (await db.execute(
        select(Checklist).where(Checklist.client_id == client.id, Checklist.check_date >= week_ago)
    )).scalars().all()
    if rows:
        fields = ["before_after", "workout_plan", "daily_care", "good_clip", "improve_clip", "meal_reaction"]
        total = len(rows) * len(fields)
        done = sum(sum(1 for f in fields if getattr(r, f)) for r in rows)
        checklist_rate = done / total * 100
    else:
        checklist_rate = 0.0

    # Streak (consecutive days with workout_plan=True)
    streak = 0
    d = ref_date
    while True:
        row = (await db.execute(
            select(Checklist).where(Checklist.client_id == client.id, Checklist.check_date == d)
        )).scalar_one_or_none()
        if row and row.workout_plan:
            streak += 1
            d -= timedelta(days=1)
        else:
            break
    workout_streak = min(streak / 7 * 100, 100)

    # Response speed: ratio of morning_care jobs that succeeded
    total_care = (await db.execute(
        select(func.count()).where(CronLog.client_id == client.id, CronLog.job_type == "morning_care", CronLog.executed_at >= week_ago)
    )).scalar_one() or 1
    success_care = (await db.execute(
        select(func.count()).where(CronLog.client_id == client.id, CronLog.job_type == "morning_care", CronLog.status == "success", CronLog.executed_at >= week_ago)
    )).scalar_one()
    response_speed = success_care / total_care * 100

    score = meal_rate * 0.30 + workout_streak * 0.30 + checklist_rate * 0.25 + response_speed * 0.15

    today_checklist = (await db.execute(
        select(Checklist).where(Checklist.client_id == client.id, Checklist.check_date == ref_date)
    )).scalar_one_or_none()

    return {
        "client_id": client.id,
        "client_name": client.name,
        "score": score,
        "meal_response_rate": meal_rate,
        "workout_streak": workout_streak,
        "checklist_completion": checklist_rate,
        "response_speed": response_speed,
        "checklist": today_checklist,
    }


@router.get("/summary", response_model=list[SatisfactionScore])
async def summary(ref_date: date = None, db: AsyncSession = Depends(get_db)):
    ref = ref_date or date.today()
    clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()
    results = []
    for client in clients:
        data = await _calc_score(db, client, ref)
        results.append(SatisfactionScore(**{k: data[k] for k in SatisfactionScore.model_fields}))
    return sorted(results, key=lambda x: x.score)


@router.get("/export/excel")
async def export_excel(ref_date: date = None, db: AsyncSession = Depends(get_db)):
    ref = ref_date or date.today()
    clients = (await db.execute(select(Client).where(Client.is_active == True))).scalars().all()

    rows = []
    for client in clients:
        data = await _calc_score(db, client, ref)
        cl = data["checklist"]
        row = {
            "name": client.name,
            "score": data["score"],
            "before_after": cl.before_after if cl else False,
            "workout_plan": cl.workout_plan if cl else False,
            "daily_care": cl.daily_care if cl else False,
            "good_clip": cl.good_clip if cl else False,
            "improve_clip": cl.improve_clip if cl else False,
            "meal_reaction": cl.meal_reaction if cl else False,
        }
        rows.append(row)

    xlsx_bytes = build_report(rows, ref)
    filename = f"bao-cao-{ref}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
