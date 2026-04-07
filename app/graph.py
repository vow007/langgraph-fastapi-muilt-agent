"""
LangGraph 主图定义

架构：Supervisor → (条件路由) → Generic Agent → Aggregator → END
                              ↘ END（直接回答）

主图不含子图，保持最简架构。如需扩展子图，可参考原项目的 subgraph_registry 机制。
"""
from langgraph.graph import StateGraph, END

from app.state import SupervisorState
from app.agent_nodes.supervisor import supervisor_node, route_to_scenarios
from app.agent_nodes.generic_agent import generic_agent_node
from app.agent_nodes.aggregator import aggregator_node
from app.utils.logger import log_info, log_debug

# ========== 节点名称常量 ==========
SUPERVISOR = "supervisor"
GENERIC_AGENT = "generic_agent"
AGGREGATOR = "aggregator"

# ========== 模块级单例 ==========
_supervisor_graph_instance = None


def create_supervisor_graph():
    """创建主 Supervisor 图

    图结构：
    ┌──────────┐     条件路由      ┌───────────────┐     ┌────────────┐
    │Supervisor│ ──────────────→  │ Generic Agent  │ ──→ │ Aggregator │ ──→ END
    └──────────┘                  └───────────────┘     └────────────┘
         │
         └──→ END（直接回答，无需子智能体）
    """
    log_debug("[CREATE_GRAPH] 开始创建主图")

    workflow = StateGraph(SupervisorState)

    # 1. 添加节点
    workflow.add_node(SUPERVISOR, supervisor_node)
    workflow.add_node(GENERIC_AGENT, generic_agent_node)
    workflow.add_node(AGGREGATOR, aggregator_node)

    # 2. 设置入口
    workflow.set_entry_point(SUPERVISOR)

    # 3. 条件路由：Supervisor → Generic Agent 或 END
    def supervisor_router(state: SupervisorState):
        """Supervisor 路由函数

        - 如果识别到场景 → 路由到 generic_agent（通过 Send 机制并发创建）
        - 如果有 final_response → 路由到 END（直接回答）
        """
        scenario_details = state.get("scenario_details", [])

        if scenario_details:
            # 使用 route_to_scenarios 创建 Send 对象列表
            result = route_to_scenarios(state)
            if result is END:
                return END
            return result

        if state.get("final_response"):
            log_debug("[ROUTER] 有 final_response，路由到 END")
            return END

        log_debug("[ROUTER] 默认路由到 END")
        return END

    workflow.add_conditional_edges(
        SUPERVISOR,
        supervisor_router,
        {
            GENERIC_AGENT: GENERIC_AGENT,
            END: END,
        }
    )

    # 4. Generic Agent → Aggregator
    workflow.add_edge(GENERIC_AGENT, AGGREGATOR)

    # 5. Aggregator → END
    workflow.add_edge(AGGREGATOR, END)

    log_debug("[CREATE_GRAPH] 主图创建完成")

    # 6. 编译图
    # === Checkpoint 扩展点（取消注释以启用断点续传）===
    # from langgraph.checkpoint.memory import MemorySaver
    # checkpointer = MemorySaver()
    # return workflow.compile(checkpointer=checkpointer)

    return workflow.compile()


def get_supervisor_graph():
    """获取编译后的 supervisor graph 单例（懒加载）

    图对象本身是无状态的执行引擎，所有请求的运行时状态通过
    config["configurable"]["thread_id"] 隔离，因此多请求并发共享同一图实例是安全的。
    """
    global _supervisor_graph_instance
    if _supervisor_graph_instance is None:
        log_info("[GRAPH] 创建 supervisor graph 单例")
        _supervisor_graph_instance = create_supervisor_graph()
    return _supervisor_graph_instance


def reset_supervisor_graph():
    """重置 supervisor graph 单例

    适用场景：
    - 热更新场景配置后需要重建图
    - 单元测试需要隔离图实例时
    """
    global _supervisor_graph_instance
    _supervisor_graph_instance = None
    log_info("[GRAPH] supervisor graph 单例已重置")
