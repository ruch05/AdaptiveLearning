"""
LLM client — supports both Groq (API, free tier) and Ollama (local, no API key).
Configured via .env file.
"""
import os
from typing import Optional
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.language_models.chat_models import BaseChatModel

load_dotenv()

_llm_instance: Optional[BaseChatModel] = None
_current_model: Optional[str] = None

# Available Groq models with their free-tier daily token limits
GROQ_MODELS = {
    "llama-3.3-70b-versatile": "Llama 3.3 70B — best quality, 100k tokens/day free",
    "llama-3.1-8b-instant":    "Llama 3.1 8B — faster, 500k tokens/day free (use if rate limited)",
    "mixtral-8x7b-32768":      "Mixtral 8x7B — 32k context, 500k tokens/day free",
}


def get_llm(model: Optional[str] = None) -> BaseChatModel:
    """Return a configured LLM instance. Pass model to override the default."""
    global _llm_instance, _current_model

    target_model = model or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    # Reset if model changed
    if _llm_instance is not None and _current_model != target_model:
        _llm_instance = None

    if _llm_instance is not None:
        return _llm_instance

    use_ollama = os.getenv("USE_OLLAMA", "false").lower() == "true"

    if use_ollama:
        try:
            from langchain_community.chat_models import ChatOllama
            ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1")
            _llm_instance = ChatOllama(model=ollama_model, temperature=0.3)
            _current_model = ollama_model
            print(f"✅ Using Ollama model: {ollama_model}")
        except ImportError:
            raise RuntimeError(
                "langchain-community not installed. Run: pip install langchain-community"
            )
    else:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key or api_key == "your_groq_api_key_here":
            raise RuntimeError(
                "GROQ_API_KEY not set in .env file.\n"
                "Get a free key at https://console.groq.com\n"
                "Or set USE_OLLAMA=true to run locally."
            )
        _llm_instance = ChatGroq(
            model=target_model,
            api_key=api_key,
            temperature=0.3,
            max_tokens=4096,
        )
        _current_model = target_model
        print(f"✅ Using Groq: {target_model}")

    return _llm_instance

