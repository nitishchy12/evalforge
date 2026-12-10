# Import previously collected responses

Use this workflow when the two responses already exist, you have permission to store them, and the original prompt exactly matches a registered task. Review the transcript before importing. The input labels and source descriptions are supplied by the operator and remain unverified. A source string is descriptive metadata and is never fetched.

The following example constructs **synthetic** input to illustrate the format. Real inputs should contain the original prompt and response text from each source.

```python
import json
from evalforge import database, load_tasks
from evalforge.imports import get_archive, import_archive

task = next(t for t in load_tasks() if t.id == "math-draw")
batch = {"schema_version": 1, "pairs": [{
    "task_id": task.id, "prompt": task.prompt,
    "A": {"label": "Example X", "source": "synthetic tutorial", "text": "1/10"},
    "B": {"label": "Example Y", "source": "synthetic tutorial", "text": "2/14"},
}]}
engine = database()
archive = import_archive(engine, json.dumps(batch).encode("utf-8"))
print(get_archive(engine, archive["id"])["pairs"][0]["comparison"])
engine.dispose()
```

To import a JSON file, use `uv run python -m evalforge.imports pair.json`. The tool prints the resulting archive as JSON. Store files and reports with appropriate access controls. Imports are all-or-nothing, limited to one MiB and 100 task IDs, and persisted separately from recorded provider runs. Reimporting the same logical JSON with the same dataset and scorer versions returns its existing ID. Human-scored criteria remain pending. Reports retain both candidate texts, labels, sources, evaluations and dataset/verifier hashes. No execution timing, original model settings, token usage or generation costs are inferred.

## Adapter capability preflight

```python
from evalforge.capabilities import CAPABILITIES, require
print(sorted(CAPABILITIES["fixture"]))
require("local", ["text", "loopback_endpoint"])
```

Use `require` before choosing the execution path. It rejects unknown providers and unsupported capabilities. Registry entries describe implemented adapter behavior. Local, OpenAI, Anthropic and Gemini adapters send a text prompt, optional system instruction and temperature parameter, and an output-token limit. They parse usage when the service returns it. Availability and accepted options depend on the selected model, account and endpoint. Fixture replay accepts pre-recorded text. The adapter registry grants no network or spending approval. Tool calling, image upload and streaming are outside these adapters' supported capabilities.
