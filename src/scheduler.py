#!/usr/bin/env python3
"""
【排程器 v5.0】簡化版

只保留核心功能：
1. 夜間資料更新
2. 早盤提醒
3. 定時掃描
"""
import os
import asyncio
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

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

logger = logging.getLogger(__name__)

# APScheduler (可選)
try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    HAS_APSCHEDULER = True
except ImportError:
    HAS_APSCHEDULER = False
    logger.warning("⚠️ APScheduler 未安裝")


class Scheduler:
    """
    排程器 v5.0
    
    排程：
    - 02:00 夜間更新 (增量)
    - 09:00 早盤提醒
    - 13:30 午盤掃描
    """
    
    def __init__(self):
        if not HAS_APSCHEDULER:
            raise ImportError("需要安裝 APScheduler")
        
        self.scheduler = AsyncIOScheduler(
            timezone='Asia/Taipei',
            job_defaults={
                'coalesce': True,
                'max_instances': 1,
            }
        )
        
        self._setup_jobs()
    
    def _setup_jobs(self):
        """設定排程任務"""
        # 夜間更新 (02:00)
        self.scheduler.add_job(
            self.task_night_update,
            CronTrigger(hour=2, minute=0),
            id='night_update'
        )
        
        # 早盤提醒 (09:00)
        self.scheduler.add_job(
            self.task_morning_report,
            CronTrigger(hour=9, minute=0, day_of_week='mon-fri'),
            id='morning_report'
        )
        
        # 午盤掃描 (13:30)
        self.scheduler.add_job(
            self.task_market_scan,
            CronTrigger(hour=13, minute=30, day_of_week='mon-fri'),
            id='market_scan'
        )
        
        logger.info("✅ 排程設定完成")
    
    async def task_night_update(self):
        """夜間更新任務"""
        logger.info("🌙 開始夜間更新...")
        
        try:
            from src.cache import get_cache
            from src.notifier import send_notification
            
            cache = get_cache()
            
            # 優先更新持股和觀察清單
            priority = []
            try:
                import json
                wl_file = Path('./data/watchlist.json')
                if wl_file.exists():
                    data = json.loads(wl_file.read_text())
                    priority.extend(data.get('holdings', []))
                    priority.extend(data.get('watchlist', []))
            except:
                pass
            
            # 執行智慧更新
            result = await asyncio.to_thread(
                cache.smart_update,
                priority_stocks=priority
            )
            
            # 發送通知
            send_notification(
                f"🌙 夜間更新完成\n\n"
                f"成功: {result.get('success', 0)} 檔\n"
                f"失敗: {result.get('failed', 0)} 檔"
            )
            
        except Exception as e:
            logger.error(f"夜間更新失敗: {e}")
    
    async def task_morning_report(self):
        """早盤提醒"""
        logger.info("☀️ 早盤提醒...")
        
        try:
            from src.cache import get_cache
            from src.notifier import send_notification
            
            cache = get_cache()
            stats = cache.get_stats()
            
            send_notification(
                f"☀️ <b>早安！今日行情即將開始</b>\n\n"
                f"📊 資料: {stats['combined_count']} 檔\n"
                f"🔄 更新進度: {stats['update_progress']}\n\n"
                f"💡 輸入股票代碼開始分析"
            )
        except Exception as e:
            logger.error(f"早盤提醒失敗: {e}")
    
    async def task_market_scan(self):
        """市場掃描"""
        logger.info("🔍 市場掃描...")
        
        try:
            from src.scanner import scan_all
            from src.notifier import send_notification
            
            results = await asyncio.to_thread(scan_all, 5)
            
            msg = "📊 <b>午盤掃描結果</b>\n\n"
            for strategy, stocks in results.items():
                msg += f"<b>{strategy}</b>: {', '.join(stocks[:3])}\n"
            
            send_notification(msg)
            
        except Exception as e:
            logger.error(f"市場掃描失敗: {e}")
    
    def get_jobs(self):
        """取得任務列表"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'next_run': job.next_run_time.isoformat() if job.next_run_time else None
            })
        return jobs
    
    async def start(self):
        """啟動"""
        logger.info("🚀 排程器啟動")
        self.scheduler.start()
    
    def stop(self):
        """停止"""
        self.scheduler.shutdown(wait=False)
        logger.info("🛑 排程器停止")


# === 全域實例 ===
_scheduler_instance: Optional[Scheduler] = None

def get_scheduler() -> Scheduler:
    """取得排程器"""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = Scheduler()
    return _scheduler_instance


if __name__ == "__main__":
    async def test():
        scheduler = get_scheduler()
        await scheduler.start()
        
        print("排程任務:")
        for job in scheduler.get_jobs():
            print(f"  {job['id']}: {job['next_run']}")
        
        await asyncio.sleep(60)
        scheduler.stop()
    
    asyncio.run(test())
