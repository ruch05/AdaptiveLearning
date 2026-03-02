"""
Single-chapter regeneration
----------------------------
Used when a user thumbs-down a chapter — re-runs writer → evaluator → formatter
for just that one (topic, level) pair without rebuilding the entire graph.
"""
from config.levels import LEVELS, MAX_RETRIES
from agents.content_writer import content_writer
from agents.evaluator import evaluator
from agents.formatter import formatter


def regenerate_chapter(topic: str, level: int, subject: str) -> dict:
    """
    Run write → evaluate (with retries) → format for a single (topic, level).
    Returns a chapter dict identical to what the graph produces.
    """
    # Minimal state for the agents
    state = {
        "subject": subject,
        "current_topic": topic,
        "current_level": level,
        "retry_count": 0,
        "draft_content": "",
        "evaluation_result": "",
        "evaluation_feedback": "",
        "formatted_content": "",
        "generated_chapters": [],
        # Provide enough context for the writer
        "topics": [topic],
        "topic_ratings": {topic: 0},
        "goal_level": level,
        "curriculum": [],
        "total_items": 1,
        "completed_items": 0,
        "status_message": "",
    }

    for attempt in range(MAX_RETRIES + 1):
        # Write
        state.update(content_writer(state))

        # Evaluate
        state.update(evaluator(state))

        if state["evaluation_result"] == "pass" or attempt >= MAX_RETRIES:
            break

        # Fail — increment retry
        state["retry_count"] = attempt + 1

    # Format
    fmt_out = formatter(state)
    state.update(fmt_out)

    # Return the last chapter added
    chapters = state.get("generated_chapters", [])
    if chapters:
        return chapters[-1]

    # Fallback — return raw formatted content
    level_config = LEVELS[level]
    return {
        "topic": topic,
        "level": level,
        "level_name": level_config["name"],
        "badge": level_config["badge"],
        "emoji": level_config["emoji"],
        "content": state.get("formatted_content", state.get("draft_content", "")),
    }
