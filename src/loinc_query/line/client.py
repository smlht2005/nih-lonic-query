"""以 stdlib urllib 呼叫 LINE Reply API，避免額外 HTTP 套件依賴。"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request

logger = logging.getLogger("loinc_query.line")

_REPLY_URL = "https://api.line.me/v2/bot/message/reply"


def reply(reply_token: str, messages: list[dict], access_token: str) -> None:
    """回覆訊息；設定環境變數 LINE_DRY_RUN=1 時只記錄、不外呼（供本機測試）。"""
    payload = {"replyToken": reply_token, "messages": messages}

    if os.getenv("LINE_DRY_RUN") == "1":
        logger.info("[DRY_RUN] reply token=%s payload=%s",
                    reply_token, json.dumps(payload, ensure_ascii=False))
        return

    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        _REPLY_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {access_token}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as resp:
            resp.read()
    except urllib.error.HTTPError as e:
        logger.error("LINE reply 失敗 %s：%s", e.code, e.read().decode("utf-8", "replace"))
        raise
