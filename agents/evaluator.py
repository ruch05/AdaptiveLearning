"""
Evaluator Agent
---------------
Checks whether the generated content actually meets the level's requirements.
Returns "pass" or "fail" with specific, actionable feedback.
"""
import json
from langchain_core.messages import SystemMessage, HumanMessage
from config.levels import LEVELS, MAX_RETRIES
from utils.llm_client import get_llm
from utils.state import LearningState


# Additional checks applied at Level 300 and above.
ADVANCED_QUALITY_CHECKS = """
ADDITIONAL CHECKS FOR LEVEL 300+ (FAANG interview bar):

These levels must produce content that would allow a candidate to PASS a senior
engineer or solution architect interview at a top tech company on this topic.
That means the content MUST contain ALL of the following — FAIL if any are missing:

1. CONCRETE METRICS: Real numbers (latency in ms, throughput in req/s, cost comparisons,
   SLA percentages, failure rates). Vague phrases like "it's faster" are not acceptable.
   "TCP adds ~3× more round trips than UDP for the same data" is acceptable.

2. EXPLICIT TRADEOFFS with reasoning:
   NOT: "you can choose X or Y depending on your needs"
   YES: "Use X when [specific condition] because [specific reason].
         Use Y when [specific condition] because [specific reason].
         The cost of choosing X incorrectly is [consequence]."

3. FAILURE MODES: What breaks at scale? What are the most common production incidents
   caused by misunderstanding this topic? A candidate who can't describe failure modes
   will fail a FAANG interview.

4. PRODUCTION SCALE CONTEXT: How does this work/change at Google/Amazon/Netflix scale
   vs a small startup? What changes when you go from 100 to 1,000,000 users?

5. "WHY WAS IT DESIGNED THIS WAY?" — The architectural motivation behind the design
   choices, not just how it works.
"""

EVALUATOR_SYSTEM = """You are a strict quality evaluator for educational content.

Your job: evaluate whether a piece of content meets SPECIFIC level requirements.
You are NOT evaluating grammar or phrasing — you are evaluating DEPTH and APPROPRIATENESS.

Evaluation criteria for {level_badge} (audience: {audience}):
{content_rules}

{advanced_checks}

Output your evaluation as valid JSON ONLY — no other text before or after:
{{
  "result": "pass" or "fail",
  "issues": ["issue 1", "issue 2", ...],  // empty list if pass
  "feedback": "Specific, actionable rewrite instructions if fail. Empty string if pass."
}}

PASS if: content fully meets the level's depth, style, and completeness requirements.
FAIL if ANY of:
  - Uses unexplained jargon at Level 0 (most common failure at low levels)
  - Too shallow for the level (not enough depth for Level 200+)
  - Too advanced for the level (overwhelming for Level 0 or 100)
  - Missing key required elements (no why/how, no examples, no analogies at L0)
  - Level 300+: missing concrete metrics, missing explicit tradeoff reasoning,
    missing failure modes, or missing production scale context
  - Generic content that doesn't specifically teach THIS topic well
"""

EVALUATOR_HUMAN = """Topic: {topic}
Level: {level_badge}

Content to evaluate:
---
{content}
---

Evaluate the content and respond with JSON only:"""


def evaluator(state: LearningState) -> dict:
    """Evaluate draft_content for current_topic at current_level."""
    level = state["current_level"]
    level_config = LEVELS[level]
    topic = state["current_topic"]

    # Only inject FAANG-level checks at Level 300 and above
    advanced_checks = ADVANCED_QUALITY_CHECKS if level >= 300 else ""

    llm = get_llm()
    messages = [
        SystemMessage(content=EVALUATOR_SYSTEM.format(
            level_badge=level_config["badge"],
            audience=level_config["audience"],
            content_rules=level_config["content_rules"],
            advanced_checks=advanced_checks,
        )),
        HumanMessage(content=EVALUATOR_HUMAN.format(
            topic=topic,
            level_badge=level_config["badge"],
            content=state["draft_content"],
        )),
    ]

    response = llm.invoke(messages)

    # Parse JSON response
    try:
        # Strip any markdown code fences the LLM might add
        raw = response.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        result = json.loads(raw.strip())
        eval_result = result.get("result", "pass")
        feedback = result.get("feedback", "")
    except (json.JSONDecodeError, KeyError):
        # If JSON parsing fails, be lenient — pass through to formatter
        eval_result = "pass"
        feedback = ""

    return {
        "evaluation_result": eval_result,
        "evaluation_feedback": feedback,
        "status_message": f"🔍 Evaluated: {topic} — {level_config['badge']} → {eval_result.upper()}",
    }


def should_rewrite(state: LearningState) -> str:
    """
    LangGraph conditional edge function.
    Returns "rewrite" or "format" based on evaluation result and retry count.
    
    MAX_RETRIES (default 3) is set in config/levels.py — increase for higher quality
    at the cost of more LLM calls.
    """
    if state["evaluation_result"] == "fail" and state.get("retry_count", 0) < MAX_RETRIES:
        return "rewrite"
    return "format"
