import json
from decimal import Decimal

import httpx
import pytest
from pydantic import ValidationError

from app import providers as p

SPEC = p.ProviderSpec(provider="openai", model="text-v1", system="Be precise.")
OPENAI = {
    "model": "text-v1-dated",
    "choices": [{"message": {"content": "17"}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 20, "completion_tokens": 2},
}


@pytest.fixture
def operator(monkeypatch):
    monkeypatch.setenv("EVALFORGE_ALLOW_LIVE", "1")
    pricing = {}
    for name, variable in p.KEY_VARIABLES.items():
        monkeypatch.setenv(variable, "dummy-private-value")
        pricing[f"{name}/text-v1"] = {
            "max_attempt_usd": "0.05",
            "input_usd_per_million": "1",
            "output_usd_per_million": "5",
        }
    monkeypatch.setenv("EVALFORGE_PRICING_JSON", json.dumps(pricing))
    monkeypatch.setattr(p.time, "sleep", lambda _: None)


def intercept(monkeypatch, callback):
    client_type = httpx.Client

    def factory(**kwargs):
        assert kwargs["follow_redirects"] is False
        assert kwargs["trust_env"] is False
        return client_type(transport=httpx.MockTransport(callback), **kwargs)

    monkeypatch.setattr(p.httpx, "Client", factory)


@pytest.mark.parametrize(
    ("provider", "raw", "expected_tokens"),
    [
        ("openai", OPENAI, (20, 2)),
        ("local", OPENAI, (20, 2)),
        (
            "anthropic",
            {
                "model": "text-v1-dated",
                "content": [{"type": "text", "text": "17"}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 20, "output_tokens": 2},
            },
            (20, 2),
        ),
        (
            "gemini",
            {
                "modelVersion": "text-v1-dated",
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": "internal", "thought": True}, {"text": "17"}]
                        },
                        "finishReason": "STOP",
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 20,
                    "candidatesTokenCount": 1,
                    "thoughtsTokenCount": 1,
                },
            },
            (20, 2),
        ),
    ],
)
def test_protocol_shape_and_accounting(operator, monkeypatch, provider, raw, expected_tokens):
    spec = p.ProviderSpec(provider=provider, model="text-v1", temperature=0.2, system="Be precise.")

    def request(req):
        payload = json.loads(req.content)
        if provider in {"openai", "local"}:
            key = "max_completion_tokens" if provider == "openai" else "max_tokens"
            assert payload[key] == 512
            assert payload["messages"] == [
                {"role": "system", "content": "Be precise."},
                {"role": "user", "content": "What is the count?"},
            ]
        elif provider == "gemini":
            assert payload["generationConfig"] == {"maxOutputTokens": 512, "temperature": 0.2}
            assert payload["systemInstruction"]["parts"][0]["text"] == "Be precise."
            assert req.headers["x-goog-api-key"] == "dummy-private-value"
        else:
            assert payload["system"] == "Be precise."
            assert payload["max_tokens"] == 512
            assert req.headers["anthropic-version"] == "2023-06-01"
        return httpx.Response(200, json=raw)

    intercept(monkeypatch, request)
    assert p.reserve_cost(spec) == (Decimal(0) if provider == "local" else Decimal("0.10"))
    rec = p.generate_prompt(spec, "What is the count?")
    assert rec["model"] == "text-v1-dated"
    assert rec["status"] == "ok" and rec["text"] == "17"
    assert tuple(rec["tokens"].values()) == expected_tokens
    assert rec["cost_usd"] == (0 if provider == "local" else pytest.approx(0.000030))
    assert rec["attempts"] == 1 and rec["raw"] == raw
    assert "dummy-private-value" not in json.dumps(rec)


@pytest.mark.parametrize("code,retry", [(401, False), (429, True), (503, True), (302, False)])
def test_error_handling(operator, monkeypatch, code, retry):
    attempts = []

    def request(req):
        attempts.append(req)
        if len(attempts) == 1:
            return httpx.Response(code, text="private error body")
        return httpx.Response(200, json=OPENAI)

    intercept(monkeypatch, request)
    rec = p.generate_prompt(SPEC, "sample")
    assert len(attempts) == (2 if retry else 1)
    assert rec["attempt_errors"][0]["error"] == f"http_{code}"
    assert rec["status"] == ("ok" if retry else "error")
    assert rec["cost_usd"] is None
    assert "private error body" not in json.dumps(rec)


@pytest.mark.parametrize(
    "exc,expected", [(httpx.ReadTimeout, "timeout"), (httpx.ConnectError, "transport_error")]
)
def test_timeout_is_bounded_and_recorded(operator, monkeypatch, exc, expected):
    def request(req):
        raise exc("private network detail")

    intercept(monkeypatch, request)
    rec = p.generate_prompt(SPEC, "sample")
    assert (rec["status"], rec["error"], rec["attempts"]) == ("error", expected, 2)
    assert len(rec["attempt_errors"]) == 2
    assert "private network detail" not in json.dumps(rec)


@pytest.mark.parametrize(
    ("raw", "status", "error"),
    [
        ({}, "error", "malformed_provider_response"),
        (
            {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]},
            "invalid",
            "empty_output",
        ),
        (
            {"choices": [{"message": {"content": "1"}, "finish_reason": "length"}]},
            "invalid",
            "incomplete_output",
        ),
        (
            {"choices": [{"message": {"content": [1]}, "finish_reason": "stop"}]},
            "error",
            "malformed_provider_response",
        ),
    ],
)
def test_empty_truncated_malformed(operator, monkeypatch, raw, status, error):
    intercept(monkeypatch, lambda req: httpx.Response(200, json=raw))
    rec = p.generate_prompt(SPEC, "sample")
    assert (rec["status"], rec["error"], rec["attempts"]) == (status, error, 1)
    assert rec["model"] is None


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/v1",
        "http://127.0.0.1:80/private",
        "http://user:pass@127.0.0.1:80/v1",
        "http://127.0.0.1:80/v1?key=x",
        "file:///v1",
    ],
)
def test_local_endpoint_is_operator_controlled_loopback(operator, monkeypatch, url):
    monkeypatch.setenv("EVALFORGE_LOCAL_BASE_URL", url)
    with pytest.raises(ValueError):
        p.reserve_cost(p.ProviderSpec(provider="local", model="local-model"))


def test_require_approval_credentials_and_price(operator, monkeypatch):
    monkeypatch.delenv("EVALFORGE_ALLOW_LIVE")
    assert p.generate_prompt(SPEC, "x")["attempts"] == 0
    monkeypatch.setenv("EVALFORGE_ALLOW_LIVE", "1")
    monkeypatch.delenv("OPENAI_API_KEY")
    with pytest.raises(ValueError, match="Missing OPENAI_API_KEY"):
        p.reserve_cost(SPEC)
    monkeypatch.setenv("OPENAI_API_KEY", "demo-test-token")
    monkeypatch.setenv("EVALFORGE_PRICING_JSON", '{"openai/text-v1":{"max_attempt_usd":0}}')
    with pytest.raises(ValueError, match="ceiling"):
        p.reserve_cost(SPEC)


@pytest.mark.parametrize(
    "fields",
    [
        {"provider": "fixture", "model": "other"},
        {"provider": "gemini", "model": "models/subpath"},
        {"provider": "anthropic", "model": "abc", "temperature": 1.5},
        {"provider": "openai", "model": "x", "api_key": "bad"},
        {"provider": "local", "model": "x", "max_retries": 4},
        {"provider": "local", "model": "x", "max_tokens": 1000000},
    ],
)
def test_reject_unsupported_config(fields):
    with pytest.raises(ValidationError):
        p.ProviderSpec(**fields)


def test_io_limits(operator, monkeypatch):
    assert p.generate_prompt(SPEC, "x" * p.INPUT_LIMIT_BYTES)["error"] == "input_limit"
    monkeypatch.setattr(p, "RESPONSE_LIMIT_BYTES", 16)
    intercept(monkeypatch, lambda req: httpx.Response(200, json=OPENAI))
    assert p.generate_prompt(SPEC, "x")["error"] == "malformed_provider_response"


def test_fixture_has_no_invented_usage(monkeypatch):
    monkeypatch.delenv("EVALFORGE_ALLOW_LIVE", raising=False)
    spec = p.ProviderSpec(provider="fixture", model="baseline")
    rec = p.generate_prompt(spec, "x", fixture_text="27")
    assert (rec["status"], rec["text"], rec["model"], rec["cost_usd"]) == (
        "ok",
        "27",
        "baseline",
        0,
    )
    assert rec["tokens"] == {"input": None, "output": None}
    assert p.generate_prompt(spec, "x")["error"] == "missing_fixture"
    assert p.generate_prompt(spec, "x", fixture_text=" ")["status"] == "invalid"
