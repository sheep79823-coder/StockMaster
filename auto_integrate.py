#!/usr/bin/env python3
"""
StockMaster v6 自動整合腳本

功能:
1. 檢查必要檔案和模組
2. 自動創建缺失的配置
3. 驗證整合狀態
4. 提供修復建議

使用方式:
    python auto_integrate.py
"""
import os
import sys
from pathlib import Path

def banner():
    print("="*70)
    print(" "*20 + "StockMaster v6 自動整合")
    print("="*70)

def check_file(filepath: str, description: str) -> bool:
    """檢查檔案是否存在"""
    path = Path(filepath)
    exists = path.exists()
    status = "✅" if exists else "❌"
    print(f"{status} {description}: {filepath}")
    return exists

def create_config_module():
    """創建 config 模組"""
    print("\n🔧 創建 config 模組...")
    
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    
    config_file = config_dir / "__init__.py"
    
    if config_file.exists():
        print("  ⏭️  config/__init__.py 已存在,跳過")
        return True
    
    content = '''"""
StockMaster Configuration Module
"""
import os

class Config:
    """配置類別"""
    FINMIND_TOKEN = os.getenv('FINMIND_TOKEN', '')
    TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
    
    # 快取設定
    CACHE_DIR = os.getenv('CACHE_DIR', 'data/cache')
    
    # API 設定
    API_RATE_LIMIT = 600  # FinMind 每小時限制
    API_REQUEST_DELAY = 0.1  # 請求間隔(秒)

config = Config()
'''
    
    with open(config_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("  ✅ 已創建 config/__init__.py")
    return True

def create_stock_capital_stub():
    """創建 stock_capital stub"""
    print("\n🔧 創建 stock_capital 模組...")
    
    src_dir = Path("src")
    src_dir.mkdir(exist_ok=True)
    
    stock_capital_file = src_dir / "stock_capital.py"
    
    if stock_capital_file.exists():
        print("  ⏭️  src/stock_capital.py 已存在,跳過")
        return True
    
    content = '''"""
Stock Capital Module - Stub Version
"""

def get_capital_info(stock_id: str):
    """取得股本資訊"""
    return {
        'stock_name': stock_id,
        'industry_category': '其他',
        'type': '上市',
        'capital': 0
    }

def get_tdcc_concentration(stock_id: str):
    """取得籌碼集中度"""
    return {
        'concentration': 0,
        'top10_percent': 0,
        'top20_percent': 0
    }

def get_capital_manager():
    """取得股本管理器"""
    class StubCapitalManager:
        def __init__(self):
            self.static_data = {}
        
        def get_stock_info(self, stock_id):
            return get_capital_info(stock_id)
        
        def _init_static_data(self):
            pass
    
    return StubCapitalManager()

def get_tdcc_manager():
    """取得 TDCC 管理器"""
    class StubTDCCManager:
        def batch_update(self, stock_ids, delay=1.0):
            return []
    
    return StubTDCCManager()

def refresh_capital_data():
    """更新股本資料"""
    return 0
'''
    
    with open(stock_capital_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("  ✅ 已創建 src/stock_capital.py (stub)")
    return True

def check_env_file():
    """檢查 .env 檔案"""
    print("\n🔧 檢查 .env 配置...")
    
    env_file = Path(".env")
    
    if not env_file.exists():
        print("  ⚠️  .env 不存在,創建範本...")
        
        content = '''# StockMaster 環境變數
FINMIND_TOKEN=your_finmind_token_here
TELEGRAM_TOKEN=your_telegram_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# 快取目錄
CACHE_DIR=data/cache
'''
        
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("  ✅ 已創建 .env 範本")
        print("  ⚠️  請編輯 .env 填入正確的 Token!")
        return False
    
    # 檢查必要的環境變數
    with open(env_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    required_vars = ['FINMIND_TOKEN', 'TELEGRAM_TOKEN', 'TELEGRAM_CHAT_ID']
    missing_vars = []
    
    for var in required_vars:
        if var not in content or f'{var}=your_' in content:
            missing_vars.append(var)
    
    if missing_vars:
        print(f"  ⚠️  以下環境變數需要設定: {', '.join(missing_vars)}")
        return False
    
    print("  ✅ .env 配置完整")
    return True

def test_imports():
    """測試模組導入"""
    print("\n🧪 測試模組導入...")
    
    results = {}
    
    # 測試 config
    try:
        from config import config
        results['config'] = True
        print("  ✅ config 模組")
    except Exception as e:
        results['config'] = False
        print(f"  ❌ config 模組: {e}")
    
    # 測試 data_cache
    try:
        from src.data_cache import get_cache
        results['data_cache'] = True
        print("  ✅ data_cache 模組")
    except Exception as e:
        results['data_cache'] = False
        print(f"  ❌ data_cache 模組: {e}")
    
    # 測試 market_scanner
    try:
        from src.market_scanner import MarketScanner, StrategyType
        results['market_scanner'] = True
        print("  ✅ market_scanner 模組")
    except Exception as e:
        results['market_scanner'] = False
        print(f"  ❌ market_scanner 模組: {e}")
    
    # 測試 stock_capital
    try:
        from src.stock_capital import get_capital_info
        results['stock_capital'] = True
        print("  ✅ stock_capital 模組")
    except Exception as e:
        results['stock_capital'] = False
        print(f"  ❌ stock_capital 模組: {e}")
    
    return all(results.values())

def check_packages():
    """檢查必要的 Python 套件"""
    print("\n📦 檢查 Python 套件...")
    
    required_packages = [
        ('pandas', 'pandas'),
        ('numpy', 'numpy'),
        ('FinMind', 'FinMind'),
        ('fastapi', 'FastAPI'),
        ('uvicorn', 'Uvicorn'),
    ]
    
    missing = []
    
    for package, display_name in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {display_name}")
        except ImportError:
            print(f"  ❌ {display_name}")
            missing.append(display_name)
    
    if missing:
        print(f"\n  ⚠️  缺少套件: {', '.join(missing)}")
        print(f"  提示: pip install {' '.join(missing)}")
        return False
    
    return True

def main():
    """主函數"""
    banner()
    
    print("\n📋 步驟 1: 檢查核心檔案")
    print("-" * 70)
    
    files_to_check = [
        ('docker-compose.yml', 'Docker Compose 配置'),
        ('web_server.py', 'Web API 伺服器'),
        ('src/market_scanner.py', 'Market Scanner'),
        ('src/data_cache.py', 'Data Cache'),
    ]
    
    for filepath, desc in files_to_check:
        check_file(filepath, desc)
    
    print("\n📋 步驟 2: 創建必要模組")
    print("-" * 70)
    
    create_config_module()
    create_stock_capital_stub()
    env_ok = check_env_file()
    
    print("\n📋 步驟 3: 檢查 Python 套件")
    print("-" * 70)
    
    packages_ok = check_packages()
    
    print("\n📋 步驟 4: 測試模組導入")
    print("-" * 70)
    
    imports_ok = test_imports()
    
    # 總結
    print("\n" + "="*70)
    print("整合結果總結")
    print("="*70)
    
    all_ok = env_ok and packages_ok and imports_ok
    
    if all_ok:
        print("\n✅ 所有檢查通過!")
        print("\n下一步:")
        print("  1. 確認 .env 中的 Token 正確")
        print("  2. 重新啟動 Docker: docker-compose down && docker-compose up -d --build")
        print("  3. 查看日誌: docker-compose logs -f")
        print("  4. 測試 API: curl http://localhost:8000/api/status")
        return 0
    else:
        print("\n⚠️ 發現問題,請修復後重試")
        
        if not env_ok:
            print("  • 請編輯 .env 填入正確的 Token")
        if not packages_ok:
            print("  • 請安裝缺少的 Python 套件")
        if not imports_ok:
            print("  • 請檢查模組導入錯誤")
        
        return 1

if __name__ == "__main__":
    sys.exit(main())
