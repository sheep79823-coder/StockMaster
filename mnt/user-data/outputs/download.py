#!/usr/bin/env python3
"""
【下載測試腳本】download.py

測試整合後的下載功能

使用方式:
    # 下載單支股票
    python download.py 2330
    
    # 下載多支股票
    python download.py 2330 2454 2603
    
    # 下載前 N 檔
    python download.py --top 50
"""
import sys
import asyncio
import logging

# 修正路徑
sys.path.insert(0, '/app')
sys.path.insert(0, '/app/src')

from src.data_downloader import get_downloader

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)


async def download_stocks(stock_ids: list):
    """下載指定的股票"""
    downloader = get_downloader()
    
    if len(stock_ids) == 1:
        # 單支股票
        result = await downloader.download_stock(stock_ids[0])
        
        if result["success"]:
            print(f"\n✅ {stock_ids[0]} 下載成功")
            print(f"   資料類型: {', '.join(result['downloaded'])}")
        else:
            print(f"\n❌ {stock_ids[0]} 下載失敗")
    else:
        # 批次下載
        summary = await downloader.download_batch(stock_ids)
        
        print(f"\n📊 批次下載結果:")
        print(f"  總計: {summary['total']} 支")
        print(f"  成功: {summary['success']} 支")
        print(f"  失敗: {summary['failed']} 支")


async def download_top_n(n: int):
    """下載前 N 檔股票"""
    downloader = get_downloader()
    
    print(f"🚀 下載前 {n} 檔股票...")
    summary = await downloader.download_top_stocks(limit=n)
    
    print(f"\n📊 下載結果:")
    print(f"  總計: {summary['total']} 支")
    print(f"  成功: {summary['success']} 支")
    print(f"  失敗: {summary['failed']} 支")


async def main():
    """主函數"""
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    # 檢查是否是 --top 參數
    if sys.argv[1] == "--top":
        if len(sys.argv) < 3:
            print("❌ 請指定數量: python download.py --top 50")
            return
        
        try:
            n = int(sys.argv[2])
            await download_top_n(n)
        except ValueError:
            print("❌ 無效的數量")
    else:
        # 一般股票代碼
        stock_ids = sys.argv[1:]
        await download_stocks(stock_ids)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 下載中斷")
    except Exception as e:
        print(f"\n❌ 錯誤: {e}")
        import traceback
        traceback.print_exc()
