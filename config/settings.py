"""
【設定中心】全域設定與策略參數 - 修復版

修復重點：
1. 擴展預設資料天數
2. 增加錯誤容忍設定
"""
import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()

# 環境變數
ENV = {
    'TELEGRAM_TOKEN': os.getenv('TELEGRAM_TOKEN', ''),
    'TELEGRAM_CHAT_ID': os.getenv('TELEGRAM_CHAT_ID', ''),
    'FINMIND_TOKEN': os.getenv('FINMIND_TOKEN', ''),
}


# === 日誌設定 ===
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
    ]
)
logger = logging.getLogger(__name__)


# === 策略參數 ===
class StrategyConfig:
    """策略參數配置"""
    
    # 基本條件
    PRICE_MIN = 10            # 最低股價
    PRICE_MAX = 200           # 最高股價
    VOLUME_MIN = 2000         # 最低成交量(張)
    
    # 均線參數
    MA_SHORT = 20             # 短期均線
    MA_LONG = 60              # 長期均線
    
    # 投信參數
    TRUST_DAYS = 5            # 觀察投信買超天數
    TRUST_BUY_THRESHOLD = 0   # 投信買超門檻
    
    # 融資參數
    MARGIN_LOOKBACK = 5       # 融資回看天數
    MARGIN_INCREASE_LIMIT = 800  # 融資增加上限
    
    # === 修復：擴展資料天數 ===
    PRICE_HISTORY_DAYS = 120      # 價格歷史天數 (原 60)
    CHIPS_HISTORY_DAYS = 90       # 籌碼歷史天數
    MARGIN_HISTORY_DAYS = 90      # 融資歷史天數
    REVENUE_HISTORY_MONTHS = 60   # 營收歷史月數 (5年)
    
    # API 相關
    SLEEP_TIME = 2            # API 間隔時間
    MAX_WORKERS = 3           # 最大併發數
    API_RETRY = 3             # API 重試次數
    API_TIMEOUT = 10          # API 超時時間
    API_MAX_PER_HOUR = 550    # API 每小時上限
    
    # 回測參數
    BACKTEST_SAMPLES = 30     # 回測樣本數
    BACKTEST_TOP_N = 3        # 顯示前N名
    
    # 其他
    MIN_AVG_VOLUME = 500      # 最低平均成交量
    OBSERVATION_DAYS = 3      # 觀察期天數


# 全域配置實例
config = StrategyConfig()


# === 檔案路徑配置 ===
class PathConfig:
    """路徑配置"""
    ROOT = Path(__file__).parent.parent
    DATA_DIR = ROOT / 'data'
    CACHE_DIR = DATA_DIR / 'cache'
    STOCK_DATA_FILE = DATA_DIR / 'stock_data.csv'
    LAST_PICKS_FILE = DATA_DIR / 'last_picks.json'
    STOCKS_FILE = ROOT / 'stocks.txt'
    WATCHLIST_FILE = DATA_DIR / 'watchlist.json'
    
    @classmethod
    def ensure_dirs(cls):
        """確保目錄存在"""
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        cls.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        
        # 快取子目錄
        for subdir in ['price', 'chips', 'margin', 'revenue', 'tdcc']:
            (cls.CACHE_DIR / subdir).mkdir(parents=True, exist_ok=True)


# 初始化目錄
PathConfig.ensure_dirs()
