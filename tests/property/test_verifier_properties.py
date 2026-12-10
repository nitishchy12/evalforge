from fractions import Fraction

from hypothesis import given
from hypothesis import strategies as st

from app.benchmark import Numeric, WordCount, load_tasks
from app.verifiers import normalize, verify

BASE = load_tasks()[0]


@given(st.text(max_size=80))
def test_normalization_idempotent(text):
    assert normalize(normalize(text)) == normalize(text)


@given(st.integers(-10000, 10000), st.integers(1, 100), st.integers(-100, 100))
def test_exact_rational_tolerance(target, denominator, perturbation):
    center = Fraction(target, denominator)
    response = center + Fraction(perturbation, 100)
    cfg = Numeric(kind="numeric", value=str(center), absolute="0.05", relative="0.001")
    criterion = BASE.criteria[0].model_copy(update={"check": cfg})
    result = verify(BASE.model_copy(update={"criteria": [criterion]}), str(response))[0]
    expected = abs(response - center) <= max(Fraction(1, 20), abs(center) / 1000)
    assert (result["status"] == "pass") == expected


@given(st.integers(min_value=0, max_value=35), st.sampled_from([" ", "\n", "\t", "\u2003"]))
def test_whitespace_word_counts(n, separator):
    cfg = WordCount(kind="word_count", low=7, high=19)
    c = BASE.criteria[0].model_copy(update={"check": cfg})
    text = separator + separator.join(["tile"] * n) + separator
    assert (verify(BASE.model_copy(update={"criteria": [c]}), text)[0]["status"] == "pass") == (
        7 <= n <= 19
    )
