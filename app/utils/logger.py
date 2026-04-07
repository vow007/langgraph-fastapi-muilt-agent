"""
日志工具模块
提供统一的日志接口，支持 Debug 开关控制
"""
import logging
import sys

# 创建全局 logger
_logger = logging.getLogger("agent")


def init_logger(level: str = "DEBUG"):
    """初始化日志配置"""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    )
    _logger.addHandler(handler)
    _logger.setLevel(getattr(logging, level.upper(), logging.DEBUG))


def log_info(message: str):
    """输出 INFO 级别日志"""
    _logger.info(message)


def log_debug(message: str):
    """输出 DEBUG 级别日志（生产环境可通过 env_config.debug 控制）"""
    _logger.debug(message)


def log_error(message: str):
    """输出 ERROR 级别日志"""
    _logger.error(message)


def close_logger():
    """关闭日志"""
    for handler in _logger.handlers[:]:
        handler.close()
        _logger.removeHandler(handler)
