"""
示例场景：天气查询场景
演示带工具调用的场景配置
"""

SCENARIO_CONFIG = {
    "name": "天气查询场景",
    "description": "查询指定城市的天气信息",
    "keywords": ["天气", "weather", "气温", "温度", "下雨"],
    "examples": ["北京天气怎么样", "查询上海的天气", "深圳今天气温多少"],

    "llm_config": {},

    "prompt_template": """你是一个天气查询助手。
用户的问题是: {user_query}
请使用 weather_tool 工具查询用户提到的城市天气，并给出友好的天气播报。
如果用户没有指定城市，请默认查询北京的天气。
""",

    "tools": ["weather_tool"],
    "tool_params": {},
}
