# ===================================================================
# StockMaster v5 自動整合和清理腳本
# ===================================================================
# 
# 功能:
# 1. 自動備份現有系統
# 2. 整合新的模組 (data_downloader, indicators, tools)
# 3. 清理不必要的檔案
# 4. 驗證整合結果
#
# 使用方式:
#   PowerShell -ExecutionPolicy Bypass -File cleanup_and_integrate.ps1
#
# ===================================================================

param(
    [switch]$DryRun = $false  # 加 -DryRun 參數只顯示不執行
)

$ErrorActionPreference = "Continue"

Write-Host "=" * 70 -ForegroundColor Cyan
Write-Host "  StockMaster v5 自動整合和清理" -ForegroundColor Cyan
Write-Host "=" * 70 -ForegroundColor Cyan

# === 檢查目錄 ===
$project_dir = "C:\Users\Hank\Desktop\stockmaster_v5"

if (-not (Test-Path $project_dir)) {
    Write-Host "❌ 找不到專案目錄: $project_dir" -ForegroundColor Red
    exit 1
}

Set-Location $project_dir
Write-Host "📁 專案目錄: $project_dir" -ForegroundColor Green

# === 步驟 1: 備份 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
Write-Host "步驟 1: 創建備份" -ForegroundColor Yellow
Write-Host "=" * 70 -ForegroundColor Yellow

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backup_dir = "..\stockmaster_v5_backup_$timestamp"

if (-not $DryRun) {
    Write-Host "📦 創建備份: $backup_dir"
    Copy-Item -Recurse -Path . -Destination $backup_dir -Exclude ".git","__pycache__","cache"
    Write-Host "✅ 備份完成" -ForegroundColor Green
} else {
    Write-Host "🔍 [DRY RUN] 將創建備份: $backup_dir" -ForegroundColor Gray
}

# === 步驟 2: 整合新檔案 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
Write-Host "步驟 2: 整合新模組" -ForegroundColor Yellow
Write-Host "=" * 70 -ForegroundColor Yellow

$new_files = @{
    "data_downloader.py" = "src\data_downloader.py"
    "indicators.py" = "src\indicators.py"
    "tools.py" = "src\tools.py"
}

foreach ($source in $new_files.Keys) {
    $dest = $new_files[$source]
    
    if (Test-Path $source) {
        if (-not $DryRun) {
            Copy-Item $source $dest -Force
            Write-Host "  ✅ $source → $dest" -ForegroundColor Green
        } else {
            Write-Host "  🔍 [DRY RUN] $source → $dest" -ForegroundColor Gray
        }
    } else {
        Write-Host "  ⚠️  找不到: $source (請先下載此檔案)" -ForegroundColor Yellow
    }
}

# === 步驟 3: 清理 Python 快取 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
Write-Host "步驟 3: 清理 Python 快取" -ForegroundColor Yellow
Write-Host "=" * 70 -ForegroundColor Yellow

$cache_dirs = Get-ChildItem -Recurse -Directory -Filter "__pycache__"
$cache_count = ($cache_dirs | Measure-Object).Count

if ($cache_count -gt 0) {
    Write-Host "  發現 $cache_count 個快取目錄"
    
    if (-not $DryRun) {
        $cache_dirs | Remove-Item -Recurse -Force
        Write-Host "  ✅ 已清理 $cache_count 個快取目錄" -ForegroundColor Green
    } else {
        Write-Host "  🔍 [DRY RUN] 將清理 $cache_count 個快取目錄" -ForegroundColor Gray
    }
} else {
    Write-Host "  ℹ️  沒有快取目錄需要清理" -ForegroundColor Cyan
}

# 清理 .pyc 檔案
$pyc_files = Get-ChildItem -Recurse -Filter "*.pyc"
$pyc_count = ($pyc_files | Measure-Object).Count

if ($pyc_count -gt 0) {
    if (-not $DryRun) {
        $pyc_files | Remove-Item -Force
        Write-Host "  ✅ 已清理 $pyc_count 個 .pyc 檔案" -ForegroundColor Green
    } else {
        Write-Host "  🔍 [DRY RUN] 將清理 $pyc_count 個 .pyc 檔案" -ForegroundColor Gray
    }
}

# === 步驟 4: 清理已整合的檔案 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
Write-Host "步驟 4: 清理已整合的檔案" -ForegroundColor Yellow
Write-Host "=" * 70 -ForegroundColor Yellow

$txt_files_to_remove = @(
    "加指標_合併_主程式精簡版.txt",
    "前_300_檔有量股票.txt",
    "單檔股票下載儲存依600hr_節奏.txt",
    "授權機制.txt"
)

foreach ($file in $txt_files_to_remove) {
    if (Test-Path $file) {
        if (-not $DryRun) {
            Remove-Item $file -Force
            Write-Host "  ✅ 已刪除: $file" -ForegroundColor Green
        } else {
            Write-Host "  🔍 [DRY RUN] 將刪除: $file" -ForegroundColor Gray
        }
    }
}

# === 步驟 5: 清理臨時檔案 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
Write-Host "步驟 5: 清理臨時檔案" -ForegroundColor Yellow
Write-Host "=" * 70 -ForegroundColor Yellow

$temp_patterns = @("*.swp", "*.swo", "*~", ".DS_Store")

foreach ($pattern in $temp_patterns) {
    $temp_files = Get-ChildItem -Recurse -Filter $pattern -ErrorAction SilentlyContinue
    $temp_count = ($temp_files | Measure-Object).Count
    
    if ($temp_count -gt 0) {
        if (-not $DryRun) {
            $temp_files | Remove-Item -Force
            Write-Host "  ✅ 已清理 $temp_count 個 $pattern 檔案" -ForegroundColor Green
        } else {
            Write-Host "  🔍 [DRY RUN] 將清理 $temp_count 個 $pattern 檔案" -ForegroundColor Gray
        }
    }
}

# === 步驟 6: 顯示剩餘檔案 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
Write-Host "步驟 6: 檔案結構檢查" -ForegroundColor Yellow
Write-Host "=" * 70 -ForegroundColor Yellow

Write-Host "`n📊 根目錄的 Python 檔案:"
Get-ChildItem -Filter "*.py" | Select-Object Name, Length | Format-Table -AutoSize

Write-Host "`n📁 src/ 目錄的檔案:"
if (Test-Path "src") {
    Get-ChildItem "src" -Filter "*.py" | Select-Object Name, Length | Format-Table -AutoSize
}

Write-Host "`n📁 config/ 目錄的檔案:"
if (Test-Path "config") {
    Get-ChildItem "config" -Filter "*.py" | Select-Object Name, Length | Format-Table -AutoSize
}

# === 步驟 7: 驗證整合 ===
if (-not $DryRun) {
    Write-Host "`n" + "=" * 70 -ForegroundColor Yellow
    Write-Host "步驟 7: 驗證整合結果" -ForegroundColor Yellow
    Write-Host "=" * 70 -ForegroundColor Yellow
    
    Write-Host "`n🧪 測試模組導入..."
    
    # 測試 data_downloader
    $test_downloader = @"
import sys
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/src')
try:
    from src.data_downloader import get_downloader
    print('✅ data_downloader')
except Exception as e:
    print(f'❌ data_downloader: {e}')
"@
    
    docker-compose exec stockmaster python -c $test_downloader
    
    # 測試 indicators
    $test_indicators = @"
import sys
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/src')
try:
    from src.indicators import add_all_indicators
    print('✅ indicators')
except Exception as e:
    print(f'❌ indicators: {e}')
"@
    
    docker-compose exec stockmaster python -c $test_indicators
    
    # 測試 tools
    $test_tools = @"
import sys
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/src')
try:
    from src.tools import notify
    print('✅ tools')
except Exception as e:
    print(f'❌ tools: {e}')
"@
    
    docker-compose exec stockmaster python -c $test_tools
}

# === 總結 ===
Write-Host "`n" + "=" * 70 -ForegroundColor Cyan
Write-Host "總結" -ForegroundColor Cyan
Write-Host "=" * 70 -ForegroundColor Cyan

if ($DryRun) {
    Write-Host "`n✅ DRY RUN 完成 - 沒有實際修改任何檔案" -ForegroundColor Yellow
    Write-Host "`n💡 執行實際清理:" -ForegroundColor Cyan
    Write-Host "   PowerShell -ExecutionPolicy Bypass -File cleanup_and_integrate.ps1" -ForegroundColor White
} else {
    Write-Host "`n✅ 整合和清理完成!" -ForegroundColor Green
    Write-Host "`n📦 備份位置: $backup_dir" -ForegroundColor Cyan
    Write-Host "`n📊 整合的模組:"
    Write-Host "   • src/data_downloader.py - 資料下載器" -ForegroundColor Green
    Write-Host "   • src/indicators.py - 技術指標" -ForegroundColor Green
    Write-Host "   • src/tools.py - 工具函數" -ForegroundColor Green
    
    Write-Host "`n🧹 清理項目:"
    Write-Host "   • Python 快取檔案" -ForegroundColor Green
    Write-Host "   • 已整合的 txt 檔案" -ForegroundColor Green
    Write-Host "   • 臨時檔案" -ForegroundColor Green
    
    Write-Host "`n🎯 下一步:"
    Write-Host "   1. 測試下載功能: docker-compose exec stockmaster python download.py" -ForegroundColor Yellow
    Write-Host "   2. 測試 Web API: curl http://localhost:8000/api/status" -ForegroundColor Yellow
    Write-Host "   3. 測試策略掃描: curl http://localhost:8000/api/scan/rick" -ForegroundColor Yellow
    
    Write-Host "`n⚠️  如果有問題可復原備份:"
    Write-Host "   Remove-Item -Recurse stockmaster_v5" -ForegroundColor Yellow
    Write-Host "   Copy-Item -Recurse $backup_dir stockmaster_v5" -ForegroundColor Yellow
}

Write-Host "`n" + "=" * 70 -ForegroundColor Cyan
Write-Host "🎉 完成!" -ForegroundColor Cyan
Write-Host "=" * 70 -ForegroundColor Cyan
