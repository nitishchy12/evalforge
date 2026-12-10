"""Run with Python 3 to inspect a tiny synthetic paired experiment."""

from itertools import product
from statistics import mean


def main() -> None:
    # In each matched item, candidate success minus baseline success is -1, 0, or 1.
    families = {"charts": [1, 1], "reports": [-1, -1]}
    changes = [delta for family in families.values() for delta in family]
    assert sum(changes) == 0 and sum(delta != 0 for delta in changes) == 4
    print("Paired difference:", mean(changes))
    print("Changed task outcomes:", sum(delta != 0 for delta in changes))
    # Enumerate draws of two equally sized families with replacement.
    contrasts = [
        mean(families[first] + families[second]) for first, second in product(families, repeat=2)
    ]
    print("All family-resampled contrasts:", sorted(contrasts))


if __name__ == "__main__":
    main()
