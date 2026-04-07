"""
Pydantic 数据模型定义
定义 API 请求/响应模型和流式事件类型
"""
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum


# ========== 流式事件类型 ==========

class EventType(str, Enum):
    """流式事件类型枚举"""
    # 会话管理
    SESSION_START = "session_start"
    SESSION_END = "session_end"

    # 思考过程
    THINKING_START = "thinking_start"
    THINKING_STEP = "thinking_step"
    THINKING_END = "thinking_end"

    # 工具调用
    TOOL_CALL_START = "tool_call_start"
    TOOL_CALL_END = "tool_call_end"
    TOOL_RESULT = "tool_result"

    # Agent 执行
    AGENT_START = "agent_start"
    AGENT_END = "agent_end"

    # 场景识别
    SCENARIO_IDENTIFICATION = "scenario_identification"

    # 结果
    RESULT = "result"
    ERROR = "error"
    COMPLETE = "complete"


# ========== 请求模型 ==========

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str = Field(..., description="用户输入消息")
    session_id: Optional[str] = Field(None, description="会话ID，为空时创建新会话")
    stream: bool = Field(True, description="是否使用流式响应")
    staff_name: Optional[str] = Field(None, description="用户标识")
    scenario_id: str = Field("", description="场景ID（可选，不传则由 Supervisor 自动识别）")


# ========== 响应模型 ==========

class APIResponse(BaseModel):
    """通用 API 响应模型"""
    success: bool = Field(..., description="是否成功")
    data: Optional[Dict[str, Any]] = Field(None, description="响应数据")
    message: str = Field(..., description="响应消息")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")


class HealthCheckResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="服务状态")
    version: str = Field("1.0.0", description="版本号")
    scenarios_count: int = Field(0, description="已注册场景数")
    tools_count: int = Field(0, description="已注册工具数")
    timestamp: datetime = Field(default_factory=datetime.now, description="检查时间")


class StreamEvent(BaseModel):
    """流式事件模型"""
    event: EventType = Field(..., description="事件类型")
    data: Dict[str, Any] = Field(..., description="事件数据")


class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    details: Optional[Dict[str, Any]] = Field(None, description="错误详情")
    timestamp: datetime = Field(default_factory=datetime.now, description="时间戳")
