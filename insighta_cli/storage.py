import json
from typing import Any

from insighta_cli.config import CREDENTIALS_PATH
from insighta_cli.errors import CliError


def load_credentials() -> dict[str, Any]:
    if not CREDENTIALS_PATH.exists():
        return {}
    try:
        return json.loads(CREDENTIALS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CliError(f"Could not read credentials: {exc}") from exc


def save_credentials(credentials: dict[str, Any]) -> None:
    CREDENTIALS_PATH.parent.mkdir(parents=True, exist_ok=True)
    CREDENTIALS_PATH.write_text(
        json.dumps(credentials, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def clear_credentials() -> None:
    if CREDENTIALS_PATH.exists():
        CREDENTIALS_PATH.unlink()


def require_credentials() -> dict[str, Any]:
    credentials = load_credentials()
    if not credentials.get("access_token"):
        raise CliError("You are not logged in. Run `insighta login` first.")
    return credentials
