"""Which provider a model name belongs to, for the generator and the judge.

  gpt-4.1-mini              OpenAI (default), needs OPENAI_API_KEY
  vertex/gemini-3.8-flash   Gemini on Vertex AI, needs PROJECT_ID and
                            `gcloud auth application-default login`
  gemini/gemini-3.5-flash   Gemini on Google AI Studio, needs GEMINI_API_KEY
  groq/openai/gpt-oss-120b  Groq (OpenAI-compatible API), needs GROQ_API_KEY

LOCATION defaults to "global" (Vertex only). JUDGE_MODEL in .env replaces each
eval's default judge.
"""
import asyncio
import os
import re
import threading
import time

from dotenv import load_dotenv

load_dotenv()

VERTEX_PREFIX = "vertex/"
GEMINI_PREFIX = "gemini/"
GROQ_PREFIX = "groq/"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


def is_vertex(name: str) -> bool:
    return name.startswith(VERTEX_PREFIX)


def is_gemini(name: str) -> bool:
    return name.startswith(GEMINI_PREFIX)


def is_groq(name: str) -> bool:
    return name.startswith(GROQ_PREFIX)


def judge_concurrency() -> int:
    """How many DeepEval test cases are judged at once. Free-tier judges need a low
    number: set JUDGE_CONCURRENCY in .env or the regression scripts' --judge-concurrency."""
    return int(os.getenv("JUDGE_CONCURRENCY") or 5)


def default_judge(fallback: str) -> str:
    return os.getenv("JUDGE_MODEL") or fallback


def required_env(name: str) -> str:
    if is_vertex(name):
        return "PROJECT_ID"
    if is_gemini(name):
        return "GEMINI_API_KEY"
    if is_groq(name):
        return "GROQ_API_KEY"
    return "OPENAI_API_KEY"


def check_model_env(*names: str) -> None:
    """Stop early if a key or setting for one of these models is missing."""
    missing = sorted({required_env(n) for n in names if not os.getenv(required_env(n))})
    if missing:
        raise SystemExit(f"Missing required .env values: {', '.join(missing)}")


def _vertex_settings(name: str) -> dict:
    return {
        "model": name.removeprefix(VERTEX_PREFIX),
        "project": os.environ["PROJECT_ID"],
        "location": os.getenv("LOCATION") or "global",
    }


def vertex_chat_model(name: str, thinking: str | None = None):
    """LangChain chat model, used by the generator.

    thinking: Gemini 3+ thinking level ("minimal", "low", "medium", "high").
    None keeps the model's default, which is high-effort reasoning."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    extra = {"thinking_level": thinking} if thinking else {}
    return ChatGoogleGenerativeAI(vertexai=True, temperature=0, max_retries=6,
                                  **_vertex_settings(name), **extra)


def gemini_chat_model(name: str, thinking: str | None = None):
    """Gemini on Google AI Studio (API key, no GCP project)."""
    from langchain_google_genai import ChatGoogleGenerativeAI

    extra = {"thinking_level": thinking} if thinking else {}
    return ChatGoogleGenerativeAI(model=name.removeprefix(GEMINI_PREFIX), temperature=0,
                                  max_retries=6, api_key=os.environ["GEMINI_API_KEY"], **extra)


def groq_chat_model(name: str, thinking: str | None = None):
    """Groq through its OpenAI-compatible endpoint.

    thinking: reasoning effort ("low", "medium", "high") for the gpt-oss models,
    which reason by default; it is ignored for other Groq models."""
    from langchain_openai import ChatOpenAI

    model = name.removeprefix(GROQ_PREFIX)
    kwargs = {}
    if "gpt-oss" in model:
        kwargs["reasoning_effort"] = thinking or "low"
    return ChatOpenAI(model=model, base_url=GROQ_BASE_URL, api_key=os.environ["GROQ_API_KEY"],
                      temperature=0, max_retries=6, stream_usage=True, **kwargs)


class _RateLimiter:
    """Spaces calls 60/rpm seconds apart, across threads and event loops. AI Studio's
    free tier allows 15 requests per minute per model, and one DeepEval metric makes
    3 to 6 calls."""

    def __init__(self, rpm: float):
        self.interval, self.next, self.lock = 60.0 / rpm, 0.0, threading.Lock()

    def _reserve(self) -> float:
        with self.lock:
            now = time.monotonic()
            start = max(now, self.next)
            self.next = start + self.interval
            return start - now

    def wait(self) -> None:
        delay = self._reserve()
        if delay > 0:
            time.sleep(delay)

    async def await_turn(self) -> None:
        delay = self._reserve()
        if delay > 0:
            await asyncio.sleep(delay)


_LIMITERS: dict[str, _RateLimiter] = {}
RETRY_ATTEMPTS = 5


def _retry_wait(error: Exception, attempt: int) -> float | None:
    """Seconds to wait before another try, or None if the error is not a quota/overload."""
    text = str(error)
    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        m = re.search(r"retry in ([\d.]+)s", text) or re.search(r"retryDelay'?: '?(\d+)", text)
        return (float(m.group(1)) if m else 30.0) + 2
    if "503" in text or "UNAVAILABLE" in text or "504" in text or "DEADLINE" in text:
        return 10.0 * attempt
    return None


def _throttled_gemini(name: str):
    """DeepEval's GeminiModel with a requests-per-minute limit and retry on 429/503."""
    from deepeval.models import GeminiModel

    limiter = _LIMITERS.setdefault(name, _RateLimiter(float(os.getenv("JUDGE_RPM") or 13)))

    class ThrottledGemini(GeminiModel):
        def generate(self, *args, **kwargs):
            for attempt in range(1, RETRY_ATTEMPTS + 1):
                limiter.wait()
                try:
                    return GeminiModel.generate(self, *args, **kwargs)
                except Exception as e:
                    wait = _retry_wait(e, attempt)
                    if wait is None or attempt == RETRY_ATTEMPTS:
                        raise
                    time.sleep(wait)

        async def a_generate(self, *args, **kwargs):
            for attempt in range(1, RETRY_ATTEMPTS + 1):
                await limiter.await_turn()
                try:
                    return await GeminiModel.a_generate(self, *args, **kwargs)
                except Exception as e:
                    wait = _retry_wait(e, attempt)
                    if wait is None or attempt == RETRY_ATTEMPTS:
                        raise
                    await asyncio.sleep(wait)

    return ThrottledGemini(model=name.removeprefix(GEMINI_PREFIX),
                           api_key=os.environ["GEMINI_API_KEY"], temperature=0)


def judge_model(name: str):
    """The `model` argument of a DeepEval metric. OpenAI takes the plain name."""
    if is_gemini(name):
        return _throttled_gemini(name)
    if is_groq(name):
        from deepeval.models import LiteLLMModel

        return LiteLLMModel(model=name, api_key=os.environ["GROQ_API_KEY"], temperature=0)
    if not is_vertex(name):
        return name
    from deepeval.models import GeminiModel

    return GeminiModel(use_vertexai=True, **_vertex_settings(name))
