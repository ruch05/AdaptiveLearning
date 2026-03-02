"""
Curriculum Planner Agent
------------------------
Maps per-topic self-ratings to starting levels and builds an
ordered list of (topic, level) pairs for the writer to work through.
"""
from config.levels import get_start_level, levels_to_generate
from utils.state import LearningState


def curriculum_planner(state: LearningState) -> dict:
    """
    Pure logic — no LLM call needed here.
    Maps ratings → levels and computes total work items.
    """
    goal_level = state["goal_level"]
    topic_ratings = state["topic_ratings"]
    topics = state["topics"]

    curriculum = []
    total_items = 0

    for topic in topics:
        rating = topic_ratings.get(topic, 0)
        start_level = get_start_level(rating)
        levels = levels_to_generate(start_level, goal_level)

        if levels:
            curriculum.append({"topic": topic, "levels": levels})
            total_items += len(levels)

    return {
        "curriculum": curriculum,
        "total_items": total_items,
        "completed_items": 0,
        "generated_chapters": [],
        "status_message": f"📋 Curriculum planned: {len(curriculum)} topics, {total_items} content pieces to generate.",
    }
