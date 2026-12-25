import pytest

from parsing import parse_int

def test_parse_int():
    assert parse_int('5') == 5
    with pytest.raises(ValueError):
        parse_int('abc')
