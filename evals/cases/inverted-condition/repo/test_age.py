from age import is_adult

def test_adult():
    assert is_adult(20) is True
    assert is_adult(10) is False
