# Using a run to design the next experiment

The two configurations in this demonstration are scripted response profiles. Their observed differences exercise the feedback workflow. They are unsuitable for claims about a trained model.

## A development failure worth isolating

In `instruction-dispatch`, the source says that the return number is absent and specifies the fallback string `pending`. The baseline returned `{"channel":"radio","callback":"pending"}`. The candidate returned `{"channel":"radio","callback":"555"}`. Both satisfy the object-shape check, and both preserve the source channel. Only the candidate fails the callback criterion. Adding more strict JSON-format examples alone would leave this failure unaddressed. [Development evidence](../reports/development/experiment.json)

A focused demonstration for supervised fine-tuning could pair a *new* incomplete dispatch record with the specified missing-value fallback. A contrastive training pair could use two schema-valid responses that differ only in whether they invent the missing field. A verifiable reward could check the field value independently of shape. These are proposed training examples. The repository performs no weight update.

A real prompt experiment could add a system instruction to use the specified fallback wherever the record lacks a field. Hold the model version, sampling settings, prompt and task-specific rubric fixed across the two sides. Freeze the change on development data, then collect both configurations on **fresh, restricted task families**. Check whether the intervention also incorrectly substitutes the fallback when a value is present. The public release and its authored controls are already exposed.

## Reading the fixture comparison

The candidate passed three development tasks that the baseline failed, including conditional probability. The baseline answered `1/10` on `math-draw`; the candidate answered `2/14`. Conditioning on at least one tin disc leaves seven equally likely pairs and one all-tin pair. The candidate's fraction is equivalent to the reference. The same candidate regressed on four other tasks. Both profiles passed the objective checks on 15 of 20 tasks.

The held-out fixture exercise produced two gains, three regressions and four unchanged binary outcomes among nine comparable tasks. On `math-cutoff`, the candidate answered five. Counting the pulse at the exclusive upper endpoint would produce that value. On `math-concentration`, it reported a proportion of 0.175 where the prompt requested the percentage number 17.5. Either case can motivate a development probe for the next benchmark version. Reusing these exact tasks after targeted changes would measure retest performance. [Held-out evidence](../reports/heldout/experiment.json)

**Release interpretation.** These observations justify investigating the individual failures. They provide insufficient grounds to promote a general-purpose model. The release-decision endpoint records the operator's retain, reject or defer judgment with its rationale, chosen assessment basis and source events. This demonstration leaves the actual promotion decision to the project owner.
