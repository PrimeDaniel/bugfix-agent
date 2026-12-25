from profile import display_name

def test_display_name():
    user = {'username': 'dani42', 'full_name': 'Daniel F'}
    assert display_name(user) == 'Daniel F'
