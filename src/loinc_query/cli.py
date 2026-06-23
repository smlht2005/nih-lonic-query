from __future__ import annotations

import argparse
import json

from .models import LoincMapping
from .repository import MappingRepository


def _fmt(r: LoincMapping) -> str:
    return (f"{r.nhi_code}  {r.nhi_name or '-'}  →  "
            f"LOINC {r.loinc_code}  [{r.loinc_long_name}]  檢體:{r.specimen or '-'}")


def _emit(rows: list[LoincMapping], as_json: bool) -> None:
    if as_json:
        print(json.dumps([r.to_dict() for r in rows], ensure_ascii=False, indent=2))
    elif not rows:
        print("（無對應結果）")
    else:
        for r in rows:
            print(_fmt(r))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="loinc-query", description="健保檢驗代碼 ↔ LOINC 查詢")
    parser.add_argument("--data", help="指定 loinc_mapping.json 路徑")
    parser.add_argument("--json", action="store_true", help="以 JSON 輸出")
    sub = parser.add_subparsers(dest="command", required=True)

    p_nhi = sub.add_parser("nhi", help="以健保碼查 LOINC")
    p_nhi.add_argument("code")

    p_loinc = sub.add_parser("loinc", help="以 LOINC 碼查健保項目")
    p_loinc.add_argument("code")

    p_search = sub.add_parser("search", help="以名稱/COMPONENT 關鍵字搜尋")
    p_search.add_argument("keyword")
    p_search.add_argument("-n", "--limit", type=int, default=50)

    sub.add_parser("stats", help="顯示資料統計")

    args = parser.parse_args(argv)
    repo = MappingRepository.load(args.data)

    if args.command == "nhi":
        _emit(repo.by_nhi(args.code), args.json)
    elif args.command == "loinc":
        _emit(repo.by_loinc(args.code), args.json)
    elif args.command == "search":
        _emit(repo.search(args.keyword, args.limit), args.json)
    elif args.command == "stats":
        print(json.dumps(repo.stats(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
