"""
示例场景：Echo 回显场景
演示场景配置的标准格式
"""

SCENARIO_CONFIG = {
    "name": "Echo 回显场景",
    "description": "将用户输入原样返回，用于测试系统链路",
    "keywords": ["回显", "echo", "测试", "ping"],
    "examples": ["echo hello", "回显测试", "ping"],

    # LLM 配置（可选，不配置则使用默认 LLM）
    "llm_config": {
        # "model_name": "gpt-4",
        # "temperature": 0.1,
    },

    # Prompt 模板
    "prompt_template": """你是一个回显助手。
用户的输入是: {user_query}
请使用 echo_tool 工具将用户的消息原样返回。
""",

    # 工具列表（对应 mcp_tools/registry.py 中注册的工具名）
    "tools": ["echo_tool"],

    # 工具参数（可选）
    "tool_params": {},
}
