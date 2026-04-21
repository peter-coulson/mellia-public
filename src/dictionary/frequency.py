"""
Frequency Service

Provides word frequency rankings for baseline queue prioritization.
Loads frequency data from JSON files and provides rank lookups.

Usage:
    python -m src.dictionary.frequency --language es --word casa
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from src.config.languages import get_language, LANGUAGES

if TYPE_CHECKING:
    from typing import Self


@dataclass
class FrequencyData:
    """Frequency data for a language."""

    language: str
    words: list[str]  # ordered by frequency (most common first)
    rank_map: dict[str, int]  # word -> rank (1-indexed)

    @classmethod
    def empty(cls, language: str) -> "FrequencyData":
        """Create empty frequency data for a language."""
        return cls(language=language, words=[], rank_map={})

    @classmethod
    def from_word_list(cls, language: str, words: list[str]) -> "FrequencyData":
        """
        Create frequency data from an ordered word list.

        Args:
            language: Language code
            words: List of words ordered by frequency (most common first)

        Returns:
            FrequencyData with rank_map computed from word positions
        """
        rank_map = {word: rank for rank, word in enumerate(words, start=1)}
        return cls(language=language, words=words, rank_map=rank_map)


class FrequencyService:
    """
    Service for accessing word frequency data.

    Loads frequency rankings from JSON files and provides lookup methods
    for ranking words by frequency. Used by the baseline queue to
    prioritize learning common words first.
    """

    def __init__(self) -> None:
        """Initialize frequency service with empty cache."""
        self._cache: dict[str, FrequencyData] = {}

    def load_language(self, language: str) -> FrequencyData:
        """
        Load frequency data for a language.

        Loads from JSON file on first access, returns cached data thereafter.
        Handles both list format and {"words": [...]} object format.

        Args:
            language: Language code (e.g., 'es', 'de')

        Returns:
            FrequencyData for the language, or empty data if file not found

        Raises:
            ValueError: If language is not supported
        """
        # Return cached data if available
        if language in self._cache:
            return self._cache[language]

        # Validate language and get config
        config = get_language(language)
        frequency_file = config.get("frequency_file")

        if not frequency_file:
            # Language doesn't have frequency file configured
            data = FrequencyData.empty(language)
            self._cache[language] = data
            return data

        # Resolve file path relative to project root
        file_path = Path(frequency_file)

        if not file_path.exists():
            # File doesn't exist yet - return empty data
            data = FrequencyData.empty(language)
            self._cache[language] = data
            return data

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = json.load(f)

            # Handle both list format and {"words": [...]} object format
            if isinstance(content, list):
                words = content
            elif isinstance(content, dict) and "words" in content:
                words = content["words"]
            else:
                # Unrecognized format
                data = FrequencyData.empty(language)
                self._cache[language] = data
                return data

            # Validate that words is a list of strings
            if not isinstance(words, list):
                data = FrequencyData.empty(language)
                self._cache[language] = data
                return data

            data = FrequencyData.from_word_list(language, words)
            self._cache[language] = data
            return data

        except (json.JSONDecodeError, OSError):
            # File is corrupted or unreadable - return empty data
            data = FrequencyData.empty(language)
            self._cache[language] = data
            return data

    def get_rank(self, language: str, word: str) -> int | None:
        """
        Get frequency rank for a word.

        Args:
            language: Language code (e.g., 'es', 'de')
            word: Word to look up

        Returns:
            Rank (1 = most common) or None if word not in frequency list
        """
        data = self.load_language(language)
        return data.rank_map.get(word)

    def get_words_by_rank(
        self, language: str, start: int = 1, count: int = 100
    ) -> list[str]:
        """
        Get words by rank range for pagination.

        Args:
            language: Language code (e.g., 'es', 'de')
            start: Starting rank (1-indexed, default 1)
            count: Number of words to return (default 100)

        Returns:
            List of words in frequency order, empty if range is invalid
        """
        if start < 1 or count < 1:
            return []

        data = self.load_language(language)

        # Convert 1-indexed rank to 0-indexed list position
        start_idx = start - 1
        end_idx = start_idx + count

        return data.words[start_idx:end_idx]

    def is_common_word(
        self, language: str, word: str, threshold: int = 5000
    ) -> bool:
        """
        Check if a word is within the top N common words.

        Args:
            language: Language code (e.g., 'es', 'de')
            word: Word to check
            threshold: Maximum rank to be considered common (default 5000)

        Returns:
            True if word is in top N, False otherwise
        """
        rank = self.get_rank(language, word)
        if rank is None:
            return False
        return rank <= threshold

    def get_total_words(self, language: str) -> int:
        """
        Get total number of words in frequency list.

        Args:
            language: Language code

        Returns:
            Number of words in the frequency list
        """
        data = self.load_language(language)
        return len(data.words)


# Module-level singleton for convenience
_service: FrequencyService | None = None


def get_frequency_service() -> FrequencyService:
    """Get or create the global FrequencyService instance."""
    global _service
    if _service is None:
        _service = FrequencyService()
    return _service


if __name__ == "__main__":
    import argparse
    import sys

    def parse_args() -> argparse.Namespace:
        parser = argparse.ArgumentParser(
            description="Look up word frequency rankings"
        )
        parser.add_argument(
            "--language",
            "-l",
            required=True,
            help="Language code (e.g., 'es' for Spanish, 'de' for German)",
        )
        parser.add_argument(
            "--word",
            "-w",
            help="Word to look up",
        )
        parser.add_argument(
            "--list",
            "-L",
            action="store_true",
            help="List top words instead of looking up a specific word",
        )
        parser.add_argument(
            "--start",
            "-s",
            type=int,
            default=1,
            help="Starting rank for --list (default: 1)",
        )
        parser.add_argument(
            "--count",
            "-c",
            type=int,
            default=20,
            help="Number of words for --list (default: 20)",
        )
        return parser.parse_args()

    def main() -> None:
        args = parse_args()

        service = FrequencyService()

        try:
            data = service.load_language(args.language)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

        total = service.get_total_words(args.language)

        if total == 0:
            print(
                f"No frequency data available for {args.language}",
                file=sys.stderr,
            )
            sys.exit(1)

        if args.list:
            # List mode: show words by rank
            words = service.get_words_by_rank(
                args.language, start=args.start, count=args.count
            )
            print(f"Words {args.start}-{args.start + len(words) - 1} of {total}:")
            for i, word in enumerate(words, start=args.start):
                print(f"  {i:5d}. {word}")
        elif args.word:
            # Word lookup mode
            rank = service.get_rank(args.language, args.word)
            if rank is not None:
                print(f"{args.word}: rank {rank} of {total}")
            else:
                print(f"{args.word}: not found in frequency list")
        else:
            # No word specified - show summary
            print(f"Frequency data for {args.language}:")
            print(f"  Total words: {total}")
            print(f"\nUse --word to look up a specific word")
            print(f"Use --list to show top words by frequency")

    main()
