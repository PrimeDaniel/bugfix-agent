import asyncio

from service import get_value

def test_get_value():
    assert asyncio.run(get_value()) == 42
