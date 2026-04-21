"""
RQ Worker Entry Point

Runs an RQ worker that processes jobs from specified queues.

Queue types:
- images: Image generation jobs (Runware - generous limits)
- audio: Audio generation jobs (ElevenLabs - 2 concurrent max)

Usage:
    # Listen to all queues (default)
    python -m src.jobs.rq_worker

    # Listen to specific queue(s)
    python -m src.jobs.rq_worker --queues images
    python -m src.jobs.rq_worker --queues audio

    # With verbose logging
    python -m src.jobs.rq_worker -v

Production (Railway):
    # Scale audio workers to exactly 2 for ElevenLabs limit
    rq worker --url $REDIS_URL audio
    rq worker --url $REDIS_URL audio

    # Scale image workers as needed
    rq worker --url $REDIS_URL images
"""

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

import argparse
import logging
import sys

from rq import Worker

from src.jobs.rq_client import get_redis_connection, handle_job_failure, IMAGES_QUEUE, AUDIO_QUEUE


# Default queues to listen to
DEFAULT_QUEUES = [IMAGES_QUEUE, AUDIO_QUEUE]


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the worker."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Quiet down noisy libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("rq.worker").setLevel(logging.INFO)


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="RQ worker for media generation jobs",
        prog="python -m src.jobs.rq_worker",
    )
    parser.add_argument(
        "--queues",
        nargs="+",
        default=DEFAULT_QUEUES,
        help=f"Queues to listen on (default: {' '.join(DEFAULT_QUEUES)})",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable debug logging",
    )
    return parser.parse_args()


def main() -> int:
    """Main entry point."""
    args = parse_args()
    setup_logging(args.verbose)

    logger = logging.getLogger(__name__)
    logger.info(f"Starting RQ worker on queues: {args.queues}")

    conn = get_redis_connection()
    if conn is None:
        logger.error("REDIS_URL not configured. Cannot start worker.")
        return 1

    # Create worker with the specified queues and exception handler
    # The exception handler syncs RQ failures back to SQLite
    worker = Worker(
        args.queues,
        connection=conn,
        exception_handlers=[handle_job_failure],
    )

    # Run the worker (blocks until interrupted)
    worker.work(with_scheduler=False)

    return 0


if __name__ == "__main__":
    sys.exit(main())
