"""
LangGraph shared state schema — the data that flows between all agents.
"""
from typing import TypedDict, Optional


class LearningState(TypedDict):
    # --- Session setup (set once at the start) ---
    subject: str                          # e.g. "Networking"
    topics: list[str]                     # ordered list of topics
    topic_ratings: dict[str, int]         # {"IP Addressing": 3, "DNS": 7, ...}
    goal_level: int                       # 100 / 200 / 300 / 400

    # --- Curriculum plan (set by curriculum planner) ---
    curriculum: list[dict]                # [{"topic": "IP", "levels": [0, 100, 200]}, ...]

    # --- Current work item (updated per iteration) ---
    current_topic: str
    current_level: int
    retry_count: int

    # --- Agent outputs ---
    draft_content: str                    # raw content from writer
    evaluation_result: str               # "pass" or "fail"
    evaluation_feedback: str             # specific feedback on failure
    formatted_content: str              # polished content from formatter

    # --- Final accumulator ---
    generated_chapters: list[dict]       # [{"topic": ..., "level": ..., "content": ...}, ...]

    # --- Progress tracking ---
    total_items: int                      # total (topic × level) pairs to generate
    completed_items: int                  # how many done so far
    status_message: str                  # human-readable current status
