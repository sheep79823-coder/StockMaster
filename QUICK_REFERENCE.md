# 🎯 StockMaster v6 快速參考卡

## 📥 檔案對照表

| 下載的檔案 | 複製到 | 說明 |
|-----------|--------|------|
| market_scanner_v6.py | src/market_scanner.py | ✅ 整合版掃描器 |
| data_cache_fixed.py | src/data_cache.py | ✅ 修正版快取 |
| auto_integrate.py | auto_integrate.py | 🔧 自動整合腳本 |

## ⚡ 5 分鐘快速修復

### 步驟 1: 複製檔案
```powershell
cd C:\Users\Hank\Desktop\stockmaster_v5

# 複製 3 個核心檔案
Copy-Item market_scanner_v6.py src\market_scanner.py -Force
Copy-Item data_cache_fixed.py src\data_cache.py -Force
Copy-Item auto_integrate.py . -Force
```

### 步驟 2: 執行自動整合
```powershell
python auto_integrate.py
```

這會自動:
- ✅ 創建 config 模組
- ✅ 創建 stock_capital stub
- ✅ 檢查 .env
- ✅ 測試所有模組

### 步驟 3: 修改 docker-compose.yml

**選項 A - 分離服務 (推薦)**:

在 `docker-compose.yml` 添加:
```yaml
  # Web API 服務 (新增這個)
  stockmaster-web:
    build: .
    container_name: stockmaster-web
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./data:/app/data
      - ./stocks.txt:/app/stocks.txt
    ports:
      - "8000:8000"
    environment:
      - TZ=Asia/Taipei
    command: uvicorn web_server:app --host 0.0.0.0 --port 8000
```

**選項 B - 簡單修復**:

創建 `start.sh`:
```bash
#!/bin/bash
uvicorn web_server:app --host 0.0.0.0 --port 8000 &
python app.py
```

修改 `Dockerfile` 最後:
```dockerfile
COPY start.sh /app/
RUN chmod +x /app/start.sh
CMD ["/app/start.sh"]
```

### 步驟 4: 重啟
```powershell
docker-compose down
docker-compose up -d --build
docker-compose logs -f
```

### 步驟 5: 測試
```powershell
# 測試 API
curl http://localhost:8000/api/status

# 或瀏覽器打開
# http://localhost:8000
```

---

## 🔍 常見問題速查

### Q1: 網頁還是打不開?

```powershell
# 檢查 Web 容器
docker-compose ps

# 查看 Web 日誌
docker-compose logs stockmaster-web

# 手動啟動測試
docker-compose exec stockmaster bash
uvicorn web_server:app --host 0.0.0.0 --port 8000
```

### Q2: ModuleNotFoundError: config

```powershell
# 重新執行自動整合
python auto_integrate.py

# 手動檢查
docker-compose exec stockmaster ls -la config/
```

### Q3: 策略掃描沒結果?

```powershell
# 檢查快取
docker-compose exec stockmaster python -c "
from src.data_cache import get_cache
stats = get_cache().get_cache_stats()
print('快取:', stats)
"

# 如果快取為空,下載資料
docker-compose exec stockmaster python -c "
from src.data_cache import get_cache
cache = get_cache()
# 測試下載幾支股票
for sid in ['2330', '2454', '2603']:
    cache.get_price(sid, days=30, force_refresh=True)
"
```

---

## 📊 驗證清單

完成後確認:

- [ ] `auto_integrate.py` 全部通過 ✅
- [ ] `docker-compose ps` 顯示容器運行中
- [ ] `http://localhost:8000` 可以打開網頁
- [ ] `/api/status` 返回 online
- [ ] `/api/scan/rick` 有結果
- [ ] 網頁策略按鈕可以點擊

---

## 🚀 核心改進總結

### 1. market_scanner v6
- ✅ 完整的策略定義 (7 種策略)
- ✅ 只處理個股 (排除 ETF/權證)
- ✅ 優先使用 combined 資料
- ✅ 智能資料合併
- ✅ Web API 友好

### 2. data_cache 修正
- ✅ 修正 config import 路徑
- ✅ 多種方式取得 Token
- ✅ 容錯處理更完善

### 3. 整合特性
- ✅ 本地快取優先
- ✅ 自動股票篩選
- ✅ 支援批次 API
- ✅ 完整錯誤處理

---

## 💡 最重要的事

1. **先確保 v5 能運行** - 不要急著升級
2. **執行 auto_integrate.py** - 自動修復大部分問題
3. **分離 Web 服務** - 確保 API 獨立啟動
4. **檢查日誌** - 所有問題都在日誌裡

---

## 📞 需要幫助?

提供以下資訊:

```powershell
# 1. 自動整合結果
python auto_integrate.py

# 2. 容器狀態
docker-compose ps

# 3. 日誌
docker-compose logs --tail=50

# 4. 模組測試
docker-compose exec stockmaster python -c "
from config import config
from src.data_cache import get_cache
from src.market_scanner import MarketScanner
print('所有模組載入成功')
"
```

把這些輸出給我,我會精準診斷問題! 🎯
