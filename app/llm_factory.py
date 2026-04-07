"""
LLM 工厂模块
负责创建和管理 LLM 实例，支持场景级别的配置和兜底机制

当前使用 Mock LLM 保证可运行，接入真实模型时替换 _create_llm 方法即可
"""
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class MockLLM:
    """Mock LLM 实现

    模拟 ChatOpenAI 的基本接口，用于脚手架工程的本地运行和测试
    接入真实模型时，将此类替换为 langchain_openai.ChatOpenAI
    """

    def __init__(self, model_name: str = "mock-model", temperature: float = 0.3, **kwargs):
        self.model_name = model_name
        self.temperature = temperature
        self._config = kwargs

    def invoke(self, messages, **kwargs) -> Any:
        """同步调用（Mock 实现）"""
        from langchain_core.messages import AIMessage
        # 提取用户消息内容
        user_content = ""
        if isinstance(messages, list):
            for msg in messages:
                if hasattr(msg, 'content'):
                    user_content = msg.content
        elif isinstance(messages, dict) and 'messages' in messages:
            for msg in messages['messages']:
                if hasattr(msg, 'content'):
                    user_content = msg.content

        return AIMessage(content=f"[Mock LLM 响应] 收到查询: {user_content[:100]}... \n\n"
                         f"这是一个 Mock 响应，请替换为真实 LLM 以获得实际结果。\n"
                         f"模型: {self.model_name}")

    async def ainvoke(self, messages, **kwargs) -> Any:
        """异步调用（Mock 实现）"""
        return self.invoke(messages, **kwargs)

    def with_structured_output(self, schema):
        """结构化输出（Mock 实现）"""
        return MockStructuredLLM(self, schema)

    def bind_tools(self, tools, **kwargs):
        """绑定工具（Mock 实现）"""
        return self

    def __or__(self, other):
        """支持 | 管道操作符"""
        return MockChain(self, other)


class MockStructuredLLM:
    """Mock 结构化输出 LLM"""

    def __init__(self, llm: MockLLM, schema):
        self.llm = llm
        self.schema = schema

    def invoke(self, inputs, **kwargs):
        """返回 schema 的默认实例"""
        # 尝试创建 schema 的默认实例
        try:
            if hasattr(self.schema, 'model_fields'):
                # Pydantic v2 模型
                defaults = {}
                for field_name, field_info in self.schema.model_fields.items():
                    if field_info.default is not None:
                        defaults[field_name] = field_info.default
                    elif field_info.annotation == str:
                        defaults[field_name] = f"mock_{field_name}"
                    elif field_info.annotation == list:
                        defaults[field_name] = []
                return self.schema(**defaults)
        except Exception:
            pass
        return None

    def __or__(self, other):
        return MockChain(self, other)


class MockChain:
    """Mock 链式调用"""

    def __init__(self, first, second):
        self.first = first
        self.second = second

    def invoke(self, inputs, **kwargs):
        result = self.first.invoke(inputs, **kwargs)
        if callable(self.second):
            return self.second(result)
        return result


class LLMFactory:
    """LLM 工厂类：负责创建和管理 LLM 实例

    特性：
    - 单例模式：默认 LLM 只创建一次
    - 缓存机制：场景级 LLM 按场景 ID 缓存
    - 配置驱动：从 config.py 读取配置
    - 兜底机制：主模型失败时自动切换备用模型

    使用示例：
        # 获取默认 LLM
        llm = LLMFactory.get_default_llm()

        # 获取场景特定 LLM（带兜底）
        llm = LLMFactory.get_llm_with_fallback("my_scenario")

        # 清除缓存（测试用）
        LLMFactory.clear_cache()
    """

    _default_llm: Optional[MockLLM] = None
    _llm_cache: Dict[str, MockLLM] = {}

    @classmethod
    def get_default_llm(cls) -> MockLLM:
        """获取默认 LLM 实例（单例模式）"""
        if cls._default_llm is None:
            from app.config import DEFAULT_LLM_CONFIG
            logger.info("Initializing default LLM...")
            cls._default_llm = cls._create_llm(DEFAULT_LLM_CONFIG)
            logger.info(f"Default LLM initialized: model={DEFAULT_LLM_CONFIG['model_name']}")
        return cls._default_llm

    @staticmethod
    def _create_llm(config: dict) -> MockLLM:
        """创建 LLM 实例

        当前使用 Mock 实现，接入真实模型时替换为：
        ```python
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            temperature=config.get("temperature", 0.3),
            model=config["model_name"],
            api_key=config["api_key"],
            base_url=config["base_url"],
        )
        ```
        """
        return MockLLM(
            model_name=config.get("model_name", "mock-model"),
            temperature=config.get("temperature", 0.3),
        )

        # === 真实 LLM 接入示例（取消注释以启用）===
        # from langchain_openai import ChatOpenAI
        # return ChatOpenAI(
        #     temperature=config.get("temperature", 0.3),
        #     model=config["model_name"],
        #     api_key=config["api_key"],
        #     base_url=config["base_url"],
        # )

    @classmethod
    def get_llm_with_fallback(cls, scenario_id: str = None, max_retries: int = 3) -> MockLLM:
        """获取 LLM 实例，支持备用模型兜底机制

        Args:
            scenario_id: 场景 ID，如果为 None 则使用默认配置
            max_retries: 最大重试次数

        Returns:
            成功创建的 LLM 实例
        """
        from app.config import DEFAULT_LLM_CONFIG, BACKUP_LLM_CONFIGS

        # 获取场景配置
        config = DEFAULT_LLM_CONFIG.copy()
        if scenario_id:
            from app.scenarios.registry import SCENARIO_TEMPLATES
            if scenario_id in SCENARIO_TEMPLATES:
                scenario_config = SCENARIO_TEMPLATES[scenario_id]
                if "llm_config" in scenario_config:
                    filtered = {k: v for k, v in scenario_config["llm_config"].items() if v is not None}
                    config.update(filtered)

        # 构建模型配置列表（主模型 + 备用模型）
        model_configs = [config] + BACKUP_LLM_CONFIGS
        model_configs.sort(key=lambda x: x.get("priority", 999))

        last_error = None
        for i, model_config in enumerate(model_configs[:max_retries]):
            try:
                logger.info(f"尝试使用模型 {i + 1}/{len(model_configs[:max_retries])}: {model_config.get('model_name')}")
                llm_instance = cls._create_llm(model_config)
                logger.info(f"模型 {model_config.get('model_name')} 初始化成功")

                # 缓存成功的实例
                if scenario_id:
                    cls._llm_cache[scenario_id] = llm_instance
                else:
                    cls._default_llm = llm_instance
                return llm_instance

            except Exception as e:
                last_error = e
                logger.error(f"模型 {model_config.get('model_name')} 初始化失败: {e}")
                if i < len(model_configs[:max_retries]) - 1:
                    logger.info("尝试使用备用模型...")
                    continue

        error_msg = f"所有模型都初始化失败，最后一个错误: {last_error}"
        logger.error(error_msg)
        raise Exception(error_msg)

    @classmethod
    def clear_cache(cls):
        """清除所有缓存的 LLM 实例"""
        cls._llm_cache.clear()
        cls._default_llm = None
        logger.info("LLM cache cleared")

    @classmethod
    def get_cache_info(cls) -> dict:
        """获取缓存信息（用于监控和调试）"""
        return {
            "default_llm_initialized": cls._default_llm is not None,
            "cached_scenarios": list(cls._llm_cache.keys()),
            "cache_size": len(cls._llm_cache),
        }


# 默认 LLM 实例（懒加载）
llm = LLMFactory.get_default_llm()

# 带兜底机制的 LLM 获取函数
get_llm_with_fallback = LLMFactory.get_llm_with_fallback

__all__ = [
    "LLMFactory",
    "llm",
    "get_llm_with_fallback",
    "MockLLM",
]
