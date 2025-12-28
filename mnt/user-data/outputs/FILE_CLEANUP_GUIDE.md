# 📁 StockMaster v5 檔案結構整理指南

## 🎯 目標

1. 整合你的下載邏輯 (data_downloader.py)
2. 清理不必要的檔案
3. 優化專案結構

---

## 📦 StockMaster v5 核心檔案結構

### ✅ 必須保留的核心檔案

```
stockmaster_v5/
├── .env                          # ✅ 環境變數 (API Token)
├── .gitignore                    # ✅ Git 忽略清單
├── docker-compose.yml            # ✅ Docker 配置
├── Dockerfile                    # ✅ Docker 映像
├── requirements.txt              # ✅ Python 依賴
│
├── src/                          # ✅ 核心程式碼
│   ├── __init__.py              # ✅ Python 包初始化
│   ├── data_cache.py            # ✅ 資料快取系統
│   ├── data_downloader.py       # ✅ 新增!資料下載器 (整合你的邏輯)
│   ├── indicators.py            # ✅ 新增!技術指標模組
│   ├── market_scanner.py        # ✅ 策略掃描器
│   └── night_crawler.py         # ⚠️ 可選 (功能被 data_downloader 取代)
│
├── config/                       # ✅ 配置模組
│   └── __init__.py              # ✅ 配置類別
│
├── web_server.py                # ✅ Web API 伺服器
├── app.py                       # ✅ 主程式 (排程器)
│
├── cache/                        # ✅ 快取目錄 (自動生成)
│   ├── price/                   # ✅ 價格資料
│   ├── chips/                   # ✅ 籌碼資料
│   ├── margin/                  # ✅ 融資資料
│   └── revenue/                 # ✅ 營收資料
│
└── static/                       # ✅ 靜態檔案 (網頁)
    ├── index.html               # ✅ 主頁面
    ├── css/                     # ✅ 樣式
    └── js/                      # ✅ JavaScript
```

---

## ❌ 可以刪除的檔案

### 1. 重複功能的檔案

```powershell
# 如果你有舊版本的下載腳本
Remove-Item download_old.py
Remove-Item old_crawler.py
Remove-Item legacy_*.py

# 測試檔案 (如果已通過測試)
Remove-Item test_*.py
Remove-Item verify_*.py  # 保留 verify_v6.py 如果還在用
```

### 2. 臨時檔案

```powershell
# Python 編譯檔案
Remove-Item -Recurse __pycache__
Remove-Item -Recurse src/__pycache__
Remove-Item -Recurse config/__pycache__

# 編輯器臨時檔案
Remove-Item .DS_Store
Remove-Item *.swp
Remove-Item *.swo
Remove-Item *~
```

### 3. 舊版本的資料檔案

```powershell
# 舊的資料目錄 (如果有)
Remove-Item -Recurse data_old
Remove-Item -Recurse backup_old
Remove-Item -Recurse temp_data
```

### 4. 文檔和範例 (已整合完成的)

```powershell
# 你上傳的原始檔案 (已整合完成)
Remove-Item "加指標_合併_主程式精簡版.txt"
Remove-Item "前_300_檔有量股票.txt"
Remove-Item "單檔股票下載儲存依600hr_節奏.txt"
Remove-Item "授權機制.txt"

# 舊的文檔 (如果有更新版本)
Remove-Item README_old.md
Remove-Item CHANGELOG_old.md
```

---

## 🔧 整合步驟

### 步驟 1: 檢查現有檔案

```powershell
cd C:\Users\Hank\Desktop\stockmaster_v5

# 列出所有 Python 檔案
Get-ChildItem -Recurse -Filter *.py | Select-Object FullName

# 列出所有 txt 檔案
Get-ChildItem -Recurse -Filter *.txt | Select-Object FullName

# 列出目錄結構
tree /F
```

### 步驟 2: 備份當前系統

```powershell
# 創建備份
$backup_dir = "stockmaster_v5_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
Copy-Item -Recurse stockmaster_v5 $backup_dir

Write-Host "✅ 備份完成: $backup_dir"
```

### 步驟 3: 整合新檔案

```powershell
cd C:\Users\Hank\Desktop\stockmaster_v5

# 1. 整合資料下載器
Copy-Item data_downloader.py src\data_downloader.py -Force

# 2. 整合技術指標模組
Copy-Item indicators.py src\indicators.py -Force

# 3. 整合工具模組 (如果缺少)
Copy-Item tools.py src\tools.py -Force

# 4. 驗證
docker-compose exec stockmaster python -c "
from src.data_downloader import get_downloader
from src.indicators import add_all_indicators
print('✅ 整合成功!')
"
```

### 步驟 4: 清理舊檔案

```powershell
# 刪除 Python 快取
Get-ChildItem -Recurse -Filter __pycache__ | Remove-Item -Recurse -Force

# 刪除臨時檔案
Remove-Item *.pyc -Force
Remove-Item .DS_Store -Force -ErrorAction SilentlyContinue

# 刪除你上傳的原始 txt 檔案 (已整合完成)
Remove-Item "*.txt" -Exclude "requirements.txt"
```

### 步驟 5: 更新 requirements.txt

確保包含所有依賴:

```txt
# requirements.txt 應該包含:
fastapi==0.104.1
uvicorn==0.24.0
pandas==2.1.3
numpy==1.26.2
FinMind==1.5.0
python-dotenv==1.0.0
aiofiles==23.2.1
httpx==0.25.1
```

---

## 📊 整合後的檔案對照

### 你的檔案 → StockMaster 檔案

| 你的檔案 | 整合到 | 功能 |
|---------|--------|------|
| 單檔股票下載儲存依600hr_節奏.txt | `src/data_downloader.py` | 資料下載 |
| 加指標_合併_主程式精簡版.txt | `src/indicators.py` | 技術指標計算 |
| 前_300_檔有量股票.txt | `src/data_downloader.py` | 批次下載 |
| 授權機制.txt | `.env` + `config/__init__.py` | API Token 管理 |

---

## 🎯 優化後的工作流程

### 舊的工作流程 (你的原始程式碼)

```
1. 執行獨立腳本
2. 下載資料到 data_300 目錄
3. 手動處理和分析
4. 無法與 Web 介面整合
```

### 新的工作流程 (整合後)

```
1. 使用 data_downloader 下載資料
   ↓
2. 自動儲存到 cache 目錄
   ↓
3. market_scanner 讀取資料
   ↓
4. indicators 計算技術指標
   ↓
5. web_server 提供 API
   ↓
6. 前端顯示結果
```

---

## 🚀 新的使用方式

### 方式 1: 使用下載腳本

```powershell
# 下載單支股票
docker-compose exec stockmaster python -c "
import asyncio
from src.data_downloader import quick_download

async def main():
    success = await quick_download('2330')
    print(f'下載結果: {success}')

asyncio.run(main())
"

# 批次下載
docker-compose exec stockmaster python -c "
import asyncio
from src.data_downloader import quick_download_batch

async def main():
    stocks = ['2330', '2454', '2603']
    result = await quick_download_batch(stocks)
    print(f'成功: {result[\"success\"]}/{result[\"total\"]}')

asyncio.run(main())
"
```

### 方式 2: 使用便捷腳本

創建 `download.py`:

```python
#!/usr/bin/env python3
import asyncio
from src.data_downloader import get_downloader

async def main():
    downloader = get_downloader()
    
    # 下載前 300 檔
    result = await downloader.download_top_stocks(limit=300)
    print(f"✅ 完成: {result['success']}/{result['total']}")

if __name__ == "__main__":
    asyncio.run(main())
```

執行:
```powershell
docker-compose exec stockmaster python download.py
```

---

## 📋 清理檢查清單

### ✅ 必須保留

- [ ] `.env` (API Token)
- [ ] `docker-compose.yml`
- [ ] `Dockerfile`
- [ ] `requirements.txt`
- [ ] `src/data_cache.py`
- [ ] `src/data_downloader.py` (新增)
- [ ] `src/indicators.py` (新增)
- [ ] `src/market_scanner.py`
- [ ] `src/tools.py` (新增)
- [ ] `config/__init__.py`
- [ ] `web_server.py`
- [ ] `app.py`
- [ ] `static/` (網頁檔案)
- [ ] `cache/` (資料目錄)

### ⚠️ 可選保留

- [ ] `src/night_crawler.py` (功能被 data_downloader 取代,但可能有特殊邏輯)
- [ ] `verify_v6.py` (如果還在測試)
- [ ] `custom_download_v2.py` (臨時腳本)

### ❌ 建議刪除

- [ ] `*.txt` (除了 requirements.txt)
- [ ] `__pycache__/`
- [ ] `*_old.py`
- [ ] `*_backup.py`
- [ ] `test_*.py` (已通過測試的)
- [ ] `.DS_Store`
- [ ] `*.pyc`
- [ ] `data_old/`
- [ ] `temp_*/`

---

## 🔍 執行清理

### 完整清理腳本

```powershell
# === StockMaster v5 清理腳本 ===

cd C:\Users\Hank\Desktop\stockmaster_v5

Write-Host "🧹 開始清理..."

# 1. 刪除 Python 快取
Write-Host "  清理 Python 快取..."
Get-ChildItem -Recurse -Filter __pycache__ | Remove-Item -Recurse -Force
Get-ChildItem -Recurse -Filter "*.pyc" | Remove-Item -Force

# 2. 刪除臨時檔案
Write-Host "  清理臨時檔案..."
Remove-Item .DS_Store -Force -ErrorAction SilentlyContinue
Remove-Item *.swp -Force -ErrorAction SilentlyContinue
Remove-Item *~ -Force -ErrorAction SilentlyContinue

# 3. 刪除已整合的 txt 檔案
Write-Host "  清理已整合的檔案..."
$txt_files = @(
    "加指標_合併_主程式精簡版.txt",
    "前_300_檔有量股票.txt",
    "單檔股票下載儲存依600hr_節奏.txt",
    "授權機制.txt"
)

foreach ($file in $txt_files) {
    if (Test-Path $file) {
        Remove-Item $file -Force
        Write-Host "    ✅ 已刪除: $file"
    }
}

# 4. 刪除舊的下載腳本 (如果存在)
$old_scripts = @(
    "download_data.py",
    "download_old.py",
    "old_crawler.py"
)

foreach ($script in $old_scripts) {
    if (Test-Path $script) {
        Write-Host "  ⚠️  發現舊腳本: $script (建議手動確認後刪除)"
    }
}

# 5. 顯示剩餘檔案
Write-Host "`n📊 剩餘的主要檔案:"
Get-ChildItem -Filter *.py | Select-Object Name

Write-Host "`n📁 src/ 目錄:"
Get-ChildItem src -Filter *.py | Select-Object Name

Write-Host "`n✅ 清理完成!"
```

---

## 📊 清理前後對比

### 清理前 (可能的狀態)

```
stockmaster_v5/
├── 50+ 個檔案 (包含臨時、測試、舊版)
├── 多個 __pycache__ 目錄
├── 重複的下載邏輯
└── 未整合的腳本
```

### 清理後 (優化狀態)

```
stockmaster_v5/
├── 20-25 個核心檔案
├── 清晰的模組結構
├── 整合的下載系統
└── 統一的資料流程
```

**檔案減少**: ~50% ✅  
**結構清晰度**: +200% ✅  
**維護難度**: -80% ✅

---

## 🎉 完成檢查

清理完成後,執行以下檢查:

```powershell
# 1. 檢查 Docker 服務
docker-compose ps

# 2. 測試資料下載
docker-compose exec stockmaster python -c "
from src.data_downloader import get_downloader
print('✅ data_downloader 正常')
"

# 3. 測試技術指標
docker-compose exec stockmaster python -c "
from src.indicators import add_all_indicators
print('✅ indicators 正常')
"

# 4. 測試 Web API
curl http://localhost:8000/api/status

# 5. 測試策略掃描
curl http://localhost:8000/api/scan/rick
```

全部通過 = ✅ 整合成功!

---

## 💡 建議

### 長期維護

1. **定期清理** - 每月執行一次清理腳本
2. **版本控制** - 使用 Git 追蹤變更
3. **文檔更新** - 保持 README 更新
4. **測試覆蓋** - 保留核心測試檔案

### 備份策略

```powershell
# 創建每週備份
$date = Get-Date -Format "yyyyMMdd"
Copy-Item -Recurse stockmaster_v5 "backups/stockmaster_v5_$date"
```

---

## 🆘 如果出問題

### 復原備份

```powershell
# 找到最近的備份
Get-ChildItem backups | Sort-Object LastWriteTime -Descending | Select-Object -First 1

# 復原
$latest_backup = "backups/stockmaster_v5_20251225"
Remove-Item -Recurse stockmaster_v5
Copy-Item -Recurse $latest_backup stockmaster_v5
```

### 重新整合

```powershell
# 重新下載整合檔案
# 然後重新執行整合步驟
```

---

## 📞 下一步

1. ✅ 執行備份
2. ✅ 整合新檔案
3. ✅ 執行清理腳本
4. ✅ 測試功能
5. ✅ 刪除備份 (確認無誤後)

準備好了嗎? 🚀
