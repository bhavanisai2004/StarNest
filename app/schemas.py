"""Pydantic request, response, and error schemas for StarNest API."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.generator import validate_difficulty, validate_environment
from app.services.mission_catalog import MAX_DIFFICULTY, MIN_DIFFICULTY


class MissionBriefRequest(BaseModel):
    """Validated mission brief generation request payload."""

    model_config = ConfigDict(extra="forbid")

    environment: str
    difficulty: int

    @field_validator("environment", mode="before")
    @classmethod
    def _check_environment(cls, value: object) -> str:
        """Normalize and validate environment against the canonical catalog."""
        return validate_environment(value)

    @field_validator("difficulty", mode="before")
    @classmethod
    def _check_difficulty(cls, value: object) -> int:
        """Enforce strict integer difficulty between 1 and 5 without coercion."""
        return validate_difficulty(value)


class MissionBriefResponse(BaseModel):
    """Mission brief generation response payload."""

    environment: str
    difficulty: int = Field(ge=MIN_DIFFICULTY, le=MAX_DIFFICULTY)
    mission_brief: str = Field(min_length=1)


class ValidationErrorDetail(BaseModel):
    """Field-level validation error entry."""

    field: str
    message: str


class ErrorResponse(BaseModel):
    """Structured HTTP 400 error response payload."""

    error: str = "INVALID_INPUT"
    message: str
    details: list[ValidationErrorDetail]
