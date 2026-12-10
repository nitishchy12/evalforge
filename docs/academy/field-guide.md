# Evaluation engineering field guide

Beginner readers can start with A, C and E. Intermediate readers should complete B, D and F. Advanced readers can work through G, H and I; staff-level practice starts with the release decision in J and the measurement design in K. The [scenarios](interviews.md) span all five interview levels. Each exercise below ends with a diagnostic question suitable for an interview.

## A. From text to an observable answer

A tokenizer turns text into a sequence of integers. Embeddings turn those integers into learned vectors. A transformer builds contextual representations by assigning attention weights to positions; one attention head computes a weighted sum of values using similarities between queries and keys. Position information distinguishes otherwise identical tokens in different locations. An autoregressive decoder samples successive tokens conditional on the prefix. For logits z and positive temperature T, the next-token probabilities are proportional to exp(z/T). Top-k keeps a bounded number of candidates; top-p keeps enough candidates to cover a chosen probability mass.

Pretraining learns regularities from a corpus. Supervised instruction tuning uses example requests and target responses. Inference runs a fixed model; quantization approximates its weights or activations with lower precision. Different decoding settings, context truncation, preprocessing of images and quantization can all change a measured result. Save the requested configuration and reported model version. An incorrect, confident factual statement is a grounding failure; calibrated probabilities require observed correctness over comparable examples.

**Exercise.** Inspect a response with valid JSON but an incorrect numeric field. Mark the structure check separately from the value check. For a hypothetical context overflow, inspect rendered input length, truncation policy and output budget before attributing an omission to domain reasoning. Which recorded inputs would let another engineer reproduce the prompt exactly? [Structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Calibration](https://arxiv.org/abs/1706.04599)

## B. Rewards, preferences and generalization

An environment has a state, exposes an observation, accepts an action and issues a reward. A policy chooses actions from available observations. An episode terminates when success, failure or a budget condition is reached. The value of a policy at a state is its expected future discounted return. In the line-delivery fixture the observable state can be summarized as position, possession and delivery status. A successful path is `right → load → right → drop`. The terminal reward is one. Rewarding each move would favor walking back and forth and change the behavior being optimized.

RLHF uses human feedback; RLAIF uses AI-generated feedback. A reward model estimates preferences from comparisons. PPO adjusts a policy using a clipped update objective. DPO uses preference pairs and a reference policy to optimize relative response likelihoods. GRPO uses rewards relative to a sampled group for the same prompt. An outcome reward assesses the final result. Process supervision assesses intermediate decisions. These are alternative training approaches; an offline evaluation in EvalForge performs zero weight updates.

**Exercise.** Compare a successful detour with the shortest successful path. Both deserve the outcome reward under the published contract. Add a separate step-count metric if efficiency matters. Debug the action legality, terminal state and reward separately. How would you test whether tuning for this reward transfers to unseen layouts? [InstructGPT](https://arxiv.org/abs/2203.02155) · [Reward overoptimization](https://arxiv.org/abs/2210.10760)

## C. Define the construct

An evaluation objective names the capability, population and decision. Construct validity asks whether the evidence measures that intended capability. Reliability asks whether repeated measurements agree under stated conditions. A golden dataset contains reviewed examples. A reference answer gives one defensible answer, while the acceptable-answer set can be wider. A pointwise rubric rates one output against anchors; a pairwise preference compares two answers to each other. Multi-candidate rankings need common prompts, balanced pairing and a stated treatment of ties.

**Exercise.** In the calculus case, differentiate the antiderivative to settle correctness, then ask a reviewer which passage helps a frustrated learner apply the formula. Using response length to represent helpfulness confounds style with teaching quality. Inspect explicit requests, constraints, implied intent and anchor wording. A stable offline score on familiar tasks can coexist with regressions on a new user population. What fresh sample would justify deployment? [Course case](../COURSE_CASE_STUDY.md) · [Measurement methodology](../METHODOLOGY.md)

## D. Make the grader earn trust

A specification names inputs, supported representations, observables and failure conditions. Derive an oracle independently. For a page length, enumerate indices from zero through total minus one and count those in the requested half-open interval. This gives independent evidence for a reference based on min and max. Reject the starter on an empty collection and a near miss when start exceeds total. Accept an algebraically different expression covering the same finite domain.

For a conceptual translation to Go, a counting loop over eligible indices suffices. In Python the same oracle is `sum(start <= i < start + limit for i in range(total))`. The lab accepts its documented expression grammar; these counting loops explain the oracle, not the submission format. Record environment and toolchain versions for any actual cross-language benchmark. For n sampled solutions with c successes and k ≤ n, estimated pass@k is 1 − choose(n−c,k)/choose(n,k). Task difficulty depends on the sampled candidates and their budgets.

**Exercise.** Run `python -m app.cli labs audit`. Find a passing alternative and a failing mutant for the same requirement. Compare the counterexample with a hand calculation. Which input region could be entirely missing if you tested only the reference and one happy path? [HumanEval](https://arxiv.org/abs/2107.03374)

## E. Check what the candidate could perceive

Grounding connects a claim to a specific image region, document span, audio segment or video interval. OCR recovers text; chart interpretation additionally needs series identification, units and scale. A spatial relation can change when a page is cropped or rotated. Preserve the artifact and the actual representation delivered. For the original dispatch chart, identify the winning depot, the runner-up and the difference in crate counts. A response can identify the winner and still misread the margin.

**Exercise.** Compare the correct chart preference with its margin mutant. For a follow-up study, hide identifying filenames, randomize output order and create another chart with the same labels but a different winner. Inspect alternate text, contrast, resolution and the possibility that text metadata gives away the answer. What would count as an image-independent shortcut? [MathVista](https://mathvista.github.io/) · [Multimodal RewardBench](https://github.com/facebookresearch/multimodal_rewardbench)

## F. Verify a chain of evidence

Write a claim graph before writing the answer. For route Wren the dispatch desk identifies a berth, a license sets its base capacity, and a dated works order reduces it. On March 10 the active reduction is eight against a licensed 36, giving 28. A later official restoration is reliable but inapplicable on that date. An earlier shopkeeper estimate has the wrong authority. Capture the source identity, publication date, effective interval, entity and units.

**Exercise.** Check the arithmetic without consulting any candidate answer. Then test a correct number with no citations, and the correct source IDs paired with the wrong number. Inspect evidence completeness separately from synthesis. Offline fixtures can establish the reasoning chain; measuring independent discovery needs a retrieval log and a defined corpus or web snapshot. Which source changes your conclusion on March 13? [BrowseComp](https://openai.com/index/browsecomp/) · [GAIA](https://arxiv.org/abs/2311.12983)

## G. Observe agents through state

A tool loop takes an observation, selects an allowed operation, receives a result and either continues or terminates. A trajectory records that public interaction. Retrieval-augmented generation (RAG) inserts retrieved evidence into the model context. Memory carries selected information across sessions. Both need explicit scope and expiry. As plans grow longer, retries, tool errors and stale state compound. Multiple workers also require exclusive claims or idempotent mutations.

**Exercise.** Replay a file operation on draft P9 using the extension grader. The final filed set shows whether the goal was reached; validating each call detects a second, invalid filing attempt. Capture task ID, caller, accepted action, response and resulting state. Do not infer private reasoning from the sequence. Which failures could an unobserved network retry introduce? [BrowserGym](https://github.com/ServiceNow/BrowserGym) · [Agent evaluation research](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

## H. Define who may change the evidence

A false positive rewards an incorrect answer. A false negative rejects a correct one. Protect the oracle and reviewer evidence from candidate writes. In a production design, privileges for submitting output should be narrower than privileges for installing graders. Validate sizes and schemas before parsing. Store credentials outside artifacts, restrict exports and treat retrieved instructions as untrusted data. A constrained interpreter limits the supported behaviors and reduces the need for host execution.

**Exercise.** Feed a syntactically valid chart answer with a wrong margin. The grader should reject it and identify the affected claim. Then try the allowed lowercase spelling from the alternative control. Check that the two cases have different verdicts. Investigate unjustified invariants, overly permissive normalization, reviewer prompt boundaries and sensitive fields in logs. What additional evidence is needed before trusting a new artifact parser? [Security model](../SECURITY.md) · [Browser-use research](https://www.anthropic.com/research/prompt-injection-defenses)

## I. Quantify the unit of uncertainty

Variance summarizes squared deviations from the mean; its square root expresses dispersion in the original units. Neither is automatically an uncertainty interval for the mean. Repeated trials of one question measure variation on that question; repeated closely related questions can still share the same failure. Pair models on the same items and resample the experimental units that could reasonably vary independently. Pearson correlation measures linear association, while agreement asks whether reviewers assign the same label. Two judges can rank all answers identically and systematically disagree on their scores.

**Exercise.** Run the standard-library [paired comparison](paired_demo.py). Predict why the rate difference is zero while four labels changed. Look at the two-family contrast before interpreting an interval. Examine missingness, sample selection, sample size, seed and the number of comparisons made. How would exploratory analysis across 100 subgroups change your confidence in the strongest apparent gain? [Paired inference](https://arxiv.org/abs/2411.00640) · [Agreement](https://aclanthology.org/J08-4004/)

## J. Turn an experiment into a release decision

Measure the full user operation, including routing, fallbacks, retries and formatting. Record completion rate, tail latency, truncation, token usage and billed cost when available. Separate time to first visible token from total response time for streaming. A shadow deployment observes real inputs without exposing candidate outputs to users. A canary serves a small eligible cohort. A randomized A/B comparison needs stable assignment and outcome definitions.

**Exercise.** A synthetic change reduces median response cost, but times out more often on long prompts. Compare paired task results by length bucket, inspect retry and fallback provenance, and record a rollout stop rule. Validate the rate denominator and distinguish missing usage from zero cost. When would a smaller canary offer too little evidence to detect a rare critical error? [Provider guide](../PROVIDERS.md) · [Eval methodology](../METHODOLOGY.md)

## K. Add a domain through its observations

| Domain | Concrete observation | Counterexample to test |
| --- | --- | --- |
| Memory | Selected IDs and their timestamps | Old formatting instruction overrides the newer preference. |
| Voice | Aligned reference and hypothesis words; for live turn-taking, separate audio timestamps | Word-perfect transcript interrupts the speaker. |
| Computer use | App state after a UI action | A visible success toast appears while the saved record remains unchanged. |
| RAG | Ranked passages, answer and cited passage | Correct answer accompanied by a stale source. |
| Artifact generation | Parsed row contents and schema | Plausible CSV header hides an incorrect group total. |
| Scientific reasoning | Prediction, units, uncertainty and an independent calculation | Correct magnitude with a dimensionally inconsistent unit. |
| Workflow automation | Authorized final state and observable action sequence | Two workers each complete the same non-idempotent operation. |
| Long-horizon RL | Initial state, bounded episode, actions and reward | Repeating rewarded intermediate steps prevents terminal delivery. |
| Distribution shift | Stratified outcomes on a newly sampled cohort | A global average hides a collapse for one language. |

**Exercise.** Compare retrieval at rank two, answer accuracy and grounding on the queue-code extension. Then describe the additional observations needed to evaluate a voice assistant's barge-in behavior. Transcript word error rate alone cannot locate overlapping speech. Which domain would require separate permission or specialist review to collect its inputs? [Extension guide](../extensions.md) · [Source registry](../research/source-registry.md)
