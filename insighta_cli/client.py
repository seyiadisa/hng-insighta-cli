import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from insighta_cli.config import API_VERSION, api_base_url
from insighta_cli.errors import CliError
from insighta_cli.storage import save_credentials


def build_url(path: str, query: dict[str, Any] | None = None) -> str:
    url = f"{api_base_url()}/{path.lstrip('/')}"
    if query:
        cleaned = {key: value for key, value in query.items() if value is not None}
        if cleaned:
            url += "?" + urllib.parse.urlencode(cleaned)
    return url


def auth_headers(credentials: dict[str, Any], csrf: bool = False) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "X-API-Version": API_VERSION,
    }
    access_token = credentials.get("access_token")
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    csrf_token = credentials.get("csrf_token")
    if csrf and csrf_token:
        headers["X-CSRF-Token"] = csrf_token
    return headers


def cookie_header(credentials: dict[str, Any]) -> str | None:
    cookies = []
    for key in ("access_token", "refresh_token", "csrf_token"):
        value = credentials.get(key)
        if value:
            cookies.append(f"{key}={value}")
    return "; ".join(cookies) if cookies else None


def update_credentials_from_response(
    credentials: dict[str, Any],
    response: Any,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if data:
        for key in ("access_token", "refresh_token", "csrf_token", "username"):
            if data.get(key):
                credentials[key] = data[key]

    for header in response.headers.get_all("Set-Cookie", []):
        first = header.split(";", 1)[0]
        if "=" not in first:
            continue
        key, value = first.split("=", 1)
        if key in {"access_token", "refresh_token", "csrf_token"} and value:
            credentials[key] = value
    return credentials


def request_json(
    method: str,
    path: str,
    *,
    body: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
    credentials: dict[str, Any] | None = None,
    csrf: bool = False,
    retry_refresh: bool = True,
) -> tuple[int, dict[str, Any], Any]:
    credentials = credentials or {}
    payload = None
    headers = auth_headers(credentials, csrf=csrf)
    if body is not None:
        payload = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    cookies = cookie_header(credentials)
    if cookies:
        headers["Cookie"] = cookies

    request = urllib.request.Request(
        build_url(path, query),
        data=payload,
        headers=headers,
        method=method,
    )
    try:
        response = urllib.request.urlopen(request, timeout=30)
        raw = response.read()
        data = json.loads(raw.decode("utf-8")) if raw else {}
        return response.status, data, response
    except urllib.error.HTTPError as exc:
        data = _http_error_data(exc)
        if exc.code == 401 and retry_refresh and credentials.get("refresh_token"):
            refresh(credentials)
            return request_json(
                method,
                path,
                body=body,
                query=query,
                credentials=credentials,
                csrf=csrf,
                retry_refresh=False,
            )
        message = data.get("message") or data.get("detail") or f"HTTP {exc.code}"
        raise CliError(str(message)) from exc
    except urllib.error.URLError as exc:
        raise CliError(f"Could not reach API at {api_base_url()}: {exc.reason}") from exc


def request_bytes(
    method: str,
    path: str,
    *,
    query: dict[str, Any] | None = None,
    credentials: dict[str, Any] | None = None,
) -> tuple[bytes, Any]:
    credentials = credentials or {}
    headers = auth_headers(credentials)
    cookies = cookie_header(credentials)
    if cookies:
        headers["Cookie"] = cookies
    request = urllib.request.Request(
        build_url(path, query),
        headers=headers,
        method=method,
    )
    try:
        response = urllib.request.urlopen(request, timeout=60)
        return response.read(), response
    except urllib.error.HTTPError as exc:
        if exc.code == 401 and credentials.get("refresh_token"):
            refresh(credentials)
            return request_bytes(method, path, query=query, credentials=credentials)
        data = _http_error_data(exc)
        message = data.get("message") or data.get("detail") or f"HTTP {exc.code}"
        raise CliError(str(message)) from exc
    except urllib.error.URLError as exc:
        raise CliError(f"Could not reach API at {api_base_url()}: {exc.reason}") from exc


def refresh(credentials: dict[str, Any]) -> None:
    refresh_token = credentials.get("refresh_token")
    if not refresh_token:
        raise CliError("Session expired. Run `insighta login` again.")
    status, data, response = request_json(
        "POST",
        "/auth/refresh",
        body={"refresh_token": refresh_token},
        credentials=credentials,
        csrf=True,
        retry_refresh=False,
    )
    if status >= 400:
        raise CliError("Session refresh failed. Run `insighta login` again.")
    update_credentials_from_response(credentials, response, data)
    save_credentials(credentials)


def _http_error_data(exc: urllib.error.HTTPError) -> dict[str, Any]:
    raw = exc.read()
    try:
        return json.loads(raw.decode("utf-8")) if raw else {}
    except json.JSONDecodeError:
        return {"status": "error", "message": raw.decode("utf-8", "replace")}
