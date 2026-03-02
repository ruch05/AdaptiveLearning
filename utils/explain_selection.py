"""
Explain Selection — LLM-powered context-aware explanation of selected text.
Called when the user highlights a word, phrase, or paragraph in the reading panel.
"""
from langchain_core.messages import SystemMessage, HumanMessage
from utils.llm_client import get_llm


EXPLAIN_SYSTEM = """You are a patient, brilliant tutor helping someone understand a technical document.

The user is reading educational content and has highlighted something they don't understand.
Your job: explain it clearly, in plain English, at exactly the right depth for a learner.

RULES:
1. ALWAYS start with the simplest possible one-sentence definition or summary.
2. Then give a concrete real-world analogy (use everyday objects — no jargon in the analogy itself).
3. Then explain how it connects to the context the user is reading about.
4. If it's a single word: define it + analogy + context.
   If it's a phrase: explain what the whole phrase means as a unit.
   If it's a paragraph: summarise the core idea, then explain why it matters.
5. Be warm and encouraging — never make the learner feel stupid.
6. Use maximum 4-5 short paragraphs. Do NOT over-explain.
7. End with one sentence: "In the context of [topic], this means: [one-sentence takeaway]."

DO NOT:
- Use the phrase "great question"
- Start with "Sure!"
- Repeat the selected text back verbatim as an entire opening sentence
"""

EXPLAIN_HUMAN = """The user is reading content about: **{topic}** (at the **{level}** learning level).

They highlighted this text:
---
{selection}
---

Provide a clear, context-aware explanation of this. Start simple, then go deeper if needed.
"""


def explain_selection(
    selection: str,
    topic: str = "",
    level: str = "",
) -> str:
    """Return an LLM explanation of the selected text in context."""
    llm = get_llm()
    messages = [
        SystemMessage(content=EXPLAIN_SYSTEM),
        HumanMessage(content=EXPLAIN_HUMAN.format(
            selection=selection.strip(),
            topic=topic or "this topic",
            level=level or "Beginner",
        )),
    ]
    try:
        response = llm.invoke(messages)
        return response.content
    except Exception as e:
        return f"⚠️ Could not generate explanation: {e}"
