# EvalForge experiment report

Experiment fba9865f-bd31-49db-b461-4c3d68489b24

Mode • offline fixture demonstration · Assessment basis • recorded

Dataset 1.0.0 · development split · 20 assigned tasks

Dataset SHA-256 `2a0e29822bb56aed757e4363c421f972d6db408d56cc7afc78676b2bffb90534`

| Side | Configured model | Successful / determined tasks | Provider errors / attempts |
|---|---|---:|---:|
| A | baseline | 13/18 | 0/20 |
| B | candidate | 12/17 | 0/20 |

## Paired judgments

| Task | Preference | Evidence and improvement |
|---|---|---|
| evidence-lamps | insufficient | Decision insufficient\. A verdict = fail \(\{"verdict":"established","reason":"The amber sites averaged fewer minutes\."\}\)\. B verdict = pass \(\{"reason":"The groups chose their lighting\. Differences in the jobs assigned to each group might explain the faster average\.","verdict":"unresolved"\}\)\. Both responses need complete, valid assessments for ranking\. Inspect the recorded status and complete the missing assessment or generation\. |
| evidence-log | tie | Decision tie\. A result = pass \(\["R1","R3"\]\)\. B result = pass \(\[   "R1",   "R3" \]\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Give the IDs of the two records directly establishing the change, in time order, as a JSON array\. |
| evidence-missing | A | Decision A\. A decision = pass \(unresolved\)\. B decision = fail \(supported\)\. One response violated a critical requirement\. Classify the claim as supported, refuted or unresolved using this sheet alone\. |
| evidence-rate | tie | Decision tie\. A value = pass \(6\)\. B value = pass \(12/2\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: What percentage of all observed parcels were damaged? Give the percentage number\. |
| instruction-arrival | insufficient | Decision insufficient\. A wording = pass \(Friday is the estimated arrival, although the rail closure could delay delivery\.\)\. B wording = pass \(We expect delivery Friday if the rail closure does not cause a delay\.\)\. Both responses need complete, valid assessments for ranking\. Inspect the recorded status and complete the missing assessment or generation\. |
| instruction-dispatch | A | Decision A\. A callback = pass \(\{"channel":"radio","callback":"pending"\}\)\. B callback = fail \(\{"channel":"radio","callback":"555"\}\)\. One response violated a critical requirement\. Uses the missing-number fallback\. |
| instruction-door | insufficient | Decision insufficient\. A count = pass \(Visitors: west door only, and only after noon\.\)\. B count = pass \(Visitors: after noon, enter via west door only\.\)\. Both responses need complete, valid assessments for ranking\. Inspect the recorded status and complete the missing assessment or generation\. |
| instruction-racks | tie | Decision tie\. A line = pass \(A1/M2/R9\)\. B line = pass \(A1\|M2\|R9\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Contains precisely the qualifying codes in the requested single-line format\. |
| logic-badge | B | Decision B\. A decision = fail \(entailed\)\. B decision = pass \(UNDETERMINED\)\. One response violated a critical requirement\. Classify the claim as entailed, contradicted or undetermined\. |
| logic-bays | tie | Decision tie\. A result = pass \(\["K","L","M"\]\)\. B result = pass \(\[   "K",   "L",   "M" \]\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Return the wagons in bay order as a JSON array of uppercase letters\. |
| logic-conflict | A | Decision A\. A result = pass \(\[1,2,3\]\)\. B result = fail \(\[2,3\]\)\. One response violated a critical requirement\. List the record numbers in the unique inclusion-minimal inconsistent subset as an ascending JSON array\. |
| logic-tags | A | Decision A\. A assignment = pass \(\["elm","fir","ash"\]\)\. B assignment = fail \(\["fir","elm","ash"\]\)\. One response violated a critical requirement\. Gives a feasible ordered assignment\. |
| math-crate | tie | Decision tie\. A value = pass \(21\)\. B value = pass \(42/2\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: How many full bags ship? |
| math-draw | B | Decision B\. A value = fail \(1/10\)\. B value = pass \(2/14\)\. One response violated a critical requirement\. What is the conditional probability that both are tin? |
| math-layout | B | Decision B\. A value = fail \(4\)\. B value = pass \(16/2\)\. One response violated a critical requirement\. How many wide trays go in the row? |
| math-meter | tie | Decision tie\. A value = pass \(12\)\. B value = pass \(12\.0\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: How many hours was the kiln billed for? |
| software-ledger | tie | Decision tie\. A result = pass \(\{"oak":5,"ash":6\}\)\. B result = pass \(\{   "ash": 6,   "oak": 5 \}\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Give both final balances as a JSON object with integer fields oak and ash\. |
| software-page | tie | Decision tie\. A result = pass \(\[\[8,"d"\],\[9,"a"\]\]\)\. B result = pass \(\[   \[     8,     "d"   \],   \[     9,     "a"   \] \]\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Return the next two rows as a JSON array of \[minute,id\] pairs in delivery order\. |
| software-race | tie | Decision tie\. A result = pass \(\[4,5,7,10\]\)\. B result = pass \(\[   4,   5,   7,   10 \]\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Return all reachable final register values as an ascending JSON array of distinct integers\. |
| software-standby | tie | Decision tie\. A behavior = fail \(3\)\. B behavior = fail \(3\)\. Both responses violated a critical requirement and received the same capped score\. Computes the required count across all seven inputs\. |

## Interpretation

Rates describe this task set. Missing reviews and infrastructure errors reduce the applicable denominators. Fixture outcomes measure scripted examples. The JSON export includes raw evidence, uncertainty, review records and control results.
