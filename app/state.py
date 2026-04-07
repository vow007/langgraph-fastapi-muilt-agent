"""
LangGraph 状态定义模块
定义 Supervisor 和 GenericAgent 的状态结构
"""
import operator
from typing import List, Dict, Any, Annotated, TypedDict, Optional
from langchain_core.messages import BaseMessage


class GenericAgentState(TypedDict):
    """通用子智能体状态 - LangGraph State Schema

    由 Supervisor 通过 Send() 注入，包含执行子智能体所需的全部配置和上下文
    """
    # === 必需字段 ===
    user_query: str  # 用户查询（可能经过 Supervisor 改写）
    staff_name: str  # 用户标识

    # === 动态配置字段（由 Supervisor 注入）===
    session_id: str  # 会话 ID
    scenario_id: str  # 场景 ID
    system_prompt: str  # 系统提示词
    allowed_tools: List[str]  # 允许使用的工具列表
    tool_params: Dict[str, Any]  # 工具参数配置

    # === ReAct Agent 消息历史 ===
    messages: Annotated[List[BaseMessage], operator.add]

    # === 执行结果 ===
    shared_context: List[Dict[str, Any]]  # 跨工具共享上下文
    final_response: Annotated[List[str], operator.add]  # 最终响应
    error_messages: Annotated[List[str], operator.add]  # 错误消息

    # === 流式输出 ===
    streaming_enabled: bool  # 是否启用流式输出


class SupervisorState(TypedDict):
    """Supervisor 智能体状态

    主图的全局状态，管理场景识别、子智能体分发和结果聚合
    """
    # === 用户输入 ===
    user_query: str  # 用户原始查询
    staff_name: str  # 用户标识
    session_id: str  # 会话 ID
    scenario_id: str  # 场景 ID（可由前端指定，也可由 Supervisor 识别）

    # === 场景识别结果 ===
    scenario_details: List[Dict[str, Any]]  # 识别出的场景详情列表

    # === 子智能体执行结果 ===
    final_response: Annotated[List[str], operator.add]  # 最终响应（支持多个子智能体并发写入）
    error_messages: Annotated[List[str], operator.add]  # 错误消息列表
    shared_context: List[Dict[str, Any]]  # 共享上下文

    # === 流式输出 ===
    streaming_enabled: bool  # 是否启用流式输出
    partial_results: Annotated[List[str], operator.add]  # 部分结果（用于流式返回）

    # === 对话上下文 ===
    conversation_context: str  # 历史对话上下文
    conversation_memories: List[BaseMessage]  # 对话记忆
