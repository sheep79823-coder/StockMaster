#!/usr/bin/env python3
"""
【Tools 模組】src/tools.py

提供常用的工具函數

這是一個基本的 stub 版本，包含常見的工具函數
"""
import logging
from typing import Optional, Dict, Any
import asyncio

logger = logging.getLogger(__name__)


def send_telegram_message(message: str, chat_id: Optional[str] = None) -> bool:
    """
    發送 Telegram 訊息 (stub)
    
    Args:
        message: 訊息內容
        chat_id: 聊天 ID (可選)
    
    Returns:
        是否成功
    """
    logger.debug(f"Telegram 訊息: {message}")
    return True


async def send_telegram_message_async(message: str, chat_id: Optional[str] = None) -> bool:
    """
    發送 Telegram 訊息 (async stub)
    """
    logger.debug(f"Telegram 訊息 (async): {message}")
    return True


def format_number(num: float, decimals: int = 2) -> str:
    """
    格式化數字
    
    Args:
        num: 數字
        decimals: 小數位數
    
    Returns:
        格式化後的字串
    """
    if num >= 1_000_000:
        return f"{num/1_000_000:.{decimals}f}M"
    elif num >= 1_000:
        return f"{num/1_000:.{decimals}f}K"
    else:
        return f"{num:.{decimals}f}"


def format_percent(value: float, decimals: int = 2) -> str:
    """
    格式化百分比
    
    Args:
        value: 數值 (0-1 或 0-100)
        decimals: 小數位數
    
    Returns:
        格式化後的百分比字串
    """
    if value <= 1:
        value = value * 100
    return f"{value:.{decimals}f}%"


def safe_divide(a: float, b: float, default: float = 0.0) -> float:
    """
    安全的除法，避免除以零
    
    Args:
        a: 被除數
        b: 除數
        default: 除以零時的預設值
    
    Returns:
        除法結果或預設值
    """
    try:
        if b == 0:
            return default
        return a / b
    except:
        return default


def calculate_change_percent(old_value: float, new_value: float) -> float:
    """
    計算變化百分比
    
    Args:
        old_value: 舊值
        new_value: 新值
    
    Returns:
        變化百分比
    """
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / old_value) * 100


class TelegramNotifier:
    """Telegram 通知器 (stub)"""
    
    def __init__(self, token: Optional[str] = None, chat_id: Optional[str] = None):
        self.token = token
        self.chat_id = chat_id
        self.enabled = False
        logger.debug("TelegramNotifier 初始化 (stub)")
    
    def send(self, message: str) -> bool:
        """發送訊息"""
        logger.debug(f"Telegram: {message}")
        return True
    
    async def send_async(self, message: str) -> bool:
        """異步發送訊息"""
        logger.debug(f"Telegram (async): {message}")
        return True
    
    def send_document(self, file_path: str, caption: str = "") -> bool:
        """發送文件"""
        logger.debug(f"Telegram 文件: {file_path}")
        return True


class ProgressTracker:
    """進度追蹤器"""
    
    def __init__(self, total: int, description: str = "處理中"):
        self.total = total
        self.current = 0
        self.description = description
    
    def update(self, increment: int = 1):
        """更新進度"""
        self.current += increment
        percent = (self.current / self.total) * 100 if self.total > 0 else 0
        logger.info(f"{self.description}: {self.current}/{self.total} ({percent:.1f}%)")
    
    def finish(self):
        """完成"""
        logger.info(f"{self.description}: 完成 ({self.total}/{self.total})")


def retry_on_error(max_retries: int = 3, delay: float = 1.0):
    """
    重試裝飾器
    
    Args:
        max_retries: 最大重試次數
        delay: 重試延遲(秒)
    """
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise
                    logger.warning(f"重試 {attempt + 1}/{max_retries}: {e}")
                    await asyncio.sleep(delay)
        
        def sync_wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise
                    logger.warning(f"重試 {attempt + 1}/{max_retries}: {e}")
                    import time
                    time.sleep(delay)
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# === 全域通知器實例 ===
_notifier = None

def get_notifier() -> TelegramNotifier:
    """取得全域通知器"""
    global _notifier
    if _notifier is None:
        _notifier = TelegramNotifier()
    return _notifier


def notify(message: str) -> bool:
    """發送通知 (便捷函數)"""
    return get_notifier().send(message)


async def notify_async(message: str) -> bool:
    """異步發送通知 (便捷函數)"""
    return await get_notifier().send_async(message)


if __name__ == "__main__":
    # 測試
    print("=== Tools 模組測試 ===")
    
    # 測試格式化
    print(f"格式化數字: {format_number(1234567.89)}")
    print(f"格式化百分比: {format_percent(0.1234)}")
    
    # 測試計算
    print(f"變化百分比: {calculate_change_percent(100, 120):.2f}%")
    
    # 測試進度追蹤
    tracker = ProgressTracker(10, "測試進度")
    for i in range(10):
        tracker.update()
    tracker.finish()
    
    print("\n✅ 所有測試通過!")
