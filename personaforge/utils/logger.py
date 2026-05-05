"""
日志系统模块

提供统一的日志记录功能。
"""

import os
import sys
import logging
from datetime import datetime
from typing import Optional


def setup_logger(
    name: str = "personaforge",
    level: str = "INFO",
    log_file: Optional[str] = None,
    log_dir: Optional[str] = None,
) -> logging.Logger:
    """设置并返回日志记录器。

    Args:
        name: 日志记录器名称
        level: 日志级别（DEBUG/INFO/WARNING/ERROR/CRITICAL）
        log_file: 日志文件路径（为None则不写文件）
        log_dir: 日志目录（log_file为None时使用此目录生成文件名）

    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)

    # 避免重复添加handler
    if logger.handlers:
        return logger

    # 设置日志级别
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)

    # 日志格式
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件handler
    if log_file or log_dir:
        if log_file:
            log_path = log_file
        else:
            os.makedirs(log_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d")
            log_path = os.path.join(log_dir, f"personaforge_{timestamp}.log")

        # 确保日志目录存在
        log_dir_path = os.path.dirname(log_path)
        if log_dir_path:
            os.makedirs(log_dir_path, exist_ok=True)

        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "personaforge") -> logging.Logger:
    """获取已存在的日志记录器，不存在则创建默认的。

    Args:
        name: 日志记录器名称

    Returns:
        日志记录器
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logger(name)
    return logger


class LoggerMixin:
    """日志混入类，为类提供便捷的日志方法。"""

    @property
    def logger(self) -> logging.Logger:
        """获取当前类的日志记录器。

        Returns:
            以当前类名为名称的日志记录器
        """
        name = f"personaforge.{self.__class__.__name__}"
        return get_logger(name)

    def log_debug(self, msg: str) -> None:
        """记录调试日志。"""
        self.logger.debug(msg)

    def log_info(self, msg: str) -> None:
        """记录信息日志。"""
        self.logger.info(msg)

    def log_warning(self, msg: str) -> None:
        """记录警告日志。"""
        self.logger.warning(msg)

    def log_error(self, msg: str) -> None:
        """记录错误日志。"""
        self.logger.error(msg)
