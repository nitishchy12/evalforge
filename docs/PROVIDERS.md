# Generating and judging responses

A development run defaults to the scripted baseline and candidate. Fixture collection reads stored task examples and adds a timestamp and elapsed time. Fixture tokens have no measurement and fixture cost is zero. The judge fixture emits an explicit abstention in both orders. No live network is required for this path.

## Enabling a provider

Live generation is opt-in on the API server. Configure the environment before starting the process, then create an experiment with a request limit and a spending limit. Each paid provider/model combination needs its own entry in the pricing allowlist. Only an operator who has checked the current pricing and authorized the spending limit should enable it.

| Server environment variable | Accepted value |
| --- | --- |
| EVALFORGE_ALLOW_LIVE | Set to 1 to enable non-fixture adapters |
| OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY | Credential for the selected provider |
| EVALFORGE_PRICING_JSON | JSON object keyed by provider/model. Each entry needs a positive max_attempt_usd. Optional input_usd_per_million and output_usd_per_million provide estimated costs when usage is reported. |
| EVALFORGE_LOCAL_BASE_URL | OpenAI-compatible endpoint on a numeric loopback IP with an explicit port and /v1 path. Default http://127.0.0.1:11434/v1 |
| EVALFORGE_LOCAL_API_KEY | Optional credential for the local endpoint |

The application process and local inference server must share a loopback network namespace. Only point the local adapter at a self-hosted, unmetered service. The adapter reserves zero dollars for this path. Configuring a local relay to a paid service invalidates that assumption.

An entry in the pricing JSON has this shape. The names and values below illustrate the format. They are unsuitable for estimating any actual model's price.

```json
{
  "openai/example-model": {
    "max_attempt_usd": "1.00",
    "input_usd_per_million": "1.00",
    "output_usd_per_million": "1.00"
  }
}
```

Choose a conservative per-attempt ceiling covering all prompt, generated, internal reasoning and fixed charges, applicable tiers and rounding. The local adapter layer allows at most 32,768 combined UTF-8 bytes of prompt and system text plus protocol framing, and an output limit up to 4,096 tokens. Verify token accounting against the specific model. Byte counts alone do not establish billable tokens for every tokenizer. Where an enforceable bound cannot be established, leave that model disabled. The application checks operator-supplied bounds. Provider-side billing limits provide a separate control.

The runner reserves the per-attempt ceiling times the allowed number of attempts, for every response. Swapped judging requires two generations. A timeout may incur charges. The runner keeps its reservation and records the failed attempt. A cost estimate from a successful response is available only with suitable rates and counts and a single attempt. Prices, caching, billing identity, model version and token accounting can differ across deployments. Verify the provider invoice before treating an estimate as a charge.

## Protocol differences

| Provider | Text input and generation settings | Observations |
| --- | --- | --- |
| OpenAI | Chat Completions with role messages, max_completion_tokens and optional temperature | choices[0], stop reason, version and usage when supplied |
| Anthropic | Messages with top-level system text, max_tokens and optional temperature up to one | Text blocks only, stop reason and usage |
| Gemini | generateContent with systemInstruction, maxOutputTokens and optional temperature | First candidate's public text, finishReason and modelVersion. Reported thinking tokens are added to candidate tokens when both are available. |
| Local | Chat Completions with max_tokens | The local server determines its model name and supported settings |

Omitted temperature preserves the provider default. Defaults can differ by model. Unsupported settings surface as provider errors. Local and remote adapters transmit the task prompt and configured system text. References, attacks and graders stay out of candidate requests. No tools or output-side instructions run automatically. Include the exact model IDs, settings and generation record when documenting a comparison. HTTP request headers and provider error bodies are excluded from stored records. Successful raw response envelopes and task content are visible locally to anyone with experiment access.

Transient HTTP failures, timeouts and connection failures use bounded exponential backoff. Authentication failures stop immediately. A partial completion from a length limit retains its text and an invalid-output outcome. A provider filter, unsupported termination or malformed response receives an error outcome. An absent returned model version remains missing. Before live use, test one inexpensive development task with the intended model and validate request options and usage fields against current provider documentation. This release exercised local protocol doubles with no paid API calls. [OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create), [Anthropic](https://platform.claude.com/docs/en/api/messages/create), [Gemini](https://ai.google.dev/api/generate-content)

## Judge interpretation

Request a judge through the experiment's judge endpoint in the API docs. Choose a model distinct from both candidates and raise max_tokens sufficiently for a complete JSON assessment. The rubric, reference material, strict schema and anonymous answers travel in one JSON record under a fixed system instruction. The judge has no tool access. Candidate instructions inside response strings have no special privileges. A suitably capable model may still follow them.

The second call reverses the answer order. The validator requires actual response substrings as evidence and checks that criterion scores and preference agree after remapping both orders. It routes malformed output, missing evidence, order dependence, abstention and model-identity conflicts to review. Check the original order records to see each reason. Matching quotes prove that a phrase occurred. Determining whether it supports the judgment still requires interpretation. Names alone cannot detect shared training, dependence between models, or self-identification inside a response. A judge result is advisory and cannot override a deterministic failure.
