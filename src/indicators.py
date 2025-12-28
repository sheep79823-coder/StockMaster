#!/usr/bin/env python3
"""
【技術指標模組】src/indicators.py

提供完整的技術指標和基本面指標計算

包含:
- 技術指標: MA, RSI, MACD, KD, 布林通道, ATR
- 基本面指標: 營收成長率, EPS 成長率
- 籌碼指標: TDCC 集中度, 法人買賣超累積

使用範例:
    from src.indicators import add_all_indicators
    
    df = add_all_indicators(df)
"""
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


class TechnicalIndicators:
    """技術指標計算器"""
    
    @staticmethod
    def add_ma(df: pd.DataFrame, periods: list = [5, 10, 20, 60, 120]) -> pd.DataFrame:
        """
        添加移動平均線
        
        Args:
            df: 包含 close 和 Trading_Volume 的 DataFrame
            periods: MA 週期列表
        
        Returns:
            添加了 MA 的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        for period in periods:
            df[f"ma_{period}"] = df["close"].rolling(period).mean()
            
            if "Trading_Volume" in df.columns:
                df[f"vol_ma_{period}"] = df["Trading_Volume"].rolling(period).mean()
        
        return df
    
    @staticmethod
    def add_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        添加 RSI (相對強弱指標)
        
        Args:
            df: 包含 close 的 DataFrame
            period: RSI 週期
        
        Returns:
            添加了 RSI 的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        delta = df["close"].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        df[f"rsi_{period}"] = 100 - (100 / (1 + rs))
        
        return df
    
    @staticmethod
    def add_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
        """
        添加 MACD (指數平滑移動平均線)
        
        Args:
            df: 包含 close 的 DataFrame
            fast: 快線週期
            slow: 慢線週期
            signal: 訊號線週期
        
        Returns:
            添加了 MACD 的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        ema_fast = df["close"].ewm(span=fast, adjust=False).mean()
        ema_slow = df["close"].ewm(span=slow, adjust=False).mean()
        
        df["macd"] = ema_fast - ema_slow
        df["macd_signal"] = df["macd"].ewm(span=signal, adjust=False).mean()
        df["macd_hist"] = df["macd"] - df["macd_signal"]
        
        return df
    
    @staticmethod
    def add_bollinger_bands(df: pd.DataFrame, period: int = 20, std: float = 2.0) -> pd.DataFrame:
        """
        添加布林通道 (Bollinger Bands)
        
        Args:
            df: 包含 close 的 DataFrame
            period: 週期
            std: 標準差倍數
        
        Returns:
            添加了布林通道的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        df["bb_middle"] = df["close"].rolling(period).mean()
        bb_std = df["close"].rolling(period).std()
        
        df["bb_upper"] = df["bb_middle"] + (std * bb_std)
        df["bb_lower"] = df["bb_middle"] - (std * bb_std)
        df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["bb_middle"] * 100
        
        # BB 位置 (%B)
        df["bb_pct"] = (df["close"] - df["bb_lower"]) / (df["bb_upper"] - df["bb_lower"]) * 100
        
        return df
    
    @staticmethod
    def add_kd(df: pd.DataFrame, n: int = 9, m1: int = 3, m2: int = 3) -> pd.DataFrame:
        """
        添加 KD 指標 (隨機指標)
        
        Args:
            df: 包含 high, low, close 的 DataFrame
            n: RSV 週期
            m1: K 值平滑週期
            m2: D 值平滑週期
        
        Returns:
            添加了 KD 的 DataFrame
        """
        if not all(col in df.columns for col in ["high", "low", "close"]):
            logger.warning("KD 需要 high, low, close 欄位")
            return df
        
        df = df.sort_values("date").copy()
        
        low_min = df["low"].rolling(window=n).min()
        high_max = df["high"].rolling(window=n).max()
        
        rsv = (df["close"] - low_min) / (high_max - low_min) * 100
        
        df["k"] = rsv.ewm(com=m1-1, adjust=False).mean()
        df["d"] = df["k"].ewm(com=m2-1, adjust=False).mean()
        df["j"] = 3 * df["k"] - 2 * df["d"]  # J 值
        
        return df
    
    @staticmethod
    def add_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        添加 ATR (真實波動幅度均值)
        
        Args:
            df: 包含 high, low, close 的 DataFrame
            period: ATR 週期
        
        Returns:
            添加了 ATR 的 DataFrame
        """
        if not all(col in df.columns for col in ["high", "low", "close"]):
            logger.warning("ATR 需要 high, low, close 欄位")
            return df
        
        df = df.sort_values("date").copy()
        
        high_low = df["high"] - df["low"]
        high_close = np.abs(df["high"] - df["close"].shift())
        low_close = np.abs(df["low"] - df["close"].shift())
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df[f"atr_{period}"] = true_range.rolling(period).mean()
        
        return df
    
    @staticmethod
    def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """
        一次添加所有技術指標
        
        Args:
            df: 原始資料
        
        Returns:
            添加了所有指標的 DataFrame
        """
        df = TechnicalIndicators.add_ma(df, periods=[5, 10, 20, 60, 120])
        df = TechnicalIndicators.add_rsi(df, period=14)
        df = TechnicalIndicators.add_macd(df)
        df = TechnicalIndicators.add_bollinger_bands(df)
        df = TechnicalIndicators.add_kd(df)
        df = TechnicalIndicators.add_atr(df)
        
        return df


class FundamentalIndicators:
    """基本面指標計算器"""
    
    @staticmethod
    def add_revenue_yoy_mom(df: pd.DataFrame) -> pd.DataFrame:
        """
        添加營收成長率
        
        Args:
            df: 包含 revenue 的 DataFrame
        
        Returns:
            添加了營收成長率的 DataFrame
        """
        if "revenue" not in df.columns:
            return df
        
        df = df.sort_values("date").copy()
        
        # 月增率 (MoM) - Month over Month
        df["revenue_mom"] = df["revenue"].pct_change(1) * 100
        
        # 年增率 (YoY) - Year over Year  
        df["revenue_yoy"] = df["revenue"].pct_change(12) * 100
        
        # 3 個月平均年增率 (更穩定)
        df["revenue_yoy_3m"] = df["revenue_yoy"].rolling(3).mean()
        
        # 營收趨勢 (3 個月 vs 前 3 個月)
        revenue_3m = df["revenue"].rolling(3).sum()
        revenue_3m_prev = revenue_3m.shift(3)
        df["revenue_trend"] = (revenue_3m - revenue_3m_prev) / revenue_3m_prev * 100
        
        return df
    
    @staticmethod
    def add_eps_growth(df: pd.DataFrame) -> pd.DataFrame:
        """
        添加 EPS 成長率
        
        Args:
            df: 包含 eps 的 DataFrame
        
        Returns:
            添加了 EPS 成長率的 DataFrame
        """
        if "eps" not in df.columns:
            return df
        
        df = df.sort_values("date").copy()
        
        # 季 YoY
        df["eps_yoy"] = df["eps"].pct_change(4) * 100
        
        # 累積 EPS
        df["eps_ttm"] = df["eps"].rolling(4).sum()  # TTM = Trailing 12 Months
        
        return df


class ChipsIndicators:
    """籌碼指標計算器"""
    
    @staticmethod
    def add_tdcc_concentration(df: pd.DataFrame) -> pd.DataFrame:
        """
        添加 TDCC 籌碼集中度指標
        
        Args:
            df: 包含 TDCC 資料的 DataFrame
        
        Returns:
            添加了籌碼集中度的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        # 大戶持股比例 (400張以上 + 1000張以上)
        if "hold_shares_400up" in df.columns and "hold_shares_1000up" in df.columns:
            df["big_holder_ratio"] = df["hold_shares_400up"] + df["hold_shares_1000up"]
        
        # 散戶持股比例 (1-400張)
        if "hold_shares_1to400" in df.columns:
            df["retail_ratio"] = df["hold_shares_1to400"]
        
        # 籌碼集中度變化
        if "big_holder_ratio" in df.columns:
            df["chips_change_5d"] = df["big_holder_ratio"].diff(5)
            df["chips_change_20d"] = df["big_holder_ratio"].diff(20)
            
            # 籌碼集中度趨勢 (正值 = 集中, 負值 = 分散)
            df["chips_trend"] = df["big_holder_ratio"].rolling(5).mean() - \
                               df["big_holder_ratio"].rolling(20).mean()
        
        return df
    
    @staticmethod
    def add_institution_flow(df: pd.DataFrame) -> pd.DataFrame:
        """
        添加法人買賣超指標
        
        Args:
            df: 包含法人買賣超資料的 DataFrame
        
        Returns:
            添加了法人流向指標的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        # 投信
        if "Investment_Trust_buy" in df.columns and "Investment_Trust_sell" in df.columns:
            df["it_net"] = df["Investment_Trust_buy"] - df["Investment_Trust_sell"]
            df["it_net_5d"] = df["it_net"].rolling(5).sum()
            df["it_net_20d"] = df["it_net"].rolling(20).sum()
            
            # 連續買超天數
            df["it_consecutive"] = (df["it_net"] > 0).astype(int)
            df["it_consecutive"] = df.groupby(
                (df["it_consecutive"] != df["it_consecutive"].shift()).cumsum()
            )["it_consecutive"].cumsum()
        
        # 外資
        if "Foreign_Investor_buy" in df.columns and "Foreign_Investor_sell" in df.columns:
            df["foreign_net"] = df["Foreign_Investor_buy"] - df["Foreign_Investor_sell"]
            df["foreign_net_5d"] = df["foreign_net"].rolling(5).sum()
            df["foreign_net_20d"] = df["foreign_net"].rolling(20).sum()
        
        # 自營商
        if "Dealer_self_buy" in df.columns and "Dealer_self_sell" in df.columns:
            df["dealer_net"] = df["Dealer_self_buy"] - df["Dealer_self_sell"]
            df["dealer_net_5d"] = df["dealer_net"].rolling(5).sum()
            df["dealer_net_20d"] = df["dealer_net"].rolling(20).sum()
        
        # 三大法人合計
        net_cols = [c for c in ["it_net", "foreign_net", "dealer_net"] if c in df.columns]
        if net_cols:
            df["total_institution_net"] = df[net_cols].sum(axis=1)
            df["total_institution_net_5d"] = df["total_institution_net"].rolling(5).sum()
            df["total_institution_net_20d"] = df["total_institution_net"].rolling(20).sum()
        
        return df
    
    @staticmethod
    def add_margin_indicators(df: pd.DataFrame) -> pd.DataFrame:
        """
        添加融資融券指標
        
        Args:
            df: 包含融資融券資料的 DataFrame
        
        Returns:
            添加了融資融券指標的 DataFrame
        """
        df = df.sort_values("date").copy()
        
        # 融資使用率
        if "margin_purchase_buy" in df.columns and "margin_purchase_limit" in df.columns:
            df["margin_usage"] = df["margin_purchase_buy"] / df["margin_purchase_limit"] * 100
            df["margin_change_5d"] = df["margin_purchase_buy"].diff(5)
        
        # 券資比
        if "margin_purchase_buy" in df.columns and "short_sale_balance" in df.columns:
            df["券資比"] = df["short_sale_balance"] / df["margin_purchase_buy"] * 100
        
        return df


# === 便捷函數 ===

def add_all_indicators(df: pd.DataFrame, include_chips: bool = True, include_fundamental: bool = False) -> pd.DataFrame:
    """
    一次添加所有指標
    
    Args:
        df: 原始資料
        include_chips: 是否包含籌碼指標
        include_fundamental: 是否包含基本面指標
    
    Returns:
        添加了所有指標的 DataFrame
    
    使用範例:
        >>> df = add_all_indicators(df)
    """
    # 技術指標 (一定計算)
    df = TechnicalIndicators.add_all_indicators(df)
    
    # 籌碼指標
    if include_chips:
        df = ChipsIndicators.add_tdcc_concentration(df)
        df = ChipsIndicators.add_institution_flow(df)
        df = ChipsIndicators.add_margin_indicators(df)
    
    # 基本面指標
    if include_fundamental:
        df = FundamentalIndicators.add_revenue_yoy_mom(df)
        df = FundamentalIndicators.add_eps_growth(df)
    
    return df


# === 測試 ===
if __name__ == "__main__":
    import pandas as pd
    from datetime import datetime, timedelta
    
    print("="*60)
    print("技術指標模組測試")
    print("="*60)
    
    # 創建測試資料
    dates = pd.date_range(end=datetime.now(), periods=100)
    np.random.seed(42)
    
    test_df = pd.DataFrame({
        "date": dates,
        "stock_id": "2330",
        "open": 500 + np.random.randn(100).cumsum(),
        "high": 505 + np.random.randn(100).cumsum(),
        "low": 495 + np.random.randn(100).cumsum(),
        "close": 500 + np.random.randn(100).cumsum(),
        "Trading_Volume": 50000 + np.random.randn(100) * 10000,
    })
    
    print(f"\n原始資料: {len(test_df)} 筆, {len(test_df.columns)} 欄")
    
    # 添加所有指標
    result_df = add_all_indicators(test_df, include_chips=False)
    
    print(f"添加指標後: {len(result_df)} 筆, {len(result_df.columns)} 欄")
    
    # 顯示新增的指標
    new_cols = [c for c in result_df.columns if c not in test_df.columns]
    print(f"\n新增指標 ({len(new_cols)} 個):")
    for col in sorted(new_cols):
        print(f"  • {col}")
    
    # 顯示最新值
    print(f"\n最新資料:")
    latest = result_df.iloc[-1]
    print(f"  收盤價: {latest['close']:.2f}")
    print(f"  MA20: {latest.get('ma_20', 0):.2f}")
    print(f"  RSI14: {latest.get('rsi_14', 0):.2f}")
    print(f"  K值: {latest.get('k', 0):.2f}")
    print(f"  D值: {latest.get('d', 0):.2f}")
    
    print("\n✅ 測試完成!")
