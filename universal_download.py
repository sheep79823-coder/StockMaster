#!/usr/bin/env python3
"""
【通用下載腳本】universal_download.py

用途: 自動適配不同版本的 NightCrawler,執行資料下載

使用方式:
    python universal_download.py [選項]

選項:
    full        - 完整下載
    test        - 測試系統
    list        - 列出所有可用方法
"""
import sys
import os
import asyncio
import logging

# 修正 import 路徑
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/src')

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def get_crawler():
    """取得 NightCrawler 實例 (智能 import)"""
    try:
        from src.night_crawler import get_night_crawler
        return get_night_crawler()
    except:
        try:
            from night_crawler import get_night_crawler
            return get_night_crawler()
        except:
            try:
                from src.night_crawler import NightCrawler
                return NightCrawler()
            except:
                from night_crawler import NightCrawler
                return NightCrawler()


async def smart_download():
    """
    智能下載 - 自動檢測並使用正確的方法
    """
    print("="*70)
    print("開始智能下載")
    print("="*70)
    
    crawler = get_crawler()
    
    # 檢測可用的下載方法
    methods_to_try = {
        'price': [
            'download_price_data',
            'update_price',
            'download_price',
            'update_stock_price',
        ],
        'chips': [
            'download_chips_data',
            'update_chips',
            'download_chips',
            'update_stock_chips',
        ],
        'margin': [
            'download_margin_data',
            'update_margin',
            'download_margin',
            'update_stock_margin',
        ],
        'revenue': [
            'download_revenue_data',
            'update_revenue',
            'download_revenue',
            'update_stock_revenue',
        ]
    }
    
    # 找到實際可用的方法
    available_methods = {}
    
    for category, method_names in methods_to_try.items():
        for method_name in method_names:
            if hasattr(crawler, method_name):
                available_methods[category] = method_name
                print(f"✅ 找到 {category} 方法: {method_name}")
                break
        
        if category not in available_methods:
            print(f"⚠️  未找到 {category} 方法")
    
    if not available_methods:
        print("\n❌ 錯誤: 沒有找到任何下載方法!")
        print("請執行: python universal_download.py list")
        return
    
    # 執行下載
    print("\n" + "="*70)
    
    try:
        # 1. 價格
        if 'price' in available_methods:
            print("\n📊 1/4 下載價格資料...")
            method = getattr(crawler, available_methods['price'])
            
            # 檢查是否是協程
            if asyncio.iscoroutinefunction(method):
                await method()
            else:
                method()
            
            print("   ✅ 價格下載完成")
        
        # 2. 籌碼
        if 'chips' in available_methods:
            print("\n💰 2/4 下載籌碼資料...")
            method = getattr(crawler, available_methods['chips'])
            
            if asyncio.iscoroutinefunction(method):
                await method()
            else:
                method()
            
            print("   ✅ 籌碼下載完成")
        
        # 3. 融資
        if 'margin' in available_methods:
            print("\n📈 3/4 下載融資融券...")
            method = getattr(crawler, available_methods['margin'])
            
            if asyncio.iscoroutinefunction(method):
                await method()
            else:
                method()
            
            print("   ✅ 融資下載完成")
        
        # 4. 營收
        if 'revenue' in available_methods:
            print("\n💵 4/4 下載營收資料...")
            method = getattr(crawler, available_methods['revenue'])
            
            if asyncio.iscoroutinefunction(method):
                await method()
            else:
                method()
            
            print("   ✅ 營收下載完成")
        
        print("\n" + "="*70)
        print("✅ 下載完成!")
        print("="*70)
        
        # 顯示統計
        try:
            from src.data_cache import get_cache
            stats = get_cache().get_cache_stats()
        except:
            from data_cache import get_cache
            stats = get_cache().get_cache_stats()
        
        print(f"\n📊 快取統計:")
        print(f"  價格檔案: {stats.get('price_files', 0)}")
        print(f"  籌碼檔案: {stats.get('chips_files', 0)}")
        print(f"  融資檔案: {stats.get('margin_files', 0)}")
        print(f"  營收檔案: {stats.get('revenue_files', 0)}")
        print(f"  總大小: {stats.get('total_size_mb', 0):.1f} MB")
        
    except Exception as e:
        logger.error(f"下載失敗: {e}")
        import traceback
        traceback.print_exc()


def list_methods():
    """列出所有可用方法"""
    print("="*70)
    print("NightCrawler 可用方法")
    print("="*70)
    
    crawler = get_crawler()
    
    # 取得所有方法
    all_methods = [m for m in dir(crawler) if not m.startswith('_') and callable(getattr(crawler, m))]
    
    # 分類
    download_methods = [m for m in all_methods if 'download' in m.lower()]
    update_methods = [m for m in all_methods if 'update' in m.lower() and 'download' not in m.lower()]
    run_methods = [m for m in all_methods if 'run' in m.lower()]
    
    if download_methods:
        print("\n📥 下載方法:")
        for m in download_methods:
            print(f"   - {m}")
    
    if update_methods:
        print("\n🔄 更新方法:")
        for m in update_methods:
            print(f"   - {m}")
    
    if run_methods:
        print("\n🚀 執行方法:")
        for m in run_methods:
            print(f"   - {m}")
    
    print("\n" + "="*70)


def test_system():
    """測試系統"""
    print("="*70)
    print("系統測試")
    print("="*70)
    
    success = True
    
    # 1. 測試 import
    print("\n1. 測試模組 import...")
    try:
        crawler = get_crawler()
        print("   ✅ NightCrawler")
    except Exception as e:
        print(f"   ❌ NightCrawler: {e}")
        success = False
    
    # 2. 測試快取
    print("\n2. 測試快取系統...")
    try:
        try:
            from src.data_cache import get_cache
        except:
            from data_cache import get_cache
        
        cache = get_cache()
        stats = cache.get_cache_stats()
        print(f"   ✅ 快取系統")
        print(f"      - 價格: {stats.get('price_files', 0)} 檔")
        print(f"      - 籌碼: {stats.get('chips_files', 0)} 檔")
    except Exception as e:
        print(f"   ❌ 快取系統: {e}")
        success = False
    
    # 3. 測試 API
    print("\n3. 測試 FinMind API...")
    try:
        from FinMind.data import DataLoader
        api = DataLoader()
        df = api.taiwan_stock_info()
        if df is not None and not df.empty:
            print(f"   ✅ API 正常 ({len(df)} 支股票)")
        else:
            print("   ⚠️  API 回應為空")
    except Exception as e:
        print(f"   ❌ API: {e}")
        success = False
    
    # 4. 測試 Scanner
    print("\n4. 測試 Market Scanner...")
    try:
        try:
            from src.market_scanner import MarketScanner
        except:
            from market_scanner import MarketScanner
        
        scanner = MarketScanner()
        stocks = scanner.get_all_cached_stocks()
        print(f"   ✅ Scanner ({len(stocks)} 支股票)")
    except Exception as e:
        print(f"   ❌ Scanner: {e}")
        success = False
    
    print("\n" + "="*70)
    if success:
        print("✅ 所有測試通過!")
    else:
        print("⚠️  部分測試失敗")
    print("="*70)


async def main():
    """主函數"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1].lower()
    
    if command == 'full':
        await smart_download()
    elif command == 'test':
        test_system()
    elif command == 'list':
        list_methods()
    else:
        print(f"❌ 未知選項: {command}")
        print(__doc__)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 操作中斷")
    except Exception as e:
        print(f"\n❌ 錯誤: {e}")
        import traceback
        traceback.print_exc()
