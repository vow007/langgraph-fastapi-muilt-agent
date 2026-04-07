"""
API 路由定义
定义所有 REST API 端点
"""
import json
import uuid
import asyncio
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.models import ChatRequest, APIResponse, EventType
from app.api.stream_engine import stream_engine
from app.utils.logger import log_info, log_error

router = APIRouter(prefix="/agent-api", tags=["智能代理API"])


async def generate_stream_response(
    session_id: str,
    user_query: str,
    staff_name: str,
    scenario_id: str,
):
    """生成流式响应（NDJSON 格式）"""
    try:
        async for event in stream_engine.execute_agent_with_streaming(
            session_id=session_id,
            user_query=user_query,
            staff_name=staff_name,
            scenario_id=scenario_id,
        ):
            response_chunk = {
                "event": event.event.value,
                "data": event.data,
                "id": str(uuid.uuid4()),
            }
            yield json.dumps(response_chunk, ensure_ascii=False) + "\n"

    except asyncio.CancelledError:
        log_error(f"[ROUTES] 客户端断开连接，session_id={session_id}")

    except Exception as e:
        error_chunk = {
            "event": EventType.ERROR.value,
            "data": {
                "session_id": session_id,
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
                "message": "流式响应生成失败",
            },
            "id": str(uuid.uuid4()),
        }
        yield json.dumps(error_chunk, ensure_ascii=False) + "\n"


@router.post("/chat", response_model=APIResponse)
async def chat_endpoint(fastapi_request: Request, request: ChatRequest):
    """聊天接口 - 支持流式和非流式响应"""
    try:
        staff_name = request.staff_name or "anonymous"
        session_id = request.session_id or str(uuid.uuid4())

        log_info(f"[ROUTES] Chat 请求: session_id={session_id}, message={request.message[:100]}")

        if request.stream:
            return StreamingResponse(
                generate_stream_response(
                    session_id=session_id,
                    user_query=request.message,
                    staff_name=staff_name,
                    scenario_id=request.scenario_id,
                ),
                media_type="application/x-ndjson",
            )

        # 非流式响应
        return APIResponse(
            success=True,
            data={
                "session_id": session_id,
                "response": "非流式响应模式暂未实现，请使用流式模式（stream=true）",
            },
            message="请求处理成功",
        )

    except Exception as e:
        log_error(f"[ROUTES] 聊天接口错误: {str(e)}")
        return APIResponse(
            success=False,
            data=None,
            message=f"请求处理失败: {str(e)}",
        )


@router.post("/sessions/{session_id}/cancel", response_model=APIResponse)
async def cancel_session(session_id: str):
    """取消正在执行的会话"""
    stream_engine.cancel_session(session_id)
    return APIResponse(
        success=True,
        data={"session_id": session_id},
        message="会话已取消",
    )
