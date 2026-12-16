"""FastAPI application initialization, HTTP 400 handling, and REST endpoints."""

from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.schemas import (
    ErrorResponse,
    MissionBriefRequest,
    MissionBriefResponse,
    ValidationErrorDetail,
)
from app.services.generator import generate_mission_brief
from app.services.history import MissionHistory
from app.services.mission_catalog import MAX_DIFFICULTY, MIN_DIFFICULTY
from app.services.mission_orchestrator import GenerationMode, generate_mission_with_mode


def _clean_pydantic_message(raw_message: str) -> str:
    """Strip Pydantic's internal 'Value error, ' prefix from validator messages."""
    prefix = "Value error, "
    if raw_message.startswith(prefix):
        return raw_message[len(prefix) :]
    return raw_message


def _build_validation_error_response(exc: RequestValidationError) -> ErrorResponse:
    """Convert a FastAPI RequestValidationError into a safe, structured HTTP 400 payload."""
    details: list[ValidationErrorDetail] = []
    missing_or_empty_fields: set[str] = set()
    has_extra_fields = False

    for err in exc.errors():
        err_type = err.get("type", "")
        loc = err.get("loc", ())

        if err_type == "json_invalid":
            return ErrorResponse(
                error="INVALID_INPUT",
                message=(
                    "Invalid JSON request body. Please send a valid JSON object "
                    "with 'environment' and 'difficulty'."
                ),
                details=[
                    ValidationErrorDetail(
                        field="body",
                        message="Request body must be valid JSON.",
                    )
                ],
            )

        if loc == ("body",) and err_type in {"model_attributes_type", "model_type", "dict_type"}:
            return ErrorResponse(
                error="INVALID_INPUT",
                message=(
                    "Request body must be a JSON object containing 'environment' and 'difficulty'."
                ),
                details=[
                    ValidationErrorDetail(
                        field="body",
                        message="Expected a JSON object with 'environment' and 'difficulty'.",
                    )
                ],
            )

        field = str(loc[-1]) if loc else "request"

        if err_type == "missing":
            missing_or_empty_fields.add(field)
            if field == "environment":
                msg = "Environment is required and cannot be empty."
            elif field == "difficulty":
                msg = (
                    f"Difficulty is required and must be an integer between "
                    f"{MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
                )
            else:
                msg = "This field is required."
        elif err_type == "extra_forbidden":
            has_extra_fields = True
            msg = "Unexpected field is not allowed."
        elif loc == ("query", "mode"):
            msg = "Generation mode must be 'standard' or 'genai'."
        else:
            msg = _clean_pydantic_message(str(err.get("msg", "Invalid input.")))
            if "is required" in msg.lower():
                missing_or_empty_fields.add(field)

        details.append(ValidationErrorDetail(field=field, message=msg))

    if missing_or_empty_fields:
        top_message = (
            "Both environment and difficulty are required. Please provide a supported "
            f"environment and an integer difficulty between {MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
        )
    elif has_extra_fields and len(details) == 1:
        top_message = (
            "Request contains unsupported fields. Only 'environment' and 'difficulty' are allowed."
        )
    elif len(details) == 1 and details[0].field == "mode":
        top_message = "Generation mode must be 'standard' or 'genai'."
    else:
        top_message = (
            "Please provide a supported environment and an integer difficulty between "
            f"{MIN_DIFFICULTY} and {MAX_DIFFICULTY}."
        )

    return ErrorResponse(
        error="INVALID_INPUT",
        message=top_message,
        details=details,
    )


async def request_validation_exception_handler(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return HTTP 400 instead of FastAPI's default HTTP 422 on validation errors."""
    error_payload = _build_validation_error_response(exc)
    return JSONResponse(status_code=400, content=error_payload.model_dump())


def _configure_openapi(application: FastAPI) -> None:
    """Remove FastAPI's auto-generated 422 response so OpenAPI reflects HTTP 400 accurately."""

    def custom_openapi() -> dict[str, Any]:
        if application.openapi_schema:
            return application.openapi_schema

        schema = get_openapi(
            title=application.title,
            version=application.version,
            description=application.description,
            routes=application.routes,
        )
        for path_item in schema.get("paths", {}).values():
            if not isinstance(path_item, dict):
                continue
            for operation in path_item.values():
                if isinstance(operation, dict) and "responses" in operation:
                    operation["responses"].pop("422", None)

        application.openapi_schema = schema
        return application.openapi_schema

    application.openapi = custom_openapi  # type: ignore[method-assign]


def create_app() -> FastAPI:
    """Create and configure the StarNest FastAPI application instance."""
    application = FastAPI(
        title="StarNest Mission Brief Generator",
        description=(
            "Fictional planetary expedition mission brief generation service using "
            "offline rule-based natural language generation by default, with optional "
            "Gemini Developer API enhancement (?mode=genai) and automatic fallback."
        ),
        version="0.1.0",
    )
    application.add_exception_handler(
        RequestValidationError,
        request_validation_exception_handler,
    )
    history = MissionHistory()

    @application.get("/health", summary="Check service health")
    def health_check() -> dict[str, str]:
        """Return basic service liveness status."""
        return {"status": "ok"}

    @application.post(
        "/generate-brief",
        response_model=MissionBriefResponse,
        responses={
            200: {
                "description": "Mission brief generated successfully.",
                "headers": {
                    "X-StarNest-Generation-Mode": {
                        "description": (
                            "Actual generation mode used: 'standard', 'genai', or 'fallback'."
                        ),
                        "schema": {
                            "type": "string",
                            "enum": ["standard", "genai", "fallback"],
                        },
                    },
                    "X-StarNest-Fallback-Reason": {
                        "description": (
                            "Safe categorical reason when GenAI falls back to the baseline."
                        ),
                        "schema": {"type": "string"},
                    },
                },
            },
            400: {
                "model": ErrorResponse,
                "description": "Invalid, missing, or empty input parameters.",
            },
        },
        summary="Generate a planetary expedition mission brief",
    )
    async def generate_brief(
        payload: MissionBriefRequest,
        response: Response,
        mode: Annotated[
            GenerationMode,
            Query(
                description=(
                    "Generation mode: 'standard' (default offline rule-based) or "
                    "'genai' (optional Gemini enhancement with automatic fallback)."
                ),
            ),
        ] = "standard",
    ) -> MissionBriefResponse:
        """Generate a mission brief for a supported environment and integer difficulty (1-5).

        Defaults to offline rule-based natural language generation ('standard').
        When '?mode=genai' is requested, attempts optional Gemini enhancement with
        output guardrails and falls back automatically to the baseline if unavailable.
        """
        generation = await generate_mission_with_mode(
            payload.environment,
            payload.difficulty,
            mode=mode,
            baseline_generator=generate_mission_brief,
        )
        result = MissionBriefResponse(
            environment=payload.environment,
            difficulty=payload.difficulty,
            mission_brief=generation.mission_brief,
        )
        history.add(result.mission_brief)
        response.headers["X-StarNest-Generation-Mode"] = generation.generation_mode
        if generation.fallback_reason is not None:
            response.headers["X-StarNest-Fallback-Reason"] = generation.fallback_reason
        return result

    @application.get(
        "/last-briefs",
        response_model=list[str],
        summary="Retrieve the latest five mission briefs",
    )
    def get_last_briefs() -> list[str]:
        """Return up to the five most recently generated mission briefs, newest first.

        Mission history is stored in process-local in-memory storage and resets on
        server restart.
        """
        return history.get_recent()

    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"

    @application.get("/", include_in_schema=False)
    def serve_frontend() -> FileResponse:
        """Serve the StarNest mission control web interface."""
        return FileResponse(frontend_dir / "index.html")

    application.mount(
        "/static",
        StaticFiles(directory=frontend_dir),
        name="static",
    )

    _configure_openapi(application)
    return application


app = create_app()
