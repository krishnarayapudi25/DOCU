"""
Langfuse Observability Setup for DuCO-Agent.

Configures the Langfuse callback handler for tracing
all LangGraph agent interactions.
"""

from src.config import LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST


def get_langfuse_config() -> dict:
    """
    Get the LangGraph config with Langfuse callback handler.

    Returns:
        Config dict with callbacks list for use in graph.invoke().
    """
    try:
        from langfuse.callback import CallbackHandler

        handler = CallbackHandler(
            public_key=LANGFUSE_PUBLIC_KEY,
            secret_key=LANGFUSE_SECRET_KEY,
            host=LANGFUSE_HOST,
        )

        return {"callbacks": [handler]}

    except Exception as e:
        print(f"Warning: Langfuse setup failed ({e}). Running without observability.")
        return {"callbacks": []}
