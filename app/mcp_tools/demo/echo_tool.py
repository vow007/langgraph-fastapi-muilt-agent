"""
示例工具：Echo 回显工具
演示如何创建一个最简单的 MCP 工具
"""
import json
from pydantic import BaseModel, Field
from app.mcp_tools.base import BaseMCPTool


class EchoInput(BaseModel):
    """Echo 工具输入参数"""
    message: str = Field(..., description="要回显的消息内容")


class EchoTool(BaseMCPTool):
    """Echo 回显工具：将输入消息原样返回

    这是一个最简单的工具示例，用于验证工具链路是否正常工作。
    """
    name: str = "echo_tool"
    description: str = "回显工具：将输入消息原样返回，用于测试工具调用链路"
    args_schema: type = EchoInput

    def _run(self, message: str = "") -> str:
        """执行回显"""
        result = {
            "code": 0,
            "message": "回显成功",
            "data": {
                "echo": message,
                "tool_name": self.name,
                "staff_name": self.staff_name,
            }
        }
        # 更新共享上下文
        self._update_context(result)
        return json.dumps(result, ensure_ascii=False)
