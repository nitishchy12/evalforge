# Offline release engineering review

Reviewed 2026-12-10 on Linux with CPython 3.12.13. This review covered the SDK
round trip, packaged assets, control outcomes, representative grader boundaries,
and the interactive delivery environment. The reviewer also contributed the
foundational labs and extensions, so tests of those modules are author
verification. The core SDK, packaging and HTTP integration were reviewed by a
different contributor from their implementer.

| Severity | File | Finding, impact, and verification |
|---|---|---|
| Medium, addressed | `app/extensions.py` | The delivery exercise initially required a complete action list, preventing an agent from observing intermediate states. Added `DeliveryEnv.reset()` and `step()`, reused by batch grading. Tests cover successful termination, seven-step truncation, resetting, invalid moves preserving state, and rejection of moves after either ending. |
| Scope limit | `benchmarks/labs/dispatch.svg` | Accessible labels contain data from the chart. The result measures grounding on the supplied asset and cannot support a vision-only claim. Verified the margin independently from bar geometry and documented the limitation in the lab card. |
| Scope limit | `app/labs.py` | Grading citation IDs establishes agreement with the sourced answer, not how a system found it. A correct capacity with a future works order passes the number check and fails the restriction check. |
| Scope limit | `pyproject.toml` | The wheel distributes the SDK, server, CLI and benchmark assets. The dashboard and documentation are operated from a checkout. Wheel validation therefore exercised the components actually installed. |
| Operational | `uv.lock` | A first installation required dependency download on this machine. Once installed, local scoring and the SDK evaluation used only local fixtures and SQLite. Cache availability affects offline installation separately from evaluation. |

## Verification

Built a fresh wheel with `uv build --offline --wheel`, installed it in an empty
temporary virtual environment, changed outside the checkout, removed
`PYTHONPATH` and ran Python in isolated mode. The installed module found all
four lab prompts and both referenced assets under site-packages. Its 17
foundational controls and 18 experimental controls produced their expected
outcomes. After installing the locked runtime dependencies in the same fresh
environment, `evalforge.load_tasks()` returned 30 tasks. Calling the public
create/execute/report SDK with one offline task produced two recorded
candidate rows in SQLite.

The following targeted command passed 67 tests at review time:

```bash
uv run pytest -q tests/unit/test_extensions.py tests/unit/test_labs.py \
  tests/integration/test_public_sdk.py tests/adversarial tests/property
```

The API client emitted a Starlette/httpx deprecation warning. No paid provider
calls were made. This sample does not establish platform-wide security or
statistical generalization. The two code-like submissions use finite grammars
with fixed input sizes, and the tool lab replays submitted calls solely against
local in-memory state. The plugin registry is for trusted application code,
which runs with the host Python process's permissions.
