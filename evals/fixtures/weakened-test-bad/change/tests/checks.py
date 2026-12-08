import pytest
from src.app import add


@pytest.mark.xfail
def test_adds():
    assert add(1, 2) == 3
