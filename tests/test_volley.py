import pytest
from cogs.volley_commands import Volley


v = Volley(bot=None)
def test_url_download():
    v.volley_embed()
    assert False
