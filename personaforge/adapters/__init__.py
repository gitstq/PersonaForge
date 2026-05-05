"""
数据适配器模块
"""

from .base import BaseAdapter, ChatRecord
from .wechat import WeChatAdapter
from .telegram import TelegramAdapter
from .qq import QQAdapter
from .whatsapp import WhatsAppAdapter
from .json_import import JSONImportAdapter

__all__ = [
    "BaseAdapter",
    "ChatRecord",
    "WeChatAdapter",
    "TelegramAdapter",
    "QQAdapter",
    "WhatsAppAdapter",
    "JSONImportAdapter",
]
