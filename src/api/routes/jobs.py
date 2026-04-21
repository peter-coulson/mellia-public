"""
Job status and media regeneration endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg2.extras import RealDictCursor

from src.api.dependencies import get_current_user, get_db, check_rate_limit_regenerate
from src.data.rate_limiting import RateLimiter
from src.jobs.queue import JobQueue
from src.config.languages import get_all_voice_ids, get_default_voice_id


router = APIRouter(prefix="/api", tags=["jobs"])


@router.get("/jobs/{job_id}")
async def get_job_status(
    job_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get status of a media generation job."""
    job_queue = JobQueue(db)
    job = job_queue.get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # For enrichment jobs (no card_id), verify user owns a card with this sense
    # For card jobs, verify job belongs to user's card
    if job.card_id is None:
        # Enrichment job - check if user has access via params
        # For now, allow access if job exists (enrichment jobs are shared)
        pass
    else:
        with db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT user_id, image_url FROM cards WHERE id = %s",
                (job.card_id,)
            )
            card = cur.fetchone()

        if not card or card["user_id"] != user_id:
            raise HTTPException(status_code=404, detail="Job not found")

    response = {
        "id": job.id,
        "card_id": job.card_id,
        "job_type": job.job_type.value if hasattr(job.job_type, 'value') else job.job_type,
        "status": job.status.value if hasattr(job.status, 'value') else job.status,
        "params": job.params,
        "error": job.error,
        "created_at": job.created_at,
        "completed_at": job.completed_at,
    }

    # Include result when job is completed (for card jobs)
    if job.card_id and job.status.value == "completed":
        with db.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT image_url FROM cards WHERE id = %s",
                (job.card_id,)
            )
            card = cur.fetchone()
        if card:
            response["result"] = {
                "image_url": card["image_url"],
                "audio_word_url": None,  # Audio URL computed client-side
                "audio_sentence_url": None,
            }

    return response


@router.get("/cards/{card_id}/jobs")
async def get_card_jobs(
    card_id: int,
    user_id: str = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get all jobs for a card."""
    # Verify card belongs to user
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT id FROM cards WHERE id = %s AND user_id = %s",
            (card_id, user_id)
        )
        card = cur.fetchone()

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    job_queue = JobQueue(db)
    jobs = job_queue.get_jobs_for_card(card_id)

    return {
        "card_id": card_id,
        "jobs": [
            {
                "id": j.id,
                "job_type": j.job_type.value if hasattr(j.job_type, 'value') else j.job_type,
                "status": j.status.value if hasattr(j.status, 'value') else j.status,
                "params": j.params,
                "error": j.error,
                "created_at": j.created_at,
                "completed_at": j.completed_at,
            }
            for j in jobs
        ],
    }


@router.post("/cards/{card_id}/regenerate")
async def regenerate_card_media(
    card_id: int,
    job_type: str = Query(default="all", pattern="^(image|audio|all)$"),
    user_id: str = Depends(check_rate_limit_regenerate),
    db = Depends(get_db),
):
    """Trigger media regeneration for a card.

    Rate limited: 10 regenerations per hour per user.

    job_type options:
    - "image": Regenerate only the image
    - "audio": Regenerate audio for all voices (user's voice first)
    - "all": Regenerate both image and audio

    Returns the primary job_id (image job if regenerating image, first audio job otherwise).
    """
    from src.jobs.rq_client import enqueue_image_job, enqueue_audio_job

    # Verify card belongs to user and get card data
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT c.id, c.language, ulp.elevenlabs_voice_id
            FROM cards c
            LEFT JOIN user_language_preferences ulp
                ON c.user_id = ulp.user_id AND c.language = ulp.language
            WHERE c.id = %s AND c.user_id = %s
            """,
            (card_id, user_id)
        )
        card = cur.fetchone()

    if not card:
        raise HTTPException(status_code=404, detail="Card not found")

    # Record rate limit attempt after validation
    limiter = RateLimiter(db)
    limiter.record_attempt(user_id, "card_regenerate")

    job_queue = JobQueue(db)
    job_ids = []
    language = card["language"]
    user_voice_id = card["elevenlabs_voice_id"] or get_default_voice_id(language)

    # Queue image job if requested
    if job_type in ("image", "all"):
        image_job_id = job_queue.create_job(card_id, "image")
        enqueue_image_job(image_job_id, card_id)
        job_ids.append(("image", image_job_id))

    # Queue audio jobs if requested
    if job_type in ("audio", "all"):
        all_voice_ids = get_all_voice_ids(language)

        # User's voice first (high priority)
        if user_voice_id:
            audio_job_id = job_queue.create_job(
                card_id, "audio", params={"voice_id": user_voice_id}
            )
            enqueue_audio_job(audio_job_id, card_id, user_voice_id, priority="high")
            job_ids.append(("audio", audio_job_id))

        # Other voices (low priority)
        for voice_id in all_voice_ids:
            if voice_id != user_voice_id:
                audio_job_id = job_queue.create_job(
                    card_id, "audio", params={"voice_id": voice_id}
                )
                enqueue_audio_job(audio_job_id, card_id, voice_id, priority="low")

    # Return the primary job_id (first job created)
    primary_job_id = job_ids[0][1] if job_ids else None

    return {
        "job_id": primary_job_id,
        "card_id": card_id,
        "job_type": job_type,
        "jobs_queued": len(job_ids),
    }
