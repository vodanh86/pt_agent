from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Client, CronLog, MessageTemplate
from app.schemas import SendMessageRequest, TemplateCreate, TemplateOut
from app.services import zalo

router = APIRouter(prefix="/messages", tags=["messages"])


@router.post("/send")
async def send_message(body: SendMessageRequest, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, body.client_id)
    if not client or not client.group_id:
        raise HTTPException(404, "Client or group not found")

    try:
        await zalo.send_zalo_message(client.group_id, body.message)
        log = CronLog(job_type="manual_send", client_id=client.id, group_id=client.group_id, message_sent=body.message, status="success")
        db.add(log)
        await db.commit()
        return {"ok": True}
    except Exception as e:
        log = CronLog(job_type="manual_send", client_id=client.id, group_id=client.group_id, message_sent=body.message, status="failed", error_msg=str(e))
        db.add(log)
        await db.commit()
        raise HTTPException(500, str(e))


@router.get("/templates", response_model=list[TemplateOut])
async def list_templates(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(MessageTemplate).order_by(MessageTemplate.job_type))
    return result.scalars().all()


@router.post("/templates", response_model=TemplateOut, status_code=201)
async def create_template(body: TemplateCreate, db: AsyncSession = Depends(get_db)):
    t = MessageTemplate(**body.model_dump())
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return t


@router.patch("/templates/{template_id}", response_model=TemplateOut)
async def update_template(template_id: int, body: dict, db: AsyncSession = Depends(get_db)):
    t = await db.get(MessageTemplate, template_id)
    if not t:
        raise HTTPException(404, "Template not found")
    for k, v in body.items():
        setattr(t, k, v)
    await db.commit()
    await db.refresh(t)
    return t
