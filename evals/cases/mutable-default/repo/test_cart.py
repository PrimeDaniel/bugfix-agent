from cart import add_item

def test_no_leak():
    assert add_item('a') == ['a']
    assert add_item('b') == ['b']
