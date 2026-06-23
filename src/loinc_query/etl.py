"""將官方 Excel 對照表轉為 data/loinc_mapping.json。

執行時相依 pandas/openpyxl（pip install -e ".[etl]"），與查詢主流程脫鉤，
讓 repository 在無資料庫、無 pandas 的環境也能載入 JSON 查詢。
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import pandas as pd

# 13 欄位依官方表頭順序對應 LoincMapping 的欄位
_FIELDS = [
    "seq", "nhi_code", "nhi_name", "hospital_name", "unit", "specimen",
    "loinc_code", "component", "property", "time", "system", "scale", "method",
]


def _clean(value) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    return text or None


def _find_header_row(raw: pd.DataFrame) -> int:
    for i in range(min(8, len(raw))):
        row = [str(c) for c in raw.iloc[i].tolist()]
        if any("LOINC" in c for c in row) and any("COMPONENT" in c for c in row):
            return i
    raise ValueError("找不到表頭列（需同時含 'LOINC' 與 'COMPONENT'）")


def build(xlsx_path: Path, out_path: Path) -> dict:
    raw = pd.read_excel(xlsx_path, header=None)
    header_idx = _find_header_row(raw)
    body = raw.iloc[header_idx + 1:]

    records = []
    for _, row in body.iterrows():
        values = [_clean(row.iloc[i]) for i in range(len(_FIELDS))]
        if values[1] is None and values[6] is None:   # 健保碼與 LOINC 碼皆空 → 跳過尾端空列
            continue
        record = dict(zip(_FIELDS, values))
        record["seq"] = int(float(record["seq"])) if record["seq"] else None
        records.append(record)

    metadata = {
        "source": xlsx_path.name,
        "row_count": len(records),
        "nhi_code_count": len({r["nhi_code"] for r in records if r["nhi_code"]}),
        "loinc_code_count": len({r["loinc_code"] for r in records if r["loinc_code"]}),
    }
    payload = {"metadata": metadata, "records": records}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return metadata


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="轉換 LOINC 對照 Excel 為 JSON")
    parser.add_argument(
        "xlsx",
        nargs="?",
        default=str(next(root.glob("*LOINC*.xlsx"), "")),
        help="來源 Excel 路徑（預設自動尋找專案根目錄的 *LOINC*.xlsx）",
    )
    parser.add_argument(
        "-o", "--out",
        default=str(root / "data" / "loinc_mapping.json"),
        help="輸出 JSON 路徑",
    )
    args = parser.parse_args(argv)
    if not args.xlsx:
        parser.error("找不到來源 Excel，請以參數指定路徑")

    meta = build(Path(args.xlsx), Path(args.out))
    print(f"已輸出 {args.out}：{meta['row_count']} 列，"
          f"健保碼 {meta['nhi_code_count']} 項，LOINC {meta['loinc_code_count']} 項")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
