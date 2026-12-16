"""Integration and security tests for same-origin StarNest frontend serving (M05)."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def frontend_client() -> TestClient:
    """Create a fresh StarNest FastAPI TestClient instance."""
    return TestClient(create_app())


def test_root_serves_starnest_html(frontend_client: TestClient) -> None:
    """GET / returns HTTP 200 with offline StarNest Mission Control HTML."""
    response = frontend_client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]

    html = response.text
    assert "STARNEST" in html
    assert "Planetary Mission Control" in html
    assert "Plan your next expedition." in html
    assert "/static/styles.css" in html
    assert "/static/app.js" in html
    assert "Generation Mode" in html
    assert "https://" not in html
    assert "http://" not in html


def test_static_css_is_accessible(frontend_client: TestClient) -> None:
    """GET /static/styles.css returns HTTP 200 with CSS stylesheet."""
    response = frontend_client.get("/static/styles.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]
    assert len(response.text.strip()) > 0


def test_static_js_is_accessible_and_uses_safe_same_origin_patterns(
    frontend_client: TestClient,
) -> None:
    """GET /static/app.js uses relative same-origin endpoints and safe DOM rendering."""
    response = frontend_client.get("/static/app.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"].lower()

    script = response.text
    assert "/generate-brief" in script
    assert "/last-briefs" in script
    assert "/health" in script
    assert "X-StarNest-Generation-Mode" in script
    assert "localhost" not in script.lower()
    assert "innerhtml" not in script.lower()


@pytest.mark.parametrize(
    "blocked_path",
    [
        "/static/../pyproject.toml",
        "/static/../app/main.py",
        "/static/../docs/REQUIREMENTS.md",
        "/static/.gitkeep",
        "/pyproject.toml",
        "/app/main.py",
        "/docs/REQUIREMENTS.md",
    ],
)
def test_static_serving_does_not_expose_unrelated_repo_files(
    frontend_client: TestClient,
    blocked_path: str,
) -> None:
    """Repository config, source code, and docs cannot be accessed via static routes."""
    response = frontend_client.get(blocked_path)
    assert response.status_code == 404


def test_existing_api_and_openapi_routes_remain_operational(
    frontend_client: TestClient,
) -> None:
    """Frontend static serving does not shadow API, health, or OpenAPI endpoints."""
    assert frontend_client.get("/health").status_code == 200
    assert frontend_client.get("/last-briefs").status_code == 200
    assert frontend_client.get("/docs").status_code == 200

    openapi_resp = frontend_client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    spec = openapi_resp.json()
    assert "/generate-brief" in spec["paths"]
    assert "/last-briefs" in spec["paths"]

    post_resp = frontend_client.post(
        "/generate-brief",
        json={"environment": "desert", "difficulty": 3},
    )
    assert post_resp.status_code == 200
    brief = post_resp.json()["mission_brief"]
    assert "rescue the stranded rover" in brief
    assert "level 3 challenges" in brief
