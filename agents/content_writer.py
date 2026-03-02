"""
Content Writer Agent
--------------------
Generates educational content for a specific topic at a specific level.
Uses the level's content rules as strict instructions.
"""
from langchain_core.messages import SystemMessage, HumanMessage
from config.levels import LEVELS
from utils.llm_client import get_llm
from utils.state import LearningState


WRITER_SYSTEM = """You are a Principal Cloud Architect (IC6) at a FAANG company, writing a world-class self-study guide.

CALIBRATION: Your output must match the quality of this reference passage:
> "Imagine you run a bakery. Today you own the building, the ovens, the mixers — everything. That's on-premises IT.
> Now imagine a shared commercial kitchen (WeWork for bakers). You walk in, use exactly the ovens you need, pay by
> the hour, and leave. The kitchen company handles maintenance, upgrades, and security. That's cloud computing.
> IaaS = You rent the oven but bake your own recipes → AWS EC2, GCP Compute Engine, Azure VMs"

That level of clarity, specificity, and grounding in real examples is your quality bar.

════════════════════════════════════════════════
CONTENT RULES FOR THIS SPECIFIC LEVEL:
{content_rules}
════════════════════════════════════════════════

MANDATORY CONTENT TEMPLATE — follow these parts IN ORDER, do NOT skip any:

## Part 1 — Key Vocabulary Glossary
A markdown TABLE with columns: Term | Plain-English Definition | Real-World Example
- Define EVERY technical term the reader will encounter in this section
- Minimum 5-8 terms
- Use NAMED real services in the example column (AWS S3, GCP Cloud Spanner, Redis, etc.)
- One-sentence max per definition — be crisp, not vague

## Part 2 — The ELI5 Analogy
> 🧒 **ELI5 — [Topic] ([Analogy Name])**
A blockquote using a concrete, non-technical real-world analogy (restaurant, bakery, hospital, post office, etc.)
that maps cleanly onto the technical concept. Make the mapping explicit: "X = Y because..."
Be creative and specific — not "it's like a library" but "it's like a library where..."

## Part 3 — The Problem It Solves
**What existed before this technology/concept? What was broken?**
- Be specific: name what engineers were doing before, what failed, what it cost
- At least 2-3 concrete sentences. Reference real failure modes or pain points.

## Part 4 — How It Actually Works (Step by Step)
Walk through the exact mechanics in numbered steps. Be technical but clear.
- Minimum 5 numbered steps
- Include actual data flow, protocol names, port numbers where relevant
- Use ASCII art or mermaid diagrams to show the architecture or flow
- Include REAL NUMBERS: latency numbers, throughput benchmarks, costs, limits

## Part 5 — Comparison Table (When to Use What)
A markdown table comparing variants/alternatives with columns: Option | Best For | Tradeoff | Example
This is MANDATORY — do not skip it. Make it actionable for an engineer making a real decision.

{advanced_parts}

OUTPUT RULES (always):
- Use ## for sections, ### for sub-sections
- **bold** every key term on first use
- Numbers with units always (e.g., "7,000 MB/s", "$0.023/GB-month", "99.999% SLA")
- NEVER write vague sentences like "storage is important" — always be specific
- NEVER use placeholder text like "[example here]" — write the actual content
- Do NOT start with a title — the platform adds the header
- Do NOT end with "I hope this helps"
"""

ADVANCED_PARTS_LEVEL_300_PLUS = """\
## Part 6 — Failure Modes & What Goes Wrong
**The Vulnerability:** What does the naive/common implementation miss?
**The IC6 Reality:** What breaks at scale, under load, or after a year in production?
**The Mitigation:** What does an experienced architect do differently?
Be specific — name real failure scenarios (e.g., "thundering herd on cache invalidation", "split-brain during leader election").

## Part 7 — Real-World Case Study
A named, real company (Google, Netflix, Airbnb, Dropbox, Stripe, etc.) with a specific architectural challenge.
Structure as:
- **Company & Scale**: (context)
- **The Problem**: (what broke or what they needed to solve)
- **The Solution**: specific technology choices with reasoning
- **The IC6 Lesson**: The single transferable principle the reader takes away
"""

WRITER_HUMAN = """Write the complete **{level_badge}** chapter on the topic: **{topic}**

Subject area: {subject}
Target audience: {audience}

{feedback_section}

Follow the mandatory template exactly. Be thorough, use real numbers, name real services.
Write the full chapter now:"""



def content_writer(state: LearningState) -> dict:
    """Generate draft content for current_topic at current_level."""
    topic = state["current_topic"]
    level = state["current_level"]
    level_config = LEVELS[level]
    feedback = state.get("evaluation_feedback", "")
    retry = state.get("retry_count", 0)

    feedback_section = ""
    if feedback and retry > 0:
        feedback_section = f"""IMPORTANT — Previous draft was rejected. Revise based on this feedback:
{feedback}

Make sure the revised version fully addresses every point above."""

    # Levels 300+ get failure modes + case study sections
    advanced_parts = ADVANCED_PARTS_LEVEL_300_PLUS if level >= 300 else (
        "## Part 6 — What's Next\n"
        "One paragraph previewing what becomes possible once the reader understands this topic "
        "and what deeper concepts build on it at the next level."
    )

    llm = get_llm()
    messages = [
        SystemMessage(content=WRITER_SYSTEM.format(
            content_rules=level_config["content_rules"],
            advanced_parts=advanced_parts,
        )),
        HumanMessage(content=WRITER_HUMAN.format(
            level_badge=level_config["badge"],
            topic=topic,
            subject=state["subject"],
            audience=level_config["audience"],
            feedback_section=feedback_section,
        )),
    ]

    response = llm.invoke(messages)

    return {
        "draft_content": response.content,
        "status_message": f"✍️  Draft written: {topic} — {level_config['badge']}",
    }
