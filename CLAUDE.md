# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 專案目的

台灣**健保檢驗代碼 ↔ LOINC 編碼**雙向對照查詢工具（Python CLI + 函式庫 + LINE bot）。
資料源自官方《全國醫事檢驗 LOINC 編碼對照表》Excel（台灣醫事檢驗學會），約 5,149 列、
健保碼 ~750 項、LOINC 碼 ~5,050 項唯一值，屬**多對多**關係（同一健保碼可對多個 LOINC，反之亦然）。
對外服務以 LINE Messaging API webhook 形式部署於 Google Cloud Run。

## 常用指令

```powershell
python -m pip install -e ".[etl,web,dev]"   # 安裝（etl=轉檔, web=FastAPI, dev=pytest+httpx）
python -m loinc_query.etl                   # ETL：Excel → data/loinc_mapping.json（首次或來源更新時跑）
python -m pytest -q                         # 全部測試
python -m pytest tests/test_repository.py::test_by_nhi_returns_all_loinc_for_code  # 單一測試
loinc-query nhi|loinc|search|stats ...      # CLI 查詢
# LINE webhook 本機（DRY_RUN 不外呼 LINE，回覆印日誌）
$env:LINE_CHANNEL_SECRET="test-secret"; $env:LINE_DRY_RUN="1"
python -m uvicorn loinc_query.web.app:app --port 8099 --reload
```

## 架構

資料管線：`*LOINC*.xlsx → (etl.py) → data/loinc_mapping.json → (repository.load) → 記憶體索引`
對外管道共用同一個 `repository`：CLI（`cli.py`）與 LINE webhook（`web/app.py` + `line/`）。

- `src/loinc_query/etl.py`：唯一相依 pandas/openpyxl 之處。靠 `_find_header_row()`
  偵測表頭列（找同時含 `LOINC` 與 `COMPONENT` 的列），再以 **13 欄固定位置** `_FIELDS`
  對應到模型欄位 → 輸出 `{metadata, records}` 的 UTF-8 JSON。
- `src/loinc_query/repository.py`：執行時**零外部相依**，純讀 JSON。載入後於記憶體
  建 `_by_nhi` / `_by_loinc` 兩個索引（key 一律 `.upper()` 正規化）。
- `src/loinc_query/models.py`：`LoincMapping`（frozen dataclass）。`loinc_long_name`
  以六軸 COMPONENT/PROPERTY/TIME/SYSTEM/SCALE/METHOD 組 LOINC 慣用長名。
- `src/loinc_query/cli.py`：argparse 子指令 `nhi` / `loinc` / `search` / `stats`，`--json` 切換輸出。
- `src/loinc_query/line/`：webhook 共用核心（與部署方式無關）。`signature.py` 驗
  `X-Line-Signature`（stdlib HMAC，`hmac.compare_digest`）；`handler.build_messages()`
  以 regex 路由輸入（`^\d{5}[A-Za-z]$`→健保碼、`^\d{1,7}-\d$`→LOINC、其餘→search）並組 LINE text；
  `client.reply()` 以 stdlib urllib 呼叫 Reply API，`LINE_DRY_RUN=1` 時只記錄不外呼。
- `src/loinc_query/web/app.py`：FastAPI。模組載入時 `MappingRepository.load()` 常駐。
  `GET /` healthcheck、`GET /query?q=` 免簽章 debug 查詢、`POST /callback` 正式 webhook
  （**先 `await request.body()` 取 raw bytes 再驗章**，再 `asyncio.to_thread` 非阻塞回覆）。

## 關鍵約定與陷阱

- **ETL 與查詢刻意分離**：執行時不依賴 pandas，讓 repository 在無資料庫、無 pandas 環境也能跑。
  新增查詢功能請放 `repository.py`，勿在其中引入重量級相依。
- `data/loinc_mapping.json` 為**產出物**，由 ETL 生成；改了 Excel 或 `_FIELDS` 後須重跑 ETL。
- Excel 欄位**靠位置而非欄名**對應（官方表頭含合併儲存格、空白欄名）。若官方表格欄序調整，
  需同步更新 `etl.py` 的 `_FIELDS`。
- 索引查詢一律大小寫不敏感；`search` 涵蓋健保/醫院項目名稱與 COMPONENT 的子字串比對。
- **Windows console 顯示中文會出現 mojibake**，但 JSON 與檔案內容皆為正確 UTF-8（勿據終端輸出誤判資料毀損）。
- 原始 Excel 檔名含中文與全形括號，ETL 預設以 `*LOINC*.xlsx` glob 自動尋找，避免硬編路徑。
- LINE 簽章**必須以原始 body bytes 計算**，故 `/callback` 要先 `await request.body()` 再驗章，
  不可先 `await request.json()`（會改變位元組）。
- `data/loinc_mapping.json` **烘進 Docker 映像檔**（`Dockerfile` COPY），部署前須先跑 ETL；
  `.gcloudignore` 排除 `.xlsx` 但**不可排除** `data/`。
- Cloud Run 以 `$PORT` 注入埠號，`Dockerfile` 用 shell-form `CMD` 讓變數展開。
- LINE 憑證走環境變數（`LINE_CHANNEL_SECRET` / `LINE_CHANNEL_ACCESS_TOKEN`），
  Cloud Run 以 Secret Manager `--set-secrets` 注入；本機測試用 `LINE_DRY_RUN=1`。
