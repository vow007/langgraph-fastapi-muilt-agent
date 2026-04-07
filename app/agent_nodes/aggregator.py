"""
聚合器节点：合并多智能体结果

职责：
1. 接收所有子智能体的执行结果
2. 单结果直接返回，多结果使用 LLM 智能聚合
3. 生成最终的综合响应
"""
from typing import Dict, Any

from app.llm_factory import llm
from app.state import SupervisorState
from app.utils.logger import log_info


def aggregator_node(state: SupervisorState) -> Dict[str, Any]:
    """智能聚合节点：根据用户 query 和子智能体输出进行智能组织

    Args:
        state: Supervisor 状态，包含用户 query 和子智能体结果

    Returns:
        聚合后的结果
    """
    user_query = state.get("user_query", "")
    results = state.get("final_response", [])

    # 如果没有结果，返回默认响应
    if not results:
        return {
            "final_response": ["未找到相关结果。"],
            "partial_results": [],
        }

    # 如果只有一个结果，直接返回（无需聚合）
    if len(results) == 1:
        return {
            "final_response": [results[0]],
            "partial_results": state.get("partial_results", []),
        }

    # 多个结果时，使用 LLM 进行智能聚合
    multi_results = "\n".join([
        f"场景 {i + 1}: {result}" for i, result in enumerate(results)
    ])

    try:
        # === Mock 聚合实现 ===
        # 接入真实 LLM 时，替换为 prompt | llm 调用
        final_response = f"# 综合分析结果\n\n"
        final_response += f"**用户问题**: {user_query}\n\n"
        for i, result in enumerate(results):
            final_response += f"## 场景 {i + 1} 分析\n{result}\n\n"
        final_response += "---\n*以上结果由多智能体协作生成*"

        log_info("[AGGREGATOR] 聚合完成")

        return {
            "final_response": [final_response],
            "partial_results": state.get("partial_results", []),
        }

        # === 真实 LLM 聚合示例（取消注释以启用）===
        # from langchain_core.prompts import ChatPromptTemplate
        # prompt = ChatPromptTemplate.from_messages([
        #     ("system", """你是一个专业的分析结果聚合专家。
        #     请基于用户问题和各场景分析结果，生成综合报告。
        #     保持各场景结论的完整性，并给出总体结论。"""),
        #     ("user", f"用户问题：{user_query}\n\n子智能体结果：\n{multi_results}"),
        # ])
        # chain = prompt | llm
        # response = chain.invoke({})
        # return {
        #     "final_response": [response.content.strip()],
        #     "partial_results": state.get("partial_results", []),
        # }

    except Exception as e:
        log_info(f"[AGGREGATOR] 聚合失败: {e}，使用简单拼接")
        fallback = "\n\n".join([
            f"场景 {i + 1}: {result}" for i, result in enumerate(results)
        ])
        return {
            "final_response": [fallback],
            "partial_results": state.get("partial_results", []),
        }
