from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from app.database import get_db
from app.models import Checklist, Client
from app.schemas import ChecklistOut

router = APIRouter(prefix="/checklist", tags=["checklist"])


@router.get("", response_model=list[ChecklistOut])
async def get_checklist(check_date: date = None, db: AsyncSession = Depends(get_db)):
    q = select(Checklist)
    if check_date:
        q = q.where(Checklist.check_date == check_date)
    else:
        q = q.where(Checklist.check_date == date.today())
    result = await db.execute(q)
    return result.scalars().all()


@router.patch("/{client_id}")
async def update_checklist(client_id: str, body: dict, check_date: date = None, db: AsyncSession = Depends(get_db)):
    today = check_date or date.today()
    stmt = (
        pg_insert(Checklist)
        .values(client_id=client_id, check_date=today, **body)
        .on_conflict_do_update(
            index_elements=["client_id", "check_date"],
            set_=body,
        )
    )
    await db.execute(stmt)
    await db.commit()
    row = (await db.execute(
        select(Checklist).where(Checklist.client_id == client_id, Checklist.check_date == today)
    )).scalar_one()
    return row
