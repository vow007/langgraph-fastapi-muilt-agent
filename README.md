# LangGraph + FastAPI 多智能体脚手架

基于 **LangGraph** + **FastAPI** 构建的多智能体系统脚手架，采用 **Supervisor-GenericAgent-Aggregator** 三层架构，支持流式响应、场景路由、工具注册等核心能力。

## 架构概览

```mermaid
graph TD
    A[用户请求] --> B[FastAPI 路由层]
    B --> C[StreamEngine 流式引擎]
    C --> D[Supervisor 节点]
    D -->|场景识别| E{路由决策}
    E -->|匹配到场景| F[Generic Agent 1]
    E -->|匹配到场景| G[Generic Agent N]
    E -->|直接回答| H[END]
    F --> I[Aggregator 聚合器]
    G --> I
    I --> J[流式响应返回]
    J --> K[前端展示]

    style D fill:#667eea,color:#fff
    style F fill:#38a169,color:#fff
    style G fill:#38a169,color:#fff
    style I fill:#e53e3e,color:#fff
```

## 核心特性

| 特性 | 说明 |
|------|------|
| 🏗️ 三层架构 | Supervisor → Generic Agent → Aggregator |
| 🌊 流式响应 | NDJSON 格式实时推送思考过程和工具调用 |
| 🔧 工具注册 | 延迟导入 + 字典映射，新增工具只需 2 步 |
| 📋 场景配置 | 文件级场景配置，自动加载，支持热更新 |
| 🤖 Mock LLM | 内置 Mock 实现，无需真实模型即可运行 |
| 📊 LangSmith | 预留追踪扩展点（注释状态） |
| 🐳 Docker | 提供 Dockerfile，一键部署 |

## 快速开始

### 环境要求

- Python 3.11+

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动服务

```bash
# 开发模式（热重载）
python run_api.py

# 生产模式
python run_api.py --prod --workers 4

# 自定义端口
python run_api.py --port 9090
```

### 启动测试页面

```bash
# 新开终端
python start-web-demo.py
```

### 访问

| 地址 | 说明 |
|------|------|
| http://localhost:8080 | API 服务 |
| http://localhost:8080/docs | Swagger 文档 |
| http://localhost:8080/health | 健康检查 |
| http://localhost:8081 | Web Demo 测试页面 |

## 测试说明

### 使用 Web Demo

1. 启动后端：`python run_api.py`
2. 启动前端：`python start-web-demo.py`
3. 打开浏览器访问 `http://localhost:8081`
4. 输入测试消息：
   - `echo hello` → 触发回显场景
   - `北京天气怎么样` → 触发天气查询场景
   - `你好` → Supervisor 直接回答

### 使用 curl 测试

```bash
# 健康检查
curl http://localhost:8080/health

# 流式聊天
curl -X POST http://localhost:8080/agent-api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "echo hello", "stream": true}'

# 非流式聊天
curl -X POST http://localhost:8080/agent-api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好", "stream": false}'
```

## 项目结构

```
.
├── app/                          # 主应用目录
│   ├── __init__.py
│   ├── config.py                 # 全局配置（环境、LLM、日志）
│   ├── state.py                  # LangGraph 状态定义
│   ├── llm_factory.py            # LLM 工厂（Mock + 真实 LLM 扩展点）
│   ├── graph.py                  # LangGraph 主图定义
│   ├── agent_nodes/              # Agent 节点
│   │   ├── supervisor.py         # Supervisor：场景识别和路由
│   │   ├── generic_agent.py      # GenericAgent：ReAct Agent 执行
│   │   └── aggregator.py         # Aggregator：结果聚合
│   ├── api/                      # FastAPI 接口层
│   │   ├── main.py               # 应用入口
│   │   ├── routes.py             # 路由定义
│   │   ├── models.py             # 数据模型
│   │   └── stream_engine.py      # 流式响应引擎
│   ├── scenarios/                # 场景配置
│   │   ├── registry.py           # 场景注册表
│   │   └── demo/                 # 示例场景
│   │       ├── echo_scenario.py
│   │       └── weather_scenario.py
│   ├── mcp_tools/                # MCP 工具
│   │   ├── base.py               # 工具基类
│   │   ├── registry.py           # 工具注册表
│   │   └── demo/                 # 示例工具
│   │       ├── echo_tool.py
│   │       └── weather_tool.py
│   └── utils/                    # 工具类
│       └── logger.py             # 日志工具
├── web-demo/                     # 前端测试页面
│   └── index.html
├── run_api.py                    # 服务启动脚本
├── start-web-demo.py             # Web Demo 启动脚本
├── requirements.txt              # Python 依赖
├── Dockerfile                    # Docker 构建文件
├── .gitignore
└── README.md
```

## 扩展指南

### 新增工具

1. 在 `app/mcp_tools/` 下创建工具文件：

```python
# app/mcp_tools/my_module/my_tool.py
from pydantic import BaseModel, Field
from app.mcp_tools.base import BaseMCPTool

class MyInput(BaseModel):
    param1: str = Field(..., description="参数1")

class MyTool(BaseMCPTool):
    name: str = "my_tool"
    description: str = "我的工具描述"
    args_schema: type = MyInput

    def _run(self, param1: str = "") -> str:
        # 实现工具逻辑
        return '{"code": 0, "data": {}}'
```

2. 在 `app/mcp_tools/registry.py` 注册：

```python
TOOL_REGISTRY = {
    "my_tool": "app.mcp_tools.my_module.my_tool.MyTool",
}
```

### 新增场景

在 `app/scenarios/demo/` 下创建配置文件：

```python
# app/scenarios/demo/my_scenario.py
SCENARIO_CONFIG = {
    "name": "我的场景",
    "description": "场景描述",
    "keywords": ["关键词1", "关键词2"],
    "examples": ["示例查询1"],
    "prompt_template": "你是一个助手。用户问题: {user_query}",
    "tools": ["my_tool"],
    "tool_params": {},
}
```

### 接入真实 LLM

修改 `app/llm_factory.py`，取消注释真实 LLM 初始化代码：

```python
# 1. 安装 LLM 依赖
# pip install langchain-openai

# 2. 设置环境变量
# export OPENAI_API_KEY=your-key
# export OPENAI_API_BASE=your-base-url

# 3. 在 llm_factory.py 中取消注释真实 LLM 代码
```

### 启用 LangSmith 追踪

```bash
# 设置环境变量
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
export LANGCHAIN_API_KEY=your-api-key
export LANGCHAIN_PROJECT=your-project

# 取消 requirements.txt 中 langsmith 的注释
```

### 启用断点续传

在 `app/graph.py` 中取消注释 checkpointer 代码：

```python
from langgraph.checkpoint.memory import MemorySaver
checkpointer = MemorySaver()
return workflow.compile(checkpointer=checkpointer)
```

## Docker 部署

```bash
# 构建镜像
docker build -t langgraph-multi-agent .

# 运行
docker run -d -p 8080:8080 --name agent langgraph-multi-agent
```

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| FastAPI | 0.104.1 | Web 框架 |
| LangGraph | ≥0.2.0 | Agent 工作流编排 |
| LangChain | ≥0.3.0 | LLM 工具链 |
| Pydantic | ≥2.0.0 | 数据验证 |
| Uvicorn | 0.24.0 | ASGI 服务器 |

## License

MIT
# langgraph-fastapi-muilt-agent
