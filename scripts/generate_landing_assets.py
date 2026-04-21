#!/usr/bin/env python3
"""
Generate landing page assets (images and audio).

Generates AI images and word audio for the landing page showcase cards,
storing them in R2 under the `landing/` prefix.

Usage:
    # Generate all assets (images + audio)
    python scripts/generate_landing_assets.py

    # Generate images only
    python scripts/generate_landing_assets.py --images-only

    # Generate audio only
    python scripts/generate_landing_assets.py --audio-only

    # Regenerate specific cards by word
    python scripts/generate_landing_assets.py --words mariposa,étoile

    # Dry run (show what would be generated)
    python scripts/generate_landing_assets.py --dry-run

Environment variables required:
    RUNWARE_API_KEY     - For image generation
    ELEVENLABS_API_KEY  - For audio generation
    R2_ACCOUNT_ID       - Cloudflare R2 account
    R2_ACCESS_KEY_ID    - R2 access credentials
    R2_SECRET_ACCESS_KEY
    R2_BUCKET_NAME
    R2_PUBLIC_URL       - Public URL for the R2 bucket
"""

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import httpx


# Sample cards data - mirrors frontend/src/components/landing/sampleCards.ts
SAMPLE_CARDS = [
    {
        "id": "1",
        "word": "mariposa",
        "ipa": "ma.ɾi.ˈpo.sa",
        "definition": "butterfly",
        "language": "es",
        "displayPrompt": "a butterfly landing on my hand",
        "generationPrompt": (
            "A young child's hand extended with fingers spread, a delicate orange monarch "
            "butterfly gently landing on their fingertip, in a sun-dappled garden full of "
            "wildflowers and lavender, grandmother's weathered cottage with climbing roses "
            "in the soft-focus background, warm golden afternoon light filtering through the trees"
        ),
        "style": "ghibli",
    },
    {
        "id": "2",
        "word": "Fahrrad",
        "ipa": "ˈfaːɐ̯ˌʁaːt",
        "definition": "bicycle",
        "language": "de",
        "displayPrompt": "learning to ride without training wheels",
        "generationPrompt": (
            "A determined child on a red bicycle with training wheels just removed and lying "
            "on the ground nearby, parent's hands visible just letting go of the seat, quiet "
            "tree-lined suburban street with golden autumn leaves scattered on the pavement, "
            "late afternoon shadows stretching long, expression of nervous excitement on the child's face"
        ),
        "style": "simpsons",
    },
    {
        "id": "3",
        "word": "étoile",
        "ipa": "e.twal",
        "definition": "star",
        "language": "fr",
        "displayPrompt": "counting stars with mom",
        "generationPrompt": (
            "A mother and young child lying side by side on a plaid blanket in a meadow at night, "
            "both pointing up at a vast sky filled with countless twinkling stars and the Milky Way "
            "visible, warm summer evening with fireflies dancing around them, tall grass swaying "
            "gently, expression of wonder and closeness, the mother's arm around the child"
        ),
        "style": "ghibli",
    },
    {
        "id": "4",
        "word": "gelato",
        "ipa": "dʒeˈlaːto",
        "definition": "ice cream",
        "language": "it",
        "displayPrompt": "my first ice cream at the beach",
        "generationPrompt": (
            "A small child sitting on a colorful striped beach towel holding a melting strawberry "
            "gelato cone with sprinkles, ice cream dripping down their hand, bright summer day with "
            "turquoise ocean waves in background, a half-built sandcastle with a tiny flag beside "
            "them, beach umbrella providing shade, pure joy on the child's face, seagulls in the distance"
        ),
        "style": "rick_morty",
    },
    {
        "id": "5",
        "word": "lluvia",
        "ipa": "ˈʎu.βja",
        "definition": "rain",
        "language": "es",
        "displayPrompt": "dancing barefoot in summer rain",
        "generationPrompt": (
            "A child with arms outstretched and face turned up to the sky in pure bliss, dancing "
            "barefoot in warm summer rain on a quiet residential street, splashing in puddles with "
            "abandon, rain boots discarded nearby, a rainbow beginning to form in the clearing sky "
            "behind them, droplets catching the light, wet hair plastered to their forehead with a huge smile"
        ),
        "style": "marvel_comic",
    },
    {
        "id": "6",
        "word": "Drachen",
        "ipa": "ˈdʁaxən",
        "definition": "kite",
        "language": "de",
        "displayPrompt": "flying my first kite with grandpa",
        "generationPrompt": (
            "A child running across a green hillside with grandfather watching proudly, flying a "
            "colorful diamond-shaped kite with long streaming rainbow tails against a bright blue "
            "sky with puffy white clouds, windy spring day with their hair and clothes blown by the "
            "breeze, the kite string taut in the child's small hands, wildflowers dotting the grass"
        ),
        "style": "rick_morty",
    },
    {
        "id": "7",
        "word": "ballon",
        "ipa": "ba.lɔ̃",
        "definition": "balloon",
        "language": "fr",
        "displayPrompt": "my red balloon at the fair",
        "generationPrompt": (
            "A small child clutching the string of a bright red helium balloon tightly in both hands "
            "at a carnival at dusk, ferris wheel glowing with colorful lights in the background, "
            "cotton candy vendor's cart nearby with pink clouds of spun sugar, carousel horses visible, "
            "the child looking up at the balloon with protective determination, magical twilight "
            "atmosphere with string lights everywhere"
        ),
        "style": "simpsons",
    },
    {
        "id": "8",
        "word": "praia",
        "ipa": "ˈpɾajɐ",
        "definition": "beach",
        "language": "pt",
        "displayPrompt": "building sandcastles with dad",
        "generationPrompt": (
            "A child and father kneeling together building an elaborate sandcastle with towers and "
            "a moat, waves gently lapping at the shore nearby threatening to reach their creation, "
            "golden hour sunset light casting long shadows, colorful beach umbrellas and towels in "
            "the distance, bucket and shovel tools scattered around, both concentrating intensely, "
            "father guiding the child's hands to place a shell decoration on top"
        ),
        "style": "marvel_comic",
    },
]

# Language code to full name mapping (for display)
LANGUAGE_NAMES = {
    "es": "Spanish",
    "de": "German",
    "fr": "French",
    "it": "Italian",
    "pt": "Portuguese",
}


@dataclass
class GenerationResult:
    """Result of generating an asset."""

    word: str
    language: str
    image_url: str | None = None
    audio_url: str | None = None
    error: str | None = None


async def generate_image(
    card: dict,
    storage,
    image_provider,
    http_client: httpx.AsyncClient,
    dry_run: bool = False,
) -> str | None:
    """Generate and upload an image for a card."""
    from src.config.app import get_image_style_prompt_suffix

    word = card["word"].lower()
    style = card["style"]
    prompt = card["generationPrompt"]

    # Build full prompt with style suffix
    style_suffix = get_image_style_prompt_suffix(style)
    full_prompt = f"{prompt}, {style_suffix}"

    key = f"landing/images/{word}.webp"

    if dry_run:
        print(f"  [DRY RUN] Would generate image:")
        print(f"    Word: {card['word']}")
        print(f"    Style: {style}")
        print(f"    Key: {key}")
        print(f"    Prompt: {full_prompt[:100]}...")
        return None

    print(f"  Generating image for '{card['word']}' ({style} style)...")

    # Generate image
    result = await image_provider.generate(prompt, style=style)

    # Download from temporary URL
    response = await http_client.get(result.image_url)
    response.raise_for_status()
    image_bytes = response.content

    # Upload to R2
    content_type = response.headers.get("content-type", "image/webp")
    url = await storage.upload_bytes(image_bytes, key, content_type)

    print(f"    ✓ Uploaded: {url}")
    return url


async def generate_audio(
    card: dict,
    storage,
    tts_provider,
    gender: str = "female",
    dry_run: bool = False,
) -> str | None:
    """Generate and upload audio for a card's word."""
    from src.config.languages import get_voice_id

    word = card["word"]
    language = card["language"]
    voice_id = get_voice_id(language, gender=gender)

    if not voice_id:
        print(f"  ⚠ No voice for {language} ({gender}), skipping audio")
        return None

    # Normalize word for filename
    word_normalized = word.lower().strip()
    key = f"landing/audio/{word_normalized}.mp3"

    if dry_run:
        print(f"  [DRY RUN] Would generate audio:")
        print(f"    Word: {word}")
        print(f"    Language: {language}")
        print(f"    Gender: {gender}")
        print(f"    Voice: {voice_id}")
        print(f"    Key: {key}")
        return None

    print(f"  Generating audio for '{word}' ({LANGUAGE_NAMES.get(language, language)}, {gender})...")

    # Generate audio
    result = await tts_provider.synthesize(
        text=word,
        voice_id=voice_id,
        language_code=language,
        is_sentence=False,
    )

    # Upload to R2
    url = await storage.upload_bytes(result.audio_bytes, key, result.content_type)

    print(f"    ✓ Uploaded: {url}")
    return url


async def generate_assets(
    cards: list[dict],
    generate_images: bool = True,
    generate_audio_files: bool = True,
    dry_run: bool = False,
    gender_override: str | None = None,
) -> list[GenerationResult]:
    """Generate all landing page assets."""
    from src.providers import RunwareProvider, ElevenLabsProvider
    from src.storage.r2 import R2Client

    results = []

    # Initialize providers
    storage = R2Client()
    image_provider = RunwareProvider() if generate_images else None
    tts_provider = ElevenLabsProvider() if generate_audio_files else None

    # Alternate genders for variety in landing page showcase
    genders = ["female", "male"]

    async with httpx.AsyncClient(timeout=60.0) as http_client:
        for i, card in enumerate(cards):
            result = GenerationResult(
                word=card["word"],
                language=card["language"],
            )

            try:
                # Generate image
                if generate_images and image_provider:
                    result.image_url = await generate_image(
                        card, storage, image_provider, http_client, dry_run
                    )

                # Generate audio (alternate male/female voices, or use override)
                if generate_audio_files and tts_provider:
                    gender = gender_override if gender_override else genders[i % 2]
                    result.audio_url = await generate_audio(
                        card, storage, tts_provider, gender=gender, dry_run=dry_run
                    )

            except Exception as e:
                result.error = str(e)
                print(f"  ✗ Error: {e}")

            results.append(result)

    return results


def print_typescript_update(results: list[GenerationResult]) -> None:
    """Print TypeScript code to update sampleCards.ts with new URLs."""
    print("\n" + "=" * 60)
    print("Update sampleCards.ts with these URLs:")
    print("=" * 60 + "\n")

    for result in results:
        if result.error:
            print(f"// {result.word}: ERROR - {result.error}")
            continue

        print(f"// {result.word}")
        if result.image_url:
            print(f"imageUrl: '{result.image_url}',")
        if result.audio_url:
            print(f"audioUrl: '{result.audio_url}',")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="Generate landing page assets (images and audio)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--images-only",
        action="store_true",
        help="Generate images only (skip audio)",
    )
    parser.add_argument(
        "--audio-only",
        action="store_true",
        help="Generate audio only (skip images)",
    )
    parser.add_argument(
        "--words",
        type=str,
        help="Comma-separated list of words to generate (default: all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be generated without actually generating",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )
    parser.add_argument(
        "--gender",
        type=str,
        choices=["male", "female"],
        help="Force a specific voice gender for all words (overrides alternation)",
    )

    args = parser.parse_args()

    # Determine what to generate
    generate_images = not args.audio_only
    generate_audio_files = not args.images_only

    # Filter cards if specific words requested
    cards = SAMPLE_CARDS
    if args.words:
        word_filter = set(w.strip().lower() for w in args.words.split(","))
        cards = [c for c in cards if c["word"].lower() in word_filter]
        if not cards:
            print(f"Error: No cards found matching words: {args.words}")
            sys.exit(1)

    print(f"Generating assets for {len(cards)} cards...")
    print(f"  Images: {'Yes' if generate_images else 'No'}")
    print(f"  Audio: {'Yes' if generate_audio_files else 'No'}")
    if args.dry_run:
        print("  Mode: DRY RUN")
    print()

    # Run generation
    results = asyncio.run(
        generate_assets(
            cards,
            generate_images=generate_images,
            generate_audio_files=generate_audio_files,
            dry_run=args.dry_run,
            gender_override=args.gender,
        )
    )

    # Output results
    if args.json:
        output = [
            {
                "word": r.word,
                "language": r.language,
                "imageUrl": r.image_url,
                "audioUrl": r.audio_url,
                "error": r.error,
            }
            for r in results
        ]
        print(json.dumps(output, indent=2))
    else:
        print_typescript_update(results)

    # Summary
    successful = sum(1 for r in results if not r.error)
    failed = sum(1 for r in results if r.error)
    print(f"\nSummary: {successful} successful, {failed} failed")

    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
