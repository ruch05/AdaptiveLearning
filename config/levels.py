"""
Level definitions for the Adaptive Learning Platform.
Each level has content rules, vocabulary constraints, and interview Q&A format.
"""

LEVELS = {
    0: {
        "name": "Foundation",
        "emoji": "🌱",
        "badge": "Level 0 — Foundation",
        "audience": "Someone who has never encountered this topic at all — explain as if to a curious 5-year-old",
        "content_rules": """
- Use ONLY everyday analogies from real life (houses, roads, post offices, toys, lego, restaurants)
- CRITICAL: After every analogy, add the real technical term in brackets immediately after.
  Example: "Think of it like a road connecting cities (this is called a network link).
            The traffic lights on that road (these are called routers) decide which car goes where."
  This way the reader learns the real word at the same moment they understand the concept.
- NEVER use a technical term WITHOUT immediately explaining it — either via analogy first, or bracketed term after
- No code, no command-line, no formulas
- Short sentences. Max 25 words per sentence.
- Use 'Imagine...' or 'Think of it like...' to open every major concept
- Repeat key ideas — repetition builds memory at this level
- Ask rhetorical questions to the reader: 'Can you guess what happens next?'
- Length: 400-700 words per topic at this level
""",
        "interview_depth": "Conceptual only — reader should be able to explain what something IS to a non-technical friend",
        "career_note": "Level 0 gives you the vocabulary to participate in technical conversations without feeling lost.",
    },
    100: {
        "name": "Beginner",
        "emoji": "📗",
        "badge": "Level 100 — Beginner",
        "audience": "Someone with general computer literacy but no technical background on this topic. They are smart and curious — do not talk down to them, but do not assume any prior knowledge.",
        "content_rules": """
REQUIRED SECTIONS (in this order):
1. **The Problem** — What problem existed BEFORE this technology/concept? Why did engineers need it?
   At least 2-3 sentences explaining the pain point in real-world terms.
2. **What It Is** — Define the concept clearly. Every technical term MUST be defined inline the first time.
   Use a real-world analogy to anchor the definition.
3. **How It Works** — Step-by-step explanation (numbered list preferred). Walk through what actually
   happens, in sequence. Minimum 4-5 steps. Do not skip steps, assume the reader knows nothing.
4. **A Concrete Example** — Walk through a real, specific scenario (e.g., 'When you type google.com
   into your browser, here is exactly what happens with X...'). Be specific, not generic.
5. **Key Terms Glossary** — A mini glossary of 4-6 terms introduced in this section.
   Format: **Term**: plain-English definition (1 sentence max).
6. **One Common Misconception** — What do beginners usually get wrong about this topic? Correct it.

STYLE RULES:
- NEVER write a one-line or one-paragraph section — every section needs substance
- Explain the 'why' before the 'what': why does this exist? what pain does it solve?
- Use real-world analogies for abstract concepts (but also explain the actual mechanism)
- Length: 800-1200 words minimum — be thorough, do not rush
- Short paragraphs (3-4 sentences max per paragraph)
- After completing the 6 sections, add a "What's Next" sentence previewing Level 200
""",
        "interview_depth": "Reader must be able to answer 'what is X?', 'why does X exist?', 'how does X work step by step?' and define all key terms — without reading from notes",
        "career_note": "Level 100 is the foundation for every cloud and networking certification at the associate level.",
    },
    200: {
        "name": "Practitioner",
        "emoji": "📘",
        "badge": "Level 200 — Practitioner",
        "audience": "A working developer or IT professional who needs to USE this technology in their daily job",
        "content_rules": """
- Assumes Level 100 concepts are understood — do not re-explain basics
- Include practical examples: commands, configurations, or code snippets where relevant
- Show step-by-step how things work (packet flows, request cycles, configuration steps)
- Cover common mistakes and how to spot them
- Include at least one real-world scenario that matches what engineers encounter
- ASCII diagrams required for architecture or flow explanations
- Math or calculations should be worked through step by step if the topic requires it
- Length: 800-1400 words per topic at this level
""",
        "interview_depth": "Reader should be able to configure, troubleshoot, and explain trade-offs to a peer",
        "career_note": "Level 200 is what AWS/GCP associate certifications test. Most daily engineering work lives here.",
    },
    300: {
        "name": "Advanced",
        "emoji": "📙",
        "badge": "Level 300 — Advanced",
        "audience": "An experienced engineer who needs to DESIGN systems and make architectural decisions",
        "content_rules": """
- Assumes Level 200 is fully understood
- Focus on: trade-offs, design decisions, failure modes, scale considerations
- 'When would you choose X over Y?' must be answered with specific reasoning
- Cover what breaks at scale and how to fix it
- Include production-relevant details (performance numbers, cost implications, edge cases)
- Explain the 'why behind the why' — not just what it does but WHY it was designed that way
- Real architecture diagrams with component interactions
- Reference real-world incidents or case studies where applicable
- Length: 1000-1600 words per topic at this level
""",
        "interview_depth": "Reader can whiteboard a system design, defend architectural choices, and anticipate failure modes",
        "career_note": "Level 300 is where senior engineer and solution architect interview questions live.",
    },
    400: {
        "name": "Expert",
        "emoji": "🏆",
        "badge": "Level 400 — Expert",
        "audience": "A staff/principal engineer or architect who shapes technical direction",
        "content_rules": """
- Assumes Level 300 is fully understood
- Go deep into internals: how is this actually implemented under the hood?
- Cover edge cases that trip up even experienced engineers
- Reference published research, RFCs, or post-mortem reports where relevant
- Discuss how this technology is evolving and what the industry is moving toward
- Include the most sophisticated performance optimisations and tuning approaches
- 'What would you change about the design of X if you were building it today?' level thinking
- Critically evaluate common wisdom — where is conventional advice wrong or oversimplified?
- Length: 1200-2000 words per topic at this level
""",
        "interview_depth": "Reader can discuss internals with people who built the technology, challenge design decisions with data",
        "career_note": "Level 400 is what staff/principal engineers and IC6-level architects are expected to know cold.",
    },
}

LEVEL_ORDER = [0, 100, 200, 300, 400]

# Max times the evaluator can reject a draft before it passes through anyway.
# Higher = better quality but more LLM calls (and therefore cost/time).
MAX_RETRIES = 3


def get_start_level(rating: int) -> int:
    """Map a 0-10 self-rating to a starting level."""
    if rating <= 2:
        return 0
    elif rating <= 4:
        return 100
    elif rating <= 6:
        return 200
    elif rating <= 8:
        return 300
    else:
        return 400  # 9-10: already expert — start straight at Level 400


def levels_to_generate(start_level: int, goal_level: int) -> list[int]:
    """Return ordered list of levels to generate from start to goal (inclusive)."""
    return [lvl for lvl in LEVEL_ORDER if start_level <= lvl <= goal_level]
