"""
LangGraph Orchestrator Graph
-----------------------------
Wires all agents together with conditional edges for retry logic.
Iterates through every (topic, level) pair from the curriculum plan.
"""
from langgraph.graph import StateGraph, END
from utils.state import LearningState
from agents.curriculum_planner import curriculum_planner
from agents.content_writer import content_writer
from agents.evaluator import evaluator, should_rewrite
from agents.formatter import formatter


def increment_retry(state: LearningState) -> dict:
    """Increment retry counter before sending back to writer."""
    return {"retry_count": state.get("retry_count", 0) + 1}


def pick_next_item(state: LearningState) -> dict:
    """
    Select the next (topic, level) pair from the curriculum.
    Always returns completed_items and total_items so they stay
    fresh in the LangGraph state on every step.
    """
    curriculum = state["curriculum"]
    completed = state.get("completed_items", 0)

    work_queue = []
    for entry in curriculum:
        for lvl in entry["levels"]:
            work_queue.append((entry["topic"], lvl))

    total = len(work_queue)

    if completed < total:
        next_topic, next_level = work_queue[completed]
        return {
            "current_topic": next_topic,
            "current_level": next_level,
            "retry_count": 0,
            "draft_content": "",
            "evaluation_result": "",
            "evaluation_feedback": "",
            "completed_items": completed,   # keep current value explicit
            "total_items": total,           # refresh so is_done can trust it
            "status_message": f"📝 Starting: {next_topic} — Level {next_level}",
        }

    # All done — refresh both counters explicitly
    return {
        "completed_items": completed,
        "total_items": total,
        "status_message": "🎉 All content generated!",
    }


def is_done(state: LearningState) -> str:
    """
    Derives total directly from curriculum (always in state) so it
    never relies on total_items being preserved across node updates.
    """
    curriculum = state.get("curriculum", [])
    if not curriculum:
        return "done"
    total = sum(len(entry.get("levels", [])) for entry in curriculum)
    completed = state.get("completed_items", 0)
    if total == 0 or completed >= total:
        return "done"
    return "continue"


def build_graph() -> StateGraph:
    """Build and compile the full agent graph."""
    graph = StateGraph(LearningState)

    # Nodes
    graph.add_node("plan", curriculum_planner)
    graph.add_node("pick_next", pick_next_item)
    graph.add_node("write", content_writer)
    graph.add_node("evaluate", evaluator)
    graph.add_node("increment_retry", increment_retry)
    graph.add_node("format", formatter)

    # Entry → plan → pick_next
    graph.set_entry_point("plan")
    graph.add_edge("plan", "pick_next")

    # pick_next: if more work → write, else → END
    graph.add_conditional_edges(
        "pick_next",
        is_done,
        {
            "done": END,
            "continue": "write",
        },
    )

    # write → evaluate
    graph.add_edge("write", "evaluate")

    # evaluate → rewrite (fail + retries left) OR format (pass / max retries)
    graph.add_conditional_edges(
        "evaluate",
        should_rewrite,
        {
            "rewrite": "increment_retry",
            "format": "format",
        },
    )
    graph.add_edge("increment_retry", "write")

    # format → back to pick_next to get the next item
    graph.add_edge("format", "pick_next")

    return graph.compile()


def get_graph():
    """Return a freshly compiled graph each call (compilation is fast)."""
    return build_graph()
