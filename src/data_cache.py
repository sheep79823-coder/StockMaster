"""
【資料快取模組 v6.1】Data Cache - 修正版

修正內容:
1. 修正 config import 路徑
2. 容錯處理,當模組不存在時仍可運行
"""
import datetime
import logging
import time
import os
from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd
import json

logger = logging.getLogger(__name__)


class DataCache:
    """
    資料快取管理器 v6.1
    """
    
    def __init__(self, api=None, cache_dir: str = "data/cache"):
        self.cache_root = Path(cache_dir)
        self.price_dir = self.cache_root / "price"
        self.chips_dir = self.cache_root / "chips"
        self.margin_dir = self.cache_root / "margin"
        self.revenue_dir = self.cache_root / "revenue"
        
        # 建立目錄
        for d in [self.price_dir, self.chips_dir, self.margin_dir, self.revenue_dir]:
            d.mkdir(parents=True, exist_ok=True)
        
        # Meta 資料
        self.meta_file = self.cache_root / "cache_meta.json"
        self.meta = self._load_meta()
        
        # API
        self.api = api
        if api is None:
            self._init_api()
    
    def _init_api(self):
        """初始化 FinMind API"""
        try:
            from FinMind.data import DataLoader
            
            # 嘗試多種方式取得 Token
            token = None
            
            # 方法 1: 從環境變數
            token = os.getenv('FINMIND_TOKEN')
            
            # 方法 2: 從 config 模組 (如果存在)
            if not token:
                try:
                    from config import config
                    token = config.FINMIND_TOKEN
                except:
                    pass
            
            # 方法 3: 從 config.settings (如果存在)
            if not token:
                try:
                    from config.settings import config
                    token = config.FINMIND_TOKEN
                except:
                    pass
            
            if not token:
                logger.warning("⚠️ FINMIND_TOKEN 未設定")
            
            self.api = DataLoader()
            if token:
                self.api.login_by_token(api_token=token)
                logger.info("✅ FinMind API 已初始化")
            else:
                logger.warning("⚠️ FinMind API 初始化 (無 Token)")
            
        except Exception as e:
            logger.error(f"❌ FinMind API 初始化失敗: {e}")
            raise
    
    def _load_meta(self) -> dict:
        """載入 Meta 資料"""
        if self.meta_file.exists():
            try:
                with open(self.meta_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {
            'stock_list': [],
            'update_date': '',
            'stock_count': 0
        }
    
    def _save_meta(self):
        """儲存 Meta 資料"""
        try:
            with open(self.meta_file, 'w', encoding='utf-8') as f:
                json.dump(self.meta, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"儲存 Meta 失敗: {e}")
    
    def update_stock_list(self) -> List[str]:
        """
        更新股票清單 (只包含一般個股)
        
        篩選規則:
        1. 4 碼數字代碼
        2. 不以 00 開頭 (排除 ETF)
        3. 1000-4999 範圍 (排除權證)
        4. 有產業別資料 (進一步確認)
        """
        logger.info("🔄 更新股票清單...")
        try:
            # 取得原始資料
            df = self.api.taiwan_stock_info()
            
            if df is None or df.empty:
                logger.error("❌ 無法取得股票清單")
                return self.meta.get('stock_list', [])
            
            # 基本篩選
            def is_valid_stock(stock_id):
                # 必須是 4 碼數字
                if len(stock_id) != 4 or not stock_id.isdigit():
                    return False
                
                # 排除 ETF (00xx)
                if stock_id.startswith('00'):
                    return False
                
                # 一般股票範圍: 1000-4999
                code = int(stock_id)
                if code < 1000 or code >= 5000:
                    return False
                
                return True
            
            # 第一階段篩選
            basic_filtered = df[df['stock_id'].apply(is_valid_stock)].copy()
            logger.info(f"   基本篩選: {len(basic_filtered)} 支")
            
            # 第二階段: 產業別驗證
            if 'industry_category' in basic_filtered.columns:
                # 只保留有產業別的股票
                verified = basic_filtered[
                    basic_filtered['industry_category'].notna() &
                    (basic_filtered['industry_category'] != '')
                ]
                
                if len(verified) >= 1500:  # 合理數量
                    stock_ids = verified['stock_id'].tolist()
                    logger.info(f"   產業驗證: {len(stock_ids)} 支")
                else:
                    stock_ids = basic_filtered['stock_id'].tolist()
                    logger.warning(f"   產業驗證數量不足,使用基本篩選")
            else:
                stock_ids = basic_filtered['stock_id'].tolist()
            
            # 合理性檢查
            if len(stock_ids) > 2000:
                logger.warning(f"⚠️ 股票數量過多 ({len(stock_ids)})")
            elif len(stock_ids) < 1500:
                logger.warning(f"⚠️ 股票數量過少 ({len(stock_ids)})")
            else:
                logger.info(f"✅ 股票數量合理: {len(stock_ids)} 支")
            
            # 儲存
            self.meta['stock_list'] = stock_ids
            self.meta['stock_count'] = len(stock_ids)
            self.meta['update_date'] = datetime.datetime.now().strftime("%Y-%m-%d")
            self._save_meta()
            
            return stock_ids
            
        except Exception as e:
            logger.error(f"更新股票清單失敗: {e}")
            return self.meta.get('stock_list', [])
    
    def get_stock_list(self) -> List[str]:
        """取得股票清單 (使用快取)"""
        stock_list = self.meta.get('stock_list', [])
        update_date = self.meta.get('update_date', '')
        
        # 檢查是否需要更新
        need_update = False
        
        if not stock_list:
            need_update = True
            logger.info("   股票清單為空,需要更新")
        elif update_date:
            try:
                last_update = datetime.datetime.strptime(update_date, "%Y-%m-%d")
                days_old = (datetime.datetime.now() - last_update).days
                if days_old > 7:
                    need_update = True
                    logger.info(f"   股票清單已 {days_old} 天未更新")
            except:
                need_update = True
        else:
            need_update = True
        
        if need_update:
            stock_list = self.update_stock_list()
        
        return stock_list
    
    # ==================== 價格資料 ====================
    
    def get_price(self, stock_id: str, days: int = 60, force_refresh: bool = False) -> pd.DataFrame:
        """取得價格資料"""
        file_path = self.price_dir / f"{stock_id}.csv"
        
        # 檢查快取
        if not force_refresh and file_path.exists():
            try:
                df = pd.read_csv(file_path)
                if not df.empty:
                    return df.tail(days)
            except:
                pass
        
        # 下載資料
        try:
            end_date = datetime.datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.datetime.now() - datetime.timedelta(days=days*2)).strftime("%Y-%m-%d")
            
            df = self.api.taiwan_stock_daily(
                stock_id=stock_id,
                start_date=start_date,
                end_date=end_date
            )
            
            if not df.empty:
                df.to_csv(file_path, index=False)
                return df.tail(days)
            
        except Exception as e:
            logger.debug(f"價格下載失敗 {stock_id}: {e}")
        
        return pd.DataFrame()
    
    def get_chips(self, stock_id: str, days: int = 60, force_refresh: bool = False) -> pd.DataFrame:
        """取得三大法人買賣超資料"""
        file_path = self.chips_dir / f"{stock_id}.csv"
        
        if not force_refresh and file_path.exists():
            try:
                df = pd.read_csv(file_path)
                if not df.empty:
                    return df.tail(days * 3)
            except:
                pass
        
        try:
            end_date = datetime.datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.datetime.now() - datetime.timedelta(days=days*2)).strftime("%Y-%m-%d")
            
            df = self.api.taiwan_stock_institutional_investors(
                stock_id=stock_id,
                start_date=start_date,
                end_date=end_date
            )
            
            if not df.empty:
                df.to_csv(file_path, index=False)
                return df.tail(days * 3)
            
        except Exception as e:
            logger.debug(f"籌碼下載失敗 {stock_id}: {e}")
        
        return pd.DataFrame()
    
    def get_margin(self, stock_id: str, days: int = 60, force_refresh: bool = False) -> pd.DataFrame:
        """取得融資融券資料"""
        file_path = self.margin_dir / f"{stock_id}.csv"
        
        if not force_refresh and file_path.exists():
            try:
                df = pd.read_csv(file_path)
                if not df.empty:
                    return df.tail(days)
            except:
                pass
        
        try:
            end_date = datetime.datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.datetime.now() - datetime.timedelta(days=days*2)).strftime("%Y-%m-%d")
            
            df = self.api.taiwan_stock_margin_purchase_short_sale(
                stock_id=stock_id,
                start_date=start_date,
                end_date=end_date
            )
            
            if not df.empty:
                df.to_csv(file_path, index=False)
                return df.tail(days)
            
        except Exception as e:
            logger.debug(f"融資下載失敗 {stock_id}: {e}")
        
        return pd.DataFrame()
    
    def get_revenue(self, stock_id: str, days: int = 365, force_refresh: bool = False) -> pd.DataFrame:
        """取得營收資料"""
        file_path = self.revenue_dir / f"{stock_id}.csv"
        
        if not force_refresh and file_path.exists():
            try:
                df = pd.read_csv(file_path)
                if not df.empty:
                    return df.tail(days // 30)
            except:
                pass
        
        try:
            end_date = datetime.datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.datetime.now() - datetime.timedelta(days=days*2)).strftime("%Y-%m-%d")
            
            df = self.api.taiwan_stock_month_revenue(
                stock_id=stock_id,
                start_date=start_date,
                end_date=end_date
            )
            
            if not df.empty:
                df.to_csv(file_path, index=False)
                return df.tail(days // 30)
            
        except Exception as e:
            logger.debug(f"營收下載失敗 {stock_id}: {e}")
        
        return pd.DataFrame()
    
    def get_cache_stats(self) -> Dict:
        """取得快取統計資訊"""
        stats = {
            'price_files': len(list(self.price_dir.glob("*.csv"))),
            'chips_files': len(list(self.chips_dir.glob("*.csv"))),
            'margin_files': len(list(self.margin_dir.glob("*.csv"))),
            'revenue_files': len(list(self.revenue_dir.glob("*.csv"))),
            'total_size_mb': 0.0,
            'stock_count': self.meta.get('stock_count', 0),
            'update_date': self.meta.get('update_date', 'N/A')
        }
        
        # 計算總大小
        total_size = 0
        for d in [self.price_dir, self.chips_dir, self.margin_dir, self.revenue_dir]:
            for f in d.glob("*.csv"):
                total_size += f.stat().st_size
        
        stats['total_size_mb'] = total_size / (1024 * 1024)
        
        return stats
    
    def clear_cache(self, older_than_days: int = 30):
        """清除過期快取"""
        cutoff = datetime.datetime.now() - datetime.timedelta(days=older_than_days)
        removed = 0
        
        for d in [self.price_dir, self.chips_dir, self.margin_dir, self.revenue_dir]:
            for f in d.glob("*.csv"):
                if datetime.datetime.fromtimestamp(f.stat().st_mtime) < cutoff:
                    f.unlink()
                    removed += 1
        
        logger.info(f"🗑️ 已清除 {removed} 個過期快取檔案")
        return removed


# === 全域實例 ===
_cache_instance = None

def get_cache() -> DataCache:
    """取得全域快取實例"""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = DataCache()
    return _cache_instance


if __name__ == "__main__":
    # 測試
    cache = get_cache()
    
    # 測試股票清單
    stocks = cache.get_stock_list()
    print(f"✅ 股票清單: {len(stocks)} 支")
    print(f"   前10支: {stocks[:10]}")
    
    # 測試快取統計
    stats = cache.get_cache_stats()
    print(f"\n📊 快取統計:")
    print(f"   價格: {stats['price_files']} 檔")
    print(f"   籌碼: {stats['chips_files']} 檔")
    print(f"   融資: {stats['margin_files']} 檔")
    print(f"   大小: {stats['total_size_mb']:.1f} MB")
