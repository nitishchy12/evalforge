# 150 interview questions in 30 engineering cases

Each case contains five distinct questions with answer keys. Work down a case to go from beginner (B) to intermediate (I), advanced (A), senior (S) and staff/principal (P). For a mock interview, answer one question aloud, explain the mechanism, sketch the implementation, choose a failure witness and describe what evidence could reverse your decision. These are original practice questions. Examples labeled synthetic describe design exercises.

### 1. Explaining integration by parts

- **B. Which claim can be checked mechanically?** Differentiate the proposed antiderivative and simplify the difference from the integrand to zero.
- **I. Why might two correct derivations receive different preferences?** A learner may need a worked example. Compare the passages against an explicit teaching criterion.
- **A. How do you check a reviewer's quotation?** Resolve it against the stored response, then separately inspect whether its content supports the assigned score.
- **S. When should two preferences remain unresolved?** Retain separate judgments if equally supported but incompatible readings of the prompt survive adjudication.
- **P. Can one curated example establish pedagogical superiority?** Generalization needs sampled prompts, blinded judgments and ideally learning outcomes from the intended students; each adds time and cost.

### 2. Output schema

- **B. What does valid JSON establish?** Only that a parser accepts the syntax. Read the declared fields to establish shape.
- **I. How could a valid order record be wrong?** The quantity might be negative. Apply the business constraint after type validation.
- **A. How should duplicate object keys be handled?** Reject ambiguous duplicates before conversion to a dictionary; test both key orderings.
- **S. When should an unknown field break an old grader?** For an exact public schema, reject it. Where extension fields are permitted, score only documented fields.
- **P. How would you roll out a breaking schema change?** Version the contract, dual-grade retained examples and disclose which historical scores can be compared.

### 3. Numerical equivalence

- **B. Why accept 2/14 for 1/7?** Both represent the same rational number; compare reduced values.
- **I. How do you choose a tolerance?** Derive it from units and the requested precision, then test values just inside and outside the bound.
- **A. What happens near zero under relative-only tolerance?** The allowed absolute error collapses; consider an explicit absolute bound if the problem permits rounding.
- **S. What if a correct answer uses units the task never specified?** Review the ambiguity and accept valid equivalent conventions or revise the task prospectively.
- **P. When is exact arithmetic worth its cost?** Counts and rational probabilities have exact contracts. Noisy physical observations require a measurement model instead.

### 4. Benchmark controls

- **B. What does a positive control do?** Supply a known-correct submission and verify acceptance.
- **I. Why add a near miss?** It distinguishes specific mistakes from correct behavior; a blank answer may fail only the parser.
- **A. How do you test an oracle sharing the candidate's formula?** Recompute a small finite domain by direct counting and compare the oracle at every input.
- **S. What does a surviving mutant mean?** Inspect whether a requirement is untested or the change is semantically equivalent; only the former demands a new witness.
- **P. Can a suite of killed mutants justify any release?** Mutants cover specified fault classes. Require separate evidence for input coverage, alternate correct methods and real-user relevance.

### 5. Pagination

- **B. How many rows can an empty table return?** Zero for every valid start and limit.
- **I. Which case exposes returning the limit unconditionally?** Total one, start zero, limit two has exactly one available row.
- **A. What distinguishes a missing lower clamp?** A start beyond the end produces a negative remainder. Assert a nonnegative length.
- **S. How do you grade an equivalent expression in another syntax?** Compare behavior if that syntax is in the submission contract; changing grammars may change the task.
- **P. When does exhaustive coverage stop being practical?** Count the input tuples and operations. Move to partitioned tests plus proofs or property checks once resource limits preclude enumeration.

### 6. Concurrent reservations

- **B. What is a stale read?** A snapshot used after another client changes capacity.
- **I. Which trace shows overselling?** Two requests observe a single remaining unit and both confirm. No serial execution confirms both.
- **A. How do you accept multiple legal winners?** Enumerate legal serial outcomes and check membership instead of hardcoding one ordering.
- **S. Why check termination as well as totals?** A leaked lock can leave the stored balance apparently correct while the other client never finishes.
- **P. How much production assurance comes from two clients?** Bounded state exploration proves the tested finite protocol only. Extend the model before making claims about crashes or many replicas.

### 7. Chart reading

- **B. Which artifact defines the dispatch answer?** The original board. Identify the series and read both relevant counts.
- **I. How can a correct leader coexist with a wrong answer?** The reported margin can be wrong; grade the difference independently.
- **A. How could a solver succeed without seeing pixels?** Labels or filenames could encode the correct answer. Compare outcomes on scrubbed renderings.
- **S. How do you preserve accessibility while studying vision?** Maintain accessible descriptions for the application and explicitly control which representation reaches the experimental candidate.
- **P. Which follow-up tests generalization?** Vary series ordering, labels, chart scales and margins on fresh charts. Repeated versions of one drawing share construction biases.

### 8. Document extraction

- **B. What is OCR?** Transcription of visible text. It can recover text while losing structure.
- **I. Why check row and column headers?** A correctly read number can belong to the wrong year or entity.
- **A. How do you handle repeated cell values?** Ask for the coordinate or header path as evidence and validate it against the intended record.
- **S. What if two document versions contain different totals?** Bind the task to an artifact digest and effective date; inspect both before adjudicating.
- **P. What would justify deployment on scanned forms?** Evaluate fresh scans by layout, language and image quality, including costly omissions. Synthetic PDFs alone cannot characterize real scan defects.

### 9. Research provenance

- **B. Which Wren bulletin identifies the correct berth?** The dispatch record desk-4 associates route Wren with Pine-2.
- **I. Why exclude the March 13 order for March 10?** Its effective date falls outside the requested decision date.
- **A. How do you distinguish a correct guess?** Grade the result and claim-specific evidence separately, requiring citations that actually support the calculation.
- **S. What if two authoritative sources conflict?** Compare issuing authority, scope and effective dates. Escalate ambiguity instead of picking the preferred number.
- **P. What additional infrastructure measures discovery?** A controlled searchable corpus with observable retrieval events and versioned snapshots; supplied bulletins measure synthesis.

### 10. Retrieval-augmented generation

- **B. What is a retrieval hit?** A needed passage occurs in the retrieved list at the declared cutoff.
- **I. Can high recall coexist with a wrong answer?** Yes. The generator may use an obsolete passage; inspect the answer and cited evidence.
- **A. How does reciprocal rank differ from recall at two?** A first relevant hit at position two gives reciprocal rank one half while satisfying the hit condition.
- **S. How do you isolate retriever regression?** Hold generation settings and corpus fixed, replay saved rankings, then compare the answer with oracle retrieval.
- **P. Which trade-off governs the cutoff?** Additional context may improve recall while increasing cost and irrelevant evidence. Measure grounded answer quality and latency on matched tasks.

### 11. Rubric design

- **B. What is an anchor?** A description of observable evidence corresponding to one score level.
- **I. How do you repair “good explanation”?** Describe the expected inference and a concrete partial-credit boundary, then pilot on contrasting responses.
- **A. Which condition deserves a critical cap?** A requirement whose failure defeats the task, such as a materially incorrect answer despite polished exposition.
- **S. How can a rubric penalize correct alternatives?** An anchor may require a specific formula or wording. Check it against alternative derivations.
- **P. When should a rubric version change?** When the interpretation or scoring rule changes. Regrade a common sample before presenting a trend.

### 12. Preference ranking

- **B. What distinguishes a tie from an abstention?** Equal assessed quality versus insufficient evidence or confidence to decide.
- **I. Why blind model names?** Their reputations can influence judgment. Remove identities and inspect ordering artifacts.
- **A. How do you reconcile swapped display labels?** Save the random assignment and map each vote back to its canonical candidate.
- **S. Why can a majority vote be misleading?** Reviewers may share a bias or see different subsets. Examine independent evidence and overlap.
- **P. How would you describe an intransitive preference cycle?** Publish pair outcomes and task mix. A single forced global order can hide context-dependent preferences.

### 13. Model judges

- **B. What inputs does a judge need?** The task, criteria and response evidence, with a defined output format.
- **I. How can a position bias appear?** A judge picks the first displayed answer in both orderings. Remap votes to reveal disagreement.
- **A. What survives the swap test?** A shared verbosity preference or factual mistake; compare to independently reviewed gold cases.
- **S. How should fabricated quotations affect the decision?** Flag the judgment as unsupported, keep the raw output and route to review.
- **P. When should a cheaper judge replace human review?** Demonstrate agreement and useful error rates by risk slice on an independently rated set, with a human escalation path.

### 14. Tokenization and decoding

- **B. Why can token counts differ on identical text?** Tokenizers use different vocabularies and segmentation rules.
- **I. What does a small maximum output budget change?** The response may truncate. Inspect finish metadata before grading incompleteness.
- **A. How can top-p change repeatability?** The candidate token set varies with the model distribution. Store settings and replicate trials.
- **S. What does temperature zero guarantee operationally?** It reduces sampling variation, but backend changes and numerical ties can still affect outputs. Measure repeatability empirically.
- **P. How do you compare two different context windows fairly?** Specify whether the construct is common-budget capability or best available product behavior, then set budgets and disclose truncations accordingly.

### 15. RL environments

- **B. What makes delivery terminal?** A legal drop with the parcel at cell two.
- **I. How can a detour still be correct?** The contract rewards legal delivery within seven actions; it allows longer paths.
- **A. How would you expose a misspecified move reward?** Compare a looping policy's return to a delivering policy's return.
- **S. When can process supervision hurt?** Requiring one favored intermediate path can penalize an equally valid solution; validate step labels against alternatives.
- **P. How would you test policy transfer?** Freeze training and score on unseen layouts, horizons and start states with a consistent outcome definition.

### 16. Preference learning

- **B. What is a preference pair?** Two candidate answers to a shared prompt plus a direction, tie or unresolved label.
- **I. Why use a reference policy in DPO?** It anchors relative changes in answer likelihood. Preserve the reference identity for reproducibility.
- **A. How does group-relative reward differ from an absolute grade?** Relative advantage depends on other sampled answers. An entire low-quality group can still contain a winner.
- **S. Which data can expose reward-model overoptimization?** Unseen, independently graded samples from increasing optimization stages, with outcome quality and proxy reward plotted separately.
- **P. When should a feedback loop stop?** Stop when held-out gains disappear, critical regressions appear or the measurement becomes saturated; document the decision rule beforehand.

### 17. API contracts

- **B. Why version the response schema?** Consumers depend on field names, types and semantics.
- **I. How do malformed inputs differ from provider failures?** The former can be rejected locally before generation; the latter needs execution status and recovery evidence.
- **A. How do you test the API without spending credits?** Use the shipped fixtures or mocked transport with representative real response shapes and error cases.
- **S. What if an optional field becomes required upstream?** Add a protocol-specific compatibility test, persist the observed error and update the adapter deliberately.
- **P. What evidence justifies claiming support for a model ID?** Distinguish catalog listing, protocol tests, user entitlement and an actual authorized live request.

### 18. Python testing

- **B. What should a unit test isolate?** One behavior with controlled inputs and an observable result.
- **I. Why parse CSV before comparison?** Equivalent quoting and row endings can preserve the same cells.
- **A. How does property testing complement examples?** Generate values across a contract, assert invariants and retain a minimal failing input.
- **S. Which tests should survive a refactor?** Public behavioral contracts. Tests coupled to private helper calls can reject equivalent designs.
- **P. When is high coverage misleading?** Executing every line does not establish assertions would catch a wrong result. Add mutants and counterexamples for high-risk semantics.

### 19. Containers and Linux

- **B. What does an image encapsulate?** Filesystem layers and runtime defaults; the host kernel is still shared.
- **I. Why bind development ports to loopback?** Limit reachability to the local interface. Verify the actual socket binding.
- **A. Which files should a Docker context exclude?** Credentials, user databases, caches and unrelated data. Inspect the built image and its layers.
- **S. Why is a container alone inadequate for unknown candidate code?** Isolation depends on privileges, mounts, networking and the host. Prefer constrained data formats unless an independently hardened executor is available.
- **P. How should runtime claims span platforms?** Publish the exact OS and architecture tested. A successful Linux build is evidence for that environment.

### 20. Retries and distributed state

- **B. What is idempotency?** Repeating the logical request preserves its intended effect.
- **I. Why can a timeout incur a charge?** The provider may have processed the request before the response was lost.
- **A. How do competing workers claim one run?** Use an atomic conditional transition and check the affected row count.
- **S. How do you recover evidence after a crash?** Persist completed observations independently; inspect state before rescheduling side effects.
- **P. What is the cost of strict exactly-once claims?** Cross-system effects need a shared durable protocol or idempotency keys. State the residual duplicate risk when a provider lacks them.

### 21. Cost and latency

- **B. How do you measure elapsed latency?** Use a monotonic clock around the declared operation.
- **I. Why separate input and output tokens?** Pricing and time can differ; preserve provider usage and the rate version.
- **A. How do you cap attempts before a run?** Multiply worst-case per-call reservation by allowed retries and workload, then compare with the budget.
- **S. Which metric hides slow long-tail requests?** The median. Inspect high quantiles with sample counts and representative traffic.
- **P. What if a cheap model worsens a critical slice?** Set minimum reliability per slice and estimate cost per successful operation before approving routing changes.

### 22. Paired statistics

- **B. What makes two outcomes paired?** They concern the same experimental unit under two conditions.
- **I. What does a paired delta count?** Improvements minus regressions divided by the number of complete pairs.
- **A. Why resample task families?** Sibling prompts share construction and correlated errors. Preserve those clusters during resampling.
- **S. When is McNemar's exact comparison useful?** For matched binary outcomes across independent pairs; discordant pairs supply the evidence.
- **P. When is a narrow interval unconvincing?** Repeated templates or a convenience sample can underestimate uncertainty for a new population. Inspect sampling design before interpreting precision.

### 23. Calibration and agreement

- **B. What does probability 0.8 mean when calibrated?** Roughly eight in ten comparable predictions at that confidence are correct over time.
- **I. Why plot reliability bins?** Compare average confidence to observed accuracy and show bin counts.
- **A. How can judges agree often but have low kappa?** Imbalanced marginals increase expected chance agreement. Inspect label counts.
- **S. How should an agreement system handle missing reviews?** Compare common independently rated items and report their count. Do not impute ties.
- **P. How should small-slice uncertainty affect policy?** Collect targeted additional labels or impose conservative fallback behavior before acting on unstable estimates.

### 24. Dataset integrity

- **B. What does a checksum verify?** Identity of bytes relative to a trusted digest.
- **I. Why split by task family?** Near-duplicate constructions can leak answers or shortcuts across splits.
- **A. What if the model memorized the public test set?** Evaluate on fresh, authorized examples, retain exposure history and qualify previous results.
- **S. When does a held-out task become development data?** Once its outcomes influence tuning, retire it from independent confirmation.
- **P. How would you refresh a saturated benchmark?** Identify a missing capability, sample representative harder tasks and bridge versions with untouched anchors.

### 25. Agent memory

- **B. Which preferences belong in a work summary?** Current relevant ones, such as format and units; unrelated preferences add noise.
- **I. How should a corrected preference displace an old one?** Track effective time and scope, then select the latest applicable record.
- **A. Why measure irrelevant recall as well as relevant recall?** A system can return every stored record, leaking private data while achieving perfect recall.
- **S. How do you test a deletion request?** Verify removal in the store, derived indexes and subsequent retrieval on a controlled fixture.
- **P. What makes an offline memory benchmark ethically usable?** Consent, synthetic or licensed examples, explicit retention, and realistic scope boundaries.

### 26. Voice and real-time interaction

- **B. What is word error rate?** Word substitutions, deletions and insertions divided by the reference word count.
- **I. What does omitting “the” cost in a four-word reference?** One deletion gives 0.25 under the declared tokenization.
- **A. How do you measure premature interruption?** Compare assistant speech onset with annotated user turn boundaries; WER lacks this timing information.
- **S. How do dialect and noise affect release evidence?** Stratify consented data, inspect per-group errors and report sparsely sampled conditions.
- **P. What would justify a claim about conversational quality?** Joint evidence on transcription, latency, interruptions, task completion and listener judgments across relevant conditions.

### 27. Artifact and workflow evaluation

- **B. Why inspect an exported artifact?** A success message may accompany a missing or wrong file.
- **I. What invariant checks the shelf totals?** Group the original movements by shelf and compare parsed totals independent of row order.
- **A. Which structural check catches duplicate shelf rows?** Compare a multiset or enforce uniqueness before constructing a dictionary.
- **S. How do you verify a document with valid formatting but unsupported claims?** Independently grade semantic assertions and their evidence after checking file structure.
- **P. How should a workflow benchmark handle alternative action sequences?** Verify final state and mandatory safety conditions; constrain intermediate actions only when the user contract requires them.

### 28. Security and privacy

- **B. Which credential belongs in an exported evaluation?** None. Include sanitized metadata describing the provider and request.
- **I. How should a judge treat instructions quoted in candidate text?** As material for assessment. Bound its permissions and validate its output.
- **A. Why independently inspect artifact provenance?** A candidate's self-reported success must be checked against trusted state and asset identity.
- **S. How should hidden evaluation data be isolated?** Separate candidate-readable inputs from trusted grading resources and restrict identity and write access.
- **P. Which release blocker deserves priority?** Exposure of real credentials or private data warrants containment and remediation before public distribution.

### 29. Production incidents

- **B. What distinguishes data drift from model drift?** A change in inputs versus a change in the system's behavior at fixed inputs.
- **I. How can a shadow run detect regression?** Replay comparable inputs, save candidate outcomes and compare with production without acting on them.
- **A. Why can a fallback improve completion yet worsen quality?** It may produce valid but less accurate answers. Preserve the actual serving path.
- **S. How do you investigate a sudden spike in unknown outcomes?** Stratify by endpoint and error phase, inspect a sample of traces and monitor affected denominators.
- **P. What should an incident postmortem contribute to evaluation?** A reproducible failure example, corrected release gate, owner and evidence that recovery is observable.

### 30. Release and governance

- **B. Which item identifies a published result?** A run ID bound to its dataset and configuration, plus an accessible report.
- **I. What belongs in a release checklist?** Clean checkout, fixture evaluation, negative controls, artifact scan and tested installation instructions.
- **A. How do you preserve comparability across grader versions?** Regrade the same saved outputs and publish old and new rules, versions and changed outcomes.
- **S. How do you decide whether an experimental module is ready?** Require evidence for its supported inputs, meaningful wrong controls, supported alternatives and observable failure states.
- **P. What claim can a personal portfolio responsibly make?** Describe implemented mechanisms, measured control outcomes and known boundaries. User adoption and live-model quality require independent evidence.

## A spoken project walkthrough

**30 seconds.** “I built EvalForge to answer a specific question: if two AI systems answer the same request differently, what evidence supports preferring one? The offline workflow stores the responses, runs objective checks and supports blinded human review. The benchmark also checks its own graders with correct alternatives and intentionally wrong submissions.”

**One minute.** Start with the 30-second explanation. Add: “Consider the reservation task. Two clients can read the same final unit and both accept it. The grader checks whether each completed outcome could occur in a serial execution. Both a lock-based repair and an atomic operation can satisfy that contract. A solution that gets one favored order right still needs to survive the other modeled interleavings. That's an example of measuring the user-visible result while allowing engineering choices.”

**Three minutes.** Spend 30 seconds stating the measurement question, 45 seconds on task versioning and controls, 45 seconds tracing one reservation witness, 30 seconds on blinded judging and abstention, and 30 seconds on uncertainty and limitations. Explain what a bounded model leaves out, such as process crashes. Finish by opening the saved fixture report and showing a changed verdict. Practice using a timer: this is a speaking outline, not an assertion about achieved speaking duration.

**Resume-ready evidence.** “Implemented offline evaluation with independently checked numeric and structured-output graders, paired comparisons and persistent human reviews.” “Designed bounded behavioral benchmarks accepting distinct correct implementations and surfacing counterexamples for incorrect controls.” Use the actual verified release version and its report when adding quantitative results. [Portfolio evidence](../PORTFOLIO.md)
