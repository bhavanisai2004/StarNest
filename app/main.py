"""FastAPI application initialization and HTTP 400 validation error handling."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas import ErrorResponse, ValidationErrorDetail
from app.services.mission_catalog import MAX_DIFFICULTY, MIN_DIFFICULTY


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


def create_app() -> FastAPI:
    """Create and configure the StarNest FastAPI application instance."""
    application = FastAPI(
        title="StarNest Mission Brief Generator",
        description="Planetary expedition mission brief generation service",
        version="0.1.0",
    )
    application.add_exception_handler(
        RequestValidationError,
        request_validation_exception_handler,
    )

    @application.get("/health")
    def health_check() -> dict[str, str]:
        """Return basic service liveness status."""
        return {"status": "ok"}

    return application


app = create_app()
