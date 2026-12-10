# Experimental offline disciplines

Each demonstration accepts a bounded JSON response and returns criterion outcomes, a
binary pass, and any domain metrics. Run these commands at the repository root after
installing EvalForge:

```bash
python -m app.extensions list
python -m app.extensions audit
python -m app.extensions grade line-delivery '["right","load","right","drop"]'
```

The grade command exits with 0 on success and 1 for a failed submission. The audit
passes only if each of six original fixtures accepts its reference and alternate
and rejects its labeled baseline. The inputs and controls are part of the public
source distribution.

| Fixture | Measurement | Interpretation |
|---|---|---|
| file-draft | Replays observable tool names and arguments against an isolated synthetic inbox | Graded on legal calls and resulting state; extra inspection is accepted |
| work-summary | Checks selection of current, relevant synthetic preference IDs | Stale, duplicate, and unrelated records can be diagnosed separately from omissions |
| queue-code | Computes recall at rank two and reciprocal rank; scores code and source attribution | A correct code can still lack retrieved supporting evidence |
| shelf-totals | Parses the actual CSV string and compares its aggregate rows to expected counts | Row order, quoted fields, and common line endings are accepted |
| line-delivery | Replays bounded deterministic state transitions and computes terminal reward | Correctly delivering by a longer legal route succeeds |
| folder-transcript | Computes unit-cost word edit distance divided by the four reference words | Measures text transcription agreement only; case and whitespace are normalized |

The inputs are synthetic, and the suite has one task per listed domain. Its
results validate grader behavior. It does not estimate model or human performance.
The inbox and delivery environments only manipulate local Python values.
The delivery environment also supports interactive episodes. Call `reset()`
to start fresh and `step(action)` to receive an observation, reward, terminal
flag and time-limit truncation flag. For example:

```python
from app.extensions import DeliveryEnv

env = DeliveryEnv()
env.reset()
for action in ["right", "load", "right", "drop"]:
    observation, reward, terminated, truncated = env.step(action)
assert observation.delivered and reward == 1 and terminated and not truncated
```

The transcript example uses an imported string and provides no acoustic, speaker
or latency measurements. RAG consumes a submitted ranking rather than contacting
a retriever.

## Adding a fixture

Define a grader returning `Observation(checks, metrics)` in `app/extensions.py`.
Choose finite input and computation limits, then register an `Extension` with a
unique ID, candidate-facing prompt and three controls. Include both an alternate
correct representation and an erroneous response that targets the advertised
measurement. Add independent examples in `tests/unit/test_extensions.py`. Re-run
the audit and tests before publishing updated measurements. This registry runs
only shipped Python graders. External provider output enters as data.
