from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .models import LoincMapping

_DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data" / "loinc_mapping.json"


class MappingRepository:
    """載入 JSON 後於記憶體建索引，提供健保碼／LOINC 碼雙向查詢與關鍵字搜尋。"""

    def __init__(self, records: list[LoincMapping], metadata: dict | None = None):
        self.records = records
        self.metadata = metadata or {}
        self._by_nhi: dict[str, list[LoincMapping]] = defaultdict(list)
        self._by_loinc: dict[str, list[LoincMapping]] = defaultdict(list)
        for r in records:
            if r.nhi_code:
                self._by_nhi[r.nhi_code.upper()].append(r)
            if r.loinc_code:
                self._by_loinc[r.loinc_code.upper()].append(r)

    @classmethod
    def load(cls, path: str | Path | None = None) -> "MappingRepository":
        data_path = Path(path) if path else _DEFAULT_DATA
        if not data_path.exists():
            raise FileNotFoundError(
                f"找不到 {data_path}，請先執行 ETL：python -m loinc_query.etl"
            )
        payload = json.loads(data_path.read_text(encoding="utf-8"))
        records = [LoincMapping.from_dict(d) for d in payload["records"]]
        return cls(records, payload.get("metadata"))

    def by_nhi(self, nhi_code: str) -> list[LoincMapping]:
        return list(self._by_nhi.get(nhi_code.strip().upper(), []))

    def by_loinc(self, loinc_code: str) -> list[LoincMapping]:
        return list(self._by_loinc.get(loinc_code.strip().upper(), []))

    def search(self, keyword: str, limit: int = 50) -> list[LoincMapping]:
        """跨檢驗項目名稱與 COMPONENT 的不分大小寫子字串搜尋。"""
        kw = keyword.strip().lower()
        if not kw:
            return []
        hits = [
            r for r in self.records
            if kw in (r.nhi_name or "").lower()
            or kw in (r.hospital_name or "").lower()
            or kw in (r.component or "").lower()
        ]
        return hits[:limit]

    def stats(self) -> dict:
        return {
            "records": len(self.records),
            "nhi_codes": len(self._by_nhi),
            "loinc_codes": len(self._by_loinc),
            **self.metadata,
        }
