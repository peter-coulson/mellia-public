"""
RQ Client - Interface for enqueueing jobs to Redis Queue.

Queue-based concurrency model:
- images queue: Image generation (Runware - generous limits)
- audio queue: Audio generation (ElevenLabs - 3 concurrent max)

If Redis is unavailable, jobs remain in the database with 'pending' status.
They can be processed later when Redis comes back online.

Note: redis and rq imports are lazy to allow tests to run without them installed.
"""

import os
import logging
from typing import Callable, TYPE_CHECKING

# Lazy imports to allow tests to run without redis/rq
if TYPE_CHECKING:
    from redis import Redis
    from rq import Queue, Retry


logger = logging.getLogger(__name__)

# Retry configuration: retry up to 3 times with increasing delays (1min, 2min, 5min)
# This handles transient failures like network blips, API rate limits, etc.
RETRY_INTERVALS = [60, 120, 300]
RETRY_MAX = 3

# Cache Redis connection to avoid reconnecting on every call
_redis_connection = None

# Queue names
IMAGES_QUEUE = "images"
AUDIO_QUEUE = "audio"


def get_redis_url() -> str | None:
    """Get Redis URL from environment. Returns None if not configured."""
    return os.environ.get("REDIS_URL")


def get_redis_connection():
    """
    Get Redis connection from REDIS_URL environment variable.

    Returns None if REDIS_URL is not configured (e.g., in tests) or
    if redis package is not installed.
    """
    global _redis_connection

    redis_url = get_redis_url()
    if not redis_url:
        return None

    try:
        from redis import Redis
    except ImportError:
        logger.warning("redis package not installed. Jobs will remain pending.")
        return None

    if _redis_connection is None:
        _redis_connection = Redis.from_url(redis_url)

    return _redis_connection


def get_queue(name: str = "default"):
    """Get an RQ queue by name. Returns None if Redis not configured."""
    conn = get_redis_connection()
    if conn is None:
        return None

    try:
        from rq import Queue
    except ImportError:
        logger.warning("rq package not installed. Jobs will remain pending.")
        return None

    return Queue(name, connection=conn)


def _enqueue(
    queue_name: str,
    task_func: Callable,
    at_front: bool = False,
    **task_kwargs,
) -> str | None:
    """
    Internal helper to enqueue a task to a specific queue.

    Args:
        queue_name: Name of the queue (images, audio)
        task_func: The task function to execute
        at_front: If True, add to front of queue (high priority)
        **task_kwargs: Arguments to pass to the task function

    Returns:
        RQ job ID string, or None if Redis unavailable
    """
    db_job_id = task_kwargs.get("job_id", "unknown")

    try:
        queue = get_queue(queue_name)
        if queue is None:
            logger.warning(
                f"Redis not configured (REDIS_URL not set). "
                f"Job {db_job_id} remains pending in database."
            )
            return None

        # Import Retry here to keep it lazy
        from rq import Retry

        # Use RQ's kwargs parameter to pass task arguments separately from RQ options
        # This avoids RQ interpreting job_id as its own parameter
        rq_job = queue.enqueue(
            task_func,
            kwargs=task_kwargs,
            job_timeout=300,  # 5 minutes
            result_ttl=3600,  # 1 hour
            failure_ttl=86400,  # 24 hours
            retry=Retry(max=RETRY_MAX, interval=RETRY_INTERVALS),  # Auto-retry with backoff
            at_front=at_front,
        )

        logger.info(
            f"Enqueued job {db_job_id} to queue '{queue_name}' "
            f"as RQ job {rq_job.id} (at_front={at_front})"
        )

        return rq_job.id

    except Exception as e:
        logger.warning(
            f"Redis connection failed: {e}. "
            f"Job {db_job_id} remains pending in database."
        )
        return None


def enqueue_image_job(job_id: int, card_id: int) -> str | None:
    """
    Enqueue an image generation job.

    Args:
        job_id: Database job ID (for tracking in jobs table)
        card_id: Card ID to generate image for

    Returns:
        RQ job ID string, or None if Redis unavailable
    """
    from src.jobs.tasks import process_image_job
    return _enqueue(IMAGES_QUEUE, process_image_job, job_id=job_id, card_id=card_id)


def enqueue_audio_job(
    job_id: int,
    card_id: int,
    voice_id: str,
    priority: str = "low",
) -> str | None:
    """
    Enqueue an audio generation job.

    Args:
        job_id: Database job ID
        card_id: Card ID to generate audio for
        voice_id: ElevenLabs voice ID
        priority: "high" for user's voice (front of queue), "low" for others

    Returns:
        RQ job ID string, or None if Redis unavailable
    """
    from src.jobs.tasks import process_audio_job
    return _enqueue(
        AUDIO_QUEUE,
        process_audio_job,
        at_front=(priority == "high"),
        job_id=job_id,
        card_id=card_id,
        voice_id=voice_id,
    )


def handle_job_failure(job, connection, exc_type, exc_value, traceback):
    """
    RQ exception handler - syncs failures back to SQLite jobs table.

    This is called by RQ after all retries have been exhausted.
    It ensures the SQLite job record is marked as failed so the UI
    can show the failure and offer a retry button.

    Args:
        job: The RQ job that failed
        connection: Redis connection
        exc_type: Exception type
        exc_value: Exception value/message
        traceback: Exception traceback
    """
    # Extract our database job_id from the RQ job's kwargs
    job_id = None
    if job.kwargs:
        job_id = job.kwargs.get("job_id")

    if job_id is None:
        logger.warning(f"RQ job {job.id} failed but has no job_id in kwargs")
        return

    logger.info(f"RQ job {job.id} (db job {job_id}) failed after retries: {exc_value}")

    try:
        from src.data.db import get_connection
        from src.jobs.queue import JobQueue

        conn = get_connection()
        try:
            queue = JobQueue(conn)
            queue.fail_job(job_id, str(exc_value))
            logger.info(f"Marked job {job_id} as failed in SQLite")
        finally:
            conn.close()
    except Exception as e:
        logger.error(f"Failed to sync job {job_id} failure to SQLite: {e}")
