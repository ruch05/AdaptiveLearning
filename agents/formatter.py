"""
Formatter Agent
---------------
Takes evaluated (passed) draft content and adds polishing:
- Level badge header with emoji
- "Why this level matters for your career" intro
- Interview Q&A section calibrated to this level's depth
"""
from langchain_core.messages import SystemMessage, HumanMessage
from config.levels import LEVELS
from utils.llm_client import get_llm
from utils.state import LearningState


FORMATTER_SYSTEM = """You are an expert educational content formatter.

Your job: take raw educational content and produce a final polished version with three parts.

════════════════════════════════════════
PART 1 — CAREER MOTIVATION (write this yourself, ~2-3 sentences)
A blockquote starting with: > 💡 **Why {level_name} matters for your career:**
Make it specific and motivating for someone at this level.

PART 2 — THE CONTENT (copy the raw content EXACTLY as given, only fix markdown formatting)
⚠️  CRITICAL: You MUST reproduce the FULL content from the input below.
Do NOT summarise it. Do NOT write "[content here]" or any placeholder.
Do NOT skip any section. Copy it fully, only clean up markdown formatting.

PART 3 — INTERVIEW Q&A (write this yourself)
Section header: ## 🎯 Interview Questions — {level_badge}
Write 3-4 questions calibrated to {level_badge} depth.
{interview_depth}
Format each as:
**Q: [question]**
[full paragraph answer at this level's depth — not a one-liner]

════════════════════════════════════════
EXACT OUTPUT STRUCTURE (follow this precisely):

> 💡 **Why {level_name} matters for your career:** [your 2-3 sentence motivation here]

[PASTE THE FULL RAW CONTENT HERE — do not skip or shorten anything]

---
## 🎯 Interview Questions — {level_badge}

**Q: [question 1]**
[answer]

**Q: [question 2]**
[answer]

**Q: [question 3]**
[answer]

Do NOT add any other sections or commentary outside of this structure.
"""

FORMATTER_HUMAN = """Topic: {topic}
Level: {level_badge}
Career note for the intro: {career_note}

Raw content to format:
---
{content}
---

Format the content with the intro paragraph and interview Q&A now:"""


def formatter(state: LearningState) -> dict:
    """Polish the draft content and add interview Q&A."""
    level = state["current_level"]
    level_config = LEVELS[level]
    topic = state["current_topic"]

    llm = get_llm()
    messages = [
        SystemMessage(content=FORMATTER_SYSTEM.format(
            level_name=level_config["name"],
            level_badge=level_config["badge"],
            interview_depth=level_config["interview_depth"],
        )),
        HumanMessage(content=FORMATTER_HUMAN.format(
            topic=topic,
            level_badge=level_config["badge"],
            career_note=level_config["career_note"],
            content=state["draft_content"],
        )),
    ]

    response = llm.invoke(messages)

    # Build full chapter with badge header
    header = f"# {level_config['emoji']} {level_config['badge']}: {topic}\n\n"
    formatted = header + response.content

    # Append to accumulated chapters
    chapters = state.get("generated_chapters", [])
    chapters = chapters + [{
        "topic": topic,
        "level": level,
        "level_name": level_config["name"],
        "badge": level_config["badge"],
        "emoji": level_config["emoji"],
        "content": formatted,
    }]

    completed = state.get("completed_items", 0) + 1
    total = state.get("total_items", 1)

    return {
        "formatted_content": formatted,
        "generated_chapters": chapters,
        "completed_items": completed,
        "retry_count": 0,  # reset for next item
        "evaluation_feedback": "",
        "status_message": f"✅ Done: {topic} — {level_config['badge']} ({completed}/{total})",
    }
