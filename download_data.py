#!/usr/bin/env python3
"""
【獨立下載腳本】download_data.py

用途: 手動觸發資料下載,不依賴 app.py 命令

使用方式:
    python download_data.py [選項]

選項:
    full        - 完整下載 (價格+籌碼+融資+營收)
    price       - 只下載價格
    chips       - 只下載籌碼
    margin      - 只下載融資融券
    revenue     - 只下載營收
    quick       - 快速更新 (最近 5 日)
    test        - 測試連線
"""
import sys
import asyncio
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


async def download_full():
    """完整下載"""
    from src.night_crawler import get_night_crawler
    
    crawler = get_night_crawler()
    
    print("="*60)
    print("開始完整資料下載")
    print("="*60)
    
    try:
        # 1. 價格
        print("\n📊 1/4 下載價格資料...")
        await crawler.download_price_data()
        
        # 2. 籌碼
        print("\n💰 2/4 下載籌碼資料...")
        await crawler.download_chips_data()
        
        # 3. 融資
        print("\n📈 3/4 下載融資融券...")
        await crawler.download_margin_data()
        
        # 4. 營收
        print("\n💵 4/4 下載營收資料...")
        await crawler.download_revenue_data()
        
        print("\n" + "="*60)
        print("✅ 完整下載完成!")
        print("="*60)
        
        # 顯示統計
        from src.data_cache import get_cache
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


async def download_price():
    """只下載價格"""
    from src.night_crawler import get_night_crawler
    
    print("📊 下載價格資料...")
    crawler = get_night_crawler()
    await crawler.download_price_data()
    print("✅ 價格下載完成!")


async def download_chips():
    """只下載籌碼"""
    from src.night_crawler import get_night_crawler
    
    print("💰 下載籌碼資料...")
    crawler = get_night_crawler()
    await crawler.download_chips_data()
    print("✅ 籌碼下載完成!")


async def download_margin():
    """只下載融資融券"""
    from src.night_crawler import get_night_crawler
    
    print("📈 下載融資融券...")
    crawler = get_night_crawler()
    await crawler.download_margin_data()
    print("✅ 融資下載完成!")


async def download_revenue():
    """只下載營收"""
    from src.night_crawler import get_night_crawler
    
    print("💵 下載營收資料...")
    crawler = get_night_crawler()
    await crawler.download_revenue_data()
    print("✅ 營收下載完成!")


async def quick_update():
    """快速更新"""
    from src.night_crawler import get_night_crawler
    
    print("⚡ 快速更新 (最近 5 日)...")
    crawler = get_night_crawler()
    
    # 只更新價格和籌碼
    await crawler.download_price_data()
    await crawler.download_chips_data()
    
    print("✅ 快速更新完成!")


def test_system():
    """測試系統"""
    print("="*60)
    print("測試系統連線")
    print("="*60)
    
    success = True
    
    # 1. 測試 FinMind API
    print("\n1. 測試 FinMind API...")
    try:
        from FinMind.data import DataLoader
        api = DataLoader()
        
        # 嘗試取得股票清單
        df = api.taiwan_stock_info()
        if df is not None and not df.empty:
            print(f"   ✅ API 正常 (取得 {len(df)} 支股票)")
        else:
            print("   ⚠️  API 回應為空")
            success = False
    except Exception as e:
        print(f"   ❌ API 失敗: {e}")
        success = False
    
    # 2. 測試快取系統
    print("\n2. 測試快取系統...")
    try:
        from src.data_cache import get_cache
        cache = get_cache()
        stats = cache.get_cache_stats()
        print(f"   ✅ 快取正常")
        print(f"      - 價格檔案: {stats.get('price_files', 0)}")
        print(f"      - 籌碼檔案: {stats.get('chips_files', 0)}")
    except Exception as e:
        print(f"   ❌ 快取失敗: {e}")
        success = False
    
    # 3. 測試爬蟲系統
    print("\n3. 測試爬蟲系統...")
    try:
        from src.night_crawler import get_night_crawler
        crawler = get_night_crawler()
        print("   ✅ 爬蟲正常")
    except Exception as e:
        print(f"   ❌ 爬蟲失敗: {e}")
        success = False
    
    # 4. 測試 Market Scanner
    print("\n4. 測試 Market Scanner...")
    try:
        from src.market_scanner import MarketScanner
        scanner = MarketScanner()
        stocks = scanner.get_all_cached_stocks()
        print(f"   ✅ Scanner 正常 (快取 {len(stocks)} 支股票)")
    except Exception as e:
        print(f"   ❌ Scanner 失敗: {e}")
        success = False
    
    print("\n" + "="*60)
    if success:
        print("✅ 所有測試通過!")
    else:
        print("⚠️  部分測試失敗")
    print("="*60)


async def main():
    """主函數"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1].lower()
    
    if command == 'full':
        await download_full()
    elif command == 'price':
        await download_price()
    elif command == 'chips':
        await download_chips()
    elif command == 'margin':
        await download_margin()
    elif command == 'revenue':
        await download_revenue()
    elif command == 'quick':
        await quick_update()
    elif command == 'test':
        test_system()
    else:
        print(f"❌ 未知選項: {command}")
        print(__doc__)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 下載中斷")
    except Exception as e:
        print(f"\n❌ 錯誤: {e}")
        import traceback
        traceback.print_exc()
