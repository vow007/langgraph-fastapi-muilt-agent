"""
工具注册表
采用字典映射 + 延迟导入机制，避免过度设计。
新增工具只需：
1. 在对应目录下创建工具类（继承 BaseMCPTool）
2. 在 TOOL_REGISTRY 中添加映射
"""
from typing import Dict, Type, Optional
import importlib
import logging

from app.mcp_tools.base import BaseMCPTool

logger = logging.getLogger(__name__)

# 工具注册表：工具名 -> 完整类路径
TOOL_REGISTRY: Dict[str, str] = {
    # === 示例工具（开箱即用）===
    "echo_tool": "app.mcp_tools.demo.echo_tool.EchoTool",
    "weather_tool": "app.mcp_tools.demo.weather_tool.WeatherTool",

    # === 在此添加你的业务工具 ===
    # "my_tool": "app.mcp_tools.my_module.my_tool.MyTool",
}


def get_tool_class(tool_name: str) -> Optional[Type[BaseMCPTool]]:
    """工具类工厂：获取工具类（延迟导入）

    Args:
        tool_name: 工具名称

    Returns:
        工具类，如果不存在则返回 None
    """
    tool_path = TOOL_REGISTRY.get(tool_name)
    if not tool_path:
        logger.warning(f"工具 {tool_name} 未注册")
        return None

    try:
        module_path, class_name = tool_path.rsplit(".", 1)
        module = importlib.import_module(module_path)
        tool_class = getattr(module, class_name)

        if not issubclass(tool_class, BaseMCPTool):
            logger.warning(f"工具 {tool_name} 不是 BaseMCPTool 的子类")
            return None

        return tool_class

    except (ValueError, ImportError, AttributeError) as e:
        logger.error(f"加载工具 {tool_name} 失败：{e}")
        return None


def list_available_tools() -> list:
    """列出所有可用的工具名称"""
    return list(TOOL_REGISTRY.keys())


def register_tool(tool_name: str, tool_path: str) -> None:
    """动态注册工具（用于测试或插件扩展）

    Args:
        tool_name: 工具名称
        tool_path: 完整类路径，如 "app.mcp_tools.xxx.XxxTool"
    """
    if tool_name in TOOL_REGISTRY:
        logger.info(f"工具 {tool_name} 已存在，将被覆盖")
    TOOL_REGISTRY[tool_name] = tool_path
    logger.info(f"注册工具：{tool_name} -> {tool_path}")
