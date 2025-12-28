#!/usr/bin/env python3
"""
【Telegram Bot v5.0】視覺化介面版

特點：
1. 圖片選單 - 一目了然
2. 點擊操作 - 減少打字
3. 互動式介面 - 直觀易用
4. 快速分析 - 輸入代碼即回應

選單結構：
┌─────────────────────────────┐
│     🤖 StockMaster v5.0     │
├─────────────────────────────┤
│  📊 分析  │  🔍 掃描  │  📁 股池  │
├─────────────────────────────┤
│  📈 策略  │  ⚙️ 系統  │  ❓ 說明  │
└─────────────────────────────┘
"""
import os
import time
import logging
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from functools import wraps

import pandas as pd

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

# === 設定 ===
BOT_TOKEN = os.getenv('TELEGRAM_TOKEN', '')
CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"

DATA_DIR = Path(os.getenv('DATA_DIR', './data'))
CACHE_DIR = DATA_DIR / 'cache'
WATCHLIST_FILE = DATA_DIR / 'watchlist.json'

# 常用股票
HOT_STOCKS = ['2330', '2454', '2317', '2382', '2881', '2891', '2303', '3711', '2412', '2308']


# === 工具函數 ===

def safe_handler(func):
    """安全執行裝飾器"""
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except Exception as e:
            logger.error(f"❌ {func.__name__} 錯誤: {e}")
            self.send_text(f"❌ 操作失敗: {e}")
    return wrapper


def get_stock_name(stock_id: str) -> str:
    """取得股票名稱"""
    names = {
        '2330': '台積電', '2454': '聯發科', '2317': '鴻海',
        '2382': '廣達', '2881': '富邦金', '2891': '中信金',
        '2303': '聯電', '3711': '日月光投控', '2412': '中華電',
        '2308': '台達電', '2886': '兆豐金', '2882': '國泰金',
        '2357': '華碩', '3008': '大立光', '2603': '長榮',
        '2615': '萬海', '2609': '陽明', '1301': '台塑',
        '1303': '南亞', '2002': '中鋼',
    }
    return names.get(stock_id, stock_id)


def get_stock_data(stock_id: str, days: int = 60) -> pd.DataFrame:
    """取得股票資料 (只讀本地)"""
    combined_file = CACHE_DIR / 'combined' / f'{stock_id}.csv'
    if combined_file.exists():
        try:
            df = pd.read_csv(combined_file)
            return df.sort_values('date').tail(days)
        except:
            pass
    return pd.DataFrame()


# === 觀察清單管理 ===

class Watchlist:
    """觀察清單管理"""
    
    def __init__(self):
        self.file = WATCHLIST_FILE
        self.data = self._load()
    
    def _load(self) -> Dict:
        if self.file.exists():
            try:
                import json
                return json.loads(self.file.read_text(encoding='utf-8'))
            except:
                pass
        return {'holdings': [], 'watchlist': []}
    
    def _save(self):
        import json
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )
    
    def get_holdings(self) -> List[str]:
        return self.data.get('holdings', [])
    
    def get_watchlist(self) -> List[str]:
        return self.data.get('watchlist', [])
    
    def add_holding(self, stock_id: str) -> bool:
        if stock_id not in self.data['holdings']:
            self.data['holdings'].append(stock_id)
            self._save()
            return True
        return False
    
    def remove_holding(self, stock_id: str) -> bool:
        if stock_id in self.data['holdings']:
            self.data['holdings'].remove(stock_id)
            self._save()
            return True
        return False
    
    def add_watch(self, stock_id: str) -> bool:
        if stock_id not in self.data['watchlist']:
            self.data['watchlist'].append(stock_id)
            self._save()
            return True
        return False
    
    def remove_watch(self, stock_id: str) -> bool:
        if stock_id in self.data['watchlist']:
            self.data['watchlist'].remove(stock_id)
            self._save()
            return True
        return False


# === Telegram Bot ===

class TelegramBot:
    """
    Telegram Bot v5.0 - 視覺化介面版
    """
    
    def __init__(self):
        self.token = BOT_TOKEN
        self.chat_id = CHAT_ID
        self.api_base = API_BASE
        self.last_update_id = 0
        self.running = False
        self.watchlist = Watchlist()
        
        # 用戶狀態
        self.user_state = {}
    
    # === 訊息發送 ===
    
    def send_text(self, text: str, keyboard: List = None, 
                  parse_mode: str = 'HTML') -> bool:
        """發送文字訊息"""
        try:
            url = f"{self.api_base}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': text,
                'parse_mode': parse_mode,
                'disable_web_page_preview': True
            }
            
            if keyboard:
                data['reply_markup'] = {
                    'inline_keyboard': keyboard
                }
            
            resp = requests.post(url, json=data, timeout=10)
            return resp.ok
        except Exception as e:
            logger.error(f"發送訊息失敗: {e}")
            return False
    
    def send_photo(self, photo_url: str, caption: str = "", 
                   keyboard: List = None) -> bool:
        """發送圖片訊息"""
        try:
            url = f"{self.api_base}/sendPhoto"
            data = {
                'chat_id': self.chat_id,
                'photo': photo_url,
                'caption': caption,
                'parse_mode': 'HTML'
            }
            
            if keyboard:
                data['reply_markup'] = {
                    'inline_keyboard': keyboard
                }
            
            resp = requests.post(url, json=data, timeout=10)
            return resp.ok
        except:
            # 圖片發送失敗，改用文字
            return self.send_text(caption, keyboard)
    
    def answer_callback(self, callback_id: str, text: str = ""):
        """回應按鈕點擊"""
        try:
            url = f"{self.api_base}/answerCallbackQuery"
            requests.post(url, json={
                'callback_query_id': callback_id,
                'text': text
            }, timeout=5)
        except:
            pass
    
    def edit_message(self, message_id: int, text: str, keyboard: List = None):
        """編輯訊息"""
        try:
            url = f"{self.api_base}/editMessageText"
            data = {
                'chat_id': self.chat_id,
                'message_id': message_id,
                'text': text,
                'parse_mode': 'HTML'
            }
            if keyboard:
                data['reply_markup'] = {'inline_keyboard': keyboard}
            requests.post(url, json=data, timeout=10)
        except:
            pass
    
    # === 選單介面 ===
    
    def show_main_menu(self):
        """
        主選單 - 視覺化按鈕
        """
        text = (
            "🤖 <b>StockMaster v5.0</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "💡 直接輸入 <code>股票代碼</code> 快速分析\n"
            "例如: <code>2330</code>\n\n"
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        
        keyboard = [
            # 第一排：核心功能
            [
                {'text': '📊 個股分析', 'callback_data': 'menu:analyze'},
                {'text': '🔍 策略掃描', 'callback_data': 'menu:scan'},
            ],
            # 第二排：股池管理
            [
                {'text': '💼 我的持股', 'callback_data': 'menu:holdings'},
                {'text': '👀 觀察清單', 'callback_data': 'menu:watchlist'},
            ],
            # 第三排：策略
            [
                {'text': '🎯 Rick', 'callback_data': 'strategy:rick'},
                {'text': '💰 成本', 'callback_data': 'strategy:cost'},
                {'text': '📈 籌碼', 'callback_data': 'strategy:chip'},
            ],
            # 第四排：系統
            [
                {'text': '🔄 更新資料', 'callback_data': 'system:update'},
                {'text': '📊 系統狀態', 'callback_data': 'system:status'},
            ],
            # 第五排：說明
            [
                {'text': '❓ 使用說明', 'callback_data': 'menu:help'},
            ]
        ]
        
        self.send_text(text, keyboard)
    
    def show_analyze_menu(self):
        """分析選單 - 熱門股票快捷"""
        text = (
            "📊 <b>個股分析</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "👇 點擊快速分析，或輸入代碼\n"
        )
        
        # 熱門股票按鈕 (每行3個)
        keyboard = []
        row = []
        for stock_id in HOT_STOCKS:
            name = get_stock_name(stock_id)
            row.append({
                'text': f'{stock_id} {name}',
                'callback_data': f'analyze:{stock_id}'
            })
            if len(row) == 2:
                keyboard.append(row)
                row = []
        if row:
            keyboard.append(row)
        
        # 返回按鈕
        keyboard.append([{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}])
        
        self.send_text(text, keyboard)
    
    def show_holdings_menu(self):
        """持股選單"""
        holdings = self.watchlist.get_holdings()
        
        if not holdings:
            text = (
                "💼 <b>我的持股</b>\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "📌 目前沒有持股\n\n"
                "💡 分析股票後可點擊「加入持股」"
            )
            keyboard = [[{'text': '📊 去分析股票', 'callback_data': 'menu:analyze'}],
                       [{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]]
        else:
            text = (
                f"💼 <b>我的持股</b> ({len(holdings)} 檔)\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
            )
            
            # 顯示每檔持股狀態
            for stock_id in holdings[:10]:
                name = get_stock_name(stock_id)
                df = get_stock_data(stock_id, 2)
                
                if not df.empty and len(df) >= 2:
                    price = float(df.iloc[-1]['close'])
                    prev = float(df.iloc[-2]['close'])
                    change = (price - prev) / prev * 100
                    emoji = '🔴' if change < 0 else '🟢'
                    text += f"{emoji} <code>{stock_id}</code> {name} ${price:.0f} ({change:+.1f}%)\n"
                else:
                    text += f"⚪ <code>{stock_id}</code> {name} (無資料)\n"
            
            # 按鈕：分析每檔
            keyboard = []
            row = []
            for stock_id in holdings[:8]:
                row.append({'text': stock_id, 'callback_data': f'analyze:{stock_id}'})
                if len(row) == 4:
                    keyboard.append(row)
                    row = []
            if row:
                keyboard.append(row)
            
            keyboard.append([
                {'text': '🔍 全部健檢', 'callback_data': 'holdings:check_all'},
                {'text': '➕ 新增持股', 'callback_data': 'holdings:add'}
            ])
            keyboard.append([{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}])
        
        self.send_text(text, keyboard)
    
    def show_watchlist_menu(self):
        """觀察清單"""
        watchlist = self.watchlist.get_watchlist()
        
        if not watchlist:
            text = (
                "👀 <b>觀察清單</b>\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                "📌 目前沒有觀察股票"
            )
            keyboard = [[{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]]
        else:
            text = f"👀 <b>觀察清單</b> ({len(watchlist)} 檔)\n━━━━━━━━━━━━━━━━━━━━\n\n"
            
            for stock_id in watchlist[:10]:
                name = get_stock_name(stock_id)
                text += f"• <code>{stock_id}</code> {name}\n"
            
            keyboard = []
            row = []
            for stock_id in watchlist[:8]:
                row.append({'text': stock_id, 'callback_data': f'analyze:{stock_id}'})
                if len(row) == 4:
                    keyboard.append(row)
                    row = []
            if row:
                keyboard.append(row)
            keyboard.append([{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}])
        
        self.send_text(text, keyboard)
    
    def show_scan_menu(self):
        """掃描選單"""
        text = (
            "🔍 <b>策略掃描</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            "選擇掃描策略:\n"
        )
        
        keyboard = [
            [
                {'text': '🎯 Rick策略 (投信連買)', 'callback_data': 'scan:rick'}
            ],
            [
                {'text': '💰 成本策略 (接近成本)', 'callback_data': 'scan:cost'}
            ],
            [
                {'text': '📈 籌碼策略 (法人同買)', 'callback_data': 'scan:chip'}
            ],
            [
                {'text': '🔥 全部掃描', 'callback_data': 'scan:all'}
            ],
            [{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]
        ]
        
        self.send_text(text, keyboard)
    
    def show_help(self):
        """使用說明"""
        text = (
            "❓ <b>使用說明</b>\n"
            "━━━━━━━━━━━━━━━━━━━━\n\n"
            
            "🔤 <b>快速分析</b>\n"
            "直接輸入股票代碼，如 <code>2330</code>\n\n"
            
            "📊 <b>功能說明</b>\n"
            "• 個股分析 - 完整技術分析\n"
            "• 策略掃描 - 尋找機會股\n"
            "• 我的持股 - 追蹤持股表現\n"
            "• 觀察清單 - 收藏感興趣股票\n\n"
            
            "🎯 <b>策略說明</b>\n"
            "• Rick - 投信連續買超股\n"
            "• 成本 - 接近投信成本價\n"
            "• 籌碼 - 外資投信同步買\n\n"
            
            "💡 <b>提示</b>\n"
            "點擊按鈕操作更快速！"
        )
        
        keyboard = [[{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]]
        self.send_text(text, keyboard)
    
    # === 分析功能 ===
    
    @safe_handler
    def analyze_stock(self, stock_id: str):
        """分析單一股票"""
        name = get_stock_name(stock_id)
        self.send_text(f"🔍 分析 {stock_id} {name}...")
        
        df = get_stock_data(stock_id, 60)
        
        if df.empty:
            keyboard = [
                [{'text': '🔄 更新此股資料', 'callback_data': f'update_stock:{stock_id}'}],
                [{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]
            ]
            self.send_text(f"❌ 找不到 {stock_id} 的資料\n\n💡 點擊下方按鈕更新", keyboard)
            return
        
        latest = df.iloc[-1]
        price = float(latest['close'])
        
        # 成交量
        vol_col = 'Trading_Volume' if 'Trading_Volume' in df.columns else 'volume'
        volume = int(float(latest.get(vol_col, 0)) / 1000)
        
        # 漲跌
        change = 0
        if len(df) > 1:
            prev = float(df.iloc[-2]['close'])
            if prev > 0:
                change = (price - prev) / prev * 100
        
        emoji = '🔴' if change < 0 else '🟢'
        change_str = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
        
        # 均線
        ma5 = df['close'].astype(float).tail(5).mean()
        ma20 = df['close'].astype(float).tail(20).mean()
        ma60 = df['close'].astype(float).mean()
        
        # 籌碼
        it_net = 0
        fi_net = 0
        if 'Investment_Trust_buy' in df.columns:
            recent = df.tail(5)
            for _, row in recent.iterrows():
                it_net += float(row.get('Investment_Trust_buy', 0)) - float(row.get('Investment_Trust_sell', 0))
                fi_net += float(row.get('Foreign_Investor_buy', 0)) - float(row.get('Foreign_Investor_sell', 0))
            it_net = int(it_net / 1000)
            fi_net = int(fi_net / 1000)
        
        # 訊號
        signals = []
        if price > ma20 > ma60:
            signals.append("✅ 多頭排列")
        elif price < ma20 < ma60:
            signals.append("⚠️ 空頭排列")
        
        if it_net > 100:
            signals.append("✅ 投信買超")
        elif it_net < -100:
            signals.append("⚠️ 投信賣超")
        
        if fi_net > 500:
            signals.append("✅ 外資買超")
        elif fi_net < -500:
            signals.append("⚠️ 外資賣超")
        
        # 組合訊息
        text = (
            f"{emoji} <b>{stock_id} {name}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n\n"
            
            f"💰 <b>現價:</b> ${price:.2f} ({change_str})\n"
            f"📊 <b>成交:</b> {volume:,} 張\n\n"
            
            f"📈 <b>均線</b>\n"
            f"   MA5:  ${ma5:.2f}\n"
            f"   MA20: ${ma20:.2f}\n"
            f"   MA60: ${ma60:.2f}\n\n"
            
            f"🏦 <b>籌碼 (5日)</b>\n"
            f"   投信: {it_net:+,} 張\n"
            f"   外資: {fi_net:+,} 張\n"
        )
        
        if signals:
            text += f"\n📋 <b>訊號</b>\n"
            for s in signals:
                text += f"   {s}\n"
        
        # 按鈕
        in_holdings = stock_id in self.watchlist.get_holdings()
        in_watch = stock_id in self.watchlist.get_watchlist()
        
        keyboard = [
            [
                {'text': '❌ 移除持股' if in_holdings else '➕ 加入持股', 
                 'callback_data': f'holding:{"remove" if in_holdings else "add"}:{stock_id}'},
                {'text': '❌ 取消觀察' if in_watch else '👀 加入觀察', 
                 'callback_data': f'watch:{"remove" if in_watch else "add"}:{stock_id}'}
            ],
            [
                {'text': '🎯 Rick分析', 'callback_data': f'rick:{stock_id}'},
                {'text': '🔄 更新資料', 'callback_data': f'update_stock:{stock_id}'}
            ],
            [{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]
        ]
        
        self.send_text(text, keyboard)
    
    @safe_handler
    def run_scan(self, strategy: str):
        """執行策略掃描"""
        self.send_text(f"🔍 執行 {strategy.upper()} 策略掃描...")
        
        try:
            from src.scanner import Scanner
            scanner = Scanner()
            
            if strategy == 'all':
                results = scanner.scan_all()
            else:
                results = scanner.scan(strategy, limit=10)
            
            if not results:
                self.send_text("⚠️ 沒有找到符合條件的股票")
                return
            
            # 顯示結果
            if strategy == 'all':
                text = "🔍 <b>全市場掃描結果</b>\n━━━━━━━━━━━━━━━━━━━━\n\n"
                
                for strat, stocks in results.items():
                    text += f"<b>{strat}</b>: {len(stocks)} 檔\n"
                    for sid in stocks[:3]:
                        text += f"  • {sid} {get_stock_name(sid)}\n"
                    text += "\n"
            else:
                text = f"🎯 <b>{strategy.upper()} 策略結果</b>\n━━━━━━━━━━━━━━━━━━━━\n\n"
                
                for i, stock_id in enumerate(results[:10], 1):
                    name = get_stock_name(stock_id)
                    text += f"{i}. <code>{stock_id}</code> {name}\n"
            
            # 快捷按鈕
            keyboard = []
            stocks = results if isinstance(results, list) else []
            if isinstance(results, dict):
                for v in results.values():
                    stocks.extend(v[:3])
            
            row = []
            for sid in stocks[:8]:
                row.append({'text': sid, 'callback_data': f'analyze:{sid}'})
                if len(row) == 4:
                    keyboard.append(row)
                    row = []
            if row:
                keyboard.append(row)
            
            keyboard.append([{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}])
            
            self.send_text(text, keyboard)
            
        except Exception as e:
            self.send_text(f"❌ 掃描失敗: {e}")
    
    @safe_handler
    def show_system_status(self):
        """系統狀態"""
        try:
            from src.cache import get_cache
            cache = get_cache()
            stats = cache.get_stats()
            
            quota = stats['api_quota']
            
            text = (
                "📊 <b>系統狀態</b>\n"
                "━━━━━━━━━━━━━━━━━━━━\n\n"
                
                f"📁 <b>快取資料</b>\n"
                f"   整合資料: {stats['combined_count']} 檔\n"
                f"   營收資料: {stats['revenue_count']} 檔\n"
                f"   總大小: {stats['total_size_mb']} MB\n\n"
                
                f"🔄 <b>更新狀態</b>\n"
                f"   進度: {stats['update_progress']}\n"
                f"   今日更新: {stats['today_updated']} 檔\n"
                f"   上次完整: {stats['last_full_update'] or 'N/A'}\n\n"
                
                f"📡 <b>API 配額</b>\n"
                f"   已使用: {quota['used']}/{quota['limit']}\n"
                f"   剩餘: {quota['remaining']}\n"
            )
        except Exception as e:
            text = f"❌ 無法取得系統狀態: {e}"
        
        keyboard = [
            [{'text': '🔄 立即更新資料', 'callback_data': 'system:update'}],
            [{'text': '🏠 返回主選單', 'callback_data': 'menu:main'}]
        ]
        self.send_text(text, keyboard)
    
    @safe_handler
    def do_update(self, stock_id: str = None):
        """執行更新"""
        try:
            from src.cache import get_cache
            cache = get_cache()
            
            if stock_id:
                # 更新單一股票
                self.send_text(f"🔄 更新 {stock_id}...")
                df = cache.fetch_stock(stock_id)
                if not df.empty:
                    self.send_text(f"✅ {stock_id} 更新完成")
                    self.analyze_stock(stock_id)
                else:
                    self.send_text(f"❌ {stock_id} 更新失敗")
            else:
                # 增量更新
                quota = cache.get_api_quota()
                self.send_text(
                    f"🔄 開始增量更新...\n"
                    f"剩餘配額: {quota['remaining']}"
                )
                
                def progress_callback(current, total, sid):
                    if current % 10 == 0:
                        self.send_text(f"📊 進度: {current}/{total} - {sid}")
                
                result = cache.incremental_update(max_stocks=30, callback=progress_callback)
                
                self.send_text(
                    f"✅ <b>更新完成</b>\n\n"
                    f"成功: {result['success']} 檔\n"
                    f"失敗: {result['failed']} 檔\n"
                    f"進度: {result['progress']}\n"
                    f"剩餘配額: {result['quota_remaining']}"
                )
        except Exception as e:
            self.send_text(f"❌ 更新失敗: {e}")
    
    # === 事件處理 ===
    
    def handle_callback(self, callback_query: Dict):
        """處理按鈕點擊"""
        callback_id = callback_query['id']
        data = callback_query.get('data', '')
        
        self.answer_callback(callback_id)
        
        # 解析 callback data
        parts = data.split(':')
        action = parts[0]
        param = parts[1] if len(parts) > 1 else ''
        param2 = parts[2] if len(parts) > 2 else ''
        
        # 選單導航
        if action == 'menu':
            if param == 'main':
                self.show_main_menu()
            elif param == 'analyze':
                self.show_analyze_menu()
            elif param == 'holdings':
                self.show_holdings_menu()
            elif param == 'watchlist':
                self.show_watchlist_menu()
            elif param == 'scan':
                self.show_scan_menu()
            elif param == 'help':
                self.show_help()
        
        # 分析
        elif action == 'analyze':
            self.analyze_stock(param)
        
        # 策略
        elif action == 'strategy' or action == 'scan':
            self.run_scan(param)
        
        # 持股管理
        elif action == 'holding':
            if param == 'add':
                if self.watchlist.add_holding(param2):
                    self.send_text(f"✅ 已將 {param2} 加入持股")
                self.analyze_stock(param2)
            elif param == 'remove':
                if self.watchlist.remove_holding(param2):
                    self.send_text(f"✅ 已將 {param2} 移出持股")
                self.analyze_stock(param2)
        
        # 觀察清單
        elif action == 'watch':
            if param == 'add':
                if self.watchlist.add_watch(param2):
                    self.send_text(f"✅ 已將 {param2} 加入觀察")
                self.analyze_stock(param2)
            elif param == 'remove':
                if self.watchlist.remove_watch(param2):
                    self.send_text(f"✅ 已將 {param2} 移出觀察")
                self.analyze_stock(param2)
        
        # 持股健檢
        elif action == 'holdings' and param == 'check_all':
            holdings = self.watchlist.get_holdings()
            for sid in holdings[:5]:
                self.analyze_stock(sid)
                time.sleep(1)
        
        # 更新
        elif action == 'update_stock':
            self.do_update(param)
        elif action == 'system':
            if param == 'status':
                self.show_system_status()
            elif param == 'update':
                self.do_update()
        
        # Rick 分析
        elif action == 'rick':
            # TODO: Rick 策略詳細分析
            self.send_text(f"🎯 Rick 策略分析 {param} (開發中)")
    
    def handle_message(self, message: Dict):
        """處理文字訊息"""
        text = message.get('text', '').strip()
        
        if not text:
            return
        
        # 指令
        if text.startswith('/'):
            cmd = text.split()[0].lower()
            
            if cmd in ['/start', '/menu']:
                self.show_main_menu()
            elif cmd == '/help':
                self.show_help()
            elif cmd == '/scan':
                self.show_scan_menu()
            elif cmd == '/holdings':
                self.show_holdings_menu()
            elif cmd == '/status':
                self.show_system_status()
            elif cmd == '/update':
                self.do_update()
            else:
                self.show_main_menu()
        
        # 股票代碼 (4位數字)
        elif text.isdigit() and len(text) == 4:
            self.analyze_stock(text)
        
        # 其他
        else:
            self.send_text(
                "💡 請輸入 4 位數股票代碼\n"
                "例如: <code>2330</code>\n\n"
                "或點擊下方按鈕操作"
            )
            self.show_main_menu()
    
    def handle_update(self, update: Dict):
        """處理更新"""
        # 按鈕回調
        if 'callback_query' in update:
            self.handle_callback(update['callback_query'])
        
        # 文字訊息
        elif 'message' in update:
            self.handle_message(update['message'])
    
    # === 主循環 ===
    
    def get_updates(self) -> List[Dict]:
        """取得更新"""
        try:
            url = f"{self.api_base}/getUpdates"
            params = {
                'offset': self.last_update_id + 1,
                'timeout': 30,
                'allowed_updates': ['message', 'callback_query']
            }
            
            resp = requests.get(url, params=params, timeout=35)
            if resp.ok:
                data = resp.json()
                if data.get('ok'):
                    updates = data.get('result', [])
                    if updates:
                        self.last_update_id = updates[-1]['update_id']
                    return updates
        except:
            pass
        return []
    
    def start(self):
        """啟動 Bot"""
        if not self.token:
            logger.error("❌ TELEGRAM_TOKEN 未設定")
            return
        
        self.running = True
        logger.info("🤖 Telegram Bot v5.0 啟動")
        
        # 發送啟動訊息
        self.show_main_menu()
        
        while self.running:
            try:
                updates = self.get_updates()
                for update in updates:
                    self.handle_update(update)
            except Exception as e:
                logger.error(f"Bot 錯誤: {e}")
                time.sleep(5)
    
    def stop(self):
        """停止 Bot"""
        self.running = False
        logger.info("🛑 Bot 已停止")


# === 全域實例 ===
_bot_instance: Optional[TelegramBot] = None

def get_bot() -> TelegramBot:
    """取得 Bot 實例"""
    global _bot_instance
    if _bot_instance is None:
        _bot_instance = TelegramBot()
    return _bot_instance


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    bot = get_bot()
    bot.start()
