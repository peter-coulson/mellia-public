"""
Database-backed Job Queue

Provides a simple job queue backed by PostgreSQL for managing async media generation.
Jobs are stored in the `jobs` table and transition through states:
    pending -> processing -> completed | failed

The queue supports atomic claiming to prevent duplicate processing in
concurrent worker environments.

Queue-based concurrency model:
- images queue: N workers (Runware has generous limits)
- audio queue: 3 workers max (ElevenLabs concurrent request limit)
"""

import json
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from psycopg2.extras import RealDictCursor


class JobStatus(str, Enum):
    """Job lifecycle states."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobType(str, Enum):
    """Types of atomic jobs."""
    IMAGE = "image"  # Generate image for a card
    AUDIO = "audio"  # Generate word+sentence audio for ONE voice


@dataclass
class Job:
    """
    Represents a media generation job.

    Attributes:
        id: Unique job identifier
        card_id: ID of the card this job is for
        job_type: Type of generation (image, audio)
        status: Current job status
        params: Job-specific parameters (JSON dict, e.g., voice_id for audio)
        error: Error message if job failed
        attempts: Number of processing attempts (incremented by RQ retries)
        created_at: When job was created
        started_at: When processing began
        completed_at: When job finished (success or failure)
    """
    id: int
    card_id: int
    job_type: JobType
    status: JobStatus
    params: dict | None = None
    error: str | None = None
    attempts: int = 0
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    @classmethod
    def from_row(cls, row: dict) -> "Job":
        """Create Job from database row (RealDictCursor row)."""
        params_str = row["params"]
        params = json.loads(params_str) if params_str else None
        return cls(
            id=row["id"],
            card_id=row["card_id"],
            job_type=JobType(row["job_type"]),
            status=JobStatus(row["status"]),
            params=params,
            error=row["error"],
            attempts=row.get("attempts", 0),
            created_at=_parse_timestamp(row["created_at"]),
            started_at=_parse_timestamp(row["started_at"]),
            completed_at=_parse_timestamp(row["completed_at"]),
        )


def _parse_timestamp(value) -> datetime | None:
    """Parse timestamp to datetime.

    PostgreSQL psycopg2 returns datetime objects directly,
    but we handle string format as fallback.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    # Fallback for string format
    try:
        return datetime.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


class JobQueue:
    """
    Database-backed job queue for media generation.

    Usage:
        queue = JobQueue(conn)
        job_id = queue.create_job(card_id=123, job_type="image")

        # Worker loop
        for job in queue.get_pending_jobs():
            if queue.claim_job(job.id):
                try:
                    # Process job
                    queue.complete_job(job.id)
                except Exception as e:
                    queue.fail_job(job.id, str(e))
    """

    def __init__(self, conn):
        """
        Initialize job queue with database connection.

        Args:
            conn: PostgreSQL connection (psycopg2)
        """
        self.conn = conn

    def create_job(
        self,
        card_id: int,
        job_type: str | JobType,
        params: dict | None = None,
    ) -> int:
        """
        Create a new job.

        Args:
            card_id: ID of the card
            job_type: Type of job ('image', 'audio')
            params: Job-specific parameters (e.g., voice_id for audio jobs)

        Returns:
            ID of the created job
        """
        if isinstance(job_type, JobType):
            job_type = job_type.value

        params_json = json.dumps(params) if params else None

        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO jobs (card_id, job_type, status, params)
                VALUES (%s, %s, %s, %s)
                RETURNING id
                """,
                (card_id, job_type, JobStatus.PENDING.value, params_json),
            )
            result = cur.fetchone()
        job_id = result[0] if result else None
        self.conn.commit()
        return job_id

    def get_job(self, job_id: int) -> Job | None:
        """
        Get a job by ID.

        Args:
            job_id: Job ID to look up

        Returns:
            Job if found, None otherwise
        """
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, card_id, job_type, status, params, error, attempts,
                       created_at, started_at, completed_at
                FROM jobs
                WHERE id = %s
                """,
                (job_id,),
            )
            row = cur.fetchone()
        return Job.from_row(row) if row else None

    def get_pending_jobs(self, limit: int = 10) -> list[Job]:
        """
        Get pending jobs ordered by creation time (FIFO).

        Args:
            limit: Maximum number of jobs to return

        Returns:
            List of pending jobs, oldest first
        """
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, card_id, job_type, status, params, error, attempts,
                       created_at, started_at, completed_at
                FROM jobs
                WHERE status = %s
                ORDER BY created_at ASC
                LIMIT %s
                """,
                (JobStatus.PENDING.value, limit),
            )
            rows = cur.fetchall()
        return [Job.from_row(row) for row in rows]

    def claim_job(self, job_id: int, timeout_minutes: int = 10) -> bool:
        """
        Atomically claim a job for processing.

        Uses optimistic locking - only claims if job is still pending OR
        if job has been stuck in 'processing' for longer than timeout.
        Sets status to processing, records start time, and increments attempts.

        Args:
            job_id: Job ID to claim
            timeout_minutes: Reclaim jobs stuck in processing longer than this

        Returns:
            True if job was claimed, False if already claimed or not found
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE jobs
                SET status = %s, started_at = CURRENT_TIMESTAMP, attempts = attempts + 1
                WHERE id = %s AND (
                    status = %s OR
                    (status = %s AND started_at < NOW() - INTERVAL '1 minute' * %s)
                )
                """,
                (
                    JobStatus.PROCESSING.value,
                    job_id,
                    JobStatus.PENDING.value,
                    JobStatus.PROCESSING.value,
                    timeout_minutes,
                ),
            )
            rowcount = cur.rowcount
        self.conn.commit()
        return rowcount > 0

    def complete_job(self, job_id: int) -> None:
        """
        Mark a job as completed successfully.

        Args:
            job_id: Job ID to complete
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE jobs
                SET status = %s, completed_at = CURRENT_TIMESTAMP, error = NULL
                WHERE id = %s
                """,
                (JobStatus.COMPLETED.value, job_id),
            )
        self.conn.commit()

    def fail_job(self, job_id: int, error: str) -> None:
        """
        Mark a job as failed with an error message.

        Args:
            job_id: Job ID to mark as failed
            error: Error message describing the failure
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE jobs
                SET status = %s, completed_at = CURRENT_TIMESTAMP, error = %s
                WHERE id = %s
                """,
                (JobStatus.FAILED.value, error, job_id),
            )
        self.conn.commit()

    def get_jobs_for_card(self, card_id: int) -> list[Job]:
        """
        Get all jobs for a specific card.

        Args:
            card_id: Card ID to look up jobs for

        Returns:
            List of jobs for the card, ordered by creation time (newest first)
        """
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, card_id, job_type, status, params, error, attempts,
                       created_at, started_at, completed_at
                FROM jobs
                WHERE card_id = %s
                ORDER BY created_at DESC
                """,
                (card_id,),
            )
            rows = cur.fetchall()
        return [Job.from_row(row) for row in rows]

    def cancel_pending_jobs(self, card_id: int) -> int:
        """
        Cancel all pending jobs for a card.

        Useful when a card is deleted or a new job supersedes old ones.

        Args:
            card_id: Card ID to cancel jobs for

        Returns:
            Number of jobs cancelled
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM jobs
                WHERE card_id = %s AND status = %s
                """,
                (card_id, JobStatus.PENDING.value),
            )
            rowcount = cur.rowcount
        self.conn.commit()
        return rowcount

    def cleanup_stale_jobs(self, timeout_minutes: int = 30) -> int:
        """
        Reset jobs that have been processing too long.

        Jobs stuck in 'processing' state for longer than timeout are
        reset to 'pending' to be retried.

        Args:
            timeout_minutes: How long before a processing job is considered stale

        Returns:
            Number of jobs reset
        """
        with self.conn.cursor() as cur:
            cur.execute(
                """
                UPDATE jobs
                SET status = %s, started_at = NULL
                WHERE status = %s
                  AND started_at < NOW() - INTERVAL '1 minute' * %s
                """,
                (
                    JobStatus.PENDING.value,
                    JobStatus.PROCESSING.value,
                    timeout_minutes,
                ),
            )
            rowcount = cur.rowcount
        self.conn.commit()
        return rowcount

    def get_audio_jobs_summary(self, card_id: int, user_voice_id: str | None = None) -> dict:
        """
        Get summary of audio jobs for a card.

        Used by the card detail endpoint to show audio generation status.

        Args:
            card_id: Card ID to look up audio jobs for
            user_voice_id: User's preferred voice ID to check if ready

        Returns:
            Dict with total, completed, pending, failed counts and user_voice_ready flag
        """
        with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT status, params FROM jobs
                WHERE card_id = %s AND job_type = 'audio'
                """,
                (card_id,),
            )
            jobs = cur.fetchall()

        total = len(jobs)
        completed = 0
        pending = 0
        failed = 0
        user_voice_ready = False

        for job in jobs:
            status = job["status"]
            if status == JobStatus.COMPLETED.value:
                completed += 1
            elif status == JobStatus.PENDING.value:
                pending += 1
            elif status == JobStatus.FAILED.value:
                failed += 1

            # Check if user's voice is ready
            if user_voice_id and status == JobStatus.COMPLETED.value:
                params = json.loads(job["params"]) if job["params"] else {}
                if params.get("voice_id") == user_voice_id:
                    user_voice_ready = True

        return {
            "total": total,
            "completed": completed,
            "pending": pending,
            "failed": failed,
            "user_voice_ready": user_voice_ready,
        }
