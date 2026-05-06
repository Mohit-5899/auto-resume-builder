"""Thin wrapper around `litellm.completion()` with retry + JSON parsing.

We use LiteLLM so the model string is the *only* knob: swap providers, swap
prices, swap reasoning effort by editing one config line.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass

import litellm

# Suppress LiteLLM telemetry / verbose logging noise.
litellm.suppress_debug_info = True


@dataclass(frozen=True)
class LLMResponse:
    parsed: dict
    raw_text: str
    model: str
    input_tokens: int | None
    output_tokens: int | None


class LLMError(RuntimeError):
    """Bullet generation or verify call failed."""


def call_json(
    *,
    model: str,
    system: str,
    user: str,
    temperature: float = 0.2,
    max_tokens: int = 800,
    retries: int = 2,
    timeout: float = 60.0,
) -> LLMResponse:
    """Call an LLM and parse a JSON response. Retries with backoff on transient errors."""
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise LLMError(
            "OPENROUTER_API_KEY not set. Add it to .env or environment."
        )

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = litellm.completion(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                timeout=timeout,
            )

            text = response.choices[0].message.content or ""
            parsed = _parse_json_lenient(text)

            usage = getattr(response, "usage", None)
            return LLMResponse(
                parsed=parsed,
                raw_text=text,
                model=model,
                input_tokens=getattr(usage, "prompt_tokens", None) if usage else None,
                output_tokens=(
                    getattr(usage, "completion_tokens", None) if usage else None
                ),
            )
        except (litellm.RateLimitError, litellm.Timeout, litellm.APIConnectionError) as e:
            last_err = e
            if attempt < retries:
                time.sleep(2**attempt)  # 1s, 2s, 4s
            continue
        except Exception as e:
            raise LLMError(f"LLM call failed ({type(e).__name__}): {e}") from e

    raise LLMError(f"LLM call failed after {retries + 1} attempts: {last_err}")


def _parse_json_lenient(text: str) -> dict:
    """Some models wrap JSON in ```json fences. Strip and parse."""
    s = text.strip()
    if s.startswith("```"):
        # Strip leading ```json or ``` and trailing ```
        first_nl = s.find("\n")
        if first_nl != -1:
            s = s[first_nl + 1 :]
        if s.endswith("```"):
            s = s[:-3]
        s = s.strip()

    try:
        result = json.loads(s)
    except json.JSONDecodeError as e:
        raise LLMError(f"Could not parse JSON response: {e}\nRaw: {text[:500]}") from e

    if not isinstance(result, dict):
        raise LLMError(f"Expected JSON object, got {type(result).__name__}")
    return result
