"""
DuCO-Agent Configuration Module.

Centralizes environment variable loading, LLM initialization,
and Langfuse observability setup.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


# --- Google Gemini Configuration ---
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
GEMINI_VISION_MODEL = os.getenv("GEMINI_VISION_MODEL", "gemini-2.5-flash-lite")

# --- Langfuse Configuration ---
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

# --- Mock API Configuration ---
MOCK_API_HOST = os.getenv("MOCK_API_HOST", "http://localhost")
MOCK_API_PORT = int(os.getenv("MOCK_API_PORT", "8100"))
MOCK_API_BASE_URL = f"{MOCK_API_HOST}:{MOCK_API_PORT}"

# --- Project Paths ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "generated_outputs")
PREAUTH_LETTERS_DIR = os.path.join(OUTPUT_DIR, "preauth_letters")
AUDIO_BRIEFINGS_DIR = os.path.join(OUTPUT_DIR, "audio_briefings")
COST_FLOW_DIR = os.path.join(OUTPUT_DIR, "cost_flow_diagrams")

# Ensure output directories exist
for dir_path in [OUTPUT_DIR, PREAUTH_LETTERS_DIR, AUDIO_BRIEFINGS_DIR, COST_FLOW_DIR]:
    os.makedirs(dir_path, exist_ok=True)


def get_llm():
    """Initialize and return the Gemini LLM for text tasks."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0.1,
        convert_system_message_to_human=True,
    )


def get_vision_llm():
    """Initialize and return the Gemini LLM for vision tasks."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=GEMINI_VISION_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0.0,
    )


def get_langfuse_handler():
    """Initialize and return the Langfuse callback handler."""
    try:
        from langfuse.callback import CallbackHandler

        handler = CallbackHandler(
            public_key=LANGFUSE_PUBLIC_KEY,
            secret_key=LANGFUSE_SECRET_KEY,
            host=LANGFUSE_HOST,
        )
        return handler
    except Exception as e:
        print(f"Warning: Langfuse initialization failed: {e}")
        return None
