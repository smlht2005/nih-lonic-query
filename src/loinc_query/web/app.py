from __future__ import annotations

import asyncio
import json
import logging
import os

from fastapi import FastAPI, Request, Response

from ..repository import MappingRepository
from ..line import client, handler, signature

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("loinc_query.web")

# 冷啟動時載入一次，常駐記憶體供所有請求共用（read-only，執行緒安全）
repo = MappingRepository.load(os.getenv("LOINC_DATA"))

CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET", "")
CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")

app = FastAPI(title="loinc-query LINE bot")


@app.get("/")
def health() -> dict:
    return {"status": "ok", **repo.stats()}


@app.get("/query")
def query(q: str = "") -> dict:
    """開發/測試用唯讀端點：直接回傳 build_messages 結果，免簽章。正式對話走 /callback。"""
    return {"query": q, "messages": handler.build_messages(q, repo)}


@app.post("/callback")
async def callback(request: Request) -> Response:
    body = await request.body()      # 先取 raw bytes，簽章須以原始位元組計算
    if not signature.verify(CHANNEL_SECRET, body, request.headers.get("X-Line-Signature")):
        return Response(status_code=400, content="invalid signature")

    events = json.loads(body).get("events", [])
    for event in events:
        if event.get("type") != "message" or event.get("message", {}).get("type") != "text":
            continue
        messages = handler.build_messages(event["message"]["text"], repo)
        await asyncio.to_thread(
            client.reply, event["replyToken"], messages, CHANNEL_ACCESS_TOKEN
        )
    return Response(status_code=200, content="OK")
