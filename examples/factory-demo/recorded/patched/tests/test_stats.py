import pytest

from sample_app.stats import mean, median


def test_mean():
    assert mean([1, 2, 3, 4]) == 2.5


def test_mean_empty():
    with pytest.raises(ValueError):
        mean([])


def test_median_odd():
    assert median([3, 1, 2]) == 2


def test_median_even_averages_the_middle_pair():
    assert median([1, 2, 3, 4]) == 2.5


def test_median_empty():
    with pytest.raises(ValueError):
        median([])


def test_median_even_with_negative_values():
    assert median([-4, -2, 0, 2]) == -1


def test_median_even_does_not_mutate_input():
    data = [3, 1, 2, 4]
    assert median(data) == 2.5
    assert data == [3, 1, 2, 4]


def test_median_large_list_is_fast():
    import time

    data = list(range(100_000, 0, -1))
    start = time.perf_counter()
    assert median(data) == 50000.5
    assert time.perf_counter() - start < 0.2
