# From a question to a defensible evaluation

Suppose two candidates both identify the correct value in a chart. One reads the plotted series. The other guesses the most common answer in the development set. Exact match records two correct answers and supplies no evidence about their methods. To investigate grounding, create a matched second chart with a different series and the same question. Preserve each chart and its expected value. Score the readings separately, then report consistency across the pair. This design tests a narrower, reproducible hypothesis than a claim about general visual intelligence. [ChartQA](https://github.com/vis-nlp/ChartQA)

## Bind the experiment before generating responses

An evaluation should specify the input, permitted tools, observable output, scoring procedure and unit of comparison. The existing task loader checks the typed record and split membership. Experiments record configuration and benchmark identity. Providers return candidate outputs and usage metadata. A reviewer can inspect a stored response without making a second model call. Distinguish the requested provider alias from any resolved model ID actually returned. [Inspect components](https://inspect.aisi.org.uk/), [HELM methodology](https://arxiv.org/abs/2211.09110)

## Choose evidence for each discipline

| Discipline | Practical evidence | Limit to state in the report |
| --- | --- | --- |
| Terminal and coding | One fixed task can be checked against a correct control, an alternative with identical behavior, and a plausible wrong answer. Executable repairs additionally need the original environment and independent tests. | Predicting program output demonstrates understanding on the case. It does not demonstrate applying a patch in a shell. |
| Expert engineering | Grade recovery after a partial failure with exact invariants over durable state. Include duplicates and a subsequent retry. | A finite trace does not establish correctness for every possible interleaving. |
| Multimodal preference | Preserve the visual input and both answers, vary presentation order, record a tie or abstention, and ask for the image evidence behind a preference. | Structural validity of an evidence field cannot establish that its contents are grounded. |
| Deep research | Preserve source IDs, dated statements, claim-to-source links and the final derived answer. Vary quantities or dates in development controls. | Offline evidence synthesis measures use of supplied material. Demonstrating independent discovery also requires a retrieval environment and observable search events. |

These choices adapt task design principles from [SWE-bench](https://www.swebench.com/), [Multimodal RewardBench](https://github.com/facebookresearch/multimodal_rewardbench), [GAIA](https://arxiv.org/abs/2311.12983) and [BrowseComp](https://openai.com/index/browsecomp/). Those benchmarks have different sampling frames. Their published scores cannot serve as baselines for EvalForge fixtures.

## Keep grading and execution privileges separate

Trusted deterministic grading code can accept a constrained result artifact without interpreting it as shell, Python or instructions. A grader can assess a sequence of proposed actions against a synthetic, bounded state machine. Supporting arbitrary terminal submissions would require a separate disposable executor, resource limits, restricted credentials and an independent verifier outside the candidate's write scope. Network access, cost limits and provider credentials belong to the execution boundary. [Anthropic's browser-use research](https://www.anthropic.com/research/prompt-injection-defenses), [Terminal-Bench](https://www.tbench.ai/)

## Report disagreement, coverage and uncertainty

Keep missing provider responses distinguishable from incorrect answers and abstentions. Include actual denominators. Compute paired comparisons over the same task IDs with the same rubric. Separate deterministic checks from qualitative ratings. If a judge changes its preference after the order is reversed, retain both outcomes. An aggregate over the project's original fixtures describes those fixtures. A claim about other domains needs sampled tasks and independently collected labels from those domains. [Miller on paired comparisons](https://arxiv.org/abs/2411.00640), [Artstein and Poesio on agreement](https://aclanthology.org/J08-4004/)

See the [source registry](source-registry.md) for versions, reuse constraints, model documentation and research on emerging task types.
