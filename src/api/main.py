"""
Mellia API

FastAPI application with endpoints for cards, reviews, queue, preferences,
dictionary lookup, subscriptions, and background-job status.
"""

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.dependencies import get_db
from src.api.errors import register_exception_handlers
from src.api.routes import (
    cards,
    decks,
    dictionary,
    export,
    jobs,
    preferences,
    queue,
    reviews,
    subscription,
    webhooks,
)
from src.auth.supabase import get_supabase_auth
from src.config.app import get_app_config
from src.config.languages import LANGUAGES, get_available_languages
from src.data.db import (
    ensure_db_exists,
    get_connection,
    get_direct_connection,
    return_connection,
)
from src.dictionary.loader import load_dictionary

load_dotenv()

logger = logging.getLogger(__name__)


def _ensure_dev_user() -> None:
    """Create or refresh the dev user row when JWT verification is disabled."""
    auth = get_supabase_auth()
    if not auth.is_dev_mode:
        return

    dev_email = os.environ.get("DEV_USER_EMAIL", "dev@example.com")
    db = get_connection()
    try:
        with db.cursor() as cur:
            cur.execute(
                """INSERT INTO users (id, email) VALUES (%s, %s)
                   ON CONFLICT (id) DO UPDATE SET email = EXCLUDED.email""",
                ("dev-user-123", dev_email),
            )
        db.commit()
        logger.warning(
            "Running in DEV MODE - JWT verification is disabled. "
            "All requests will use the dev user."
        )
        logger.info("Dev user email: %s", dev_email)
    finally:
        return_connection(db)


async def _load_missing_dictionaries() -> None:
    """Populate dictionaries for any configured language that has no rows."""

    def log(msg: str) -> None:
        print(f"[Dictionary] {msg}", file=sys.stderr, flush=True)

    db = get_direct_connection()
    try:
        for lang_code, lang_config in LANGUAGES.items():
            with db.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM dictionary_words WHERE language = %s",
                    (lang_code,),
                )
                result = cur.fetchone()
            count = result[0] if result else 0

            if count == 0:
                log(f"Dictionary missing for {lang_config['name']} ({lang_code}), loading...")
                try:
                    def progress(n: int, word: str) -> None:
                        if n % 10000 == 0:
                            log(f"  {lang_code}: Processed {n} entries...")

                    stats = await load_dictionary(db, lang_code, progress_callback=progress)
                    log(
                        f"Dictionary loaded for {lang_config['name']}: "
                        f"{stats.entries_with_senses} entries, "
                        f"{stats.total_sense_groups} sense groups"
                    )
                except Exception as e:
                    log(f"Failed to load dictionary for {lang_code}: {e}")
            else:
                log(f"Dictionary for {lang_config['name']} already loaded ({count:,} entries)")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_db_exists()
    _ensure_dev_user()
    dictionary_task = asyncio.create_task(_load_missing_dictionaries())
    try:
        yield
    finally:
        dictionary_task.cancel()


app = FastAPI(title="Mellia API", version="0.1.0", lifespan=lifespan)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if frontend_urls := os.environ.get("FRONTEND_URL"):
    for url in frontend_urls.split(","):
        url = url.strip()
        if url:
            allowed_origins.append(url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(cards.router)
app.include_router(reviews.router)
app.include_router(decks.router)
app.include_router(queue.router)
app.include_router(dictionary.router)
app.include_router(preferences.router)
app.include_router(jobs.router)
app.include_router(export.router)
app.include_router(subscription.router)
app.include_router(webhooks.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}


@app.get("/api/status")
async def get_status(db=Depends(get_db)):
    with db.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM users")
        user_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM cards")
        card_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM reviews")
        review_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM jobs WHERE status = 'pending'")
        pending_jobs = cur.fetchone()[0]

    return {
        "status": "ok",
        "version": "0.1.0",
        "stats": {
            "users": user_count,
            "cards": card_count,
            "reviews": review_count,
            "pending_jobs": pending_jobs,
        },
    }


@app.get("/api/languages")
async def list_languages():
    return {"languages": get_available_languages()}


@app.get("/api/config")
async def get_config():
    return get_app_config()
