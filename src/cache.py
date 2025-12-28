#!/usr/bin/env python3
"""
【統一快取管理 v5.0】

核心功能：
1. 整合所有資料存取
2. 增量更新 (記錄進度)
3. 自動補漏
4. API 配額管理

更新策略：
- 記錄上次更新到第幾檔
- 下次從斷點繼續
- 每日配額內最大化更新
"""
import os
import json
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

import pandas as pd

logger = logging.getLogger(__name__)

# === 設定 ===
DATA_DIR = Path(os.getenv('DATA_DIR', './data'))
CACHE_DIR = DATA_DIR / 'cache'
STATE_FILE = DATA_DIR / 'update_state.json'

# API 限制
API_HOURLY_LIMIT = 600
API_SAFE_LIMIT = 400  # 保守值
API_INTERVAL = 9.0    # 秒


@dataclass
class UpdateState:
    """更新狀態"""
    last_full_update: str = ""           # 上次完整更新日期
    last_stock_index: int = 0            # 上次更新到第幾檔 (索引)
    total_stocks: int = 0                # 總股票數
    daily_quota_used: int = 0            # 今日已使用配額
    quota_reset_date: str = ""           # 配額重置日期
    updated_today: List[str] = None      # 今日已更新
    failed_stocks: List[str] = None      # 失敗的股票
    
    def __post_init__(self):
        if self.updated_today is None:
            self.updated_today = []
        if self.failed_stocks is None:
            self.failed_stocks = []


class UnifiedCache:
    """
    統一快取管理器 v5.0
    
    特點：
    - 單一資料存取介面
    - 增量更新機制
    - 自動追蹤進度
    - 配額管理
    """
    
    def __init__(self):
        # 目錄
        self.cache_dir = CACHE_DIR
        self.combined_dir = CACHE_DIR / 'combined'
        self.revenue_dir = CACHE_DIR / 'revenue'
        
        for d in [self.combined_dir, self.revenue_dir]:
            d.mkdir(parents=True, exist_ok=True)
        
        # API
        self._api = None
        self._token = os.getenv('FINMIND_TOKEN', '')
        
        # 更新狀態
        self.state = self._load_state()
        
        # 股票清單 (延遲載入)
        self._stock_list = None
    
    # === API 管理 ===
    
    @property
    def api(self):
        """延遲載入 FinMind API"""
        if self._api is None:
            try:
                from FinMind.data import DataLoader
                self._api = DataLoader()
                if self._token:
                    self._api.login_by_token(api_token=self._token)
                logger.info("✅ FinMind API 已連接")
            except Exception as e:
                logger.error(f"❌ API 連接失敗: {e}")
        return self._api
    
    def get_api_quota(self) -> Dict:
        """取得 API 配額狀態"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # 如果是新的一天，重置配額
        if self.state.quota_reset_date != today:
            self.state.quota_reset_date = today
            self.state.daily_quota_used = 0
            self.state.updated_today = []
            self._save_state()
        
        return {
            'used': self.state.daily_quota_used,
            'limit': API_SAFE_LIMIT,
            'remaining': max(0, API_SAFE_LIMIT - self.state.daily_quota_used),
            'can_update': self.state.daily_quota_used < API_SAFE_LIMIT
        }
    
    def _use_quota(self, count: int = 1):
        """消耗配額"""
        self.state.daily_quota_used += count
        self._save_state()
    
    # === 狀態管理 ===
    
    def _load_state(self) -> UpdateState:
        """載入更新狀態"""
        if STATE_FILE.exists():
            try:
                data = json.loads(STATE_FILE.read_text(encoding='utf-8'))
                return UpdateState(**data)
            except:
                pass
        return UpdateState()
    
    def _save_state(self):
        """儲存更新狀態"""
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(
            json.dumps(asdict(self.state), ensure_ascii=False, indent=2),
            encoding='utf-8'
        )
    
    # === 股票清單 ===
    
    def get_stock_list(self) -> List[str]:
        """取得完整股票清單"""
        if self._stock_list is not None:
            return self._stock_list
        
        # 1. 嘗試從 API 取得
        try:
            if self.api:
                info = self.api.taiwan_stock_info()
                if not info.empty:
                    # 過濾：只要一般股票 (4碼數字)
                    stocks = info[info['stock_id'].str.match(r'^\d{4}$')]['stock_id'].tolist()
                    if stocks:
                        self._stock_list = sorted(stocks)
                        self.state.total_stocks = len(self._stock_list)
                        self._save_state()
                        logger.info(f"📊 從 API 取得 {len(stocks)} 檔股票")
                        return self._stock_list
        except Exception as e:
            logger.warning(f"無法從 API 取得股票清單: {e}")
        
        # 2. 從快取目錄取得
        stock_set = set()
        for d in [self.combined_dir, CACHE_DIR / 'price', CACHE_DIR / 'chips']:
            if d.exists():
                for f in d.glob('*.csv'):
                    sid = f.stem
                    if len(sid) == 4 and sid.isdigit():
                        stock_set.add(sid)
        
        self._stock_list = sorted(list(stock_set))
        self.state.total_stocks = len(self._stock_list)
        return self._stock_list
    
    def get_cached_stocks(self) -> List[str]:
        """取得已有快取的股票"""
        stocks = set()
        if self.combined_dir.exists():
            for f in self.combined_dir.glob('*.csv'):
                stocks.add(f.stem)
        return sorted(list(stocks))
    
    # === 資料讀取 (只讀本地) ===
    
    def get_data(self, stock_id: str, days: int = 120) -> pd.DataFrame:
        """
        取得股票資料 (只讀本地快取)
        
        不會觸發 API 呼叫！
        """
        cache_file = self.combined_dir / f'{stock_id}.csv'
        
        if cache_file.exists():
            try:
                df = pd.read_csv(cache_file)
                if not df.empty and 'date' in df.columns:
                    return df.sort_values('date').tail(days)
            except:
                pass
        
        # 嘗試舊格式
        for sub_dir in ['price', 'chips']:
            old_file = CACHE_DIR / sub_dir / f'{stock_id}.csv'
            if old_file.exists():
                try:
                    df = pd.read_csv(old_file)
                    if not df.empty:
                        return df.sort_values('date').tail(days)
                except:
                    pass
        
        return pd.DataFrame()
    
    def get_revenue(self, stock_id: str) -> pd.DataFrame:
        """取得營收資料 (只讀本地)"""
        cache_file = self.revenue_dir / f'{stock_id}.csv'
        if cache_file.exists():
            try:
                return pd.read_csv(cache_file)
            except:
                pass
        return pd.DataFrame()
    
    # === 資料更新 (會消耗 API) ===
    
    def fetch_stock(self, stock_id: str, days: int = 120) -> pd.DataFrame:
        """
        從 API 取得單一股票資料
        
        會消耗 API 配額！
        """
        if not self.api:
            return pd.DataFrame()
        
        quota = self.get_api_quota()
        if not quota['can_update']:
            logger.warning(f"⚠️ API 配額已用完 ({quota['used']}/{quota['limit']})")
            return pd.DataFrame()
        
        try:
            start_date = (datetime.now() - timedelta(days=days+30)).strftime("%Y-%m-%d")
            end_date = datetime.now().strftime("%Y-%m-%d")
            
            # 取得股價
            df = self.api.taiwan_stock_daily(
                stock_id=stock_id,
                start_date=start_date,
                end_date=end_date
            )
            
            if df.empty:
                return pd.DataFrame()
            
            # 整合法人資料
            try:
                df = self.api.feature.add_kline_institutional_investors(df)
            except:
                pass
            
            # 整合融資券
            try:
                df = self.api.feature.add_kline_margin_purchase_short_sale(df)
            except:
                pass
            
            # 儲存
            df.to_csv(self.combined_dir / f'{stock_id}.csv', index=False)
            
            # 更新狀態
            self._use_quota(1)
            if stock_id not in self.state.updated_today:
                self.state.updated_today.append(stock_id)
            self._save_state()
            
            logger.info(f"✅ 更新 {stock_id} 完成")
            return df
            
        except Exception as e:
            logger.error(f"❌ 更新 {stock_id} 失敗: {e}")
            if stock_id not in self.state.failed_stocks:
                self.state.failed_stocks.append(stock_id)
            self._save_state()
            return pd.DataFrame()
    
    # === 增量更新 ===
    
    def incremental_update(self, max_stocks: int = None, 
                          callback = None) -> Dict:
        """
        增量更新 - 從上次斷點繼續
        
        Args:
            max_stocks: 最多更新幾檔 (None = 用完配額)
            callback: 進度回調函數 callback(current, total, stock_id)
        
        Returns:
            更新結果統計
        """
        quota = self.get_api_quota()
        if not quota['can_update']:
            return {
                'success': 0,
                'failed': 0,
                'message': f"API 配額已用完 ({quota['used']}/{quota['limit']})"
            }
        
        stock_list = self.get_stock_list()
        if not stock_list:
            return {'success': 0, 'failed': 0, 'message': "無法取得股票清單"}
        
        # 決定更新數量
        available = quota['remaining']
        if max_stocks:
            to_update = min(max_stocks, available)
        else:
            to_update = available
        
        # 從上次斷點開始
        start_index = self.state.last_stock_index
        
        # 如果已經更新完一輪，從頭開始
        if start_index >= len(stock_list):
            start_index = 0
            self.state.last_full_update = datetime.now().strftime("%Y-%m-%d")
            logger.info("🔄 開始新一輪更新")
        
        success = 0
        failed = 0
        
        for i in range(to_update):
            current_index = (start_index + i) % len(stock_list)
            stock_id = stock_list[current_index]
            
            # 跳過今日已更新
            if stock_id in self.state.updated_today:
                continue
            
            # 回調
            if callback:
                callback(i + 1, to_update, stock_id)
            
            # 更新
            df = self.fetch_stock(stock_id)
            if not df.empty:
                success += 1
            else:
                failed += 1
            
            # 更新進度
            self.state.last_stock_index = current_index + 1
            self._save_state()
            
            # 間隔
            time.sleep(API_INTERVAL)
            
            # 檢查配額
            if self.state.daily_quota_used >= API_SAFE_LIMIT:
                logger.info("⚠️ 達到每日配額上限")
                break
        
        return {
            'success': success,
            'failed': failed,
            'progress': f"{self.state.last_stock_index}/{len(stock_list)}",
            'quota_used': self.state.daily_quota_used,
            'quota_remaining': API_SAFE_LIMIT - self.state.daily_quota_used
        }
    
    def smart_update(self, priority_stocks: List[str] = None) -> Dict:
        """
        智慧更新
        
        優先順序：
        1. 優先股票 (持股、觀察清單)
        2. 缺少資料的股票
        3. 資料過期的股票 (>7天)
        4. 依序更新剩餘股票
        """
        quota = self.get_api_quota()
        if not quota['can_update']:
            return {'message': "配額已用完"}
        
        to_update = []
        
        # 1. 優先股票
        if priority_stocks:
            for sid in priority_stocks:
                if sid not in self.state.updated_today:
                    to_update.append(sid)
        
        # 2. 缺少資料
        all_stocks = set(self.get_stock_list())
        cached = set(self.get_cached_stocks())
        missing = all_stocks - cached
        to_update.extend(list(missing)[:50])  # 最多 50 檔
        
        # 3. 資料過期 (>7天)
        week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        for stock_id in cached:
            if stock_id in self.state.updated_today:
                continue
            
            df = self.get_data(stock_id, days=1)
            if not df.empty:
                last_date = df['date'].max()
                if last_date < week_ago:
                    to_update.append(stock_id)
        
        # 去重
        to_update = list(dict.fromkeys(to_update))[:quota['remaining']]
        
        if not to_update:
            return {'message': "沒有需要更新的股票"}
        
        # 執行更新
        success = 0
        failed = 0
        
        for stock_id in to_update:
            df = self.fetch_stock(stock_id)
            if not df.empty:
                success += 1
            else:
                failed += 1
            time.sleep(API_INTERVAL)
            
            if self.state.daily_quota_used >= API_SAFE_LIMIT:
                break
        
        return {'success': success, 'failed': failed, 'total': len(to_update)}
    
    # === 統計 ===
    
    def get_stats(self) -> Dict:
        """取得快取統計"""
        combined_count = len(list(self.combined_dir.glob('*.csv')))
        revenue_count = len(list(self.revenue_dir.glob('*.csv')))
        
        # 計算大小
        total_size = 0
        for f in self.combined_dir.glob('*.csv'):
            total_size += f.stat().st_size
        for f in self.revenue_dir.glob('*.csv'):
            total_size += f.stat().st_size
        
        quota = self.get_api_quota()
        
        return {
            'combined_count': combined_count,
            'revenue_count': revenue_count,
            'total_size_mb': round(total_size / 1024 / 1024, 2),
            'total_stocks': self.state.total_stocks,
            'last_full_update': self.state.last_full_update,
            'update_progress': f"{self.state.last_stock_index}/{self.state.total_stocks}",
            'today_updated': len(self.state.updated_today),
            'api_quota': quota
        }


# === 全域實例 ===
_cache_instance: Optional[UnifiedCache] = None

def get_cache() -> UnifiedCache:
    """取得快取實例"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = UnifiedCache()
    return _cache_instance


if __name__ == "__main__":
    cache = get_cache()
    
    print("📊 快取統計:")
    stats = cache.get_stats()
    for k, v in stats.items():
        print(f"   {k}: {v}")
    
    print("\n📋 更新狀態:")
    print(f"   上次完整更新: {cache.state.last_full_update}")
    print(f"   進度: {cache.state.last_stock_index}/{cache.state.total_stocks}")
    print(f"   今日配額: {cache.state.daily_quota_used}/{API_SAFE_LIMIT}")
