"""Pydantic request, response, and error schemas for StarNest API."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.generator import validate_difficulty, validate_environment
from app.services.mission_catalog import MAX_DIFFICULTY, MIN_DIFFICULTY, SUPPORTED_ENVIRONMENTS

_ENVIRONMENTS_DESC = ", ".join(SUPPORTED_ENVIRONMENTS)


class MissionBriefRequest(BaseModel):
    """Validated mission brief generation request payload."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "environment": "ice field",
                "difficulty": 2,
            }
        },
    )

    environment: str = Field(
        ...,
        description=f"Supported planetary environment ({_ENVIRONMENTS_DESC}).",
        examples=["ice field"],
    )
    difficulty: int = Field(
        ...,
        ge=MIN_DIFFICULTY,
        le=MAX_DIFFICULTY,
        description=(
            f"Strict integer difficulty level between {MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
        ),
        examples=[2],
    )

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

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "environment": "ice field",
                "difficulty": 2,
                "mission_brief": (
                    "Deployment order — ice field zone: the expedition team will restore an "
                    "iced-over orbital uplink dish under level 2 challenges (guarded expedition)."
                ),
            }
        }
    )

    environment: str = Field(description="Normalized planetary environment name.")
    difficulty: int = Field(
        ge=MIN_DIFFICULTY,
        le=MAX_DIFFICULTY,
        description="Validated mission difficulty level (1-5).",
    )
    mission_brief: str = Field(
        min_length=1,
        description="Generated planetary expedition mission brief.",
    )


class ValidationErrorDetail(BaseModel):
    """Field-level validation error entry."""

    field: str = Field(description="Request field or body location that failed validation.")
    message: str = Field(description="User-friendly validation error description.")


class ErrorResponse(BaseModel):
    """Structured HTTP 400 error response payload."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "INVALID_INPUT",
                "message": (
                    "Please provide a supported environment and an integer "
                    "difficulty between 1 and 5."
                ),
                "details": [
                    {
                        "field": "environment",
                        "message": f"Unsupported environment. Choose from: {_ENVIRONMENTS_DESC}.",
                    },
                    {
                        "field": "difficulty",
                        "message": "Difficulty must be an integer between 1 and 5.",
                    },
                ],
            }
        }
    )

    error: str = Field(default="INVALID_INPUT", description="Machine-readable error category.")
    message: str = Field(description="Summary message describing why the request failed.")
    details: list[ValidationErrorDetail] = Field(
        description="List of field-specific validation error details."
    )
