#!/usr/bin/env python3
"""
Provider Test Script - Audio + LLM

Tests external providers without creating cards or modifying user data:
1. Audio: ElevenLabs TTS → R2 storage (shared audio files only)
2. LLM: Gemini Flash → definitions + examples (standalone mode, no DB)

Safe to run repeatedly - audio files are shared/deduplicated in R2.

Usage:
    # Test with default words (standalone mode auto-enabled without DB)
    python scripts/test_audio_llm.py --standalone

    # Test specific words
    python scripts/test_audio_llm.py --standalone --words "gato,perro,casa"

    # Audio only (faster)
    python scripts/test_audio_llm.py --audio-only

    # LLM only
    python scripts/test_audio_llm.py --llm-only --standalone

    # Stress test with more words
    python scripts/test_audio_llm.py --standalone --words "libro,mesa,silla,comer,beber,dormir"

Requires .env with:
    ELEVENLABS_API_KEY, GOOGLE_API_KEY, R2_* credentials
"""

import argparse
import asyncio
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv
load_dotenv()

# Default test words - common Spanish vocabulary
DEFAULT_WORDS = ["gato", "perro", "casa", "agua", "sol"]


@dataclass
class TestResult:
    word: str
    audio_ok: bool = False
    audio_time: float = 0
    audio_error: str | None = None
    llm_ok: bool = False
    llm_time: float = 0
    llm_error: str | None = None
    llm_cached: bool = False
    definition: str | None = None
    example: str | None = None


def check_env():
    """Check required environment variables."""
    print("\n=== Environment Check ===")

    required = {
        "ELEVENLABS_API_KEY": "Audio generation",
        "GOOGLE_API_KEY": "LLM enrichment",
        "R2_ACCOUNT_ID": "R2 storage",
        "R2_ACCESS_KEY_ID": "R2 storage",
        "R2_SECRET_ACCESS_KEY": "R2 storage",
        "R2_BUCKET_NAME": "R2 storage",
        "R2_PUBLIC_URL": "R2 storage",
    }

    missing = []
    for var, purpose in required.items():
        if os.environ.get(var):
            print(f"  ✅ {var}")
        else:
            print(f"  ❌ {var} ({purpose})")
            missing.append(var)

    if missing:
        print(f"\n❌ Missing {len(missing)} required variables")
        return False

    print("\n✅ All environment variables set")
    return True


async def test_audio_for_word(word: str, language: str, voice_id: str) -> tuple[bool, float, str | None]:
    """
    Test audio generation for a single word.

    Returns: (success, time_seconds, error_message)
    """
    from src.providers.elevenlabs import ElevenLabsProvider
    from src.storage.r2 import R2Client
    from src.media.audio import get_audio_key

    start = time.time()

    try:
        storage = R2Client()
        key = get_audio_key(language, voice_id, word, is_sentence=False)

        # Check if already exists
        if await storage.exists(key):
            elapsed = time.time() - start
            return (True, elapsed, "exists")

        # Generate new audio
        tts = ElevenLabsProvider()
        result = await tts.synthesize(
            text=word,
            voice_id=voice_id,
            language_code=language,
            is_sentence=False,
        )

        # Upload to R2
        await storage.upload_bytes(
            result.audio_bytes,
            key,
            result.content_type,
        )

        elapsed = time.time() - start
        return (True, elapsed, None)

    except Exception as e:
        elapsed = time.time() - start
        return (False, elapsed, str(e))


def test_llm_for_word(db, word: str, language: str, standalone: bool = False) -> tuple[bool, float, str | None, bool, str | None, str | None]:
    """
    Test LLM enrichment for a word.

    In standalone mode (no DB): calls LLM directly with synthetic sense data.
    With DB: looks up word in dictionary_senses and enriches.

    Returns: (success, time_seconds, error_message, from_cache, definition, example)
    """
    start = time.time()

    try:
        if standalone:
            # Standalone mode - test LLM directly without database
            return _test_llm_standalone(word, language, start)
        else:
            # Database mode - use full enrichment service
            return _test_llm_with_db(db, word, language, start)

    except Exception as e:
        elapsed = time.time() - start
        return (False, elapsed, str(e), False, None, None)


def _test_llm_standalone(word: str, language: str, start_time: float) -> tuple[bool, float, str | None, bool, str | None, str | None]:
    """Test LLM enrichment without database (uses matcher directly)."""
    from src.enrichment.matcher import match_definition, generate_example

    # Known word -> translation mappings for testing
    WORD_TRANSLATIONS = {
        "gato": ["cat"],
        "perro": ["dog"],
        "casa": ["house", "home"],
        "agua": ["water"],
        "sol": ["sun"],
        "hola": ["hello", "hi"],
        "adios": ["goodbye", "bye"],
        "libro": ["book"],
        "mesa": ["table"],
        "silla": ["chair"],
        "comer": ["to eat"],
        "beber": ["to drink"],
        "dormir": ["to sleep"],
        "hablar": ["to speak", "to talk"],
        "grande": ["big", "large"],
        "pequeño": ["small", "little"],
    }

    WORD_TYPES = {
        "comer": "verb",
        "beber": "verb",
        "dormir": "verb",
        "hablar": "verb",
        "grande": "adjective",
        "pequeño": "adjective",
    }

    translations = WORD_TRANSLATIONS.get(word, [word])  # Fallback to word itself
    sense_type = WORD_TYPES.get(word, "noun")

    # Generate definition (no candidates = LLM generates)
    def_result = match_definition(
        sense_translations=translations,
        sense_type=sense_type,
        candidates=[],  # Empty = LLM generates
        model=None,
        language=language,
    )

    # Generate example
    example_result = generate_example(
        word=word,
        sense_translations=translations,
        sense_type=sense_type,
        model=None,
        language=language,
    )

    elapsed = time.time() - start_time
    return (
        True,
        elapsed,
        None,
        False,  # Never cached in standalone mode
        def_result.definition,
        example_result.sentence,
    )


def _test_llm_with_db(db, word: str, language: str, start_time: float) -> tuple[bool, float, str | None, bool, str | None, str | None]:
    """Test LLM enrichment with database (full service)."""
    from src.enrichment.service import enrich_sense

    # Look up word in dictionary_senses
    cursor = db.execute(
        """
        SELECT id, translations, type
        FROM dictionary_senses
        WHERE language = ? AND word = ?
        LIMIT 1
        """,
        (language, word),
    )
    row = cursor.fetchone()

    if not row:
        elapsed = time.time() - start_time
        return (False, elapsed, f"Word '{word}' not in dictionary", False, None, None)

    sense_id = row["id"]
    # Parse translations (stored as JSON or comma-separated)
    translations_raw = row["translations"]
    if translations_raw.startswith("["):
        import json
        translations = json.loads(translations_raw)
    else:
        translations = [t.strip() for t in translations_raw.split(",")]
    sense_type = row["type"] or "noun"

    # Call enrichment
    result = enrich_sense(
        db=db,
        sense_id=sense_id,
        language=language,
        word=word,
        translations=translations,
        sense_type=sense_type,
    )

    elapsed = time.time() - start_time
    return (
        True,
        elapsed,
        None,
        result.from_cache,
        result.definition,
        result.example,
    )


async def run_tests(
    words: list[str],
    language: str = "es",
    test_audio: bool = True,
    test_llm: bool = True,
    standalone: bool = False,
) -> list[TestResult]:
    """Run audio and/or LLM tests for a list of words."""

    from src.config.languages import get_default_voice_id

    voice_id = get_default_voice_id(language)
    if not voice_id:
        print(f"❌ No default voice for language: {language}")
        return []

    print(f"\nLanguage: {language}")
    print(f"Voice ID: {voice_id}")
    print(f"Words: {', '.join(words)}")
    print(f"Tests: {'Audio' if test_audio else ''} {'LLM' if test_llm else ''}")
    if test_llm:
        print(f"LLM Mode: {'standalone (no DB)' if standalone else 'with database'}")

    results = []

    # Get DB connection for LLM tests (unless standalone)
    db = None
    if test_llm and not standalone:
        try:
            from src.data.db import get_connection
            db = get_connection()
        except Exception as e:
            print(f"\n⚠️  Database unavailable ({e}), switching to standalone mode")
            standalone = True

    try:
        for i, word in enumerate(words, 1):
            print(f"\n[{i}/{len(words)}] Testing '{word}'...")
            result = TestResult(word=word)

            # Audio test
            if test_audio:
                print(f"  Audio: ", end="", flush=True)
                ok, elapsed, error = await test_audio_for_word(word, language, voice_id)
                result.audio_ok = ok
                result.audio_time = elapsed
                result.audio_error = error

                if ok:
                    if error == "exists":
                        print(f"✅ exists ({elapsed:.2f}s)")
                    else:
                        print(f"✅ generated ({elapsed:.2f}s)")
                else:
                    print(f"❌ {error}")

            # LLM test
            if test_llm:
                print(f"  LLM:   ", end="", flush=True)
                ok, elapsed, error, cached, definition, example = test_llm_for_word(
                    db, word, language, standalone=standalone
                )
                result.llm_ok = ok
                result.llm_time = elapsed
                result.llm_error = error
                result.llm_cached = cached
                result.definition = definition
                result.example = example

                if ok:
                    cache_label = "cached" if cached else "generated"
                    print(f"✅ {cache_label} ({elapsed:.2f}s)")
                    if definition:
                        print(f"         Definition: {definition[:60]}...")
                    if example:
                        print(f"         Example: {example[:60]}...")
                else:
                    print(f"❌ {error}")

            results.append(result)

    finally:
        if db:
            db.close()

    return results


def print_summary(results: list[TestResult], test_audio: bool, test_llm: bool):
    """Print test summary."""
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    if test_audio:
        audio_ok = sum(1 for r in results if r.audio_ok)
        audio_total_time = sum(r.audio_time for r in results)
        audio_generated = sum(1 for r in results if r.audio_ok and r.audio_error != "exists")
        audio_cached = sum(1 for r in results if r.audio_ok and r.audio_error == "exists")

        print(f"\nAudio: {audio_ok}/{len(results)} successful")
        print(f"  - Generated: {audio_generated}")
        print(f"  - Already existed: {audio_cached}")
        print(f"  - Total time: {audio_total_time:.2f}s")
        if audio_generated > 0:
            print(f"  - Avg generation time: {audio_total_time/max(audio_generated,1):.2f}s")

    if test_llm:
        llm_ok = sum(1 for r in results if r.llm_ok)
        llm_total_time = sum(r.llm_time for r in results)
        llm_generated = sum(1 for r in results if r.llm_ok and not r.llm_cached)
        llm_cached = sum(1 for r in results if r.llm_ok and r.llm_cached)

        print(f"\nLLM: {llm_ok}/{len(results)} successful")
        print(f"  - Generated: {llm_generated}")
        print(f"  - From cache: {llm_cached}")
        print(f"  - Total time: {llm_total_time:.2f}s")
        if llm_generated > 0:
            print(f"  - Avg generation time: {llm_total_time/max(llm_generated,1):.2f}s")

    # Failures
    failures = [r for r in results if (test_audio and not r.audio_ok) or (test_llm and not r.llm_ok)]
    if failures:
        print(f"\n❌ Failures:")
        for r in failures:
            if test_audio and not r.audio_ok:
                print(f"  - {r.word} (audio): {r.audio_error}")
            if test_llm and not r.llm_ok:
                print(f"  - {r.word} (llm): {r.llm_error}")


def main():
    parser = argparse.ArgumentParser(description="Test Audio + LLM subsystems")
    parser.add_argument("--words", help="Comma-separated list of words to test")
    parser.add_argument("--language", default="es", help="Language code (default: es)")
    parser.add_argument("--audio-only", action="store_true", help="Only test audio")
    parser.add_argument("--llm-only", action="store_true", help="Only test LLM")
    parser.add_argument("--standalone", action="store_true",
                        help="Standalone mode: test LLM without database (auto-enabled if no DB)")

    args = parser.parse_args()

    # Parse words
    if args.words:
        words = [w.strip() for w in args.words.split(",")]
    else:
        words = DEFAULT_WORDS

    # Determine what to test
    test_audio = not args.llm_only
    test_llm = not args.audio_only

    print("=" * 60)
    print("Audio + LLM Test")
    print("=" * 60)

    # Check environment
    if not check_env():
        sys.exit(1)

    # Run tests
    results = asyncio.run(run_tests(
        words=words,
        language=args.language,
        test_audio=test_audio,
        test_llm=test_llm,
        standalone=args.standalone,
    ))

    # Print summary
    print_summary(results, test_audio, test_llm)

    # Exit code
    all_ok = all(
        (not test_audio or r.audio_ok) and (not test_llm or r.llm_ok)
        for r in results
    )
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
