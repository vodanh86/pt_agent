from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models import CronLog
from app.schemas import CronLogOut

router = APIRouter(prefix="/cron-logs", tags=["cron-logs"])


@router.get("", response_model=list[CronLogOut])
async def list_cron_logs(
    job_type: Optional[str] = None,
    status: Optional[str] = None,
    client_id: Optional[str] = None,
    from_date: Optional[date] = Query(None, alias="from"),
    to_date: Optional[date] = Query(None, alias="to"),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    q = select(CronLog).order_by(desc(CronLog.executed_at))
    if job_type:
        q = q.where(CronLog.job_type == job_type)
    if status:
        q = q.where(CronLog.status == status)
    if client_id:
        q = q.where(CronLog.client_id == client_id)
    if from_date:
        q = q.where(CronLog.executed_at >= from_date)
    if to_date:
        q = q.where(CronLog.executed_at <= to_date)
    q = q.limit(limit)
    result = await db.execute(q)
    return result.scalars().all()
