import os
from pathlib import Path

DEFAULT_API_URL = "http://127.0.0.1:8000"
API_VERSION = "1"
CREDENTIALS_PATH = Path.home() / ".insighta" / "credentials.json"


def api_base_url() -> str:
    return os.getenv("INSIGHTA_API_URL", DEFAULT_API_URL).rstrip("/")


def github_client_id() -> str | None:
    return os.getenv("INSIGHTA_GITHUB_CLIENT_ID")
