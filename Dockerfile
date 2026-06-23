FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[web]"

# 對照資料為建置產出物，需先在本機跑 `python -m loinc_query.etl` 產生
COPY data/loinc_mapping.json ./data/loinc_mapping.json

# 套件以 pip 安裝在 site-packages，無法用相對路徑找到 /app/data，故以絕對路徑指定
ENV LOINC_DATA=/app/data/loinc_mapping.json
ENV PORT=8080
# Cloud Run 以 $PORT 注入埠號；用 shell form 讓變數展開
CMD uvicorn loinc_query.web.app:app --host 0.0.0.0 --port ${PORT}
