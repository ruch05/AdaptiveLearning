"""
Persistence utilities — save/load user customisations across browser refreshes.
Data is stored in user_data.json inside the project directory.
"""
import json
import os

_DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "user_data.json")

_DEFAULTS = {
    "all_custom_topics": {},   # {subject: [topic, ...]}
    "custom_subjects": {},     # {subject: []}
}


def load_user_data() -> dict:
    """Load persisted user data. Returns defaults if file doesn't exist."""
    if not os.path.exists(_DATA_FILE):
        return dict(_DEFAULTS)
    try:
        with open(_DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Merge with defaults to handle missing keys
        for k, v in _DEFAULTS.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return dict(_DEFAULTS)


def save_user_data(all_custom_topics: dict, custom_subjects: dict) -> None:
    """Persist user customisations to disk."""
    try:
        with open(_DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "all_custom_topics": all_custom_topics,
                "custom_subjects": custom_subjects,
            }, f, indent=2, ensure_ascii=False)
    except Exception:
        pass  # fail silently — persistence is nice-to-have
