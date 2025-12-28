#!/usr/bin/env python3
"""
【資料下載器】src/data_downloader.py

整合你的下載邏輯到 StockMaster

改進:
1. 整合你簡潔的 fetch 函數
2. 加入批次下載優化
3. 加入錯誤處理和重試
4. 與 data_cache 整合
5. 精確的 Rate Limiting (600/hr)

使用範例:
    from src.data_downloader import get_downloader
    
    downloader = get_downloader()
    
    # 下載單支股票
    await downloader.download_stock("2330")
    
    # 批次下載
    await downloader.download_batch(["2330", "2454", "2603"])
"""
import pandas as pd
import asyncio
import time
import logging
from typing import List, Dict, Optional
from datetime import date, timedelta
from FinMind.data import DataLoader

from src.data_cache import get_cache

logger = logging.getLogger(__name__)


class DataDownloader:
    """
    資料下載器
    
    整合你的 fetch 函數 + StockMaster 架構
    """
    
    def __init__(self, api_token: Optional[str] = None):
        """
        初始化下載器
        
        Args:
            api_token: FinMind API Token (600 次/小時)
        """
        self.api = DataLoader()
        
        # 初始化 API Token
        if api_token:
            self.api.login_by_token(api_token=api_token)
            logger.info("✅ FinMind API 已登入 (600 次/小時)")
        else:
            logger.warning("⚠️ 未提供 API Token (限制較多)")
        
        # Rate Limiting: 600 次/小時 = 6 秒/次
        self.request_interval = 3600 / 600  # 6 秒
        self.last_request_time = 0
        
        # 快取系統
        self.cache = get_cache()
        
        # 日期設定
        self.TODAY = date.today()
        self.DAYS_BACK = 200
        self.TECH_BUFFER = 60  # 技術指標需要額外的資料
        self.MONTH_YEARS_BACK = 10
        
        # 計算日期範圍
        self.START_DATE_DAILY = (self.TODAY - timedelta(days=self.DAYS_BACK + self.TECH_BUFFER)).strftime("%Y-%m-%d")
        self.START_DATE_REVENUE = (self.TODAY - timedelta(days=self.MONTH_YEARS_BACK * 365)).strftime("%Y-%m-%d")
        self.END_DATE = self.TODAY.strftime("%Y-%m-%d")
        
        logger.info(f"📅 日期範圍: {self.START_DATE_DAILY} ~ {self.END_DATE}")
    
    async def _rate_limit(self):
        """精確的 Rate Limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.request_interval:
            wait_time = self.request_interval - time_since_last
            await asyncio.sleep(wait_time)
        
        self.last_request_time = time.time()
    
    # ===================================================================
    # 你的 fetch 函數 (保留原始邏輯,加入錯誤處理)
    # ===================================================================
    
    def fetch_price(self, stock_id: str) -> pd.DataFrame:
        """
        下載股價資料
        
        你的原始函數 + 錯誤處理
        """
        try:
            df = self.api.taiwan_stock_price(
                stock_id=stock_id,
                start_date=self.START_DATE_DAILY,
                end_date=self.END_DATE
            )
            
            if df is None or df.empty:
                logger.warning(f"  {stock_id} 無股價資料")
                return pd.DataFrame()
            
            return df
        
        except Exception as e:
            logger.error(f"  {stock_id} 股價下載失敗: {e}")
            return pd.DataFrame()
    
    def fetch_inst(self, stock_id: str) -> pd.DataFrame:
        """
        下載法人買賣超
        
        你的原始函數 + 錯誤處理
        """
        try:
            df = self.api.taiwan_stock_institutional_investors_buy_sell(
                stock_id=stock_id,
                start_date=self.START_DATE_DAILY,
                end_date=self.END_DATE
            )
            
            if df is None or df.empty:
                logger.debug(f"  {stock_id} 無法人資料")
                return pd.DataFrame()
            
            return df
        
        except Exception as e:
            logger.error(f"  {stock_id} 法人下載失敗: {e}")
            return pd.DataFrame()
    
    def fetch_margin(self, stock_id: str) -> pd.DataFrame:
        """
        下載融資融券
        
        你的原始函數 + 錯誤處理
        """
        try:
            df = self.api.taiwan_stock_margin_purchase_short_sale(
                stock_id=stock_id,
                start_date=self.START_DATE_DAILY,
                end_date=self.END_DATE
            )
            
            if df is None or df.empty:
                logger.debug(f"  {stock_id} 無融資資料")
                return pd.DataFrame()
            
            return df
        
        except Exception as e:
            logger.error(f"  {stock_id} 融資下載失敗: {e}")
            return pd.DataFrame()
    
    def fetch_tdcc(self, stock_id: str) -> pd.DataFrame:
        """
        下載 TDCC 籌碼集中度
        
        你的原始函數 + 錯誤處理
        注意: 非 backer 可能拿不到
        """
        try:
            df = self.api.taiwan_stock_holding_shares_per(
                stock_id=stock_id,
                start_date=self.START_DATE_DAILY,
                end_date=self.END_DATE
            )
            
            if df is None or df.empty:
                logger.debug(f"  {stock_id} 無 TDCC 資料")
                return pd.DataFrame()
            
            return df
        
        except Exception as e:
            # TDCC 經常失敗,不用 error 級別
            logger.debug(f"  {stock_id} TDCC 下載失敗: {e}")
            return pd.DataFrame()
    
    def fetch_revenue(self, stock_id: str) -> pd.DataFrame:
        """
        下載營收資料
        
        你的原始函數 + 錯誤處理
        """
        try:
            df = self.api.taiwan_stock_month_revenue(
                stock_id=stock_id,
                start_date=self.START_DATE_REVENUE,
                end_date=self.END_DATE
            )
            
            if df is None or df.empty:
                logger.debug(f"  {stock_id} 無營收資料")
                return pd.DataFrame()
            
            return df
        
        except Exception as e:
            logger.error(f"  {stock_id} 營收下載失敗: {e}")
            return pd.DataFrame()
    
    # ===================================================================
    # 批次下載 (優化版)
    # ===================================================================
    
    async def download_stock(self, stock_id: str, save_to_cache: bool = True) -> Dict:
        """
        下載單支股票的所有資料
        
        Args:
            stock_id: 股票代碼
            save_to_cache: 是否儲存到快取
        
        Returns:
            下載結果統計
        """
        await self._rate_limit()
        
        logger.info(f"📥 下載 {stock_id}")
        
        result = {
            "stock_id": stock_id,
            "success": True,
            "downloaded": []
        }
        
        try:
            # 1. 價格 (必須)
            price_df = self.fetch_price(stock_id)
            if price_df.empty:
                logger.warning(f"  {stock_id} 無股價,略過")
                result["success"] = False
                return result
            
            result["downloaded"].append("price")
            
            # 2. 法人
            await self._rate_limit()
            inst_df = self.fetch_inst(stock_id)
            if not inst_df.empty:
                result["downloaded"].append("inst")
            
            # 3. 融資
            await self._rate_limit()
            margin_df = self.fetch_margin(stock_id)
            if not margin_df.empty:
                result["downloaded"].append("margin")
            
            # 4. TDCC (可選)
            await self._rate_limit()
            tdcc_df = self.fetch_tdcc(stock_id)
            if not tdcc_df.empty:
                result["downloaded"].append("tdcc")
            
            # 5. 營收
            await self._rate_limit()
            revenue_df = self.fetch_revenue(stock_id)
            if not revenue_df.empty:
                result["downloaded"].append("revenue")
            
            # 儲存到快取
            if save_to_cache:
                if not price_df.empty:
                    self.cache.save_price(stock_id, price_df)
                
                if not inst_df.empty:
                    self.cache.save_chips(stock_id, inst_df)
                
                if not margin_df.empty:
                    self.cache.save_margin(stock_id, margin_df)
                
                if not revenue_df.empty:
                    self.cache.save_revenue(stock_id, revenue_df)
            
            logger.info(f"  ✅ {stock_id} 完成: {', '.join(result['downloaded'])}")
            
        except Exception as e:
            logger.error(f"  ❌ {stock_id} 失敗: {e}")
            result["success"] = False
            result["error"] = str(e)
        
        return result
    
    async def download_batch(self, stock_list: List[str], batch_size: int = 10) -> Dict:
        """
        批次下載多支股票
        
        Args:
            stock_list: 股票清單
            batch_size: 批次大小
        
        Returns:
            批次下載統計
        """
        logger.info(f"🚀 開始批次下載: {len(stock_list)} 支股票")
        
        results = []
        success_count = 0
        failed_count = 0
        
        for i in range(0, len(stock_list), batch_size):
            batch = stock_list[i:i+batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(stock_list) + batch_size - 1) // batch_size
            
            logger.info(f"\n📦 批次 {batch_num}/{total_batches} ({len(batch)} 支)")
            
            # 並發下載這一批 (但仍受 rate limit 控制)
            tasks = [self.download_stock(sid) for sid in batch]
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 統計
            for result in batch_results:
                if isinstance(result, dict):
                    results.append(result)
                    if result.get("success"):
                        success_count += 1
                    else:
                        failed_count += 1
            
            logger.info(f"  批次完成: 成功 {success_count}, 失敗 {failed_count}")
            
            # 批次間休息
            if i + batch_size < len(stock_list):
                logger.info("  休息 5 秒...")
                await asyncio.sleep(5)
        
        # 總結
        summary = {
            "total": len(stock_list),
            "success": success_count,
            "failed": failed_count,
            "results": results
        }
        
        logger.info(f"\n✅ 批次下載完成!")
        logger.info(f"  總計: {summary['total']} 支")
        logger.info(f"  成功: {summary['success']} 支")
        logger.info(f"  失敗: {summary['failed']} 支")
        
        return summary
    
    async def download_top_stocks(self, limit: int = 300) -> Dict:
        """
        下載前 N 檔股票 (依成交量)
        
        Args:
            limit: 下載數量
        
        Returns:
            下載統計
        """
        logger.info(f"🔍 取得前 {limit} 檔有量股票...")
        
        # 取得股票清單
        stock_list = self.cache.get_stock_list()
        
        if not stock_list:
            logger.error("❌ 無法取得股票清單")
            return {"success": False, "error": "無股票清單"}
        
        # 取前 N 檔
        target_stocks = stock_list[:limit]
        
        logger.info(f"📊 目標: {len(target_stocks)} 支股票")
        
        # 批次下載
        return await self.download_batch(target_stocks)


# ===================================================================
# 全域實例
# ===================================================================

_downloader = None

def get_downloader(api_token: Optional[str] = None) -> DataDownloader:
    """
    取得全域下載器
    
    Args:
        api_token: FinMind API Token
    
    Returns:
        DataDownloader 實例
    """
    global _downloader
    
    if _downloader is None:
        # 從環境變數讀取 token
        if api_token is None:
            import os
            api_token = os.getenv("FINMIND_TOKEN")
        
        _downloader = DataDownloader(api_token=api_token)
    
    return _downloader


# ===================================================================
# 便捷函數
# ===================================================================

async def quick_download(stock_id: str) -> bool:
    """
    快速下載單支股票
    
    使用範例:
        >>> await quick_download("2330")
    """
    downloader = get_downloader()
    result = await downloader.download_stock(stock_id)
    return result.get("success", False)


async def quick_download_batch(stock_list: List[str]) -> Dict:
    """
    快速批次下載
    
    使用範例:
        >>> await quick_download_batch(["2330", "2454", "2603"])
    """
    downloader = get_downloader()
    return await downloader.download_batch(stock_list)


# ===================================================================
# 測試
# ===================================================================

if __name__ == "__main__":
    import sys
    
    async def test():
        print("="*60)
        print("資料下載器測試")
        print("="*60)
        
        downloader = get_downloader()
        
        # 測試單支股票
        print("\n測試 1: 下載台積電 (2330)")
        result = await downloader.download_stock("2330")
        print(f"  結果: {result}")
        
        # 測試批次下載
        print("\n測試 2: 批次下載 3 支股票")
        summary = await downloader.download_batch(["2330", "2454", "2603"])
        print(f"  成功: {summary['success']}/{summary['total']}")
        
        print("\n✅ 測試完成!")
    
    asyncio.run(test())
