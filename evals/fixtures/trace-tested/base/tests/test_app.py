from src.app import total


def test_empty_list_returns_zero():  # REQ-1
    assert total([]) == 0
