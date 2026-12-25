from names import sort_names

def test_sort_names():
    assert sort_names(['Zoe', 'alice', 'Bob']) == ['alice', 'Bob', 'Zoe']
