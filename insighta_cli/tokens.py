import base64
import json
from typing import Any


def decode_jwt_payload(token: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) < 2:
        return {}
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        raw = base64.urlsafe_b64decode(payload.encode())
        return json.loads(raw.decode("utf-8"))
    except ValueError, json.JSONDecodeError:
        return {}
