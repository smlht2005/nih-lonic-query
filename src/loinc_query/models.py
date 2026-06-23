from __future__ import annotations

from dataclasses import dataclass, asdict


@dataclass(frozen=True, slots=True)
class LoincMapping:
    """一筆健保檢驗代碼與 LOINC 碼的對照（多對多，故同一健保碼可有多列）。"""

    seq: int
    nhi_code: str       # 健保碼
    nhi_name: str       # 健保檢驗項目名稱
    hospital_name: str | None   # 醫院檢驗項目名稱
    unit: str | None            # 單位
    specimen: str | None        # 檢體種類
    loinc_code: str             # LOINC碼
    component: str | None
    property: str | None
    time: str | None
    system: str | None
    scale: str | None
    method: str | None

    @property
    def loinc_long_name(self) -> str:
        """以六軸組出 LOINC 慣用長名（缺軸略過）。"""
        parts = [self.component, self.property, self.time, self.system, self.scale, self.method]
        return ":".join(p for p in parts if p)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "LoincMapping":
        return cls(**d)
