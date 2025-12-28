# 🚀 StockMaster v6 完整整合部署指南

## 📦 檔案清單

以下是需要更新/添加的檔案:

```
stockmaster_v5/
├── docker-compose.yml          # ✅ 已修正
├── web_server.py               # ✅ 已修正
├── src/
│   ├── market_scanner.py       # 🆕 整合版 (market_scanner_v6.py)
│   ├── data_cache.py           # ✅ 已修正 (data_cache_fixed.py)
│   ├── night_crawler.py        # ✅ 已優化
│   └── stock_capital.py        # ⚠️ 需要檢查/創建
├── config/
│   └── __init__.py             # ⚠️ 需要檢查/創建
└── .env                        # ⚠️ 需要檢查
```

---

## 🎯 完整部署步驟

### 步驟 1: 備份現有系統
```powershell
cd C:\Users\Hank\Desktop

# 備份
Copy-Item -Recurse stockmaster_v5 stockmaster_v5_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')
```

---

### 步驟 2: 更新核心檔案

#### 2.1 更新 src/market_scanner.py
```powershell
# 將 market_scanner_v6.py 重新命名並複製
Copy-Item market_scanner_v6.py stockmaster_v5\src\market_scanner.py -Force
```

#### 2.2 更新 src/data_cache.py
```powershell
# 將 data_cache_fixed.py 重新命名並複製
Copy-Item data_cache_fixed.py stockmaster_v5\src\data_cache.py -Force
```

#### 2.3 檢查/創建 config 模組
```powershell
# 創建 config 目錄
New-Item -ItemType Directory -Force -Path stockmaster_v5\config

# 創建 config/__init__.py
@"
import os

class Config:
    FINMIND_TOKEN = os.getenv('FINMIND_TOKEN', '')
    TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')

config = Config()
"@ | Out-File -FilePath stockmaster_v5\config\__init__.py -Encoding UTF8
```

#### 2.4 檢查/創建 stock_capital.py stub
```powershell
# 如果不存在,創建簡化版
$stockCapitalPath = "stockmaster_v5\src\stock_capital.py"

if (-not (Test-Path $stockCapitalPath)) {
    @"
def get_capital_info(stock_id: str):
    return {
        'stock_name': stock_id,
        'industry_category': '其他',
        'type': '上市',
        'capital': 0
    }

def get_tdcc_concentration(stock_id: str):
    return {'concentration': 0}

def get_capital_manager():
    class Manager:
        def get_stock_info(self, sid): return get_capital_info(sid)
        def _init_static_data(self): pass
        static_data = {}
    return Manager()

def get_tdcc_manager():
    class Manager:
        def batch_update(self, s, d=1): return []
    return Manager()

def refresh_capital_data():
    return 0
"@ | Out-File -FilePath $stockCapitalPath -Encoding UTF8
}
```

---

### 步驟 3: 檢查 .env 配置

```powershell
# 查看 .env
Get-Content stockmaster_v5\.env

# 確保包含:
# FINMIND_TOKEN=你的token
# TELEGRAM_TOKEN=你的token
# TELEGRAM_CHAT_ID=你的chatid
```

如果缺少,手動編輯:
```powershell
notepad stockmaster_v5\.env
```

---

### 步驟 4: 修改啟動方式

#### 方案 A: 修改 docker-compose.yml (推薦)

編輯 `docker-compose.yml`,添加 Web 服務:

```yaml
version: '3.8'  # 可以保留或移除

services:
  # 主服務 (排程器 + Bot)
  stockmaster:
    build: .
    container_name: stockmaster
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./data:/app/data
      - ./stocks.txt:/app/stocks.txt
    environment:
      - TZ=Asia/Taipei
    command: python app.py

  # Web API 服務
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
    depends_on:
      - stockmaster
```

#### 方案 B: 創建啟動腳本

創建 `start.sh`:
```bash
#!/bin/bash
set -e

echo "🚀 啟動 StockMaster v6..."

# 啟動 Web API (背景)
echo "📡 啟動 Web API..."
uvicorn web_server:app --host 0.0.0.0 --port 8000 &

# 等待 Web API 啟動
sleep 3

# 啟動主程式
echo "🤖 啟動排程器..."
python app.py
```

修改 `Dockerfile` 最後一行:
```dockerfile
COPY start.sh /app/
RUN chmod +x /app/start.sh
CMD ["/app/start.sh"]
```

---

### 步驟 5: 重新啟動系統

```powershell
cd stockmaster_v5

# 停止舊服務
docker-compose down

# 清除映像 (確保使用新代碼)
docker-compose build --no-cache

# 啟動服務
docker-compose up -d

# 等待啟動
Start-Sleep -Seconds 15

# 查看日誌
docker-compose logs -f
```

---

### 步驟 6: 驗證部署

#### 6.1 檢查容器狀態
```powershell
docker-compose ps

# 應該看到:
# stockmaster      Up
# stockmaster-web  Up (如果使用方案 A)
```

#### 6.2 測試 Web API
```powershell
# 測試健康檢查
curl http://localhost:8000/api/status

# 或在 PowerShell
Invoke-WebRequest http://localhost:8000/api/status

# 或在瀏覽器打開
# http://localhost:8000
```

預期回應:
```json
{
  "status": "online",
  "version": "5.0",
  "cache_stats": { ... }
}
```

#### 6.3 測試策略掃描
```powershell
# 測試 Rick 策略
curl http://localhost:8000/api/scan/rick

# 測試投信成本策略
curl http://localhost:8000/api/scan/it_cost

# 測試籌碼集中策略
curl http://localhost:8000/api/scan/chip
```

#### 6.4 測試 market_scanner
```powershell
# 在容器內測試
docker-compose exec stockmaster python -c "
from src.market_scanner import MarketScanner, StrategyType

scanner = MarketScanner()
stocks = scanner.get_all_cached_stocks()
print(f'快取股票: {len(stocks)} 支')

results = scanner.scan(StrategyType.RICK, limit=5)
print(f'Rick 策略結果: {results}')
"
```

---

## 🔍 問題排查

### 問題 1: Web API 無法啟動

**檢查日誌**:
```powershell
docker-compose logs stockmaster-web | Select-String "error\|Error\|ERROR"
```

**常見原因**:
- 端口 8000 被佔用
- 缺少依賴套件
- config 模組問題

**解決**:
```powershell
# 測試端口
netstat -ano | findstr :8000

# 進入容器檢查
docker-compose exec stockmaster-web bash
python -c "from config import config; print('OK')"
python -c "from src.market_scanner import MarketScanner; print('OK')"
```

---

### 問題 2: ModuleNotFoundError

**檢查模組**:
```powershell
docker-compose exec stockmaster python -c "
import sys
print('Python 路徑:', sys.path)

try:
    from config import config
    print('✅ config')
except Exception as e:
    print('❌ config:', e)

try:
    from src.data_cache import get_cache
    print('✅ data_cache')
except Exception as e:
    print('❌ data_cache:', e)

try:
    from src.market_scanner import MarketScanner
    print('✅ market_scanner')
except Exception as e:
    print('❌ market_scanner:', e)
"
```

---

### 問題 3: 策略掃描返回空結果

**原因**: 可能沒有快取資料

**解決**:
```powershell
# 檢查快取
docker-compose exec stockmaster python -c "
from src.data_cache import get_cache
cache = get_cache()
stats = cache.get_cache_stats()
print('快取統計:', stats)
"

# 如果快取為空,執行下載
docker-compose exec stockmaster python -c "
from src.night_crawler import get_night_crawler
crawler = get_night_crawler()
# 只下載少量測試
"
```

---

## ✅ 部署完成檢查清單

部署完成後,確認以下項目:

- [ ] 容器正常運行 (`docker-compose ps`)
- [ ] Web API 可訪問 (http://localhost:8000)
- [ ] API 返回狀態正常 (`/api/status`)
- [ ] 策略掃描有結果 (`/api/scan/rick`)
- [ ] 網頁可以正常顯示 (http://localhost:8000)
- [ ] 排程器正常運行 (查看日誌)
- [ ] 沒有錯誤日誌

---

## 📊 測試腳本

創建 `test_integration.py` 測試整合:

```python
#!/usr/bin/env python3
"""測試 v6 整合"""

def test_all():
    print("="*60)
    print("StockMaster v6 整合測試")
    print("="*60)
    
    # 1. 測試 config
    print("\n1. 測試 config...")
    try:
        from config import config
        print("  ✅ config 載入成功")
    except Exception as e:
        print(f"  ❌ config 失敗: {e}")
        return False
    
    # 2. 測試 data_cache
    print("\n2. 測試 data_cache...")
    try:
        from src.data_cache import get_cache
        cache = get_cache()
        stocks = cache.get_stock_list()
        print(f"  ✅ data_cache 成功 ({len(stocks)} 支股票)")
    except Exception as e:
        print(f"  ❌ data_cache 失敗: {e}")
        return False
    
    # 3. 測試 market_scanner
    print("\n3. 測試 market_scanner...")
    try:
        from src.market_scanner import MarketScanner, StrategyType
        scanner = MarketScanner()
        results = scanner.scan(StrategyType.RICK, limit=5)
        print(f"  ✅ market_scanner 成功 ({len(results)} 個結果)")
    except Exception as e:
        print(f"  ❌ market_scanner 失敗: {e}")
        return False
    
    # 4. 測試 Web API (需要運行中)
    print("\n4. 測試 Web API...")
    try:
        import requests
        resp = requests.get("http://localhost:8000/api/status", timeout=5)
        if resp.status_code == 200:
            print(f"  ✅ Web API 運行中")
        else:
            print(f"  ⚠️ Web API 回應異常: {resp.status_code}")
    except Exception as e:
        print(f"  ❌ Web API 無法連線: {e}")
    
    print("\n" + "="*60)
    print("✅ 整合測試完成!")
    return True

if __name__ == "__main__":
    test_all()
```

執行測試:
```powershell
docker-compose exec stockmaster python test_integration.py
```

---

## 🎉 完成!

如果所有測試都通過,你的 StockMaster v6 就完整整合成功了!

**可以開始使用**:
- 📊 Web 介面: http://localhost:8000
- 🔍 策略掃描: 點擊各策略按鈕
- 📈 個股分析: 查看關注清單

**下一步**:
1. 執行完整資料下載: `docker-compose exec stockmaster python app.py night_full`
2. 監控系統運行: `docker-compose logs -f`
3. 定期檢查快取: `docker-compose exec stockmaster python app.py cache`

有任何問題,查看日誌或執行測試腳本診斷! 🚀
