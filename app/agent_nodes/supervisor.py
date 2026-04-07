"""
Supervisor 节点：场景识别和任务分发

职责：
1. 接收用户查询，识别匹配的业务场景
2. 为每个场景创建子智能体任务（通过 Send 机制）
3. 支持直接回答（无需子智能体）和多场景并发分发
"""
from typing import Optional, List
from pydantic import BaseModel, Field, model_validator
from langgraph.graph import END
from langgraph.types import Send

from app.llm_factory import llm
from app.scenarios.registry import SCENARIO_TEMPLATES, get_scenario_config
from app.state import SupervisorState
from app.utils.logger import log_info


# ========== 结构化输出模型 ==========

class ScenarioDetail(BaseModel):
    """单个场景的详细信息"""
    scenario_id: str = Field(description="场景ID")
    sub_query: str = Field(description="优化后的子查询")


class SupervisorResponse(BaseModel):
    """Supervisor 的结构化输出模型

    支持两种互斥的输出格式：
    - final_response: 直接回答用户（无需调用子智能体）
    - scenario_details: 调用子智能体处理
    """
    thinking: Optional[str] = Field(default=None, description="思考过程")
    final_response: Optional[str] = Field(default=None, description="直接回答用户的内容")
    scenario_details: Optional[List[ScenarioDetail]] = Field(default=None, description="场景详情列表")

    @model_validator(mode='after')
    def check_at_least_one_output(self):
        """验证至少有一个输出字段存在，且不能同时存在"""
        if not self.final_response and not self.scenario_details:
            raise ValueError("必须至少提供 final_response 或 scenario_details 中的一个")
        if self.final_response and self.scenario_details:
            raise ValueError("final_response 和 scenario_details 不能同时存在")
        return self


# ========== Supervisor 节点 ==========

def supervisor_node(state: SupervisorState):
    """Supervisor 节点：识别场景，动态创建子智能体，并分发任务

    流程：
    1. 获取用户查询和历史对话
    2. 构建场景描述列表
    3. 调用 LLM 进行场景识别
    4. 返回识别结果（直接回答 or 场景列表）
    """
    user_query = state["user_query"]
    log_info(f"[SUPERVISOR] 收到用户查询: {user_query}")

    # 构建可用场景描述
    scenario_desc = "\n".join([
        f"{i}. {k}: {v.get('description', '')}\n"
        f"   关键词: {', '.join(v.get('keywords', []))}\n"
        f"   示例: {', '.join(v.get('examples', []))}"
        for i, (k, v) in enumerate(SCENARIO_TEMPLATES.items(), 1)
    ])

    # === Mock 实现：简单的关键词匹配 ===
    # 接入真实 LLM 时，替换为 structured_output 调用
    matched_scenarios = []
    for scenario_id, config in SCENARIO_TEMPLATES.items():
        keywords = config.get("keywords", [])
        if any(kw in user_query for kw in keywords):
            matched_scenarios.append({
                "scenario_id": scenario_id,
                "sub_query": user_query,
            })

    # 如果匹配到场景，返回场景列表
    if matched_scenarios:
        log_info(f"[SUPERVISOR] 识别到场景: {[s['scenario_id'] for s in matched_scenarios]}")
        return {
            "scenario_details": matched_scenarios,
            "scenario_id": matched_scenarios[0]["scenario_id"],
            "final_response": [],
            "shared_context": [],
            "error_messages": [],
        }

    # 未匹配到场景，直接回答
    log_info("[SUPERVISOR] 未识别到场景，直接回答")
    return {
        "final_response": [f"收到您的问题: '{user_query}'。\n\n"
                           f"当前已注册 {len(SCENARIO_TEMPLATES)} 个场景，"
                           f"但未匹配到合适的处理场景。\n"
                           f"可用场景: {', '.join(SCENARIO_TEMPLATES.keys())}\n\n"
                           f"提示: 接入真实 LLM 后，Supervisor 将使用智能场景识别替代关键词匹配。"],
    }

    # === 真实 LLM 场景识别示例（取消注释以启用）===
    # from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    # prompt = ChatPromptTemplate.from_messages([
    #     ("system", f"""你是一个场景路由专家。根据用户 query 选择合适的 agent。
    #     可用场景:\n{scenario_desc}\n
    #     规则：
    #     1. 如果能直接回答，输出 final_response
    #     2. 否则选择合适的场景，输出 scenario_details
    #     3. final_response 和 scenario_details 不能同时输出
    #     """),
    #     MessagesPlaceholder(variable_name="chat_history"),
    #     ("user", "{user_query}"),
    # ])
    # structured_llm = llm.with_structured_output(SupervisorResponse)
    # chain = prompt | structured_llm
    # response = chain.invoke({
    #     "chat_history": state.get("conversation_memories", []),
    #     "scenario_desc": scenario_desc,
    #     "user_query": user_query,
    # })


def route_to_scenarios(state: SupervisorState):
    """路由函数：为每个识别出的场景创建一个子智能体任务

    使用 LangGraph 的 Send 机制实现并发子智能体创建
    """
    scenario_details = state.get("scenario_details", [])

    # 如果有 final_response，直接结束
    final_response = state.get("final_response")
    if final_response:
        return END

    sends = []
    for scenario_detail in scenario_details:
        scenario_id = scenario_detail.get("scenario_id")
        config = get_scenario_config(scenario_id)
        if not config:
            continue

        # 构建子智能体状态
        sub_state = {
            "user_query": scenario_detail.get("sub_query", state["user_query"]),
            "staff_name": state.get("staff_name", "unknown"),
            "session_id": state.get("session_id", ""),
            "scenario_id": scenario_id,
            "system_prompt": config["prompt_template"],
            "allowed_tools": config["tools"],
            "tool_params": config.get("tool_params", {}),
            "streaming_enabled": True,
        }
        sends.append(Send("generic_agent", sub_state))

    return sends
