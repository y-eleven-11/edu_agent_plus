from langgraph.graph import StateGraph, END, START
from graph.state import TeachingState
from agents import AGENT_REGISTRY


def build_graph():
    """构建完整的多智能体图"""
    workflow = StateGraph(TeachingState)

    # 添加所有Agent节点
    for name, agent in AGENT_REGISTRY.items():
        workflow.add_node(name, agent)

    # 入口 → supervisor
    workflow.add_edge(START, "supervisor")

    # supervisor 条件路由
    def route_by_intent(state: TeachingState) -> str:
        intent_map = {
            "generate_question": "question_gen",
            "generate_answer": "answer_gen",
            "course_design": "course_design",
            "grade_homework": "grader",
            "grade_exam": "grader",
            "chitchat": "chitchat",
        }
        return intent_map.get(state.get("intent", ""), "chitchat")

    possible_targets = {name: name for name in AGENT_REGISTRY if name != "supervisor"}
    possible_targets[END] = END
    workflow.add_conditional_edges("supervisor", route_by_intent, possible_targets)

    # 批改 → 审核 → END
    workflow.add_edge("grader", "review")
    workflow.add_edge("review", END)

    # 其他Agent → END
    for name in ["question_gen", "answer_gen", "course_design", "chitchat"]:
        workflow.add_edge(name, END)

    return workflow


async def get_checkpointer():
    """获取 AsyncSqliteSaver 实例。供 graph 编译和 delete 端点共用。"""
    import aiosqlite
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    from core.config import settings
    import os

    os.makedirs(os.path.dirname(settings.CHECKPOINT_DB), exist_ok=True)
    conn = await aiosqlite.connect(settings.CHECKPOINT_DB)
    checkpointer = AsyncSqliteSaver(conn)
    await checkpointer.setup()
    return checkpointer


async def get_compiled_graph():
    """获取编译后的图（带异步 checkpointer）"""
    checkpointer = await get_checkpointer()
    workflow = build_graph()
    compiled = workflow.compile(checkpointer=checkpointer)
    return compiled
