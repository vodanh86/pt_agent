from fastapi import APIRouter, HTTPException
from app.services.scheduler import (
    job_morning_care, job_weekly_workout, job_checklist_reminder,
    job_monitor_interaction, job_weekly_conversation_analysis,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])

JOB_MAP = {
    "morning_care": job_morning_care,
    "weekly_workout_fallback": job_weekly_workout,
    "checklist_reminder": job_checklist_reminder,
    "monitor_interaction": job_monitor_interaction,
    "conversation_analysis": job_weekly_conversation_analysis,
}


@router.post("/run/{job_type}")
async def run_job(job_type: str):
    fn = JOB_MAP.get(job_type)
    if not fn:
        raise HTTPException(404, f"Unknown job: {job_type}. Available: {list(JOB_MAP.keys())}")
    await fn()
    return {"ok": True, "job": job_type}


@router.get("")
async def list_jobs():
    return [{"job_type": k} for k in JOB_MAP.keys()]
