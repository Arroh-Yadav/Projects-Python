"""Simple environment-backed configuration loader.

Loads values from a .env file (via python-dotenv if available) and exposes
well-known environment variables used by LLM integrations and the app.
"""

import os

try:
    # Optional dependency, safe to use if installed
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # dotenv not installed — environment variables may still be set externally
    pass


def _int_env(name, default):
    try:
        return int(os.getenv(name, default))
    except Exception:
        return int(default)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-pro")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "gemini")
# Only enable live LLM calls when USE_LLM is set to a truthy value (true/1/yes)
USE_LLM = os.getenv("USE_LLM", "false").lower() in ("1", "true", "yes")
TIMEOUT = _int_env("TIMEOUT", "30")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
PROGRESS_UI = os.getenv("PROGRESS_UI", "console")


def as_dict():
    return {
        "GEMINI_API_KEY": GEMINI_API_KEY,
        "GEMINI_MODEL": GEMINI_MODEL,
        "OPENAI_API_KEY": OPENAI_API_KEY,
        "OPENAI_MODEL": OPENAI_MODEL,
        "MODEL_PROVIDER": MODEL_PROVIDER,
        "USE_LLM": USE_LLM,
        "TIMEOUT": TIMEOUT,
        "LOG_LEVEL": LOG_LEVEL,
        "PROGRESS_UI": PROGRESS_UI,
    }


__all__ = [
    "GEMINI_API_KEY",
    "GEMINI_MODEL",
    "OPENAI_API_KEY",
    "OPENAI_MODEL",
    "MODEL_PROVIDER",
    "TIMEOUT",
    "LOG_LEVEL",
    "PROGRESS_UI",
    "as_dict",
]
