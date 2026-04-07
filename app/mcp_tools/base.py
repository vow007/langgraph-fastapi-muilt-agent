"""
MCP 工具基类
所有业务工具都应继承 BaseMCPTool，实现 _run 方法
"""
import json
from typing import Type, Optional, Dict, Any, List
from pydantic import BaseModel, Field, PrivateAttr
from langchain_core.tools import BaseTool


class BaseMCPTool(BaseTool):
    """MCP 工具基类

    扩展自 LangChain BaseTool，增加：
    - 共享上下文（shared_context）：跨工具数据传递
    - 参数自动注入（_inject_params）：从上下文补全缺失参数
    - 输出映射（output_mapping）：标准化 API 返回字段

    使用示例：
        class MyTool(BaseMCPTool):
            name = "my_tool"
            description = "我的工具描述"
            args_schema = MyToolInput

            def _run(self, **kwargs) -> str:
                params = self._inject_params(**kwargs)
                result = call_api(params)
                self._update_context(result)
                return json.dumps(result, ensure_ascii=False)
    """
    # 用户标识
    staff_name: str = Field(default="unknown", description="用户标识")

    # 使用 PrivateAttr 存储共享上下文（引用传递，不被 Pydantic 复制）
    _shared_context: List[Dict[str, Any]] = PrivateAttr(default_factory=list)

    # 参数映射配置
    output_mapping: Dict[str, str] = Field(default_factory=dict, description="输出参数映射")
    input_mapping: Dict[str, str] = Field(default_factory=dict, description="输入参数映射")

    def __init__(self, **data):
        super().__init__(**data)
        # 引用传递共享上下文
        if "shared_context" in data:
            self._shared_context = data["shared_context"]
        if not isinstance(self._shared_context, list):
            self._shared_context = [self._shared_context] if self._shared_context else []
        if not self._shared_context:
            self._shared_context.append({})

    @property
    def shared_context(self) -> List[Dict[str, Any]]:
        return self._shared_context

    def _inject_params(self, **kwargs) -> Dict[str, Any]:
        """从共享上下文中注入缺失的参数"""
        injected = kwargs.copy()
        context_dict = self.shared_context[0] if self.shared_context else {}

        for key, value in kwargs.items():
            if value is None:
                # 1. 尝试通过 input_mapping 查找
                context_key = None
                for ck, ta in self.input_mapping.items():
                    if ta == key:
                        context_key = ck
                        break
                if context_key and context_key in context_dict:
                    injected[key] = context_dict[context_key]
                    continue

                # 2. 尝试直接匹配
                if key in context_dict:
                    injected[key] = context_dict[key]
        return injected

    def _update_context(self, result: Dict[str, Any]):
        """更新共享上下文"""
        if not isinstance(result, dict):
            return

        data = result.get("data")
        if isinstance(data, list) and len(data) > 0:
            data = data[0]
        if not isinstance(data, dict):
            data = {k: v for k, v in result.items() if k not in ["code", "message"]}
        if not data:
            return

        if not self.shared_context:
            self.shared_context.append({})

        context_dict = self.shared_context[0]
        for key, value in data.items():
            if value is None:
                continue
            mapped_key = self.output_mapping.get(key, key)
            context_dict[mapped_key] = value
