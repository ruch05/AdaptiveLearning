"""
Adaptive Learning Platform — Streamlit UI
==========================================
A multi-agent system that generates personalised learning content
from your current level to your goal level, topic by topic.
"""
import streamlit as st
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from config.subjects import SUBJECTS
from config.levels import LEVELS, LEVEL_ORDER
from utils.llm_client import GROQ_MODELS

st.set_page_config(
    page_title="Adaptive Learning Platform",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

* { font-family: 'Inter', sans-serif; }

.main { background: #0f1117; }

.hero {
    text-align: center;
    padding: 3rem 1rem 2rem;
    background: linear-gradient(135deg, #1a1f35 0%, #0f1117 100%);
    border-radius: 16px;
    margin-bottom: 2rem;
    border: 1px solid #2a2f4a;
}

.hero h1 {
    font-size: 2.8rem;
    font-weight: 700;
    background: linear-gradient(90deg, #7c3aed, #3b82f6, #06b6d4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.5rem;
}

.hero p {
    color: #94a3b8;
    font-size: 1.1rem;
    max-width: 600px;
    margin: 0 auto;
}

.level-card {
    background: #1a1f35;
    border: 2px solid #2a2f4a;
    border-radius: 12px;
    padding: 1.2rem;
    margin-bottom: 0.8rem;
    cursor: pointer;
    transition: all 0.2s;
}

.level-card:hover {
    border-color: #7c3aed;
    transform: translateY(-2px);
}

.level-card.selected {
    border-color: #7c3aed;
    background: #1e1a3a;
}

.step-header {
    color: #7c3aed;
    font-size: 0.85rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}

.agent-log {
    background: #0d1117;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 1rem;
    font-family: 'Courier New', monospace;
    font-size: 0.85rem;
    color: #58a6ff;
    max-height: 300px;
    overflow-y: auto;
}

.chapter-tab {
    background: #1a1f35;
    border-radius: 8px;
    padding: 1.5rem;
    border: 1px solid #2a2f4a;
}

.rating-label {
    display: flex;
    justify-content: space-between;
    color: #64748b;
    font-size: 0.8rem;
    margin-top: -0.5rem;
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)



# ─────────────────────────────────────────────
# Sidebar — Model Settings
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Model Settings")
    model_options = list(GROQ_MODELS.keys())
    model_labels  = list(GROQ_MODELS.values())
    selected_model = st.selectbox(
        "Groq Model",
        options=model_options,
        format_func=lambda m: GROQ_MODELS[m],
        index=0,
        key="selected_model",
        help="Switch to a smaller model if you hit the daily rate limit.",
    )
    st.caption("💡 **Rate limited?** Switch to Llama 3.1 8B — it has 5× higher daily limit.")

    st.markdown("---")
    st.markdown("**Free tier limits (tokens/day):**")
    for m, desc in GROQ_MODELS.items():
        limit = "100k" if "70b" in m else "500k"
        active = "← active" if m == selected_model else ""
        st.caption(f"`{limit}` {m} {active}")


# ─────────────────────────────────────────────
# Session state initialisation
# ─────────────────────────────────────────────
from utils.persistence import load_user_data, save_user_data

def init_state():
    defaults = {
        "step": 1,
        "subject": None,
        "topic_ratings": {},
        "goal_level": None,
        "generating": False,
        "chapters": [],
        "status_log": [],
        "generation_done": False,
        "error": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    # Load persisted user data once per session
    if "_persistence_loaded" not in st.session_state:
        saved = load_user_data()
        st.session_state.all_custom_topics = saved.get("all_custom_topics", {})
        st.session_state.custom_subjects   = saved.get("custom_subjects", {})
        st.session_state._persistence_loaded = True

init_state()


# ─────────────────────────────────────────────
# Hero
# ─────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🎓 Adaptive Learning</h1>
    <p>Tell us what you know. We'll build a personalised guide that takes you from your level to expert — one step at a time.</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# STEP 1: Subject Selection
# ─────────────────────────────────────────────
st.markdown('<p class="step-header">Step 1 — Choose Your Subject</p>', unsafe_allow_html=True)

subject_icons = {
    "Networking": "🌐",
    "AI & GenAI": "🤖",
    "Machine Learning": "🧠",
    "Cloud Architecture": "☁️",
    "Compute": "⚡",
    "Storage": "💾",
    "Databases": "🗄️",
    "System Design": "🏗️",
    "Enterprise Architecture": "🏢",
    "Security Architecture": "🔐",
    "DevOps & CI/CD": "🔄",
    "Docker & Containers": "🐳",
    "Kubernetes": "⚓",
}

COLS_PER_ROW = 4
subject_list = list(SUBJECTS.items())

# Initialise custom subjects in session state
if "custom_subjects" not in st.session_state:
    st.session_state.custom_subjects = {}  # {name: []} — topics added later

# Merge custom subjects so they appear in the grid too
all_subject_items = subject_list + list(st.session_state.custom_subjects.items())

# Render subjects in rows of 4
for row_start in range(0, len(all_subject_items), COLS_PER_ROW):
    row_items = all_subject_items[row_start: row_start + COLS_PER_ROW]
    cols = st.columns(COLS_PER_ROW)
    for col, (subject, topics) in zip(cols, row_items):
        with col:
            selected = st.session_state.subject == subject
            icon = subject_icons.get(subject, "✏️")
            label = f"{icon} {subject}\n{len(topics)} topics" if topics else f"{icon} {subject}\nCustom subject"
            if st.button(
                label,
                key=f"subj_{subject}",
                use_container_width=True,
                type="primary" if selected else "secondary",
            ):
                st.session_state.subject = subject
                st.session_state.topic_ratings = {t: 0 for t in topics}
                st.session_state.step = 2
                st.session_state.chapters = []
                st.session_state.generation_done = False
                st.session_state.pop("selected_topics", None)  # reset so Step 2 reinitialises
                st.rerun()

# Custom subject creator
with st.expander("✏️ Create your own subject"):
    cs_col1, cs_col2 = st.columns([5, 1])
    with cs_col1:
        new_subject_name = st.text_input(
            "Subject name",
            placeholder="e.g. Quantum Computing, FinOps, WebAssembly...",
            label_visibility="collapsed",
            key="new_subject_input",
        )
    with cs_col2:
        if st.button("Create", use_container_width=True, type="primary", key="create_subject_btn"):
            if new_subject_name and new_subject_name.strip():
                clean_subj = new_subject_name.strip()
                if clean_subj not in SUBJECTS and clean_subj not in st.session_state.custom_subjects:
                    st.session_state.custom_subjects[clean_subj] = []
                    save_user_data(st.session_state.all_custom_topics, st.session_state.custom_subjects)
                    st.session_state.subject = clean_subj
                    st.session_state.topic_ratings = {}
                    st.session_state.custom_topics = []
                    st.session_state.pop("selected_topics", None)
                    st.session_state.step = 2
                    st.session_state.chapters = []
                    st.session_state.generation_done = False
                    st.rerun()

st.divider()



# ─────────────────────────────────────────────
# STEP 2: Topic Selection + Self-Ratings
# ─────────────────────────────────────────────
if st.session_state.subject:
    base_topics = list(
        SUBJECTS.get(st.session_state.subject, []) or
        st.session_state.custom_subjects.get(st.session_state.subject, [])
    )

    # Persistent per-subject custom topics — survives subject switches
    if "all_custom_topics" not in st.session_state:
        st.session_state.all_custom_topics = {}  # {subject: [topic1, topic2, ...]}

    subject_key = st.session_state.subject

    # Reset widget keys when subject changes (but keep custom topics in all_custom_topics)
    if st.session_state.get("_subject_for_topics") != subject_key:
        st.session_state._subject_for_topics = subject_key
        # Initialise checkbox + slider keys for base topics
        for t in base_topics:
            st.session_state[f"chk_{t}"] = True
            if f"rating_{t}" not in st.session_state:
                st.session_state[f"rating_{t}"] = 0
        # Restore saved custom topics for this subject
        for t in st.session_state.all_custom_topics.get(subject_key, []):
            if f"chk_{t}" not in st.session_state:
                st.session_state[f"chk_{t}"] = True
            if f"rating_{t}" not in st.session_state:
                st.session_state[f"rating_{t}"] = 0

    # Get the custom topics list for the current subject
    custom_topics_for_subject = st.session_state.all_custom_topics.get(subject_key, [])
    all_topics = base_topics + custom_topics_for_subject

    # Ensure any newly added custom topics have their keys initialised
    for t in all_topics:
        if f"chk_{t}" not in st.session_state:
            st.session_state[f"chk_{t}"] = True
        if f"rating_{t}" not in st.session_state:
            st.session_state[f"rating_{t}"] = 0

    st.markdown('<p class="step-header">Step 2 — Choose Topics & Rate Your Knowledge</p>', unsafe_allow_html=True)

    # ── Select All / Deselect All ──
    sel_col1, sel_col2, sel_col3 = st.columns([1, 1, 4])
    with sel_col1:
        if st.button("✅ Select All", use_container_width=True):
            for t in all_topics:
                st.session_state[f"chk_{t}"] = True
            st.rerun()
    with sel_col2:
        if st.button("⬜ Deselect All", use_container_width=True):
            for t in all_topics:
                st.session_state[f"chk_{t}"] = False
            st.rerun()
    with sel_col3:
        selected_count = sum(1 for t in all_topics if st.session_state.get(f"chk_{t}", True))
        st.caption(f"**{selected_count} of {len(all_topics)} topics selected** — only selected topics will be generated.")

    st.markdown("---")

    # ── Add custom topic ──
    with st.expander("➕ Add a custom topic"):
        custom_col1, custom_col2 = st.columns([5, 1])
        with custom_col1:
            new_topic = st.text_input(
                "Topic name",
                placeholder="e.g. BGP Route Reflectors, LoRA Fine-Tuning, HPA in Kubernetes...",
                label_visibility="collapsed",
                key="new_topic_input",
            )
        with custom_col2:
            if st.button("Add", use_container_width=True, type="primary"):
                if new_topic and new_topic.strip():
                    clean = new_topic.strip()
                    if clean not in all_topics:
                        # Save to persistent per-subject dict
                        if subject_key not in st.session_state.all_custom_topics:
                            st.session_state.all_custom_topics[subject_key] = []
                        st.session_state.all_custom_topics[subject_key].append(clean)
                        save_user_data(st.session_state.all_custom_topics, st.session_state.custom_subjects)
                        st.session_state[f"chk_{clean}"] = True
                        st.session_state[f"rating_{clean}"] = 0
                        st.rerun()

    st.markdown("---")

    # ── Topic list ──
    from config.levels import get_start_level
    level_label = {
        0:   "🌱 Starts at Level 0",
        100: "📗 Starts at Level 100",
        200: "📘 Starts at Level 200",
        300: "📙 Starts at Level 300",
        400: "🏆 Expert — Level 400 only",
    }

    rating_cols = st.columns(2)
    for i, topic in enumerate(all_topics):
        is_custom = topic in custom_topics_for_subject
        with rating_cols[i % 2]:
            check_col, content_col = st.columns([1, 8])
            with check_col:
                # Widget key IS the state — read/written directly by Streamlit
                st.checkbox(
                    "select",
                    key=f"chk_{topic}",
                    label_visibility="collapsed",
                )
            with content_col:
                display_name = f"✏️ {topic}" if is_custom else topic
                if st.session_state[f"chk_{topic}"]:
                    st.slider(
                        display_name,
                        min_value=0,
                        max_value=10,
                        key=f"rating_{topic}",  # widget key IS the state
                    )
                    start = get_start_level(st.session_state[f"rating_{topic}"])
                    st.caption(level_label.get(start, ""))
                else:
                    st.markdown(f"~~{display_name}~~ — *skipped*")
                    st.caption("")

    st.divider()



# ─────────────────────────────────────────────
# STEP 3: Goal Level
# ─────────────────────────────────────────────
if st.session_state.subject:
    st.markdown('<p class="step-header">Step 3 — Choose Your Target Level</p>', unsafe_allow_html=True)

    goal_cols = st.columns(4)
    goal_options = [100, 200, 300, 400]

    for i, lvl in enumerate(goal_options):
        with goal_cols[i]:
            lvl_config = LEVELS[lvl]
            selected = st.session_state.goal_level == lvl
            if st.button(
                f"{lvl_config['emoji']} **Level {lvl}**\n{lvl_config['name']}\n\n_{lvl_config['career_note'][:60]}..._",
                key=f"goal_{lvl}",
                use_container_width=True,
                type="primary" if selected else "secondary",
            ):
                st.session_state.goal_level = lvl
                st.rerun()

    st.divider()


# ─────────────────────────────────────────────
# STEP 4: Generate
# ─────────────────────────────────────────────
if st.session_state.subject and st.session_state.goal_level:
    st.markdown('<p class="step-header">Step 4 — Generate Your Learning Guide</p>', unsafe_allow_html=True)

    # Summary before generating
    if not st.session_state.generating and not st.session_state.generation_done:
        from config.levels import get_start_level, levels_to_generate

        # Read directly from widget keys — the single source of truth
        _subj = st.session_state.subject
        base_t = list(SUBJECTS.get(_subj, []) or st.session_state.custom_subjects.get(_subj, []))
        all_t  = base_t + st.session_state.get("all_custom_topics", {}).get(_subj, [])
        selected_topics_for_gen = [t for t in all_t if st.session_state.get(f"chk_{t}", True)]

        if not selected_topics_for_gen:
            st.warning("⚠️ No topics selected. Please go back to Step 2 and select at least one topic.")
        else:
            total = sum(
                len(levels_to_generate(get_start_level(st.session_state.get(f"rating_{t}", 0)), st.session_state.goal_level))
                for t in selected_topics_for_gen
            )
            goal_cfg = LEVELS[st.session_state.goal_level]
            st.info(
                f"📋 **{st.session_state.subject}** · Goal: **{goal_cfg['badge']}** · "
                f"**{total} content pieces** across **{len(selected_topics_for_gen)} selected topics**"
            )

            if st.button("🚀 Generate My Learning Guide", type="primary", use_container_width=True):
                st.session_state.generating = True
                st.session_state.status_log = []
                st.session_state.chapters = []
                st.session_state.error = None
                st.rerun()

    # Active generation
    if st.session_state.generating and not st.session_state.generation_done:
        st.info("⚙️ Agents are running... This may take a few minutes depending on the number of topics.")

        status_placeholder = st.empty()
        progress_placeholder = st.empty()

        try:
            from agents.graph import get_graph
            from config.levels import get_start_level, levels_to_generate

            graph = get_graph()

            # Propagate the sidebar model choice to all agents
            os.environ["GROQ_MODEL"] = st.session_state.get("selected_model", "llama-3.3-70b-versatile")
            import utils.llm_client as _llm_mod
            _llm_mod._llm_instance = None

            # Read selected topics + ratings from widget keys
            _subj = st.session_state.subject
            base_t = list(SUBJECTS.get(_subj, []) or st.session_state.custom_subjects.get(_subj, []))
            all_t  = base_t + st.session_state.get("all_custom_topics", {}).get(_subj, [])
            topics = [t for t in all_t if st.session_state.get(f"chk_{t}", True)]
            topic_ratings = {t: st.session_state.get(f"rating_{t}", 0) for t in topics}
            goal_level = st.session_state.goal_level

            # Build work queue
            work_queue = []
            for topic in topics:
                start = get_start_level(topic_ratings[topic])
                for lvl in levels_to_generate(start, goal_level):
                    work_queue.append((topic, lvl))


            initial_state = {
                "subject": st.session_state.subject,
                "topics": topics,
                "topic_ratings": topic_ratings,
                "goal_level": goal_level,
                "curriculum": [],
                "current_topic": "",
                "current_level": 0,
                "retry_count": 0,
                "draft_content": "",
                "evaluation_result": "",
                "evaluation_feedback": "",
                "formatted_content": "",
                "generated_chapters": [],
                "total_items": len(work_queue),
                "completed_items": 0,
                "status_message": "Starting...",
            }

            log_lines = ["🚀 Starting generation..."]
            all_chapters = []

            # Stream graph execution step by step
            # Each topic×level takes ~4 steps (write→eval→format→pick_next).
            # 2000 accommodates ~500 content pieces comfortably.
            for step_output in graph.stream(initial_state, config={"recursion_limit": 2000}):
                for node_name, node_state in step_output.items():
                    msg = node_state.get("status_message", "")
                    completed = node_state.get("completed_items", 0)
                    total = node_state.get("total_items", len(work_queue))
                    chapters = node_state.get("generated_chapters", [])

                    if msg:
                        log_lines.append(msg)

                    if chapters:
                        all_chapters = chapters

                    # Update UI
                    log_display = "\n".join(log_lines[-15:])  # last 15 lines
                    status_placeholder.markdown(
                        f'<div class="agent-log">{log_display}</div>',
                        unsafe_allow_html=True
                    )
                    if total > 0:
                        progress_placeholder.progress(
                            min(completed / total, 1.0),
                            text=f"{min(completed, total)}/{total} chapters complete"
                        )

            st.session_state.chapters = all_chapters
            st.session_state.generation_done = True
            st.session_state.generating = False
            st.rerun()

        except Exception as e:
            st.session_state.error = str(e)
            st.session_state.generating = False
            st.rerun()

    # Error state
    if st.session_state.error:
        err = st.session_state.error
        st.error(f"❌ Generation failed: {err}")

        if "rate_limit_exceeded" in err or "tokens per day" in err.lower() or "429" in err:
            # Extract wait time from error if present
            import re
            wait_match = re.search(r"Please try again in ([\d]+m[\d.]+s)", err)
            wait_str = f" Please wait **{wait_match.group(1)}**" if wait_match else ""
            current = st.session_state.get("selected_model", "llama-3.3-70b-versatile")
            st.warning(
                f"⏳ **Daily token limit reached on `{current}`.**{wait_str}\n\n"
                "**Quick fix:** Open the ⚙️ sidebar and switch to **Llama 3.1 8B** — "
                "it has 5× higher daily limit (500k tokens/day) and is still very capable."
            )
        elif "GROQ_API_KEY" in err or "API key" in err.lower():
            st.info(
                "**To fix this:**\n"
                "1. Copy `.env.example` to `.env`\n"
                "2. Get a free API key at https://console.groq.com\n"
                "3. Add your key: `GROQ_API_KEY=your_key_here`\n"
                "4. Restart the app"
            )

        if st.button("🔁 Try Again", use_container_width=True):
            st.session_state.error = None
            st.rerun()


# ─────────────────────────────────────────────
# STEP 5: Display Results
# ─────────────────────────────────────────────
if st.session_state.generation_done and st.session_state.chapters:
    st.divider()
    st.markdown('<p class="step-header">Step 5 — Your Personalised Learning Guide</p>', unsafe_allow_html=True)
    st.success(f"✅ Generated {len(st.session_state.chapters)} content pieces!")

    # Group chapters by topic
    from collections import defaultdict
    by_topic: dict[str, list] = defaultdict(list)
    for ch in st.session_state.chapters:
        by_topic[ch["topic"]].append(ch)

    # Build full markdown for download
    full_md = f"# {st.session_state.subject} — Personalised Learning Guide\n\n"
    full_md += f"*Generated by Adaptive Learning Platform — Target: Level {st.session_state.goal_level}*\n\n"
    full_md += "---\n\n"
    for ch in st.session_state.chapters:
        full_md += ch["content"] + "\n\n---\n\n"

    # ── Downloads in sidebar ──
    with st.sidebar:
        st.markdown("---")
        st.markdown("### 📥 Downloads")
        st.download_button(
            label="⬇️ Full Guide (.md)",
            data=full_md,
            file_name=f"{st.session_state.subject.replace(' ', '_')}_Level{st.session_state.goal_level}_guide.md",
            mime="text/markdown",
            use_container_width=True,
        )
        st.caption("Or download individual topics:")
        for topic_name, chapters in by_topic.items():
            topic_md = f"# {topic_name}\n\n"
            for ch in sorted(chapters, key=lambda x: x["level"]):
                topic_md += ch["content"] + "\n\n---\n\n"
            safe_name = topic_name.replace(" ", "_").replace("/", "-")[:40]
            st.download_button(
                label=f"📄 {topic_name[:35]}",
                data=topic_md,
                file_name=f"{safe_name}.md",
                mime="text/markdown",
                use_container_width=True,
                key=f"dl_{safe_name}",
            )

    # ── Read in Platform ──
    st.markdown("#### 📖 Read in the Platform")
    st.caption("All chapters are fully expanded below. Switch topics using the tabs. Rate each chapter with 👍 or 👎 — thumbs down triggers a regeneration.")

    # Initialise feedback state
    if "chapter_feedback" not in st.session_state:
        st.session_state.chapter_feedback = {}  # {(topic, level): "up" | "down" | "regenerating"}

    topic_names = list(by_topic.keys())
    if topic_names:
        tabs = st.tabs([
            f"{by_topic[t][0]['emoji']} {t}" if by_topic[t] else t
            for t in topic_names
        ])
        for tab, topic in zip(tabs, topic_names):
            with tab:
                chapters_for_topic = sorted(by_topic[topic], key=lambda x: x["level"])
                for j, ch in enumerate(chapters_for_topic):
                    fkey = (ch["topic"], ch["level"])
                    feedback = st.session_state.chapter_feedback.get(fkey)

                    st.markdown(f"### {ch['emoji']} {ch['badge']}")
                    # Store context for the explain panel
                    if st.session_state.get("_last_read_topic") != ch["topic"] or \
                       st.session_state.get("_last_read_level") != ch["level"]:
                        st.session_state._explain_topic = ch["topic"]
                        st.session_state._explain_level = ch["badge"]
                        st.session_state._last_read_topic = ch["topic"]
                        st.session_state._last_read_level = ch["level"]


                    # Show regenerating spinner if this chapter is being redone
                    if feedback == "regenerating":
                        with st.spinner(f"♻️ Regenerating {ch['topic']} — {ch['badge']}..."):
                            try:
                                import os
                                import utils.llm_client as _llm_mod
                                os.environ["GROQ_MODEL"] = st.session_state.get("selected_model", "llama-3.3-70b-versatile")
                                _llm_mod._llm_instance = None

                                from agents.regenerate import regenerate_chapter
                                new_ch = regenerate_chapter(
                                    topic=ch["topic"],
                                    level=ch["level"],
                                    subject=st.session_state.subject,
                                )
                                # Replace chapter in session state
                                updated = []
                                for c in st.session_state.chapters:
                                    if c["topic"] == ch["topic"] and c["level"] == ch["level"]:
                                        updated.append(new_ch)
                                    else:
                                        updated.append(c)
                                st.session_state.chapters = updated
                                st.session_state.chapter_feedback[fkey] = None
                            except Exception as e:
                                st.error(f"Regeneration failed: {e}")
                                st.session_state.chapter_feedback[fkey] = None
                        st.rerun()
                    else:
                        st.markdown(ch["content"])

                        # Feedback buttons
                        fb_col1, fb_col2, fb_col3 = st.columns([1, 1, 8])
                        with fb_col1:
                            thumb_up_label = "✅ Liked" if feedback == "up" else "👍"
                            if st.button(thumb_up_label, key=f"up_{ch['topic']}_{ch['level']}", help="Good content"):
                                st.session_state.chapter_feedback[fkey] = "up"
                                st.rerun()
                        with fb_col2:
                            if feedback != "up":
                                if st.button("👎", key=f"down_{ch['topic']}_{ch['level']}", help="Regenerate this chapter"):
                                    st.session_state.chapter_feedback[fkey] = "regenerating"
                                    st.rerun()

                    if j < len(chapters_for_topic) - 1:
                        st.markdown("---")

    # Restart button
    st.divider()
    if st.button("🔄 Start Over", use_container_width=True):
        for key in ["step", "subject", "topic_ratings", "goal_level", "generating",
                    "chapters", "status_log", "generation_done", "error",
                    "selected_topics", "_subject_for_topics", "custom_topics",
                    "chapter_feedback"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

