"""LangSmith tracing helpers. Spans come from @traceable in rag.py.

ONE project receives every trace: LANGSMITH_PROJECT in .env. It is passed to
tracing_context(project_name=...) in code, which outranks LANGSMITH_AGENT_ID /
LANGSMITH_AGENT_ENVIRONMENT, so those two variables cannot redirect traces.
Tracing needs LANGSMITH_API_KEY; with enabled=False nothing is sent.
"""
import os
import subprocess

from dotenv import load_dotenv

load_dotenv()

PROJECT = os.getenv("LANGSMITH_PROJECT") or ""


def git_sha() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True, timeout=5)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def tracing_available() -> bool:
    return bool(os.getenv("LANGSMITH_API_KEY")) and bool(PROJECT)


def trace_to(enabled: bool = True, tags: list[str] | None = None, metadata: dict | None = None):
    """Context manager: everything traced inside goes to PROJECT (or nowhere if disabled)."""
    from langsmith import tracing_context

    return tracing_context(project_name=PROJECT or None,
                           enabled=bool(enabled and tracing_available()),
                           tags=tags or [], metadata=metadata or {})
