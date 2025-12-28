# StockMaster v5.0 Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 複製依賴檔案
COPY requirements.txt .

# 安裝依賴
RUN pip install --no-cache-dir -r requirements.txt

# 複製程式碼
COPY . .

# 建立資料目錄
RUN mkdir -p /app/data/cache/combined /app/data/cache/revenue

# 埠
EXPOSE 8080

# 啟動
CMD ["python", "app.py"]
