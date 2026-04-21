"""
Pydantic models for API request/response validation.
"""

from pydantic import BaseModel
from typing import Optional

from src.config.app import DEFAULT_IMAGE_STYLE


class CardCreate(BaseModel):
    deck_id: int
    word: str
    sense_id: int  # FK to dictionary_senses.id (required - source of truth for translations, type)
    prompt: str
    image_style: str = DEFAULT_IMAGE_STYLE


class CardUpdate(BaseModel):
    prompt: Optional[str] = None
    image_style: Optional[str] = None


class ReviewSubmit(BaseModel):
    rating: int  # 1=Again, 2=Hard, 3=Good


class DeckCreate(BaseModel):
    language: str
    name: Optional[str] = None  # Custom name, defaults to "{Language} Vocabulary"


class SkipWord(BaseModel):
    language: str
    word: str


class SkipSense(BaseModel):
    language: str
    word: str
    sense_id: int  # FK to dictionary_senses.id (required)


class LanguagePreferences(BaseModel):
    pronunciation_region: Optional[str] = None
    voice_gender: Optional[str] = None  # 'male' or 'female'
    default_image_style: Optional[str] = None
    review_back_style: Optional[str] = None  # 'translation' or 'monolingual'


class PriorityWordAdd(BaseModel):
    language: str
    word: str
