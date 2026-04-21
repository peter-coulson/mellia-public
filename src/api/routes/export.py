"""
Export endpoints for deck data.
"""

import os
import shutil

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from psycopg2.extras import RealDictCursor

from src.api.dependencies import get_current_user, get_db
from src.export import export_deck_to_anki
from src.config.languages import get_default_voice_id


router = APIRouter(prefix="/api", tags=["export"])


def _cleanup_temp_dir(file_path: str):
    """Clean up the temporary directory after file is sent."""
    temp_dir = os.path.dirname(file_path)
    try:
        shutil.rmtree(temp_dir)
    except Exception:
        pass


@router.get("/decks/{deck_id}/export/anki")
async def export_deck_to_anki_endpoint(
    deck_id: int,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user),
    db=Depends(get_db),
):
    """
    Export a deck as an Anki APKG file.

    Returns a downloadable APKG file containing:
    - All cards with images (pending cards are excluded)
    - Word audio (if voice is configured)
    - Sentence audio (if examples exist)
    - Card templates embedded in the package

    The export is synchronous - the file is generated on request.
    """
    # Verify deck exists and belongs to user
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT id, language FROM decks WHERE id = %s AND user_id = %s AND deleted_at IS NULL",
            (deck_id, user_id),
        )
        deck = cur.fetchone()

    if not deck:
        raise HTTPException(status_code=404, detail="Deck not found")

    language = deck["language"]

    # Get user's voice preference
    voice_id = None
    with db.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT elevenlabs_voice_id FROM user_language_preferences
            WHERE user_id = %s AND language = %s
            """,
            (user_id, language),
        )
        pref = cur.fetchone()
        if pref and pref["elevenlabs_voice_id"]:
            voice_id = pref["elevenlabs_voice_id"]

    # Fall back to default voice for the language
    if not voice_id:
        voice_id = get_default_voice_id(language)

    try:
        result = await export_deck_to_anki(
            db=db,
            deck_id=deck_id,
            user_id=user_id,
            voice_id=voice_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Schedule cleanup after response is sent
    background_tasks.add_task(_cleanup_temp_dir, result.file_path)

    return FileResponse(
        path=result.file_path,
        filename=result.filename,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{result.filename}"',
        },
    )
