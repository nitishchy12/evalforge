# Computing measurements with the SDK

```python
from evalforge.metrics import classification, pass_at_k

counts = classification([1, 1, 0, None], [1, 0, 0, 1])
assert counts["missing"] == 1 and counts["recall"] == 0.5
assert round(pass_at_k(n=4, correct=2, k=2), 6) == 0.833333
```

Functions are descriptive statistics. Paired inputs must have equal lengths.
An explicit `None` in either column removes that row and increments `missing`;
invalid values still raise `ValueError`. Define which rows are eligible before
interpreting results. A selective pattern of missingness can alter the answer.
Every fraction is on the 0–1 scale unless the definition permits negative
values (agreement/correlations) or unbounded values (regression errors).
Undefined statistics return `None`, including zero-denominator rates.

| Function | Inputs, computation, and use |
|---|---|
| `classification(truth, prediction)` | Binary 0/1 or Boolean labels, with 1 positive. Counts TP, TN, FP, FN; accuracy is (TP+TN)/n, precision TP/(TP+FP), recall TP/(TP+FN), specificity TN/(TN+FP), F1 2TP/(2TP+FP+FN). Balanced accuracy is the mean of recall and specificity, defined only when both classes occur. Examine counts to detect imbalance. |
| `regression(truth, prediction)` | Finite numbers in the same units. MAE is mean absolute error; MSE is mean squared error and RMSE its square root. Prediction variance uses population denominator n on retained predictions, SD its square root. A single observation has zero dispersion. Large errors weigh more in MSE. |
| `calibration(truth, probabilities, bins=10, confidence_threshold=0.5)` | Takes probability of the positive class. Brier score is mean squared probability error. Equal-width probability bins are left-closed; 1 belongs in the last bin. Empty bins are omitted. ECE is count-weighted mean absolute difference between bin event frequency and mean probability. Changing bins changes ECE. Abstention uses max(p,1−p); labels use p ≥ 0.5. Coverage is fraction retained, selective accuracy is accuracy among retained samples. |
| `ranking(ranked, relevance, k)` | Distinct ranked document IDs and integer grades 0..30. Unknown IDs have zero gain. Reciprocal rank is 1/position of the first positive grade within k or 0. Average over comparable queries for MRR. NDCG divides discounted gain Σ(2^grade−1)/log2(position+1) by the ideal top-k gain using all known documents. Both measures are undefined for queries having no known positives. Incomplete judgments can bias both. |
| `correlations(x, y)` | Finite paired scores. SciPy computes Spearman's correlation of ranks (ties averaged) and Kendall's tau-b (concordance corrected for ties). At least two distinct values in each retained column are required. Neither coefficient measures absolute agreement. |
| `agreement(first, second, scale=None)` | Paired category strings. Percent agreement is exactly matching labels divided by n. Cohen's kappa = 1 − observed disagreement/expected disagreement under the raters' empirical marginal frequencies. Supply an explicit, ordered unique scale for linear distance weights, otherwise all differing labels carry weight 1. Constant pooled labels yield undefined kappa. |
| `nominal_alpha(units)` | Each unit is a sequence of category strings or missing cells. Units with fewer than two ratings are recorded as skipped. Krippendorff's nominal alpha = 1 − observed/expected disagreement. For unit size m and category counts c, observed contribution is Σc(m−c)/(m−1); expected uses the pooled counts across eligible units. A constant pool gives undefined alpha. Report unit counts and missing cells alongside the result. |
| `pass_at_k(n, correct, k)` | Integers with 1 ≤ k ≤ n. Chance a uniform sample of k attempts without replacement contains a passing attempt: 1 − choose(n−correct,k)/choose(n,k). For k=1 this equals correct/n. For a suite compute per task first, then average eligible tasks. Interpret as model performance only under an appropriate sampling protocol. |
| `ratio(numerator, denominator)` | Nonnegative integer counts with numerator ≤ denominator. Can summarize win/loss/tie, task success, mutation detection, false acceptance and false rejection using the eligible count for that event. For example, false acceptance divides accepted incorrect controls by all incorrect controls, not all controls. Keep infrastructure failures visible as a separate count. |

Independent fixtures in `tests/unit/test_metrics.py` check exact confusion
counts, probability-bin boundaries, chance agreement, ranked gains and small
pass@k cases against enumeration. These functions supply no independent
evidence that runs are representative or that differences are significant.
