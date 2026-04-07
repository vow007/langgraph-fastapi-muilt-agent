"""
示例工具：天气查询工具（Mock）
演示如何创建一个带参数注入和上下文更新的工具
"""
import json
import random
from pydantic import BaseModel, Field
from app.mcp_tools.base import BaseMCPTool


class WeatherInput(BaseModel):
    """天气查询输入参数"""
    city: str = Field(..., description="城市名称，如：北京、上海、深圳")


class WeatherTool(BaseMCPTool):
    """天气查询工具（Mock 实现）

    演示功能：
    - 参数定义（args_schema）
    - 共享上下文更新（_update_context）
    - 标准返回格式
    """
    name: str = "weather_tool"
    description: str = "查询指定城市的天气信息（Mock 数据）"
    args_schema: type = WeatherInput

    # 输出映射：将 API 返回字段映射为上下文标准键名
    output_mapping: dict = {"temperature": "current_temperature", "city": "queried_city"}

    def _run(self, city: str = "北京") -> str:
        """执行天气查询（Mock）"""
        # Mock 天气数据
        weather_data = {
            "city": city,
            "temperature": random.randint(15, 35),
            "humidity": random.randint(30, 90),
            "weather": random.choice(["晴", "多云", "阴", "小雨", "大风"]),
            "wind": random.choice(["东风3级", "西北风4级", "南风2级"]),
        }

        result = {
            "code": 0,
            "message": f"{city}天气查询成功",
            "data": weather_data,
        }

        # 更新共享上下文（后续工具可通过 _inject_params 获取）
        self._update_context(result)
        return json.dumps(result, ensure_ascii=False)
