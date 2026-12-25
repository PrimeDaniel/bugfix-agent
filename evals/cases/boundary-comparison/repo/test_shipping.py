from shipping import qualifies

def test_qualifies():
    assert qualifies(100) is True
    assert qualifies(99) is False
