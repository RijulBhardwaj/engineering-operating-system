from src.app import add


def test_adds():
    assert add(1, 2) == 3
    assert add(0, 0) == 0


def test_negative():
    assert add(-1, 1) == 0
    assert add(-2, -2) == -4
