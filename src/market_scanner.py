#!/usr/bin/env python3
"""
【Market Scanner v6.0】市場掃描器 - v6 整合版

整合特性:
1. ✅ 與 v6 data_cache 完全相容
2. ✅ 支援本地快取資料讀取
3. ✅ 完整的策略類型定義
4. ✅ 優化的股票篩選 (只處理個股)
5. ✅ Combined 資料優先使用
6. ✅ Web API 友好的錯誤處理
"""
import os
import logging
from enum import Enum, auto
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

# === 策略類型枚舉 ===
class StrategyType(Enum):
    """策略類型"""
    RICK = auto()              # Rick 策略 (投信連買強勢)
    IT_COST = auto()           # 投信成本策略
    CHIP = auto()              # 籌碼集中策略
    INVESTMENT_TRUST = auto()  # 投信買超策略
    FOREIGN = auto()           # 外資策略
    DEALER = auto()            # 自營商策略
    HOT = auto()               # 熱門股
    CUSTOM = auto()            # 自訂策略


class MarketScanner:
    """
    市場掃描器 v6.0
    
    功能:
    - 多種選股策略
    - 本地快取優先
    - 智能資料整合
    - 只處理一般個股
    """
    
    def __init__(self):
        self.cache = None
        self.cache_dir = Path("data/cache")
        self._init_cache()
    
    def _init_cache(self):
        """初始化快取"""
        try:
            from src.data_cache import get_cache
            self.cache = get_cache()
            logger.info("✅ 快取系統已連接")
        except Exception as e:
            logger.warning(f"⚠️ 快取載入失敗,使用檔案模式: {e}")
            self.cache = None
    
    def get_all_cached_stocks(self) -> List[str]:
        """
        取得所有快取股票 (只包含個股)
        
        優先順序:
        1. 從 cache 系統取得 (已篩選)
        2. 掃描本地檔案並篩選
        """
        # 方法 1: 從快取系統取得 (已篩選過)
        if self.cache:
            try:
                stocks = self.cache.get_stock_list()
                if stocks:
                    return stocks
            except Exception as e:
                logger.debug(f"快取取得失敗: {e}")
        
        # 方法 2: 直接掃描目錄
        stock_set = set()
        
        for sub_dir in ['combined', 'price', 'chips']:
            dir_path = self.cache_dir / sub_dir
            if dir_path.exists():
                for f in dir_path.glob('*.csv'):
                    stock_id = f.stem
                    # 只保留個股 (4碼數字, 非00開頭)
                    if (len(stock_id) == 4 and 
                        stock_id.isdigit() and 
                        not stock_id.startswith('00')):
                        code = int(stock_id)
                        # 1000-4999 範圍
                        if 1000 <= code < 5000:
                            stock_set.add(stock_id)
        
        return sorted(list(stock_set))
    
    def scan(self, strategy: StrategyType, limit: int = 20) -> List[str]:
        """
        執行策略掃描
        
        Args:
            strategy: 策略類型
            limit: 返回數量限制
        
        Returns:
            符合條件的股票代碼列表
        """
        try:
            logger.info(f"🔍 執行策略: {strategy.name}, 限制: {limit}")
            
            if strategy == StrategyType.RICK:
                return self.scan_for_rick(limit)
            elif strategy == StrategyType.IT_COST:
                return self.scan_for_it_cost(limit)
            elif strategy == StrategyType.CHIP:
                return self.scan_for_chip(limit)
            elif strategy == StrategyType.INVESTMENT_TRUST:
                return self.scan_for_investment_trust(limit)
            elif strategy == StrategyType.FOREIGN:
                return self.scan_for_foreign(limit)
            elif strategy == StrategyType.DEALER:
                return self.scan_for_dealer(limit)
            elif strategy == StrategyType.CUSTOM:
                return self.scan_for_custom(limit)
            else:
                return self.get_all_cached_stocks()[:limit]
                
        except Exception as e:
            logger.error(f"掃描錯誤: {e}")
            import traceback
            traceback.print_exc()
            return self.get_all_cached_stocks()[:limit]
    
    # === 各種策略實作 ===
    
    def scan_for_rick(self, limit: int = 20) -> List[str]:
        """
        Rick 策略 - 投信連續買超強勢股
        
        條件:
        1. 近 5 日投信買超至少 3 天
        2. 總淨買超量大
        3. 股價在合理範圍
        """
        results = []
        stocks = self.get_all_cached_stocks()
        
        logger.info(f"   掃描 {len(stocks)} 支股票...")
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=20)
                if df.empty or len(df) < 5:
                    continue
                
                # 計算投信淨買超
                it_net = self._calc_it_net(df)
                if it_net is None:
                    continue
                
                recent_5 = it_net.tail(5)
                
                # 條件：近 5 日至少 3 天買超
                buy_days = (recent_5 > 0).sum()
                total_net = recent_5.sum()
                
                if buy_days >= 3 and total_net > 0:
                    # 檢查股價合理性
                    if 'close' in df.columns:
                        price = df.iloc[-1]['close']
                        if 10 <= price <= 300:  # 合理價格範圍
                            results.append((stock_id, total_net, buy_days))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        # 按總淨買超排序
        results.sort(key=lambda x: x[1], reverse=True)
        
        logger.info(f"   找到 {len(results)} 支符合條件")
        return [r[0] for r in results[:limit]]
    
    def scan_for_it_cost(self, limit: int = 20) -> List[str]:
        """
        投信成本策略 - 現價接近投信成本
        
        條件:
        1. 計算投信 20 日加權平均成本
        2. 現價 <= 成本 × 1.05
        3. 有足夠投信買超量
        """
        results = []
        stocks = self.get_all_cached_stocks()
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=30)
                if df.empty or len(df) < 20:
                    continue
                
                # 必要欄位
                required = ['close', 'Investment_Trust_buy', 'Investment_Trust_sell']
                if not all(c in df.columns for c in required):
                    continue
                
                recent = df.tail(20)
                it_buy = recent['Investment_Trust_buy'].sum()
                
                # 有足夠買超量
                if it_buy > 1000:  # 至少 1000 張
                    # 加權平均成本
                    weighted_cost = (recent['Investment_Trust_buy'] * recent['close']).sum() / it_buy
                    current_price = df.iloc[-1]['close']
                    
                    # 現價接近或低於成本
                    ratio = current_price / weighted_cost
                    if 0.9 <= ratio <= 1.05:
                        results.append((stock_id, ratio, it_buy))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        # 按接近程度排序 (越接近 1.0 越好)
        results.sort(key=lambda x: abs(x[1] - 1.0))
        
        logger.info(f"   找到 {len(results)} 支符合條件")
        return [r[0] for r in results[:limit]]
    
    def scan_for_chip(self, limit: int = 20) -> List[str]:
        """
        籌碼集中策略 - 三大法人持續買超
        
        條件:
        1. 近 10 日三大法人總淨買超
        2. 買超力道強
        """
        results = []
        stocks = self.get_all_cached_stocks()
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=15)
                if df.empty or len(df) < 10:
                    continue
                
                recent = df.tail(10)
                total_net = 0
                
                # 投信
                it_net = self._calc_it_net(recent)
                if it_net is not None:
                    total_net += it_net.sum()
                
                # 外資
                fg_net = self._calc_foreign_net(recent)
                if fg_net is not None:
                    total_net += fg_net.sum()
                
                # 自營商
                dl_net = self._calc_dealer_net(recent)
                if dl_net is not None:
                    total_net += dl_net.sum()
                
                if total_net > 500:  # 至少 500 張淨買超
                    results.append((stock_id, total_net))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        results.sort(key=lambda x: x[1], reverse=True)
        
        logger.info(f"   找到 {len(results)} 支符合條件")
        return [r[0] for r in results[:limit]]
    
    def scan_for_investment_trust(self, limit: int = 20) -> List[str]:
        """投信買超策略 - 單日投信大買"""
        results = []
        stocks = self.get_all_cached_stocks()
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=5)
                if df.empty:
                    continue
                
                it_net = self._calc_it_net(df)
                if it_net is not None:
                    latest_net = it_net.iloc[-1]
                    if latest_net > 100:  # 買超 100 張以上
                        results.append((stock_id, latest_net))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        results.sort(key=lambda x: x[1], reverse=True)
        return [r[0] for r in results[:limit]]
    
    def scan_for_foreign(self, limit: int = 20) -> List[str]:
        """外資買超策略"""
        results = []
        stocks = self.get_all_cached_stocks()
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=10)
                if df.empty:
                    continue
                
                fg_net = self._calc_foreign_net(df)
                if fg_net is not None:
                    recent_net = fg_net.tail(5).sum()
                    if recent_net > 500:
                        results.append((stock_id, recent_net))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        results.sort(key=lambda x: x[1], reverse=True)
        return [r[0] for r in results[:limit]]
    
    def scan_for_dealer(self, limit: int = 20) -> List[str]:
        """自營商買超策略"""
        results = []
        stocks = self.get_all_cached_stocks()
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=10)
                if df.empty:
                    continue
                
                dl_net = self._calc_dealer_net(df)
                if dl_net is not None:
                    recent_net = dl_net.tail(5).sum()
                    if recent_net > 100:
                        results.append((stock_id, recent_net))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        results.sort(key=lambda x: x[1], reverse=True)
        return [r[0] for r in results[:limit]]
    
    def scan_for_custom(self, limit: int = 20) -> List[str]:
        """
        自訂策略 - 綜合條件
        
        條件:
        1. 投信近 5 日買超
        2. 股價在 20-200 之間
        3. 成交量 > 500 張
        """
        results = []
        stocks = self.get_all_cached_stocks()
        
        for stock_id in stocks:
            try:
                df = self._get_stock_data(stock_id, days=10)
                if df.empty or len(df) < 5:
                    continue
                
                latest = df.iloc[-1]
                
                # 條件檢查
                if 'close' not in df.columns or 'Trading_Volume' not in df.columns:
                    continue
                
                price = latest['close']
                volume = latest['Trading_Volume'] / 1000  # 轉張
                
                # 價格和成交量篩選
                if not (20 <= price <= 200 and volume > 500):
                    continue
                
                # 投信買超
                it_net = self._calc_it_net(df)
                if it_net is not None:
                    recent_net = it_net.tail(5).sum()
                    if recent_net > 0:
                        score = recent_net * volume  # 綜合評分
                        results.append((stock_id, score))
                
            except Exception as e:
                logger.debug(f"處理 {stock_id} 失敗: {e}")
        
        results.sort(key=lambda x: x[1], reverse=True)
        return [r[0] for r in results[:limit]]
    
    # === 輔助方法 ===
    
    def _get_stock_data(self, stock_id: str, days: int = 90) -> pd.DataFrame:
        """
        取得股票資料
        
        優先順序:
        1. Cache 系統 (整合資料)
        2. Combined 檔案
        3. Price + Chips 合併
        """
        # 方法 1: 使用快取系統
        if self.cache:
            try:
                df = self.cache.get_price(stock_id, days=days)
                if not df.empty:
                    # 嘗試合併籌碼資料
                    try:
                        df_chips = self.cache.get_chips(stock_id, days=days)
                        if not df_chips.empty:
                            # 合併籌碼資料
                            df = self._merge_chips_data(df, df_chips)
                    except:
                        pass
                    return df
            except Exception as e:
                logger.debug(f"快取讀取失敗: {e}")
        
        # 方法 2: 讀取 combined 檔案
        combined_file = self.cache_dir / 'combined' / f'{stock_id}.csv'
        if combined_file.exists():
            try:
                return pd.read_csv(combined_file)
            except Exception as e:
                logger.debug(f"Combined 讀取失敗: {e}")
        
        # 方法 3: 合併 price + chips
        price_file = self.cache_dir / 'price' / f'{stock_id}.csv'
        chips_file = self.cache_dir / 'chips' / f'{stock_id}.csv'
        
        if price_file.exists():
            try:
                df_price = pd.read_csv(price_file)
                
                if chips_file.exists():
                    df_chips = pd.read_csv(chips_file)
                    df = self._merge_chips_data(df_price, df_chips)
                    return df
                
                return df_price
            except Exception as e:
                logger.debug(f"檔案讀取失敗: {e}")
        
        return pd.DataFrame()
    
    def _merge_chips_data(self, df_price: pd.DataFrame, df_chips: pd.DataFrame) -> pd.DataFrame:
        """合併價格和籌碼資料"""
        try:
            # 確保有 date 欄位
            if 'date' not in df_price.columns or 'date' not in df_chips.columns:
                return df_price
            
            # 籌碼資料轉寬表
            if 'name' in df_chips.columns:
                # Pivot 籌碼資料
                chips_pivot = df_chips.pivot_table(
                    index='date',
                    columns='name',
                    values=['buy', 'sell'],
                    aggfunc='sum'
                ).reset_index()
                
                # 扁平化欄位名稱
                chips_pivot.columns = ['_'.join(col).strip('_') if col[0] != 'date' else col[0] 
                                      for col in chips_pivot.columns.values]
                
                # 重新命名為標準欄位
                rename_map = {}
                for col in chips_pivot.columns:
                    if 'Foreign_Investor' in col:
                        if 'buy' in col:
                            rename_map[col] = 'Foreign_Investor_buy'
                        elif 'sell' in col:
                            rename_map[col] = 'Foreign_Investor_sell'
                    elif 'Investment_Trust' in col:
                        if 'buy' in col:
                            rename_map[col] = 'Investment_Trust_buy'
                        elif 'sell' in col:
                            rename_map[col] = 'Investment_Trust_sell'
                    elif 'Dealer' in col:
                        if 'buy' in col:
                            rename_map[col] = 'Dealer_self_buy'
                        elif 'sell' in col:
                            rename_map[col] = 'Dealer_self_sell'
                
                chips_pivot.rename(columns=rename_map, inplace=True)
                
                # 合併
                df = pd.merge(df_price, chips_pivot, on='date', how='left')
                return df
            else:
                # 直接合併
                df = pd.merge(df_price, df_chips, on=['date', 'stock_id'], how='left')
                return df
                
        except Exception as e:
            logger.debug(f"合併失敗: {e}")
            return df_price
    
    def _calc_it_net(self, df: pd.DataFrame) -> Optional[pd.Series]:
        """計算投信淨買超"""
        if 'Investment_Trust_buy' in df.columns and 'Investment_Trust_sell' in df.columns:
            return df['Investment_Trust_buy'] - df['Investment_Trust_sell']
        return None
    
    def _calc_foreign_net(self, df: pd.DataFrame) -> Optional[pd.Series]:
        """計算外資淨買超"""
        if 'Foreign_Investor_buy' in df.columns and 'Foreign_Investor_sell' in df.columns:
            return df['Foreign_Investor_buy'] - df['Foreign_Investor_sell']
        return None
    
    def _calc_dealer_net(self, df: pd.DataFrame) -> Optional[pd.Series]:
        """計算自營商淨買超"""
        if 'Dealer_self_buy' in df.columns and 'Dealer_self_sell' in df.columns:
            return df['Dealer_self_buy'] - df['Dealer_self_sell']
        return None


# === 全域實例 ===
_scanner_instance = None

def get_scanner() -> MarketScanner:
    """取得掃描器實例"""
    global _scanner_instance
    if _scanner_instance is None:
        _scanner_instance = MarketScanner()
    return _scanner_instance


# === 測試 ===
if __name__ == "__main__":
    import sys
    
    scanner = MarketScanner()
    
    print("="*60)
    print("Market Scanner v6.0 測試")
    print("="*60)
    
    # 取得股票清單
    stocks = scanner.get_all_cached_stocks()
    print(f"\n✅ 快取股票: {len(stocks)} 支")
    print(f"   前10支: {stocks[:10]}")
    
    # 測試各種策略
    strategies = [
        (StrategyType.RICK, "Rick 策略"),
        (StrategyType.IT_COST, "投信成本"),
        (StrategyType.CHIP, "籌碼集中"),
        (StrategyType.INVESTMENT_TRUST, "投信買超"),
    ]
    
    for strategy, name in strategies:
        print(f"\n=== {name} ===")
        results = scanner.scan(strategy, limit=5)
        if results:
            for i, stock in enumerate(results, 1):
                print(f"  {i}. {stock}")
        else:
            print("  (無符合條件)")