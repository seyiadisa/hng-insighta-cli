import base64
import json

from insighta_cli.tokens import decode_jwt_payload


def test_decode_jwt_payload_reads_unverified_payload():
    payload = {"sub": "user-123", "type": "access"}
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")

    assert decode_jwt_payload(f"header.{encoded}.signature") == payload


def test_decode_jwt_payload_returns_empty_dict_for_invalid_token():
    assert decode_jwt_payload("not-a-jwt") == {}
