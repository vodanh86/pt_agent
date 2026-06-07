from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Client, Measurement
from app.schemas import ClientCreate, ClientUpdate, ClientOut, MeasurementCreate, MeasurementOut
import uuid

router = APIRouter(prefix="/clients", tags=["clients"])


@router.get("", response_model=list[ClientOut])
async def list_clients(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Client).order_by(Client.name))
    return result.scalars().all()


@router.post("", response_model=ClientOut, status_code=201)
async def create_client(body: ClientCreate, db: AsyncSession = Depends(get_db)):
    client = Client(id=str(uuid.uuid4()), **body.model_dump())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    return client


@router.get("/{client_id}", response_model=ClientOut)
async def get_client(client_id: str, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    return client


@router.patch("/{client_id}", response_model=ClientOut)
async def update_client(client_id: str, body: ClientUpdate, db: AsyncSession = Depends(get_db)):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(404, "Client not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(client, field, value)
    await db.commit()
    await db.refresh(client)
    return client


@router.get("/{client_id}/measurements", response_model=list[MeasurementOut])
async def list_measurements(client_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Measurement).where(Measurement.client_id == client_id).order_by(Measurement.recorded_at.desc())
    )
    return result.scalars().all()


@router.post("/{client_id}/measurements", response_model=MeasurementOut, status_code=201)
async def add_measurement(client_id: str, body: MeasurementCreate, db: AsyncSession = Depends(get_db)):
    m = Measurement(client_id=client_id, **body.model_dump())
    db.add(m)
    await db.commit()
    await db.refresh(m)
    return m
