from insighta_cli.client import auth_headers, build_url, cookie_header


def test_build_url_uses_configured_api_url(monkeypatch):
    monkeypatch.setenv("INSIGHTA_API_URL", "https://api.example.test/")

    assert build_url("/api/profiles", {"page": 2, "gender": None}) == (
        "https://api.example.test/api/profiles?page=2"
    )


def test_auth_headers_include_api_version_bearer_and_csrf():
    headers = auth_headers(
        {"access_token": "access-token", "csrf_token": "csrf-token"},
        csrf=True,
    )

    assert headers["X-API-Version"] == "1"
    assert headers["Authorization"] == "Bearer access-token"
    assert headers["X-CSRF-Token"] == "csrf-token"


def test_cookie_header_contains_available_tokens():
    cookies = cookie_header(
        {
            "access_token": "access-token",
            "refresh_token": "refresh-token",
            "csrf_token": "csrf-token",
        }
    )

    assert cookies == (
        "access_token=access-token; refresh_token=refresh-token; csrf_token=csrf-token"
    )
