"""LLM access with structured-output retries and a fallback model.

``structured()`` asks for a Pydantic object. If the model returns something that does
not validate, the validation error is fed back and it gets one more try; after that the
fallback model gets the same chance. Callers receive the model name that succeeded so it
can be recorded in the run notes. Nodes catch ``LLMError`` and degrade gracefully.
"""

from __future__ import annotations

import logging
from typing import Protocol, Sequence, TypeVar

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from pydantic import BaseModel

from .config import Settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    pass


class LLM(Protocol):
    def structured(self, schema: type[T], system: str, user: str) -> tuple[T, str]: ...
    def tool_step(self, messages: Sequence[BaseMessage], tools: Sequence[BaseTool]) -> AIMessage: ...


class GroqLLM:
    def __init__(self, settings: Settings, attempts_per_model: int = 2):
        from langchain_groq import ChatGroq  # imported lazily so tests run without the SDK configured

        if not settings.groq_api_key:
            raise LLMError("GROQ_API_KEY is not set.")
        common = dict(api_key=settings.groq_api_key, temperature=0, max_retries=4, timeout=90)
        self.models: list[tuple[str, object]] = [(settings.groq_model, ChatGroq(model=settings.groq_model, **common))]
        if settings.groq_fallback_model and settings.groq_fallback_model != settings.groq_model:
            self.models.append(
                (settings.groq_fallback_model, ChatGroq(model=settings.groq_fallback_model, **common))
            )
        self.method = settings.structured_method
        self.attempts_per_model = attempts_per_model

    def structured(self, schema: type[T], system: str, user: str) -> tuple[T, str]:
        errors: list[str] = []
        for name, model in self.models:
            runnable = model.with_structured_output(schema, method=self.method)  # type: ignore[attr-defined]
            messages: list[BaseMessage] = [SystemMessage(system), HumanMessage(user)]
            for attempt in range(self.attempts_per_model):
                try:
                    out = runnable.invoke(messages)
                    if out is None:
                        raise ValueError("model returned no structured output")
                    if not isinstance(out, schema):
                        out = schema.model_validate(out)
                    return out, name
                except Exception as e:  # noqa: BLE001 - any provider/parse error triggers retry
                    msg = f"{name} attempt {attempt + 1}: {type(e).__name__}: {str(e)[:300]}"
                    log.warning("Structured output failed: %s", msg)
                    errors.append(msg)
                    messages = messages + [
                        HumanMessage(
                            "Your previous answer could not be parsed against the required schema "
                            f"({type(e).__name__}: {str(e)[:300]}). Answer again, strictly following the schema."
                        )
                    ]
        raise LLMError("; ".join(errors))

    def tool_step(self, messages: Sequence[BaseMessage], tools: Sequence[BaseTool]) -> AIMessage:
        last: Exception | None = None
        for name, model in self.models:
            try:
                return model.bind_tools(list(tools)).invoke(list(messages))  # type: ignore[attr-defined]
            except Exception as e:  # noqa: BLE001
                log.warning("Tool step failed on %s: %s", name, e)
                last = e
        raise LLMError(f"tool calling failed: {last}")
