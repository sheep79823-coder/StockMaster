#!/usr/bin/env python3
"""
【StockMaster Web API v5.0】
重大更新：
1. ✅ 修正: 使用 lifespan 事件處理 (替代已棄用的 on_event)
2. ✅ 新增: 籌碼集中度與股本資料整合
3. ✅ 改進: 個股篩選邏輯 (排除 ETF/權證)
4. ✅ 優化: API 性能最佳化
"""
import os
import logging
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
import numpy as np
import json
from pathlib import Path

# 引用核心邏輯
from src.market_scanner import MarketScanner, StrategyType
from src.data_cache import get_cache
from src.stock_capital import get_tdcc_concentration, get_capital_info, get_capital_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("WebAPI")

# === Lifespan 事件處理 (替代已棄用的 on_event) ===
@asynccontextmanager
async def lifespan(app: FastAPI):
    """應用程式生命週期管理"""
    # 啟動時執行
    logger.info("🌐 StockMaster Web API v5.0 啟動中...")
    
    # 初始化快取
    cache = get_cache()
    stats = cache.get_cache_stats()
    logger.info(f"📊 快取統計: {stats['price_files']} 價格, {stats['chips_files']} 籌碼")
    
    # 初始化股本管理器
    capital_mgr = get_capital_manager()
    capital_mgr._init_static_data()
    logger.info("✅ 股本資料已載入")
    
    yield
    
    # 關閉時執行
    logger.info("👋 Web API 正在關閉...")

# 創建 FastAPI 應用
app = FastAPI(
    title="StockMaster Web API",
    version="5.0",
    lifespan=lifespan  # 使用 lifespan 參數
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# === 關注清單邏輯 ===
WATCHLIST_FILE = Path("data/watchlist.json")

def load_watchlist() -> List[str]:
    if not WATCHLIST_FILE.exists(): 
        return []
    try:
        with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except: 
        return []

def save_watchlist(stock_ids: List[str]):
    WATCHLIST_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(stock_ids, f)

# === 資料模型 ===
class StockResponse(BaseModel):
    stock_id: str
    name: str = ""
    price: float = 0.0
    change_pct: float = 0.0
    volume: int = 0
    reason: str = ""
    strategy: str = ""
    isSaved: bool = False
    # 新增欄位
    market_cap: str = "N/A"  # 股本(億)
    concentration: str = "N/A"  # 籌碼集中度

class StockDetail(BaseModel):
    """個股詳細資料"""
    info: Dict[str, Any]
    kline: Dict[str, List]
    charts: Dict[str, List]
    stats: Dict[str, Any]

def get_stock_meta(stock_id: str) -> Dict:
    """取得股票基本資料 (含股本、產業別)"""
    info = get_capital_info(stock_id)
    if info:
        # 計算市值 (億)
        capital = info.get('capital', 0)
        market_cap_text = f"{capital/100000000:.1f}億" if capital > 0 else "N/A"
        
        return {
            'name': info.get('stock_name', stock_id),
            'sector': info.get('industry_category', '其他'),
            'market': info.get('type', '上市'),
            'market_cap': market_cap_text
        }
    return {'name': stock_id, 'sector': '-', 'market': '-', 'market_cap': 'N/A'}

# === API 路由 ===

@app.get("/api/status")
async def get_system_status():
    """系統狀態檢查"""
    try:
        cache = get_cache()
        stats = cache.get_cache_stats()
        
        return {
            "status": "online",
            "version": "5.0",
            "cache_stats": stats,
            "features": {
                "capital_data": True,
                "tdcc_data": True,
                "optimized_api": True
            }
        }
    except Exception as e:
        logger.error(f"狀態檢查錯誤: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/api/watchlist", response_model=List[StockResponse])
async def get_watchlist():
    """取得關注清單 (含股本、集中度)"""
    stock_ids = load_watchlist()
    results = []
    cache = get_cache()
    
    for stock_id in stock_ids:
        try:
            # 價格資料
            price_df = cache.get_price(stock_id, days=2)
            price, change, vol = 0.0, 0.0, 0
            
            if not price_df.empty:
                latest = price_df.iloc[-1]
                price = float(latest['close'])
                vol = int(float(latest['Trading_Volume']) / 1000)
                if len(price_df) > 1:
                    prev = price_df.iloc[-2]
                    if float(prev['close']) > 0:
                        change = ((price - float(prev['close'])) / float(prev['close'])) * 100
            
            # 基本資料 (含股本)
            meta = get_stock_meta(stock_id)
            
            # 籌碼集中度
            tdcc_data = get_tdcc_concentration(stock_id)
            concentration = f"{tdcc_data.get('concentration', 0)}%" if tdcc_data else "N/A"
            
            results.append(StockResponse(
                stock_id=stock_id,
                name=meta['name'],
                price=round(price, 2),
                change_pct=round(change, 2),
                volume=vol,
                reason="關注個股",
                strategy="watchlist",
                isSaved=True,
                market_cap=meta.get('market_cap', 'N/A'),
                concentration=concentration
            ))
        except Exception as e:
            logger.error(f"處理 {stock_id} 失敗: {e}")
            continue
    
    return results

@app.post("/api/watchlist/{stock_id}")
async def add_to_watchlist(stock_id: str):
    """加入關注清單"""
    current = load_watchlist()
    if stock_id not in current:
        current.append(stock_id)
        save_watchlist(current)
    return {"status": "success", "message": f"{stock_id} 已加入關注清單"}

@app.delete("/api/watchlist/{stock_id}")
async def remove_from_watchlist(stock_id: str):
    """移除關注清單"""
    current = load_watchlist()
    if stock_id in current:
        current.remove(stock_id)
        save_watchlist(current)
    return {"status": "success", "message": f"{stock_id} 已移除"}

@app.get("/api/scan/{strategy_name}", response_model=List[StockResponse])
async def scan_strategy(strategy_name: str, limit: int = 10):
    """策略掃描 (含股本、集中度資訊)"""
    logger.info(f"🔍 執行策略: {strategy_name}, 限制: {limit}")
    results = []
    watchlist = load_watchlist()
    
    try:
        scanner = MarketScanner()
        stock_list = []
        reason = ""

        # 策略對應
        if strategy_name == 'rick':
            stock_list = scanner.scan(StrategyType.RICK, limit=limit)
            reason = "投信連續買超"
        elif strategy_name == 'chip':
            stock_list = scanner.scan(StrategyType.CHIP, limit=limit)
            reason = "籌碼集中度高"
        elif strategy_name == 'it_cost':
            stock_list = scanner.scan(StrategyType.IT_COST, limit=limit)
            reason = "回測投信成本"
        elif strategy_name == 'custom':
            stock_list = scanner.scan(StrategyType.CUSTOM, limit=limit)
            reason = "自訂策略選股"
        else:
            stock_list = scanner.get_all_cached_stocks()[:limit]
            reason = "市場掃描"

        if not stock_list: 
            return []

        cache = get_cache()
        for stock_id in stock_list:
            try:
                # 取得最新行情
                price_df = cache.get_price(stock_id, days=5)
                price, change, vol = 0.0, 0.0, 0
                
                if not price_df.empty:
                    latest = price_df.iloc[-1]
                    price = float(latest['close'])
                    vol = int(float(latest['Trading_Volume']) / 1000)
                    if len(price_df) > 1:
                        prev = price_df.iloc[-2]
                        if float(prev['close']) > 0:
                            change = ((price - float(prev['close'])) / float(prev['close'])) * 100
                
                # 基本資料
                meta = get_stock_meta(stock_id)
                
                # 籌碼集中度
                tdcc_data = get_tdcc_concentration(stock_id)
                concentration = f"{tdcc_data.get('concentration', 0)}%" if tdcc_data else "N/A"
                
                results.append(StockResponse(
                    stock_id=stock_id,
                    name=meta['name'],
                    price=round(price, 2),
                    change_pct=round(change, 2),
                    volume=vol,
                    reason=reason,
                    strategy=strategy_name,
                    isSaved=(stock_id in watchlist),
                    market_cap=meta.get('market_cap', 'N/A'),
                    concentration=concentration
                ))
            except Exception as e:
                logger.error(f"處理 {stock_id} 失敗: {e}")
                continue
            
        return results

    except Exception as e:
        logger.error(f"掃描錯誤: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stock/{stock_id}/full_analysis", response_model=StockDetail)
async def get_stock_analysis(stock_id: str):
    """取得個股完整分析 (K線、三大法人、融資券、營收、集保)"""
    try:
        cache = get_cache()
        meta = get_stock_meta(stock_id)
        
        # 1. K線數據
        df_price = cache.get_price(stock_id, days=120)
        kline = {'dates': [], 'values': [], 'volumes': []}
        
        if not df_price.empty:
            df_price = df_price.sort_values('date')
            kline['dates'] = df_price['date'].tolist()
            kline['values'] = df_price[['open', 'close', 'min', 'max']].values.tolist()
            kline['volumes'] = (df_price['Trading_Volume'].astype(float) / 1000).astype(int).tolist()

        # 2. 三大法人
        chips_chart = []
        try:
            df_chips = cache.get_chips(stock_id, days=90)
            if not df_chips.empty and 'name' in df_chips.columns:
                df_chips['net'] = (pd.to_numeric(df_chips['buy'], errors='coerce') - 
                                 pd.to_numeric(df_chips['sell'], errors='coerce')) / 1000
                pivot = df_chips.pivot_table(index='date', columns='name', values='net', aggfunc='sum').fillna(0)
                pivot = pivot.sort_index()
                
                for date, row in pivot.iterrows():
                    chips_chart.append({
                        'date': date,
                        'foreign': int(row.get('Foreign_Investor', 0)),
                        'trust': int(row.get('Investment_Trust', 0)),
                        'dealer': int(row.get('Dealer', 0))
                    })
        except Exception as e:
            logger.error(f"籌碼資料處理失敗: {e}")

        # 3. 融資融券
        margin_chart = []
        try:
            df_margin = cache.get_margin(stock_id, days=90)
            if not df_margin.empty:
                b_col = next((c for c in df_margin.columns if 'MarginPurchaseTodayBalance' in c or 'Margin_Purchase_today_balance' in c), None)
                s_col = next((c for c in df_margin.columns if 'ShortSaleTodayBalance' in c or 'Short_Sale_today_balance' in c), None)
                
                if b_col and s_col:
                    df_margin = df_margin.sort_values('date')
                    for _, row in df_margin.iterrows():
                        margin_chart.append({
                            'date': row['date'],
                            'margin_balance': int(float(row[b_col])/1000) if pd.notna(row[b_col]) else 0,
                            'short_balance': int(float(row[s_col])/1000) if pd.notna(row[s_col]) else 0
                        })
        except Exception as e:
            logger.error(f"融資券資料處理失敗: {e}")

        # 4. 營收 (MoM/YoY)
        revenue_chart = []
        try:
            df_rev = cache.get_revenue(stock_id, days=365)
            if not df_rev.empty:
                df_rev = df_rev.sort_values('date')
                for _, row in df_rev.iterrows():
                    rev_val = float(row.get('revenue', 0)) / 100000  # 億
                    revenue_chart.append({
                        'date': row['date'],
                        'value': round(rev_val, 2),
                        'yoy': round(float(row.get('revenue_year', 0)), 2) if 'revenue_year' in row else 0
                    })
        except Exception as e:
            logger.error(f"營收資料處理失敗: {e}")

        # 5. 籌碼集中度
        tdcc_data = get_tdcc_concentration(stock_id)
        concentration = f"{tdcc_data.get('concentration', 0)}%" if tdcc_data else "N/A"

        return StockDetail(
            info={
                "id": stock_id,
                "name": meta['name'],
                "sector": meta['sector'],
                "market": meta['market'],
                "market_cap": meta.get('market_cap', 'N/A')
            },
            kline=kline,
            charts={
                "chips": chips_chart,
                "margin": margin_chart,
                "revenue": revenue_chart
            },
            stats={
                "concentration": concentration,
                "latest_price": kline['values'][-1][1] if kline['values'] else 0,
                "avg_volume": int(sum(kline['volumes']) / len(kline['volumes'])) if kline['volumes'] else 0
            }
        )
            
    except Exception as e:
        logger.error(f"分析錯誤 {stock_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# 掛載靜態檔案
if os.path.exists("static"):
    app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
