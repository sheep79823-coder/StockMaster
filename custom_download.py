#!/usr/bin/env python3
"""
【StockMaster v5 下載腳本】custom_download.py

專門適配你的 NightCrawler 版本

使用方式:
    python custom_download.py [選項]

選項:
    full        - 完整下載 (使用 run_full_download)
    price       - 只下載價格
    chips       - 只下載籌碼 (所有批次)
    margin      - 只下載融資融券
    tdcc        - 只下載TDCC和營收
    quick       - 快速更新 (價格+籌碼第一批)
    verify      - 驗證並修復資料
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
    """取得 NightCrawler 實例"""
    try:
        from src.night_crawler import get_night_crawler
        return get_night_crawler()
    except:
        from night_crawler import get_night_crawler
        return get_night_crawler()


async def full_download():
    """完整下載 - 使用 run_full_download"""
    print("="*70)
    print("StockMaster v5 完整下載")
    print("="*70)
    
    crawler = get_crawler()
    
    print("\n🚀 開始完整下載...")
    print("   這將執行以下步驟:")
    print("   1. 下載所有股票價格資料")
    print("   2. 批次下載籌碼資料 (分批進行)")
    print("   3. 下載融資融券資料")
    print("   4. 下載 TDCC 籌碼集中度和營收")
    print()
    
    try:
        # 使用系統的完整下載方法
        result = await crawler.run_full_download(notify=False)
        
        print("\n" + "="*70)
        print("✅ 下載完成!")
        print("="*70)
        
        # 顯示結果
        if isinstance(result, dict):
            print("\n📊 下載統計:")
            for key, value in result.items():
                print(f"   {key}: {value}")
        
        # 顯示快取統計
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 下載失敗: {e}")
        import traceback
        traceback.print_exc()


async def download_price_only():
    """只下載價格"""
    print("="*70)
    print("下載價格資料")
    print("="*70)
    
    crawler = get_crawler()
    
    try:
        print("\n📊 開始下載價格資料...")
        result = await crawler.download_all_prices(notify=False)
        
        print("\n✅ 價格下載完成!")
        if isinstance(result, dict):
            print(f"   結果: {result}")
        
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 下載失敗: {e}")
        import traceback
        traceback.print_exc()


async def download_chips_only():
    """下載所有批次的籌碼資料"""
    print("="*70)
    print("下載籌碼資料 (所有批次)")
    print("="*70)
    
    crawler = get_crawler()
    
    try:
        # 籌碼資料通常分成 2-3 批次
        total_batches = 3  # 根據你的設定調整
        
        for batch in range(1, total_batches + 1):
            print(f"\n💰 下載籌碼批次 {batch}/{total_batches}...")
            result = await crawler.download_chips_batch(
                batch_number=batch,
                total_batches=total_batches,
                notify=False
            )
            
            if isinstance(result, dict):
                print(f"   批次 {batch} 結果: {result}")
        
        print("\n✅ 所有籌碼批次下載完成!")
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 下載失敗: {e}")
        import traceback
        traceback.print_exc()


async def download_margin_only():
    """只下載融資融券"""
    print("="*70)
    print("下載融資融券資料")
    print("="*70)
    
    crawler = get_crawler()
    
    try:
        print("\n📈 開始下載融資融券...")
        result = await crawler.download_margin_data(notify=False)
        
        print("\n✅ 融資融券下載完成!")
        if isinstance(result, dict):
            print(f"   結果: {result}")
        
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 下載失敗: {e}")
        import traceback
        traceback.print_exc()


async def download_tdcc_only():
    """只下載 TDCC 和營收"""
    print("="*70)
    print("下載 TDCC 和營收資料")
    print("="*70)
    
    crawler = get_crawler()
    
    try:
        print("\n💵 開始下載 TDCC 和營收...")
        await crawler.download_tdcc_and_revenue(notify=False)
        
        print("\n✅ TDCC 和營收下載完成!")
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 下載失敗: {e}")
        import traceback
        traceback.print_exc()


async def quick_update():
    """快速更新 - 只下載價格和第一批籌碼"""
    print("="*70)
    print("快速更新")
    print("="*70)
    
    crawler = get_crawler()
    
    try:
        print("\n⚡ 1/2 下載價格...")
        await crawler.download_all_prices(notify=False)
        
        print("\n⚡ 2/2 下載籌碼 (第一批)...")
        await crawler.download_chips_batch(
            batch_number=1,
            total_batches=3,
            notify=False
        )
        
        print("\n✅ 快速更新完成!")
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 更新失敗: {e}")
        import traceback
        traceback.print_exc()


async def verify_data():
    """驗證並修復資料"""
    print("="*70)
    print("驗證資料")
    print("="*70)
    
    crawler = get_crawler()
    
    try:
        print("\n🔍 執行驗證和修復...")
        
        if hasattr(crawler, 'verify_and_fix'):
            await crawler.verify_and_fix()
            print("\n✅ 驗證完成!")
        else:
            print("\n⚠️  你的版本沒有 verify_and_fix 方法")
        
        show_cache_stats()
        
    except Exception as e:
        logger.error(f"❌ 驗證失敗: {e}")
        import traceback
        traceback.print_exc()


def show_cache_stats():
    """顯示快取統計"""
    try:
        try:
            from src.data_cache import get_cache
        except:
            from data_cache import get_cache
        
        cache = get_cache()
        stats = cache.get_cache_stats()
        
        print(f"\n📊 快取統計:")
        print(f"  價格檔案: {stats.get('price_files', 0)}")
        print(f"  籌碼檔案: {stats.get('chips_files', 0)}")
        print(f"  融資檔案: {stats.get('margin_files', 0)}")
        print(f"  營收檔案: {stats.get('revenue_files', 0)}")
        print(f"  總大小: {stats.get('total_size_mb', 0):.1f} MB")
        print(f"  股票數: {stats.get('stock_count', 0)}")
        
    except Exception as e:
        logger.debug(f"無法取得快取統計: {e}")


async def main():
    """主函數"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    command = sys.argv[1].lower()
    
    if command == 'full':
        await full_download()
    elif command == 'price':
        await download_price_only()
    elif command == 'chips':
        await download_chips_only()
    elif command == 'margin':
        await download_margin_only()
    elif command == 'tdcc':
        await download_tdcc_only()
    elif command == 'quick':
        await quick_update()
    elif command == 'verify':
        await verify_data()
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
