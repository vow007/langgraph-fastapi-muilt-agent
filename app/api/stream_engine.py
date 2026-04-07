"""
流式响应引擎
负责执行 LangGraph 图并生成结构化的流式事件
"""
import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, AsyncGenerator

from app.api.models import EventType, StreamEvent
from app.graph import get_supervisor_graph
from app.utils.logger import log_info, log_debug, log_error


def create_stream_event(event_type: EventType, data: Dict[str, Any]) -> StreamEvent:
    """创建流式事件，自动处理 datetime 序列化"""
    serialized = _serialize_datetime(data)
    return StreamEvent(event=event_type, data=serialized)


def _serialize_datetime(obj):
    """递归序列化 datetime 对象"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: _serialize_datetime(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_serialize_datetime(item) for item in obj]
    return obj


class StreamResponseEngine:
    """流式响应引擎

    核心职责：
    1. 执行 LangGraph 图
    2. 捕获图执行过程中的事件（节点开始/结束、工具调用等）
    3. 将事件转换为前端可消费的流式事件格式（NDJSON）
    """

    def __init__(self):
        self.active_sessions: Dict[str, Dict[str, Any]] = {}

    async def execute_agent_with_streaming(
        self,
        session_id: str,
        user_query: str,
        staff_name: str,
        scenario_id: str = "",
    ) -> AsyncGenerator[StreamEvent, None]:
        """执行 Agent 并返回流式事件

        Args:
            session_id: 会话 ID
            user_query: 用户查询
            staff_name: 用户标识
            scenario_id: 场景 ID（可选）
        """
        start_time = datetime.now()
        self.active_sessions[session_id] = {
            "start_time": start_time,
            "status": "running",
            "completed_tools": 0,
        }

        # 1. 发送会话开始事件
        yield create_stream_event(
            EventType.SESSION_START,
            {
                "session_id": session_id,
                "timestamp": datetime.now(),
                "user_query": user_query,
                "staff_name": staff_name,
            },
        )

        try:
            # 2. 执行 Supervisor Graph
            async for event in self._execute_supervisor_graph(
                session_id, user_query, staff_name, scenario_id
            ):
                yield event

            # 3. 发送会话结束事件
            duration = (datetime.now() - start_time).total_seconds()
            yield create_stream_event(
                EventType.SESSION_END,
                {
                    "session_id": session_id,
                    "timestamp": datetime.now(),
                    "duration": duration,
                    "status": "completed",
                },
            )

            yield create_stream_event(
                EventType.COMPLETE,
                {
                    "session_id": session_id,
                    "timestamp": datetime.now(),
                    "message": "任务执行完成",
                    "summary": {"duration": duration},
                },
            )

        except asyncio.CancelledError:
            log_error(f"[STREAM_ENGINE] 客户端断开连接，session_id={session_id}")

        except Exception as e:
            log_error(f"[STREAM_ENGINE] 执行失败: {e}")
            yield create_stream_event(
                EventType.ERROR,
                {
                    "session_id": session_id,
                    "timestamp": datetime.now(),
                    "error": str(e),
                    "message": "任务执行失败",
                },
            )

        finally:
            await asyncio.sleep(0.1)
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]

    async def _execute_supervisor_graph(
        self,
        session_id: str,
        user_query: str,
        staff_name: str,
        scenario_id: str,
    ) -> AsyncGenerator[StreamEvent, None]:
        """执行 Supervisor Graph 并生成流式事件"""
        supervisor_graph = get_supervisor_graph()

        # 构建输入状态
        input_state = {
            "session_id": session_id,
            "user_query": user_query,
            "staff_name": staff_name,
            "scenario_id": scenario_id,
            "conversation_memories": [],
            "final_response": [],
            "shared_context": [],
            "error_messages": [],
        }

        config = {
            "configurable": {
                "thread_id": session_id,
            }
        }

        # 发送思考开始事件
        yield create_stream_event(
            EventType.THINKING_START,
            {
                "session_id": session_id,
                "timestamp": datetime.now(),
                "message": "开始分析用户问题...",
                "phase": "scenario_identification",
            },
        )

        final_result_content = "无结果"
        current_tool_calls = {}

        try:
            async for event in supervisor_graph.astream_events(
                input_state, config=config, version="v2"
            ):
                event_type = event["event"]
                event_name = event["name"]
                event_data = event.get("data", {})
                metadata = event.get("metadata", {})
                current_node = metadata.get("langgraph_node", "")

                # 处理节点开始事件
                if event_type == "on_chain_start":
                    if event_name == "supervisor":
                        yield create_stream_event(
                            EventType.THINKING_START,
                            {
                                "session_id": session_id,
                                "timestamp": datetime.now(),
                                "message": "正在识别场景...",
                                "phase": "scenario_identification",
                            },
                        )
                    elif event_name == "generic_agent":
                        # 从 input 中提取场景信息
                        input_data = event_data.get("input", {})
                        sid = input_data.get("scenario_id", "unknown") if isinstance(input_data, dict) else "unknown"
                        tools = input_data.get("allowed_tools", []) if isinstance(input_data, dict) else []

                        yield create_stream_event(
                            EventType.AGENT_START,
                            {
                                "session_id": session_id,
                                "timestamp": datetime.now(),
                                "agent_type": "generic_agent",
                                "scenario_id": sid,
                                "tools": tools,
                            },
                        )
                    elif event_name == "aggregator":
                        yield create_stream_event(
                            EventType.THINKING_START,
                            {
                                "session_id": session_id,
                                "timestamp": datetime.now(),
                                "message": "正在聚合结果...",
                                "phase": "result_aggregation",
                            },
                        )

                # 处理工具调用开始
                elif event_type == "on_tool_start":
                    run_id = event.get("run_id", str(uuid.uuid4()))
                    tool_input = event_data.get("input", {})
                    current_tool_calls[run_id] = {
                        "tool_name": event_name,
                        "start_time": datetime.now().timestamp(),
                    }
                    yield create_stream_event(
                        EventType.TOOL_CALL_START,
                        {
                            "session_id": session_id,
                            "timestamp": datetime.now(),
                            "tool_name": event_name,
                            "parameters": tool_input if isinstance(tool_input, dict) else {"input": str(tool_input)},
                            "call_id": run_id,
                        },
                    )

                # 处理工具调用结束
                elif event_type == "on_tool_end":
                    run_id = event.get("run_id")
                    if run_id in current_tool_calls:
                        tool_info = current_tool_calls.pop(run_id)
                        duration = datetime.now().timestamp() - tool_info["start_time"]
                        output = event_data.get("output", {})
                        content_str = getattr(output, "content", str(output)) if hasattr(output, "content") else str(output)

                        yield create_stream_event(
                            EventType.TOOL_CALL_END,
                            {
                                "session_id": session_id,
                                "timestamp": datetime.now(),
                                "tool_name": tool_info["tool_name"],
                                "call_id": run_id,
                                "duration": duration,
                                "success": True,
                            },
                        )

                        yield create_stream_event(
                            EventType.TOOL_RESULT,
                            {
                                "session_id": session_id,
                                "timestamp": datetime.now(),
                                "tool_name": tool_info["tool_name"],
                                "result": content_str[:500],
                                "call_id": run_id,
                                "duration": duration,
                            },
                        )

                        self.active_sessions.get(session_id, {})["completed_tools"] = \
                            self.active_sessions.get(session_id, {}).get("completed_tools", 0) + 1

                # 处理节点流式输出
                elif event_type == "on_chain_stream":
                    if event_name == "supervisor":
                        chunk = event_data.get("chunk", {})
                        if isinstance(chunk, dict) and "scenario_details" in chunk:
                            yield create_stream_event(
                                EventType.SCENARIO_IDENTIFICATION,
                                {
                                    "session_id": session_id,
                                    "timestamp": datetime.now(),
                                    "scenario_details": chunk["scenario_details"],
                                },
                            )

                # 处理节点结束事件
                elif event_type == "on_chain_end":
                    if event_name == "aggregator":
                        yield create_stream_event(
                            EventType.THINKING_END,
                            {
                                "session_id": session_id,
                                "timestamp": datetime.now(),
                                "conclusion": "结果聚合完成",
                                "duration": 0.0,
                            },
                        )

                    # 提取最终结果
                    if event_name == "LangGraph" or "langgraph" in event_name.lower():
                        output = event_data.get("output", {})
                        if isinstance(output, dict):
                            if "final_response" in output:
                                fr = output["final_response"]
                                if isinstance(fr, list) and fr:
                                    final_result_content = fr[-1] if isinstance(fr[-1], str) else str(fr[-1])
                                elif isinstance(fr, str) and fr:
                                    final_result_content = fr

                    # supervisor 直接回答
                    if event_name == "supervisor":
                        output = event_data.get("output", {})
                        if isinstance(output, dict) and "final_response" in output:
                            fr = output["final_response"]
                            if isinstance(fr, list) and fr:
                                final_result_content = fr[-1] if isinstance(fr[-1], str) else str(fr[-1])

        except Exception as e:
            log_error(f"[STREAM_ENGINE] Graph 执行失败: {e}")
            yield create_stream_event(
                EventType.ERROR,
                {
                    "session_id": session_id,
                    "timestamp": datetime.now(),
                    "error": str(e),
                    "message": f"Graph 执行失败: {type(e).__name__}",
                },
            )
            raise

        # 发送最终结果
        if isinstance(final_result_content, list) and final_result_content:
            final_result_str = final_result_content[-1] if isinstance(final_result_content[-1], str) else str(final_result_content[-1])
        else:
            final_result_str = str(final_result_content)

        yield create_stream_event(
            EventType.RESULT,
            {
                "session_id": session_id,
                "timestamp": datetime.now(),
                "content": final_result_str,
                "total_tools": self.active_sessions.get(session_id, {}).get("completed_tools", 0),
            },
        )

    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话状态"""
        return self.active_sessions.get(session_id)

    def cancel_session(self, session_id: str):
        """取消会话执行"""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["status"] = "cancelled"

    async def cleanup(self):
        """清理资源"""
        self.active_sessions.clear()


# 全局流式响应引擎实例
stream_engine = StreamResponseEngine()
