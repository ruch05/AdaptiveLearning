# Adaptive Learning Platform

A multi-agent AI system that generates personalised, level-by-level study guides for any technical subject.

## What It Does

1. **You pick a subject** (Networking, AI & GenAI, Cloud Architecture, Kubernetes, DevOps)
2. **You rate your knowledge** per topic from 0–10
3. **You set a goal level** (Level 100 → 400)
4. **Five AI agents collaborate** to generate content starting from YOUR level, progressing to your goal:
   - 🌱 Level 0 — Absolute beginner (5-year-old friendly, zero assumed knowledge)
   - 📗 Level 100 — Beginner (conceptual, every term defined)
   - 📘 Level 200 — Practitioner (practical, commands & examples)
   - 📙 Level 300 — Advanced (architectural trade-offs, failure modes)
   - 🏆 Level 400 — Expert (internals, edge cases, IC6-level depth)

Each level includes **interview Q&A** at the appropriate depth.

## Setup

### Option A — Groq (Free Cloud API, Recommended)

1. Get a free API key at [console.groq.com](https://console.groq.com) (no credit card)
2. Clone and install:

```bash
cd adaptive-learning-platform
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: add your GROQ_API_KEY
streamlit run app.py
```

### Option B — Ollama (100% Local, No API Key)

```bash
# Install Ollama: https://ollama.com
ollama pull llama3.1

cd adaptive-learning-platform
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: set USE_OLLAMA=true
streamlit run app.py
```

## Project Structure

```
adaptive-learning-platform/
├── app.py                    # Streamlit UI
├── requirements.txt
├── .env.example
├── config/
│   ├── levels.py             # Level 0/100/200/300/400 definitions & content rules
│   └── subjects.py           # Subject → ordered topic list
├── utils/
│   ├── state.py              # LangGraph shared state schema
│   └── llm_client.py         # Groq / Ollama LLM factory
└── agents/
    ├── curriculum_planner.py # Maps ratings → levels to generate
    ├── content_writer.py     # Generates content at a specific level
    ├── evaluator.py          # Checks content depth & quality
    ├── formatter.py          # Adds badges, career notes, interview Q&A
    └── graph.py              # LangGraph graph wiring
```

## Agent Architecture

```
User input (subject + ratings + goal level)
    │
    ▼
Curriculum Planner → creates ordered (topic, level) work queue
    │
    ▼ (for each item in queue)
Content Writer → generates draft at exact level depth
    │
    ▼
Evaluator → checks: is this actually Level 0? Too deep? Missing examples?
    │
    ├── FAIL (up to 2 retries) → Writer (with specific feedback)
    │
    └── PASS
         │
         ▼
    Formatter → adds badge, career note, interview Q&A
         │
         ▼
    (loop to next item)
         │
         ▼
    Final output: tabs per topic, downloadable .md guide
```

## Why This Project Exists

Most learning platforms write content at one fixed level and assume the same starting point for everyone. This system starts from YOUR level and generates content calibrated to the person reading it — the same way a good mentor would teach differently to a junior vs senior engineer.

Built with: **LangGraph** (agent orchestration) · **Groq** (free LLM inference) · **Streamlit** (UI)
