"""
全局配置模块
支持 local / test / prod 三种环境，通过 app_env 环境变量切换
"""
import os


class EnvironmentConfig:
    """环境配置类

    根据 app_env 环境变量加载不同环境的配置
    支持: local（本地开发）、test（测试环境）、prod（生产环境）
    """

    def __init__(self):
        self.env = os.environ.get("app_env", "local")  # local / test / prod
        self.debug = self.env in ("local", "test")

        # Redis 配置
        self.redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
        self.redis_password = os.environ.get("REDIS_PASSWORD", "")
        self.redis_db = int(os.environ.get("REDIS_DB", "0"))


# 全局配置实例
env_config = EnvironmentConfig()


def init_langsmith():
    """初始化 LangSmith 追踪（可选扩展点）

    使用方法：取消注释并配置以下环境变量即可启用
    - LANGCHAIN_TRACING_V2: 是否启用追踪
    - LANGCHAIN_ENDPOINT: LangSmith API 地址
    - LANGCHAIN_API_KEY: LangSmith API Key
    - LANGCHAIN_PROJECT: 项目名称
    """
    # === LangSmith 追踪配置（取消注释以启用）===
    # os.environ["LANGCHAIN_TRACING_V2"] = os.getenv("LANGCHAIN_TRACING_V2", "true")
    # os.environ["LANGCHAIN_ENDPOINT"] = os.getenv("LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com")
    # os.environ["LANGCHAIN_API_KEY"] = os.getenv("LANGCHAIN_API_KEY", "your-api-key")
    # os.environ["LANGCHAIN_PROJECT"] = os.getenv("LANGCHAIN_PROJECT", "langgraph-multi-agent")
    pass


# ========== LLM 配置 ==========
# 默认 LLM 配置（当前使用 Mock，接入真实模型时替换此处）
DEFAULT_LLM_CONFIG = {
    "api_key": os.environ.get("OPENAI_API_KEY", "sk-mock-key"),
    "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    "model_name": os.environ.get("MODEL_NAME", "gpt-3.5-turbo"),
    "temperature": 0.3,
    "priority": 0,
}

# 备用 LLM 配置列表（按优先级排序，接入真实模型时配置）
BACKUP_LLM_CONFIGS = [
    # {
    #     "api_key": "your-backup-api-key",
    #     "base_url": "https://api.backup-provider.com/v1",
    #     "model_name": "backup-model",
    #     "temperature": 0.3,
    #     "priority": 1,
    # },
]
