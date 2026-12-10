"""Text-only providers. All credentials and destinations belong to the local operator."""

from __future__ import annotations

import ipaddress
import json
import os
import time
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Literal, Self
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.benchmark import Task

Data = dict[str, Any]
INPUT_LIMIT_BYTES = 32_768
RESPONSE_LIMIT_BYTES = 2_097_152
KEY_VARIABLES = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
}


class ProviderSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    provider: Literal["fixture", "openai", "anthropic", "gemini", "local"]
    model: str = Field(min_length=1, max_length=180, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9.:_/-]*$")
    system: str = Field(default="", max_length=8000)
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int = Field(default=512, ge=1, le=4096)
    timeout_s: float = Field(default=30, ge=0.1, le=180)
    max_retries: int = Field(default=1, ge=0, le=3)

    @model_validator(mode="after")
    def supported(self) -> Self:
        if self.provider == "fixture" and self.model not in {"baseline", "candidate", "judge"}:
            raise ValueError("Unknown fixture profile")
        if self.provider == "anthropic" and self.temperature is not None and self.temperature > 1:
            raise ValueError("Anthropic temperature must be at most one")
        if self.provider == "gemini" and "/" in self.model:
            raise ValueError("Use the Gemini model ID without a path")
        return self


class Price(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)
    max_attempt_usd: Decimal = Field(gt=0, le=10000, decimal_places=8)
    input_usd_per_million: Decimal | None = Field(default=None, ge=0)
    output_usd_per_million: Decimal | None = Field(default=None, ge=0)


def _local_url() -> str:
    base = os.environ.get("EVALFORGE_LOCAL_BASE_URL", "http://127.0.0.1:11434/v1")
    parts = urlsplit(base)
    try:
        loopback = ipaddress.ip_address(parts.hostname or "").is_loopback
        port = parts.port
    except ValueError:
        loopback, port = False, None
    if not (
        parts.scheme in {"http", "https"}
        and loopback
        and port
        and parts.path.rstrip("/") == "/v1"
        and not parts.query
        and not parts.fragment
        and parts.username is None
        and parts.password is None
    ):
        raise ValueError("Local endpoint must use a numeric loopback address, port and /v1 path")
    return base.rstrip("/") + "/chat/completions"


def _price(spec: ProviderSpec) -> Price:
    try:
        config = json.loads(os.environ.get("EVALFORGE_PRICING_JSON", "{}"))
        return Price.model_validate(config[f"{spec.provider}/{spec.model}"])
    except (ValueError, TypeError, KeyError, ValidationError):
        raise ValueError(
            "Configure an operator-verified ceiling for this provider and model"
        ) from None


def reserve_cost(spec: ProviderSpec) -> Decimal:
    """Worst-case spend reservation for a generation, including all permitted attempts."""
    if spec.provider == "fixture":
        return Decimal(0)
    if os.environ.get("EVALFORGE_ALLOW_LIVE") != "1":
        raise ValueError("Operator has not enabled live generation")
    if spec.provider == "local":
        _local_url()
        return Decimal(0)
    if not os.environ.get(KEY_VARIABLES[spec.provider], "").strip():
        raise ValueError(f"Missing {KEY_VARIABLES[spec.provider]}")
    return _price(spec).max_attempt_usd * (1 + spec.max_retries)


def _wire(spec: ProviderSpec, prompt: str, system: str) -> tuple[str, dict[str, str], Data]:
    key = os.environ.get(KEY_VARIABLES.get(spec.provider, "EVALFORGE_LOCAL_API_KEY"), "")
    if spec.provider in {"openai", "local"}:
        remote = spec.provider == "openai"
        url = "https://api.openai.com/v1/chat/completions" if remote else _local_url()
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": prompt})
        payload: Data = {
            "model": spec.model,
            "messages": messages,
            "max_completion_tokens" if remote else "max_tokens": spec.max_tokens,
        }
        if spec.temperature is not None:
            payload["temperature"] = spec.temperature
        return url, ({"Authorization": f"Bearer {key}"} if key else {}), payload
    if spec.provider == "anthropic":
        payload = {
            "model": spec.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": spec.max_tokens,
        }
        if system:
            payload["system"] = system
        if spec.temperature is not None:
            payload["temperature"] = spec.temperature
        return (
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": key, "anthropic-version": "2023-06-01"},
            payload,
        )
    options: Data = {"maxOutputTokens": spec.max_tokens}
    if spec.temperature is not None:
        options["temperature"] = spec.temperature
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": options,
    }
    if system:
        payload["systemInstruction"] = {"parts": [{"text": system}]}
    return (
        f"https://generativelanguage.googleapis.com/v1beta/models/{spec.model}:generateContent",
        {"x-goog-api-key": key},
        payload,
    )


def _post(url: str, headers: dict[str, str], payload: Data, timeout: float) -> tuple[int, Any]:
    # Do not inherit proxy settings or follow redirects with credential-bearing requests.
    with (
        httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False) as client,
        client.stream("POST", url, headers=headers, json=payload) as response,
    ):
        if not 200 <= response.status_code < 300:
            return response.status_code, None
        contents = bytearray()
        for chunk in response.iter_bytes():
            if len(contents) + len(chunk) > RESPONSE_LIMIT_BYTES:
                raise ValueError("Oversized provider response")
            contents.extend(chunk)
        return response.status_code, json.loads(contents)


def _token(n: Any) -> int | None:
    return n if type(n) is int and n >= 0 else None


def _read(provider: str, raw: Data) -> Data:
    if provider in {"openai", "local"}:
        choice = raw["choices"][0]
        text = choice["message"]["content"]
        finish = choice["finish_reason"]
        complete = finish == "stop"
        usage = raw.get("usage") or {}
        tin, tout = _token(usage.get("prompt_tokens")), _token(usage.get("completion_tokens"))
    elif provider == "anthropic":
        text = "".join(p["text"] for p in raw["content"] if p["type"] == "text")
        finish = raw["stop_reason"]
        complete = finish in {"end_turn", "stop_sequence"}
        usage = raw.get("usage") or {}
        tin, tout = _token(usage.get("input_tokens")), _token(usage.get("output_tokens"))
    else:
        choices = raw.get("candidates", [])
        if not choices and raw.get("promptFeedback", {}).get("blockReason"):
            choice = {"finishReason": "PROMPT_BLOCKED"}
        else:
            choice = choices[0]
        parts = choice.get("content", {}).get("parts", [])
        text = "".join(p["text"] for p in parts if "text" in p and not p.get("thought"))
        finish = choice["finishReason"]
        complete = finish == "STOP"
        usage = raw.get("usageMetadata") or {}
        tin, tout = _token(usage.get("promptTokenCount")), _token(usage.get("candidatesTokenCount"))
        if tout is not None:
            tout += _token(usage.get("thoughtsTokenCount")) or 0
    if text is None:
        text = ""
    if not isinstance(text, str) or not isinstance(finish, str):
        raise TypeError("Unexpected content or finish reason")
    model_id = raw.get("modelVersion" if provider == "gemini" else "model")
    if model_id is not None and not isinstance(model_id, str):
        raise TypeError("Unexpected model identifier")
    if finish in {
        "content_filter",
        "PROMPT_BLOCKED",
        "SAFETY",
        "BLOCKLIST",
        "PROHIBITED_CONTENT",
        "SPII",
        "RECITATION",
        "refusal",
    }:
        status, error = "error", "provider_blocked"
    elif not complete and finish not in {
        "length",
        "max_tokens",
        "MAX_TOKENS",
        "tool_calls",
        "tool_use",
        "function_call",
    }:
        status, error = "error", "unsupported_finish_reason"
    elif not complete:
        status, error = "invalid", "incomplete_output"
    elif not text.strip():
        status, error = "invalid", "empty_output"
    else:
        status, error = "ok", None
    return {
        "text": text,
        "status": status,
        "error": error,
        "model": model_id,
        "finish_reason": finish,
        "tokens": {"input": tin, "output": tout},
    }


def _estimate_cost(spec: ProviderSpec, counts: Data, attempts: int) -> float | None:
    if spec.provider == "local":
        return 0.0
    # A timed-out attempt may have been charged; success tokens cannot price the whole call.
    if attempts != 1 or any(n is None for n in counts.values()):
        return None
    price = _price(spec)
    if price.input_usd_per_million is None or price.output_usd_per_million is None:
        return None
    numerator = (
        counts["input"] * price.input_usd_per_million
        + counts["output"] * price.output_usd_per_million
    )
    return float(numerator / Decimal(1_000_000))


def generate_prompt(
    spec: ProviderSpec, prompt: str, *, system: str | None = None, fixture_text: str | None = None
) -> Data:
    started = time.monotonic()
    instruction = spec.system if system is None else system
    record: Data = {
        "provider": spec.provider,
        "requested_model": spec.model,
        "model": None,
        "status": "error",
        "text": "",
        "raw": None,
        "error": None,
        "attempts": 0,
        "attempt_errors": [],
        "cost_usd": None,
        "finish_reason": None,
        "tokens": {"input": None, "output": None},
        "timestamp": datetime.now(UTC).isoformat(),
        "generation": spec.model_dump(mode="json") | {"system": instruction},
        "request": {"prompt": prompt, "system": instruction},
    }
    if spec.provider == "fixture":
        if fixture_text is None:
            record["error"] = "missing_fixture"
        else:
            record.update(
                status="ok" if fixture_text.strip() else "invalid",
                error=None if fixture_text.strip() else "empty_output",
                text=fixture_text,
                raw={"text": fixture_text},
                attempts=1,
                model=spec.model,
                cost_usd=0.0,
                finish_reason="fixture",
            )
    else:
        try:
            reserve_cost(spec)
            url, headers, payload = _wire(spec, prompt, instruction)
        except ValueError:
            record["error"] = "provider_configuration"
        if len(prompt.encode()) + len(instruction.encode()) > INPUT_LIMIT_BYTES:
            record["error"] = "input_limit"
        if record["error"] is None:
            for attempt in range(spec.max_retries + 1):
                record["attempts"] = attempt + 1
                try:
                    code, raw = _post(url, headers, payload, spec.timeout_s)
                    if 200 <= code < 300:
                        if not isinstance(raw, dict):
                            raise TypeError("Invalid provider envelope")
                        record["raw"] = raw
                        result = _read(spec.provider, raw)
                        record.update(
                            result, cost_usd=_estimate_cost(spec, result["tokens"], attempt + 1)
                        )
                        break
                    error = f"http_{code}"
                    retry = code in {408, 429, 500, 502, 503, 504}
                except httpx.TimeoutException:
                    error, retry = "timeout", True
                except httpx.TransportError:
                    error, retry = "transport_error", True
                except (
                    ValueError,
                    KeyError,
                    IndexError,
                    TypeError,
                    AttributeError,
                    RecursionError,
                ):
                    error, retry = "malformed_provider_response", False
                record["error"] = error
                record["attempt_errors"].append({"attempt": attempt + 1, "error": error})
                if not retry or attempt == spec.max_retries:
                    break
                time.sleep(min(0.25 * 2**attempt, 2))
    record["latency_ms"] = round((time.monotonic() - started) * 1000, 3)
    return record


def generate(spec: ProviderSpec, task: Task, *, fixture_text: str | None = None) -> Data:
    """Send only the public prompt to the generating model."""
    return generate_prompt(spec, task.prompt, fixture_text=fixture_text)
