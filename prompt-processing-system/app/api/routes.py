from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import JobResponse, PromptSubmitRequest, PromptSubmitResponse
from app.services.prompt_service import PromptService
from app.tasks import process_prompt_job

router = APIRouter()
prompt_service = PromptService()


@router.get("/health")
def health_check():
    return {"status": "ok"}


@router.post("/prompts", response_model=PromptSubmitResponse)
def submit_prompt(payload: PromptSubmitRequest, db: Session = Depends(get_db)):
    job = prompt_service.create_job(db, payload.prompt, payload.metadata)
    process_prompt_job.delay(str(job.id))
    return PromptSubmitResponse(
        job_id=job.id,
        status=job.status.value,
        message="Prompt accepted and queued for processing",
    )


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = prompt_service.get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse.from_model(job)


@router.get("/jobs", response_model=list[JobResponse])
def list_jobs(limit: int = 50, db: Session = Depends(get_db)):
    jobs = prompt_service.list_jobs(db, limit=limit)
    return [JobResponse.from_model(job) for job in jobs]
