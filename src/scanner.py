#!/usr/bin/env python3
"""
【策略掃描器 v5.0】整合版

整合所有策略到單一檔案：
1. Rick 策略 - 投信連續買超
2. 成本策略 - 接近投信成本價
3. 籌碼策略 - 法人同步買超
4. 外資策略 - 外資連續買超
"""
import os
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from enum import Enum, auto

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

DATA_DIR = Path(os.getenv('DATA_DIR', './data'))
CACHE_DIR = DATA_DIR / 'cache'


class Strategy(Enum):
    """策略類型"""
    RICK = auto()          # 投信連買
    IT_COST = auto()       # 投信成本
    CHIP = auto()          # 籌碼集中
    FOREIGN = auto()       # 外資連買
    ALL = auto()           # 全部


class Scanner:
    """
    策略掃描器 v5.0
    
    特點：
    - 整合所有策略
    - 只讀取本地快取
    - 快速掃描
    """
    
    def __init__(self):
        self.combined_dir = CACHE_DIR / 'combined'
    
    def get_cached_stocks(self) -> List[str]:
        """取得有快取的股票"""
        stocks = []
        if self.combined_dir.exists():
            for f in self.combined_dir.glob('*.csv'):
                sid = f.stem
                if len(sid) == 4 and sid.isdigit():
                    stocks.append(sid)
        return sorted(stocks)
    
    def load_data(self, stock_id: str, days: int = 60) -> pd.DataFrame:
        """載入股票資料"""
        cache_file = self.combined_dir / f'{stock_id}.csv'
        if not cache_file.exists():
            return pd.DataFrame()
        
        try:
            df = pd.read_csv(cache_file)
            if not df.empty and 'date' in df.columns:
                return df.sort_values('date').tail(days)
        except:
            pass
        
        return pd.DataFrame()
    
    # === 策略實現 ===
    
    def check_rick(self, df: pd.DataFrame) -> bool:
        """
        Rick 策略：投信連續買超
        
        條件：
        1. 最近 5 天投信至少買超 3 天
        2. 近 5 日投信淨買 > 0
        3. 股價在月線之上
        """
        if df.empty or len(df) < 20:
            return False
        
        if 'Investment_Trust_buy' not in df.columns:
            return False
        
        recent = df.tail(5)
        
        # 計算每日投信淨買
        buy_days = 0
        total_net = 0
        
        for _, row in recent.iterrows():
            it_buy = float(row.get('Investment_Trust_buy', 0))
            it_sell = float(row.get('Investment_Trust_sell', 0))
            net = it_buy - it_sell
            total_net += net
            if net > 0:
                buy_days += 1
        
        # 條件 1, 2
        if buy_days < 3 or total_net <= 0:
            return False
        
        # 條件 3: 股價在月線之上
        ma20 = df['close'].astype(float).tail(20).mean()
        current_price = float(df.iloc[-1]['close'])
        
        if current_price < ma20:
            return False
        
        return True
    
    def check_it_cost(self, df: pd.DataFrame) -> bool:
        """
        投信成本策略：股價接近投信成本
        
        條件：
        1. 近 20 日投信有買超
        2. 股價在投信成本 ±5% 範圍內
        3. 投信持續持有 (沒有大量賣出)
        """
        if df.empty or len(df) < 20:
            return False
        
        if 'Investment_Trust_buy' not in df.columns:
            return False
        
        recent = df.tail(20)
        
        # 計算投信成本
        total_buy = 0
        total_buy_value = 0
        total_sell = 0
        
        for _, row in recent.iterrows():
            it_buy = float(row.get('Investment_Trust_buy', 0))
            it_sell = float(row.get('Investment_Trust_sell', 0))
            price = float(row['close'])
            
            total_buy += it_buy
            total_buy_value += it_buy * price
            total_sell += it_sell
        
        # 條件 1: 有買超
        net_buy = total_buy - total_sell
        if net_buy <= 0:
            return False
        
        # 計算成本
        if total_buy > 0:
            avg_cost = total_buy_value / total_buy
        else:
            return False
        
        # 條件 2: 股價接近成本
        current_price = float(df.iloc[-1]['close'])
        diff_pct = abs(current_price - avg_cost) / avg_cost * 100
        
        if diff_pct > 5:
            return False
        
        # 條件 3: 沒有大量賣出 (賣出 < 買入的 30%)
        if total_sell > total_buy * 0.3:
            return False
        
        return True
    
    def check_chip(self, df: pd.DataFrame) -> bool:
        """
        籌碼策略：外資投信同步買超
        
        條件：
        1. 近 5 日外資淨買 > 0
        2. 近 5 日投信淨買 > 0
        3. 三大法人合計淨買 > 0
        """
        if df.empty or len(df) < 5:
            return False
        
        if 'Investment_Trust_buy' not in df.columns:
            return False
        
        recent = df.tail(5)
        
        fi_net = 0
        it_net = 0
        dealer_net = 0
        
        for _, row in recent.iterrows():
            fi_net += float(row.get('Foreign_Investor_buy', 0)) - float(row.get('Foreign_Investor_sell', 0))
            it_net += float(row.get('Investment_Trust_buy', 0)) - float(row.get('Investment_Trust_sell', 0))
            dealer_net += float(row.get('Dealer_self_buy', 0)) - float(row.get('Dealer_self_sell', 0))
        
        # 三個條件
        if fi_net <= 0:
            return False
        if it_net <= 0:
            return False
        if (fi_net + it_net + dealer_net) <= 0:
            return False
        
        return True
    
    def check_foreign(self, df: pd.DataFrame) -> bool:
        """
        外資策略：外資連續買超
        
        條件：
        1. 最近 5 天外資至少買超 3 天
        2. 近 5 日外資淨買 > 1000 張
        3. 股價在季線之上
        """
        if df.empty or len(df) < 60:
            return False
        
        if 'Foreign_Investor_buy' not in df.columns:
            return False
        
        recent = df.tail(5)
        
        buy_days = 0
        total_net = 0
        
        for _, row in recent.iterrows():
            fi_buy = float(row.get('Foreign_Investor_buy', 0))
            fi_sell = float(row.get('Foreign_Investor_sell', 0))
            net = fi_buy - fi_sell
            total_net += net
            if net > 0:
                buy_days += 1
        
        # 條件 1, 2
        if buy_days < 3:
            return False
        if total_net < 1000000:  # 1000 張 = 1000 * 1000 股
            return False
        
        # 條件 3: 股價在季線之上
        ma60 = df['close'].astype(float).mean()
        current_price = float(df.iloc[-1]['close'])
        
        if current_price < ma60:
            return False
        
        return True
    
    # === 掃描方法 ===
    
    def scan(self, strategy: str, limit: int = 20) -> List[str]:
        """
        執行單一策略掃描
        
        Args:
            strategy: 策略名稱 (rick, cost, chip, foreign)
            limit: 最多返回數量
        
        Returns:
            符合條件的股票清單
        """
        stocks = self.get_cached_stocks()
        results = []
        
        strategy_map = {
            'rick': self.check_rick,
            'cost': self.check_it_cost,
            'it_cost': self.check_it_cost,
            'chip': self.check_chip,
            'foreign': self.check_foreign,
        }
        
        check_func = strategy_map.get(strategy.lower())
        if not check_func:
            logger.warning(f"未知策略: {strategy}")
            return []
        
        for stock_id in stocks:
            if len(results) >= limit:
                break
            
            df = self.load_data(stock_id)
            if check_func(df):
                results.append(stock_id)
        
        logger.info(f"📊 {strategy} 策略掃描完成: {len(results)} 檔")
        return results
    
    def scan_all(self, limit: int = 10) -> Dict[str, List[str]]:
        """
        執行所有策略掃描
        
        Returns:
            各策略結果字典
        """
        results = {
            'rick': self.scan('rick', limit),
            'cost': self.scan('cost', limit),
            'chip': self.scan('chip', limit),
        }
        
        logger.info(f"📊 全市場掃描完成")
        return results
    
    def get_stock_score(self, stock_id: str) -> Dict:
        """
        取得股票評分
        
        Returns:
            包含各策略評分的字典
        """
        df = self.load_data(stock_id)
        
        if df.empty:
            return {'score': 0, 'strategies': []}
        
        score = 0
        strategies = []
        
        if self.check_rick(df):
            score += 30
            strategies.append('Rick')
        
        if self.check_it_cost(df):
            score += 25
            strategies.append('成本')
        
        if self.check_chip(df):
            score += 25
            strategies.append('籌碼')
        
        if self.check_foreign(df):
            score += 20
            strategies.append('外資')
        
        return {
            'score': score,
            'strategies': strategies
        }


# === 便捷函數 ===

def scan_rick(limit: int = 20) -> List[str]:
    """掃描 Rick 策略"""
    return Scanner().scan('rick', limit)


def scan_cost(limit: int = 20) -> List[str]:
    """掃描成本策略"""
    return Scanner().scan('cost', limit)


def scan_chip(limit: int = 20) -> List[str]:
    """掃描籌碼策略"""
    return Scanner().scan('chip', limit)


def scan_all(limit: int = 10) -> Dict[str, List[str]]:
    """掃描所有策略"""
    return Scanner().scan_all(limit)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    scanner = Scanner()
    
    print("📊 策略掃描")
    print("="*40)
    
    results = scanner.scan_all(limit=5)
    
    for strategy, stocks in results.items():
        print(f"\n🎯 {strategy.upper()}: {len(stocks)} 檔")
        for sid in stocks:
            print(f"   • {sid}")
