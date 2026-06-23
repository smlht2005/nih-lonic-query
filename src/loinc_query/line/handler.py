from __future__ import annotations

import re

from ..models import LoincMapping
from ..repository import MappingRepository

_NHI_RE = re.compile(r"^\d{5}[A-Za-z]$")          # 健保碼，例 06001C
_LOINC_RE = re.compile(r"^\d{1,7}-\d$")           # LOINC 碼，例 2750-8

_MAX_LINES = 10                                   # 單則訊息最多列出筆數
_LINE_TEXT_LIMIT = 4900                           # LINE 單則 text 上限 5000，留餘裕


def _fmt(r: LoincMapping) -> str:
    return (f"• {r.nhi_code} {r.nhi_name or '-'}\n"
            f"  → LOINC {r.loinc_code}｜{r.loinc_long_name}\n"
            f"  檢體：{r.specimen or '-'}")


def _compose(title: str, hits: list[LoincMapping]) -> str:
    if not hits:
        return f"{title}\n（查無對應結果）"
    lines = [_fmt(r) for r in hits[:_MAX_LINES]]
    body = "\n".join(lines)
    suffix = f"\n…共 {len(hits)} 筆，僅顯示前 {_MAX_LINES} 筆" if len(hits) > _MAX_LINES else ""
    text = f"{title}\n{body}{suffix}"
    return text[:_LINE_TEXT_LIMIT]


def build_messages(text: str, repo: MappingRepository) -> list[dict]:
    """將使用者輸入路由到對照查詢，回傳 LINE message 物件列表。"""
    query = (text or "").strip()
    if not query:
        return [{"type": "text", "text": "請輸入健保碼（例 06001C）、LOINC 碼（例 2750-8）或關鍵字（例 glucose）"}]

    if _NHI_RE.match(query):
        result = _compose(f"健保碼 {query.upper()} 對應：", repo.by_nhi(query))
    elif _LOINC_RE.match(query):
        result = _compose(f"LOINC {query} 對應健保項目：", repo.by_loinc(query))
    else:
        result = _compose(f"關鍵字「{query}」搜尋結果：", repo.search(query))

    return [{"type": "text", "text": result}]
