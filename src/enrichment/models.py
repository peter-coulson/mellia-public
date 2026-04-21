"""Pydantic models for LLM responses in enrichment generation."""

from pydantic import BaseModel, Field, field_validator


class EnrichedSense(BaseModel):
    """LLM response containing definition and example.

    All fields are required - the LLM must provide all three.
    """

    definition: str = Field(min_length=1)
    sentence: str = Field(min_length=1)
    sentence_en: str = Field(min_length=1)

    @field_validator("definition")
    @classmethod
    def validate_definition(cls, v: str) -> str:
        """Ensure definition is not empty."""
        if not v or not v.strip():
            raise ValueError("definition cannot be empty")
        return v

    @field_validator("sentence")
    @classmethod
    def validate_sentence(cls, v: str) -> str:
        """Ensure sentence is not empty."""
        if not v or not v.strip():
            raise ValueError("sentence cannot be empty")
        return v

    @field_validator("sentence_en")
    @classmethod
    def validate_sentence_en(cls, v: str) -> str:
        """Ensure sentence_en is not empty."""
        if v is None:
            raise ValueError("sentence_en is required and cannot be None")
        if not v or not v.strip():
            raise ValueError("sentence_en cannot be empty")
        return v
