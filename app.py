#!/usr/bin/env python3
"""
【StockMaster v5.0】主入口點

使用方式：
    python app.py          # 啟動 Bot + 排程
    python app.py bot      # 只啟動 Bot
    python app.py web      # 只啟動 Web
    python app.py update   # 執行更新
    python app.py scan     # 執行掃描
"""
import os
import sys
import asyncio
import logging
from pathlib import Path

# === dotenv 相容 ===
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    env_file = Path('.env')
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                os.environ.setdefault(k.strip(), v.strip())

# 設定日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


async def run_bot_and_scheduler():
    """啟動 Bot + 排程"""
    from src.bot import get_bot
    
    # 嘗試啟動排程
    try:
        from src.scheduler import get_scheduler
        scheduler = get_scheduler()
        await scheduler.start()
        logger.info("✅ 排程器已啟動")
    except Exception as e:
        logger.warning(f"⚠️ 排程器啟動失敗: {e}")
    
    # 啟動 Bot (阻塞)
    bot = get_bot()
    await asyncio.to_thread(bot.start)


async def run_bot():
    """只啟動 Bot"""
    from src.bot import get_bot
    bot = get_bot()
    await asyncio.to_thread(bot.start)


async def run_web():
    """只啟動 Web"""
    import uvicorn
    from web_server import app
    
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=int(os.getenv('PORT', 8080)),
        log_level="info"
    )
    server = uvicorn.Server(config)
    await server.serve()


def run_update(max_stocks: int = 50):
    """執行更新"""
    from src.cache import get_cache
    
    cache = get_cache()
    
    print("📊 快取狀態:")
    stats = cache.get_stats()
    for k, v in stats.items():
        print(f"   {k}: {v}")
    
    print(f"\n🔄 開始增量更新 (最多 {max_stocks} 檔)...")
    
    def progress(current, total, stock_id):
        print(f"   [{current}/{total}] {stock_id}")
    
    result = cache.incremental_update(max_stocks=max_stocks, callback=progress)
    
    print(f"\n✅ 更新完成:")
    print(f"   成功: {result['success']}")
    print(f"   失敗: {result['failed']}")
    print(f"   進度: {result['progress']}")
    print(f"   剩餘配額: {result['quota_remaining']}")


def run_scan(strategy: str = 'all'):
    """執行掃描"""
    from src.scanner import Scanner
    
    scanner = Scanner()
    
    print(f"🔍 執行 {strategy} 策略掃描...\n")
    
    if strategy == 'all':
        results = scanner.scan_all(limit=10)
        for strat, stocks in results.items():
            print(f"🎯 {strat.upper()}: {len(stocks)} 檔")
            for sid in stocks[:5]:
                print(f"   • {sid}")
            print()
    else:
        results = scanner.scan(strategy, limit=20)
        print(f"🎯 {strategy.upper()}: {len(results)} 檔")
        for sid in results:
            print(f"   • {sid}")


def show_stats():
    """顯示統計"""
    from src.cache import get_cache
    
    cache = get_cache()
    stats = cache.get_stats()
    
    print("📊 系統狀態")
    print("="*40)
    
    print(f"\n📁 快取資料:")
    print(f"   整合資料: {stats['combined_count']} 檔")
    print(f"   營收資料: {stats['revenue_count']} 檔")
    print(f"   總大小: {stats['total_size_mb']} MB")
    
    print(f"\n🔄 更新狀態:")
    print(f"   進度: {stats['update_progress']}")
    print(f"   今日更新: {stats['today_updated']} 檔")
    print(f"   上次完整: {stats['last_full_update'] or 'N/A'}")
    
    quota = stats['api_quota']
    print(f"\n📡 API 配額:")
    print(f"   已使用: {quota['used']}/{quota['limit']}")
    print(f"   剩餘: {quota['remaining']}")


def main():
    """主函數"""
    print("🤖 StockMaster v5.0")
    print("="*40)
    
    if len(sys.argv) < 2:
        # 預設：Bot + 排程
        asyncio.run(run_bot_and_scheduler())
    else:
        cmd = sys.argv[1].lower()
        
        if cmd == 'bot':
            asyncio.run(run_bot())
        
        elif cmd == 'web':
            asyncio.run(run_web())
        
        elif cmd == 'update':
            max_stocks = int(sys.argv[2]) if len(sys.argv) > 2 else 50
            run_update(max_stocks)
        
        elif cmd == 'scan':
            strategy = sys.argv[2] if len(sys.argv) > 2 else 'all'
            run_scan(strategy)
        
        elif cmd == 'stats':
            show_stats()
        
        elif cmd == 'help':
            print("""
使用方式:
    python app.py           # 啟動 Bot + 排程
    python app.py bot       # 只啟動 Bot
    python app.py web       # 只啟動 Web API
    python app.py update    # 更新資料 (預設 50 檔)
    python app.py update 100  # 更新 100 檔
    python app.py scan      # 全策略掃描
    python app.py scan rick # Rick 策略掃描
    python app.py stats     # 顯示系統狀態
            """)
        
        else:
            print(f"❌ 未知指令: {cmd}")
            print("輸入 python app.py help 查看說明")


if __name__ == "__main__":
    main()
# 在 app.py 末尾添加
if __name__ == "__main__":
    import asyncio
    from threading import Thread
    
    # 啟動 Web API (在獨立線程)
    def start_web():
        import uvicorn
        from web_server import app
        uvicorn.run(app, host="0.0.0.0", port=8000)
    
    web_thread = Thread(target=start_web, daemon=True)
    web_thread.start()
    
    # 啟動主程式 (排程器)
    asyncio.run(main())