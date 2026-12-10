# Dataset card

EvalForge 1.0.0 contains 30 English-language tasks authored for this repository. The tasks use invented operational scenarios, small exact calculations and self-contained evidence. No model transcript, customer data or published benchmark item was used as a data record. The owner is Nitish Kumar Choudhary. The authorship workflow used software agents and internal review. External subject-matter adjudication has yet to be performed.

| Category | Development | Held out | Example capability |
|---|---:|---:|---|
| Mathematics | 4 | 2 | Conditioning a probability on the information revealed |
| Software engineering | 4 | 2 | Enumerating the reachable final states of two concurrent workers |
| Instruction following | 4 | 2 | Preserving an access rule under a word-count constraint |
| Logic | 4 | 2 | Producing any valid witness under ordering constraints |
| Evidence analysis | 4 | 2 | Explaining self-selection in a causal comparison |

## Task records

The registry reads the two JSON arrays named in the manifest. A record carries its complete transmitted prompt, request, constraints, expected interpretation, reference and explanation, accepted controls, adversaries, rubric, family, version, split and revision dates. The Pydantic model rejects undisclosed requests or constraints and criterion bases that do not refer to a declared request, constraint or expectation. Fields under `criteria[].check` specify the deterministic comparison. The `critical` flag identifies a violation that can defeat the task even with full credit elsewhere. A semantic anchor describes evidence observable in this particular response. Equal criterion weights within each task avoid an unsupported ordering of the individual requirements.

Thirty-four of 39 criteria support objective checks. Five require a judgment about semantic preservation, conditionality or evidence grounding. The fixture controls for those judgments contain authored expected behavior. A pending semantic control requires a reviewer or judge assessment before anyone can claim that the response satisfied the full rubric.

## Reference verification and control labels

Each record includes a derivation or a witness argument. Tests independently recompute all six mathematics references, the pooled parcel rate and every valid interleaving of the register example. The expression task evaluates every allowed input, and the tag assignment test enumerates every permutation. Other references have been inspected against the facts and compared to their registered alternatives and near misses. Validation of a reference against its own checker alone would be circular.

The reference and alternative for each task count as positive controls for all objective criteria. The probability task also has a decimal within tolerance, bringing the positive count to 61. An adversarial example targets one named criterion. It counts as a false acceptance if that criterion passes, even if a different criterion fails. Semantic-target examples remain in the case report as pending review. The controls reside next to the criteria so a change to the grading contract can be reviewed with its examples.

| Scope | Objective positive controls | Targeted objective negatives | Semantic-target examples |
|---|---:|---:|---:|
| Development | 41 | 23 | 3 |
| Held out | 20 | 10 | 2 |

## Split construction and exposure

Four task families per category were assigned to development and two to held-out before running fixture comparisons. The 30 families cover distinct scenario mechanisms. The registry checks family separation, normalized duplicate prompts and cross-split token-set overlap above 82%. This overlap check is a lexical screen and can miss paraphrases. Shared answer formats such as JSON arrays span families. Split selection and choice of tasks were purposive.

Use development tasks for prompt changes, threshold calibration and judge debugging. Freeze the candidate and evaluator before a final comparison on new families. The included held-out examples, references and tests are inspectable by anyone with this checkout and were inspected during benchmark quality assurance. They serve as reproducibility examples. For a blind decision after inspecting or tuning on this release, create a new version with unexposed families and record when and by whom its answers were accessed. Public release also makes later model-training exposure possible. Task provenance and checksums cannot establish training independence.

## Intended interpretations and limits

The corpus supports small regression studies and evidence inspection. It samples five narrowly defined capabilities in English. Many prompts constrain the form of the answer so correctness can be checked without guessing at a writer's intent. A successful numeric answer leaves the reasoning path unknown. The code task accepts a bounded JSON expression with a finite input domain. It measures rule behavior on that domain. Open-ended implementation, long-horizon tool use, performance under load, multilingual interactions and real-world prevalence of these failure modes require additional data.

A candidate may pass all currently authored controls and still exploit a different limitation. A new suspicious answer should become a labeled development probe after independent review. Preserve the original data and mint a new release when changing labels, rubrics or checks.
