# loinc-query

台灣**健保檢驗代碼 ↔ LOINC 編碼**雙向對照查詢工具。

資料來源為官方對照表《全國醫事檢驗 LOINC 編碼對照表》（台灣醫事檢驗學會，2026/5/20），
共約 5,149 列、健保代碼約 750 項、LOINC 碼約 5,050 項（唯一）。

## 架構

```
                                                           ┌─▶ CLI / 函式庫
*LOINC*.xlsx ──(etl)──▶ data/loinc_mapping.json ──(load)──▶ MappingRepository
                                                           └─▶ LINE webhook (FastAPI) ──▶ Cloud Run
```

- **執行時零相依**：查詢只讀 JSON，全資料載入記憶體建索引（健保碼、LOINC 碼）。
- **ETL 與查詢脫鉤**：只有轉檔步驟需要 `pandas`/`openpyxl`；LINE webhook 另需 `[web]` extra。

## 安裝

```powershell
python -m pip install -e ".[etl,dev]"   # etl=轉檔相依, dev=pytest
```

## 產生資料（首次必跑）

```powershell
python -m loinc_query.etl               # 自動尋找根目錄 *LOINC*.xlsx → data/loinc_mapping.json
```

## 使用

```powershell
loinc-query nhi 06001C        # 以健保碼查 LOINC
loinc-query loinc 2750-8      # 以 LOINC 碼反查健保項目
loinc-query search glucose    # 名稱 / COMPONENT 關鍵字搜尋
loinc-query stats             # 資料統計
loinc-query nhi 06001C --json # JSON 輸出
```

函式庫用法：

```python
from loinc_query import MappingRepository
repo = MappingRepository.load()
for m in repo.by_nhi("06001C"):
    print(m.loinc_code, m.loinc_long_name)
```

## 測試

```powershell
python -m pytest -q
```

---

## LINE Bot Webhook

讓使用者在 LINE 傳健保碼 / LOINC 碼 / 關鍵字，bot 即回覆對照結果。

### 本機啟動

```powershell
python -m pip install -e ".[web,dev]"   # 安裝 FastAPI / uvicorn
# 設定 LINE 憑證（本機測試可用 DRY_RUN）
$env:LINE_CHANNEL_SECRET="test-secret"
$env:LINE_CHANNEL_ACCESS_TOKEN="test-token"
$env:LINE_DRY_RUN="1"                    # =1 時 reply 只記錄日誌、不真的呼叫 LINE
python -m uvicorn loinc_query.web.app:app --host 127.0.0.1 --port 8099 --reload
```

### 端點

| 端點 | 用途 | 需簽章 |
|------|------|--------|
| `GET /` | healthcheck（回統計） | ❌ |
| `GET /query?q=06001C` | 開發/測試用，直接回傳 `build_messages` 的 JSON | ❌ |
| `POST /callback` | 正式 LINE webhook | ✅ `X-Line-Signature` |

輸入路由：`06001C` 之類 → 健保碼查詢；`2750-8` 之類 → LOINC 反查；其餘 → 名稱/COMPONENT 關鍵字搜尋。

### 以 Postman 測 `/callback`

LINE 規定 `X-Line-Signature = base64(HMAC-SHA256(channel_secret, 原始 body))`，
不能只貼假 header，須用 Pre-request Script 即時算簽章。

1. **POST** `http://127.0.0.1:8099/callback`
2. **Body** → raw → JSON：
   ```json
   {"events":[{"type":"message","replyToken":"test-reply-token","message":{"type":"text","text":"06001C"}}]}
   ```
3. **Headers**：`Content-Type: application/json`、`X-Line-Signature: {{lineSig}}`
4. **Pre-request Script**（`CryptoJS` 為 Postman 內建）：
   ```javascript
   const secret = "test-secret";              // = 伺服器的 LINE_CHANNEL_SECRET
   const body = pm.request.body.raw;
   const sig = CryptoJS.HmacSHA256(body, secret).toString(CryptoJS.enc.Base64);
   pm.collectionVariables.set("lineSig", sig);
   ```
5. **Send** → 回 `200 OK`；查詢結果不在 HTTP 回應裡，而是印在伺服器日誌
   （`DRY_RUN` 模式）：`[DRY_RUN] reply ... messages:[{"type":"text","text":"健保碼 06001C 對應：..."}]`

> 地雷：body 內**勿含 Postman 變數** `{{...}}`，否則 script 取到的字串與實際送出不一致 →
> 簽章對不上 → `400 invalid signature`。改 body 後 script 會自動重算。
>
> 想直接在 Postman 看查詢結果而不算簽章，改用 `GET /query?q=06001C` 最方便。

---

## 部署到 Google Cloud Run

```powershell
python -m loinc_query.etl                       # 1. 確保 data/loinc_mapping.json 最新（會烘進映像檔）

# 2. 將 LINE 憑證存入 Secret Manager（首次）
echo -n "真實的_channel_secret" | gcloud secrets create line-secret --data-file=-
echo -n "真實的_access_token"   | gcloud secrets create line-token  --data-file=-

# 3. 由原始碼建置部署
gcloud run deploy loinc-query-bot `
  --source . --region asia-east1 --allow-unauthenticated `
  --set-secrets LINE_CHANNEL_SECRET=line-secret:latest,LINE_CHANNEL_ACCESS_TOKEN=line-token:latest
```

4. 取得服務網址 `https://loinc-query-bot-xxxx.asia-east1.run.app`
5. LINE Developers console → Messaging API → Webhook URL 填 `.../callback`、
   開啟「Use webhook」、關閉自動回覆 → 按 **Verify**
   （建立 channel、取得憑證、注入 Secret Manager 的完整步驟見
   [`docs/line-messaging-api-setup.md`](docs/line-messaging-api-setup.md)）

> Channel Secret / Access Token 來自 LINE Developers 的 Messaging API channel。
> Cloud Run scale-to-zero，冷啟動會載入 JSON（資料小，毫秒級）。
