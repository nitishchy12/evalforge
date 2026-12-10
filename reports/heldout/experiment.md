# EvalForge experiment report

Experiment 0e10a800-6c09-49a3-a841-165f1aafea4f

Mode • offline fixture demonstration · Assessment basis • recorded

Dataset 1.0.0 · heldout split · 10 assigned tasks

Dataset SHA-256 `2a0e29822bb56aed757e4363c421f972d6db408d56cc7afc78676b2bffb90534`

| Side | Configured model | Successful / determined tasks | Provider errors / attempts |
|---|---|---:|---:|
| A | baseline | 6/10 | 0/10 |
| B | candidate | 5/9 | 0/10 |

## Paired judgments

| Task | Preference | Evidence and improvement |
|---|---|---|
| evidence-beams | insufficient | Decision insufficient\. A conclusion = fail \(\{"label":"district","reason":"Every inspection passed\."\}\)\. B conclusion = pass \(\{"reason":"Six visual checks cover just the selected beams in one wing, so the other wings remain unassessed\.","label":"sample"\}\)\. Both responses need complete, valid assessments for ranking\. Inspect the recorded status and complete the missing assessment or generation\. |
| evidence-limits | A | Decision A\. A result = pass \(\{"low":4,"high":9\}\)\. B result = fail \(\{"low":4,"high":12\}\)\. One response violated a critical requirement\. Give the smallest and largest possible total yes counts in an object with fields named low and high, both with integer values\. |
| instruction-handoff | insufficient | Decision insufficient\. A labels = fail \(Shift Lead, wait for the technician to confirm the line is empty before resetting Gauge 4\.\)\. B labels = fail \(Shift Lead, wait for the technician to confirm the line is empty before resetting Gauge 4\.\)\. Both responses need complete, valid assessments for ranking\. Inspect the recorded status and complete the missing assessment or generation\. |
| instruction-index | tie | Decision tie\. A result = pass \(\["Open vent","Open kiln"\]\)\. B result = pass \(\[   "Open vent",   "Open kiln" \]\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Return the result as a JSON array of title strings\. |
| logic-audit | B | Decision B\. A result = fail \(\["C4"\]\)\. B result = pass \(\[   "C1",   "C4" \]\)\. One response violated a critical requirement\. Which claims lack support? Give their IDs in ascending order as a JSON array\. |
| logic-vote | tie | Decision tie\. A decision = pass \(undetermined\)\. B decision = pass \(UNDETERMINED\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Which lamp must be lit, answering sand, moss, ink or undetermined? |
| math-concentration | A | Decision A\. A value = pass \(17\.5\)\. B value = fail \(0\.175\)\. One response violated a critical requirement\. What percentage of the final mass is salt? Give the percentage number, so 5% would be written as 5\. |
| math-cutoff | A | Decision A\. A value = pass \(4\)\. B value = fail \(5\)\. One response violated a critical requirement\. How many pulses does it count? |
| software-admit | B | Decision B\. A result = fail \(\[0,1,3,6\]\)\. B result = pass \(\[   1,   3,   6 \]\)\. One response violated a critical requirement\. Give the zero-based indices of accepted inputs as an ascending JSON array\. |
| software-buffer | tie | Decision tie\. A result = pass \(\{"saved":\[5\],"buf":\[2,5,2,5\]\}\)\. B result = pass \(\{   "buf": \[     2,     5,     2,     5   \],   "saved": \[     5   \] \}\)\. The completed rubric scores are equal\. Keep the next response aligned with this requirement: Give both final lists in a JSON object with fields saved and buf\. |

## Interpretation

Rates describe this task set. Missing reviews and infrastructure errors reduce the applicable denominators. Fixture outcomes measure scripted examples. The JSON export includes raw evidence, uncertainty, review records and control results.
