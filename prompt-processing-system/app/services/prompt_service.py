from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import JobStatus, PromptJob


class PromptService:
    def create_job(self, db: Session, prompt: str, metadata: dict | None) -> PromptJob:
        job = PromptJob(prompt=prompt, metadata_json=metadata, status=JobStatus.queued)
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    def get_job(self, db: Session, job_id: UUID) -> PromptJob | None:
        return db.query(PromptJob).filter(PromptJob.id == job_id).first()

    def list_jobs(self, db: Session, limit: int = 50) -> list[PromptJob]:
        return db.query(PromptJob).order_by(PromptJob.created_at.desc()).limit(limit).all()

    def mark_processing(self, db: Session, job: PromptJob) -> PromptJob:
        job.status = JobStatus.processing
        job.started_at = datetime.utcnow()
        job.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(job)
        return job

    def mark_completed(
        self,
        db: Session,
        job: PromptJob,
        response_text: str,
        provider_name: str,
        cache_hit: bool = False,
        similarity_score: float | None = None,
    ) -> PromptJob:
        job.status = JobStatus.completed
        job.response_text = response_text
        job.provider_name = provider_name
        job.cache_hit = cache_hit
        job.similarity_score = similarity_score
        job.completed_at = datetime.utcnow()
        job.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(job)
        return job

    def mark_failed(self, db: Session, job: PromptJob, error_message: str, retry_count: int | None = None) -> PromptJob:
        job.status = JobStatus.failed
        job.error_message = error_message
        if retry_count is not None:
            job.retry_count = retry_count
        job.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(job)
        return job
