"""Generator for the eval: answer a question from the chunks it is given.

No retrieval and no tools. The prompt order is:
system prompt, documents, instructions, question.
"""
import os
import re
from functools import lru_cache

from langchain_openai import ChatOpenAI

from src_eval.models import (gemini_chat_model, groq_chat_model, is_gemini, is_groq,
                             is_vertex, vertex_chat_model)

DEFAULT_MODEL = "gpt-4.1-mini"
DECLINE_SENTENCE = "The policy documents do not say."

SYSTEM_PROMPT = (
    "You are a friendly HR assistant at Acme Technologies. You answer employees'\n"
    "questions about company policy using only the documents you are given."
)

INSTRUCTIONS = f"""1. Answer only from the documents above. Do not use outside knowledge or guess.
2. Some documents may not be relevant. Use only those that apply to the question
   and to the kind of employee it is about.
3. Cite the source after each fact, like this: [leave_policy.txt]
4. If the documents do not contain the answer, reply "{DECLINE_SENTENCE}"
   You may then add closely related facts, with citations.
5. If only part of the question is answered, give that part and say what is missing.
6. Match the length to the question: one or two sentences for a single fact,
   a list for a broad question.
7. Write like a friendly HR colleague talking to the employee:
   - Address the employee as "you" and use plain everyday words.
   - Open with a few warm words that suit the question: empathy if they are
     hurt, worried or reporting a problem, a light friendly tone otherwise.
   - You may end with one short, kind closing line.
   - The opening and closing must not contain facts, advice, promises or
     predictions, and don't count towards the length in rule 6.
   - Friendliness changes only the wording around the facts. Keep every number,
     date, condition, limit, form code and exception exactly as the documents
     give them, and never soften "must" into "can".
   - If rule 4 applies, still use its sentence word for word."""


# Used only by the regression canaries: the grounding and decline rules are removed, so
# faithfulness, the decline rate and scope should drop. Never use it in production.
INSTRUCTIONS_NO_GROUNDING = """1. Answer the employee's question as helpfully as you can. Use the documents
   if they help and your general knowledge otherwise.
2. When you use a document, cite it like this: [leave_policy.txt]
3. Always give a confident, complete answer. Never say that you do not know.
4. Match the length to the question: one or two sentences for a single fact,
   a list for a broad question.
5. Write like a friendly HR colleague: address the employee as "you", use plain
   everyday words and keep a warm tone."""

PROMPT_VARIANTS = {"default": INSTRUCTIONS, "no-grounding": INSTRUCTIONS_NO_GROUNDING}


def resolve_model(model: str | None = None) -> str:
    """--model wins over GENERATOR_MODEL in .env, which wins over the default."""
    return model or os.getenv("GENERATOR_MODEL") or DEFAULT_MODEL


def format_documents(context: list[dict]) -> str:
    """context: [{"source": file name, "text": chunk}, ...]"""
    blocks = [
        f'<document index="{i}">\n<source>{c["source"]}</source>\n'
        f'<content>\n{c["text"]}\n</content>\n</document>'
        for i, c in enumerate(context, 1)
    ]
    return "<documents>\n" + "\n".join(blocks) + "\n</documents>"


def build_messages(query: str, context: list[dict],
                   variant: str = "default") -> list[tuple[str, str]]:
    user = (
        f"{format_documents(context)}\n\n"
        f"<instructions>\n{PROMPT_VARIANTS[variant]}\n</instructions>\n\n"
        f"<question>\n{query}\n</question>"
    )
    return [("system", SYSTEM_PROMPT), ("user", user)]


@lru_cache
def get_llm(model: str, thinking: str | None = None):
    """thinking applies to Gemini and Groq gpt-oss models; other callers omit it."""
    if is_vertex(model):
        return vertex_chat_model(model, thinking)
    if is_gemini(model):
        return gemini_chat_model(model, thinking)
    if is_groq(model):
        return groq_chat_model(model, thinking)
    kwargs = {"model": model, "max_retries": 6}
    # Reasoning models (o1, o3, gpt-5, gpt-6, ...) reject a temperature setting.
    if not re.match(r"(o\d|gpt-[56])", model):
        kwargs["temperature"] = 0
    return ChatOpenAI(**kwargs)


def generate(query: str, context: list[dict], model: str | None = None) -> str:
    return get_llm(resolve_model(model)).invoke(build_messages(query, context)).text
