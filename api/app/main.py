from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import clients, checklist, cron_logs, messages, jobs, reports, inbound
from app.services.scheduler import setup_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_scheduler()
    yield


app = FastAPI(title="Fitness Agent API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(clients.router, prefix="/api")
app.include_router(checklist.router, prefix="/api")
app.include_router(cron_logs.router, prefix="/api")
app.include_router(messages.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(inbound.router, prefix="/api")


@app.get("/health")
async def health():
    from app.services.zalo import gateway_health
    return {"api": "ok", "gateway": await gateway_health()}
