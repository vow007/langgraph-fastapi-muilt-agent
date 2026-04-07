"""
通用子智能体节点：基于配置动态构建 ReAct Agent

职责：
1. 根据 Supervisor 注入的配置（场景 ID、工具列表、Prompt 等）动态构建 Agent
2. 使用 LangGraph 的 create_react_agent 创建 ReAct 风格的 Agent
3. 执行工具调用并返回结果
"""
import copy
from typing import Dict, Any, List

from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from app.llm_factory import LLMFactory
from app.mcp_tools.registry import get_tool_class
from app.state import GenericAgentState
from app.utils.logger import log_info, log_debug, log_error


async def generic_agent_node(state: GenericAgentState) -> Dict[str, Any]:
    """通用子智能体节点：基于配置动态构建 ReAct Agent

    支持功能：
    1. 场景级 LLM 配置（带兜底机制）
    2. 动态工具实例化
    3. 流式输出支持
    4. 共享上下文传递
    """
    # 1. 获取配置
    tool_names = state.get("allowed_tools", [])
    tool_params = state.get("tool_params", {})
    system_prompt = state.get("system_prompt", "")
    staff_name = state.get("staff_name", "unknown")
    scenario_id = state.get("scenario_id")
    session_id = state.get("session_id")

    log_info(f"[GENERIC_AGENT] 开始执行，scenario_id={scenario_id}")
    log_debug(f"[GENERIC_AGENT] allowed_tools={tool_names}")

    # 2. 初始化共享上下文（深拷贝，确保并发安全）
    shared_context = copy.deepcopy(state.get("shared_context", []) or [])
    if not shared_context:
        shared_context = [{}]

    # 3. 实例化工具
    tools = []
    for name in tool_names:
        tool_cls = get_tool_class(name)
        if tool_cls:
            params = tool_params.get(name, {})
            tools.append(tool_cls(
                staff_name=staff_name,
                shared_context=shared_context,
                **params
            ))

    if not tools:
        log_error(f"[GENERIC_AGENT] 场景 {scenario_id} 没有可用工具")
        return {
            "final_response": ["Error: No tools available for this scenario."],
            "shared_context": [{}],
        }

    # 4. 格式化 Prompt
    if "{user_query}" in system_prompt:
        system_prompt = system_prompt.format(user_query=state.get("user_query", ""))
    if scenario_id:
        system_prompt += f"\n当前场景ID: {scenario_id}、会话ID: {session_id}。"

    # 5. 获取场景专用 LLM（带兜底机制）
    try:
        scenario_llm = LLMFactory.get_llm_with_fallback(scenario_id, max_retries=3)
    except Exception as e:
        log_error(f"[GENERIC_AGENT] LLM 初始化失败: {e}")
        return {
            "final_response": [f"模型服务暂时不可用: {e}"],
            "shared_context": shared_context,
        }

    # 6. 创建 ReAct Agent
    agent = create_react_agent(scenario_llm, tools, prompt=system_prompt)
    log_info(f"[GENERIC_AGENT] 场景 {scenario_id} 使用模型: {scenario_llm.model_name}")

    # 7. 准备输入消息
    messages = state.get("messages", [])
    if not messages and state.get("user_query"):
        messages = [HumanMessage(content=state["user_query"])]

    # 8. 执行 Agent
    final_response = ""
    try:
        async for event in agent.astream_events(
            {"messages": messages},
            version="v1"
        ):
            event_type = event["event"]
            event_name = event["name"]

            if event_type == "on_chain_end" and event_name == "agent":
                output = event["data"].get("output", {})
                if output and isinstance(output, dict) and "messages" in output:
                    final_messages = output["messages"]
                    if final_messages:
                        last_message = final_messages[-1]
                        if hasattr(last_message, "content") and last_message.content:
                            final_response = last_message.content

    except Exception as e:
        log_error(f"[GENERIC_AGENT] Agent 执行失败: {e}")
        # 降级为同步执行
        try:
            result = agent.invoke({"messages": messages})
            final_messages = result["messages"]
            if final_messages:
                final_response = final_messages[-1].content
        except Exception as sync_error:
            log_error(f"[GENERIC_AGENT] 同步执行也失败: {sync_error}")
            final_response = f"Agent 执行失败: {sync_error}"

    log_info(f"[GENERIC_AGENT] 执行完成，响应长度: {len(final_response)}")

    return {
        "final_response": [final_response] if final_response else [],
        "shared_context": [shared_context],
    }
