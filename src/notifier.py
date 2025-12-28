#!/usr/bin/env python3
"""
【通知器 v5.0】簡化版
"""
import os
import logging
import requests
from pathlib import Path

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

BOT_TOKEN = os.getenv('TELEGRAM_TOKEN', '')
CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')


def send_notification(message: str, parse_mode: str = 'HTML') -> bool:
    """
    發送 Telegram 通知
    
    Args:
        message: 訊息內容
        parse_mode: HTML 或 Markdown
    
    Returns:
        是否成功
    """
    if not BOT_TOKEN or not CHAT_ID:
        logger.warning("Telegram 未設定，訊息:", message[:50])
        return False
    
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        data = {
            'chat_id': CHAT_ID,
            'text': message,
            'parse_mode': parse_mode,
            'disable_web_page_preview': True
        }
        
        resp = requests.post(url, data=data, timeout=10)
        return resp.ok
    except Exception as e:
        logger.error(f"通知發送失敗: {e}")
        return False


def send_error(title: str, error: str) -> bool:
    """發送錯誤通知"""
    return send_notification(f"❌ <b>{title}</b>\n\n{error}")


def send_success(title: str, message: str) -> bool:
    """發送成功通知"""
    return send_notification(f"✅ <b>{title}</b>\n\n{message}")


# 保持向下相容
class Notifier:
    """通知器類 (向下相容)"""
    
    def send(self, message: str) -> bool:
        return send_notification(message)
    
    def send_error(self, title: str, message: str) -> bool:
        return send_error(title, message)


notifier = Notifier()
get_notifier = lambda: notifier
