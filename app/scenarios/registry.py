"""
场景注册表
集中管理所有场景配置，支持从子目录自动加载

新增场景步骤：
1. 在 scenarios/ 下创建子目录（如 demo/）
2. 在子目录中创建场景配置文件（如 echo_scenario.py）
3. 文件中定义 SCENARIO_CONFIG 字典
4. 重启服务即可自动加载
"""
import os
import importlib.util
from typing import Dict, Any, List
from pathlib import Path

from app.mcp_tools.registry import get_tool_class


def load_scenarios_from_directory(directory: str) -> Dict[str, Dict[str, Any]]:
    """从指定目录加载所有场景配置

    Args:
        directory: 场景配置文件所在目录

    Returns:
        场景 ID -> 场景配置 的字典
    """
    scenarios = {}

    if not os.path.exists(directory):
        return scenarios

    for file_path in Path(directory).glob("*.py"):
        if file_path.name == "__init__.py":
            continue

        scenario_id = file_path.stem

        try:
            spec = importlib.util.spec_from_file_location(scenario_id, file_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            if hasattr(module, "SCENARIO_CONFIG"):
                scenarios[scenario_id] = module.SCENARIO_CONFIG

        except Exception as e:
            print(f"Warning: Failed to load scenario from {file_path}: {e}")

    return scenarios


# 自动加载 demo 场景
DEMO_SCENARIOS = load_scenarios_from_directory(
    os.path.join(os.path.dirname(__file__), "demo")
)

# 聚合所有场景配置
# 新增场景目录时，在此处添加加载逻辑
SCENARIO_TEMPLATES: Dict[str, Dict[str, Any]] = {
    **DEMO_SCENARIOS,
    # **YOUR_SCENARIOS,  # 添加你的场景
}


def get_scenario_config(scenario_id: str) -> Dict[str, Any]:
    """获取场景的完整配置

    Args:
        scenario_id: 场景 ID

    Returns:
        场景配置字典，不存在则返回 None
    """
    return SCENARIO_TEMPLATES.get(scenario_id)


def get_all_scenario_ids() -> List[str]:
    """获取所有场景 ID 列表"""
    return list(SCENARIO_TEMPLATES.keys())


def get_scenario_by_keyword(keyword: str) -> List[str]:
    """根据关键词查找匹配的场景 ID 列表"""
    matching = []
    for scenario_id, config in SCENARIO_TEMPLATES.items():
        if keyword.lower() in config.get("name", "").lower():
            matching.append(scenario_id)
        elif keyword.lower() in config.get("description", "").lower():
            matching.append(scenario_id)
        elif any(keyword.lower() in k.lower() for k in config.get("keywords", [])):
            matching.append(scenario_id)
    return matching


def reload_scenarios():
    """重新加载所有场景配置（用于热更新）"""
    global SCENARIO_TEMPLATES
    demo = load_scenarios_from_directory(
        os.path.join(os.path.dirname(__file__), "demo")
    )
    SCENARIO_TEMPLATES = {**demo}
    return len(SCENARIO_TEMPLATES)
