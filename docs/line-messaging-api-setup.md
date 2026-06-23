# LINE Messaging API Channel 設定指南

建立 LINE Messaging API channel、取得憑證，並接上部署於 Cloud Run 的 webhook。

- 部署服務網址：`https://loinc-query-bot-441535054378.asia-east1.run.app`
- Webhook 端點：`https://loinc-query-bot-441535054378.asia-east1.run.app/callback`

---

## A. 建立 Channel

1. 用 LINE 帳號登入 **LINE Developers Console**：<https://developers.line.biz/console/>
2. **建立 Provider**（若還沒有）：**Create** → 輸入名稱（例如 `TMHTC`）→ Create。
   > Provider＝開發者/組織的容器，一個 Provider 下可放多個 channel。
3. 在該 Provider 下 **Create a new channel** → 選 **Messaging API**。
4. 填寫：
   - **Channel name**：例如 `健保LOINC查詢`（會顯示為 bot 名稱）
   - **Channel description**：簡述
   - **Category / Subcategory**：選最接近（例如 醫療/健康）
   - 地區選 **Taiwan**，勾同意條款 → **Create**

## B. 取得兩把憑證

5. **Channel Secret**：channel → **Basic settings** 分頁 → **Channel secret**（32 字元）。
   對應環境變數 `LINE_CHANNEL_SECRET`。
6. **Channel Access Token**：**Messaging API** 分頁 → 最下方
   **Channel access token (long-lived)** → **Issue**。
   對應環境變數 `LINE_CHANNEL_ACCESS_TOKEN`。

## C. 設定 Webhook

7. **Messaging API** 分頁：
   - **Webhook URL** 填：
     ```
     https://loinc-query-bot-441535054378.asia-east1.run.app/callback
     ```
   - **Use webhook** → **開啟（ON）**
   - ⚠️ 先別按 **Verify**——須等憑證注入 Cloud Run 後才驗得過（否則簽章不符回 400）。

## D. 關閉自動回覆（重要）

8. **LINE Official Account features** → 進 **LINE Official Account Manager**：
   - **自動回應訊息(Auto-reply messages)** → **停用**
   - **加入好友的歡迎訊息(Greeting messages)** → 停用或自訂
   > 不關掉的話，LINE 內建自動回覆會蓋掉 webhook 的回應。

## E. 加好友測試

9. **Messaging API** 分頁的 **QR code**，用手機 LINE 掃描加入。

---

## F. 把憑證注入 Cloud Run（取得 B 的兩個值後）

```powershell
# 1. 存入 Secret Manager（首次建立；之後更新用 versions add）
echo -n "你的_channel_secret" | gcloud secrets create line-secret --data-file=- --project gen-lang-client-0567547134
echo -n "你的_access_token"   | gcloud secrets create line-token  --data-file=- --project gen-lang-client-0567547134

# 2. 授權 Cloud Run 服務帳號讀取 secret（專案號 441535054378）
gcloud projects add-iam-policy-binding gen-lang-client-0567547134 `
  --member="serviceAccount:441535054378-compute@developer.gserviceaccount.com" `
  --role="roles/secretmanager.secretAccessor"

# 3. 注入到既有服務（不需重建映像，約 30 秒）
gcloud run services update loinc-query-bot --region asia-east1 --project gen-lang-client-0567547134 `
  --set-secrets LINE_CHANNEL_SECRET=line-secret:latest,LINE_CHANNEL_ACCESS_TOKEN=line-token:latest
```

4. 回 LINE console **Messaging API** 分頁按 **Verify** → 應顯示 Success。
5. 手機傳「06001C」「2750-8」「glucose」實測。

---

## 安全提醒

- Access token 等同 bot 密碼，**僅存於 Secret Manager，勿寫進 repo / 公開頻道**。
- 不慎外洩 → Messaging API 分頁按 **Reissue** 重發，並更新 Secret Manager：
  ```powershell
  echo -n "新的_token" | gcloud secrets versions add line-token --data-file=- --project gen-lang-client-0567547134
  gcloud run services update loinc-query-bot --region asia-east1 --project gen-lang-client-0567547134 `
    --set-secrets LINE_CHANNEL_ACCESS_TOKEN=line-token:latest
  ```
