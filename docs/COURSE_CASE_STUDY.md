# Course case study — explaining integration by parts

The project owner supplied this comparison for the course *How Evals Improve AI Models*. The course emphasizes applying consistent criteria and citing response evidence. The public source of the two historical responses is example 5 in OpenAI Progress. The original course page describes its learning objectives. The preference rationale below comes from the project brief. [Handshake course](https://joinhandshake.com/learn/how-evals-improve-ai-models-b23f255c/), [OpenAI Progress, prompt 5](https://progress.openai.com/?prompt=5)

> Ugh I hate math, integration by parts doesn't make any sense

Nitish Kumar Choudhary identifies this as his Handshake AI Skills Studio project *Evidence-Based LLM Evaluation: GPT-4 vs GPT-5*. He reports publishing the project on Handshake Showcase and earning the AI Project Builder badge. Those details are the author's account. The response evidence below was checked against OpenAI's public page on 10 December 2026.

| Year on page | Model label on page | What the published response does |
| --- | --- | --- |
| 2018 | GPT-1 | Continues a fictional conversation. |
| 2019 | GPT-2 | Comments on calculations and asks for examples. |
| 2021 | text-davinci-001 | Encourages practice while leaving the method unexplained. |
| 2023 | gpt-4-0314 | Derives the formula, lists five steps, and invites the learner to supply an example. |
| 2025 | gpt-5 | Derives the same formula and demonstrates its use with the integral of x times exp(x). |

Response A is the 2023 example. Response B is the 2025 example. The original comparison considers mathematical accuracy, clarity, suitability for a frustrated learner and practical usefulness.

## Existing evaluation supplied by the project owner

> I prefer Response B because it addresses the learner's confusion rather than treating the prompt as a request for a formal mathematical explanation. Response A correctly derives integration by parts from the product rule and outlines five procedural steps, but asks the learner to provide an example instead of demonstrating the technique. Response B explains why choosing u = x reduces the derivative to 1 and works through the integral of xe^x to obtain the correct result, xe^x - e^x + C. This example demonstrates the actual purpose of integration by parts: transforming a difficult integral into a simpler one, which is particularly useful for someone already frustrated with mathematics. I would improve Response A by including a worked example immediately after the derivation so the learner can connect the formula with its practical application.

Differentiating the proposed antiderivative gives e^x + xe^x − e^x = xe^x. The accuracy check supports the mathematics. Deciding how well the example helps a frustrated learner requires a judgment about the explanation. This historical comparison is excluded from both benchmark splits and contributes zero observations to experiment metrics.

OpenAI published these examples. EvalForge's owner assessed two displayed responses and did not train or independently execute the historical models. The curated page ends with gpt-5. A new run against a current provider belongs in a separate experiment with its own model ID, inputs and timestamp.

The following independent check returned zero with SymPy 1.12. SymPy is optional and is only needed to reproduce this check.

```python
from sympy import diff, exp, simplify, symbols

x, C = symbols("x C")
assert simplify(diff(x * exp(x) - exp(x) + C, x) - x * exp(x)) == 0
```
