import json
import os

# 必須在 import app 之前設定，app 於模組載入時讀取這些環境變數
os.environ["LINE_CHANNEL_SECRET"] = "test-secret"
os.environ["LINE_CHANNEL_ACCESS_TOKEN"] = "test-token"
os.environ["LINE_DRY_RUN"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from loinc_query.line import signature  # noqa: E402
from loinc_query.web.app import app  # noqa: E402

client = TestClient(app)


def _event_body(text: str) -> bytes:
    return json.dumps({
        "events": [{
            "type": "message",
            "replyToken": "dummy-token",
            "message": {"type": "text", "text": text},
        }]
    }).encode("utf-8")


def test_health_endpoint():
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_query_endpoint_returns_messages():
    resp = client.get("/query", params={"q": "06001C"})
    assert resp.status_code == 200
    assert resp.json()["messages"][0]["type"] == "text"


def test_callback_rejects_invalid_signature():
    resp = client.post("/callback", content=_event_body("06001C"),
                       headers={"X-Line-Signature": "wrong"})
    assert resp.status_code == 400


def test_callback_accepts_valid_signature():
    body = _event_body("06001C")
    sig = signature.sign("test-secret", body)
    resp = client.post("/callback", content=body, headers={"X-Line-Signature": sig})
    assert resp.status_code == 200
