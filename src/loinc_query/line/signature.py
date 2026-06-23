from __future__ import annotations

import base64
import hashlib
import hmac


def sign(channel_secret: str, body: bytes) -> str:
    """產生 LINE X-Line-Signature 值（base64(HMAC-SHA256)）。"""
    digest = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
    return base64.b64encode(digest).decode("ascii")


def verify(channel_secret: str, body: bytes, header_sig: str | None) -> bool:
    """以固定時間比對防時序攻擊；header 缺失或格式錯誤一律視為驗證失敗。"""
    if not header_sig:
        return False
    return hmac.compare_digest(sign(channel_secret, body), header_sig)
