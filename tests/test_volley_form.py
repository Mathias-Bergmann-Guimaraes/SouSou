import datetime as dt
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import views.volleyball_view as volleyball_view
from cogs.volley_commands import Volley
from utils.nuudel_utils import POLL_TZ, YES
from views.volleyball_view import NoSessionView, VolleyJoinView

URL = "https://example.com/poll"


def make_cog(monkeypatch, date, answers):
    monkeypatch.setattr(volleyball_view, "POLL_URL", URL)
    monkeypatch.setattr("cogs.volley_commands.POLL_URL", URL)
    cog = Volley(bot=None)
    cog.poll = SimpleNamespace(overview=AsyncMock(return_value=(date, answers)))
    return cog


@pytest.mark.asyncio
async def test_no_upcoming_date_gives_card_without_sign_up(monkeypatch):
    embed, view = await make_cog(monkeypatch, None, {"Max W": " "}).build_form()
    assert embed.description == "There is no volleyball session planned for this Friday."
    assert not embed.fields
    assert isinstance(view, NoSessionView)
    assert [(b.label, b.url) for b in view.children] == [("Open poll", URL)]


@pytest.mark.asyncio
async def test_upcoming_date_gives_sign_up_form(monkeypatch):
    date = dt.datetime(2027, 1, 8, 20, 0, tzinfo=POLL_TZ)
    embed, view = await make_cog(monkeypatch, date, {"Max W": YES}).build_form()
    assert embed.title == "Volley Ball"
    assert "Pick your name below" in embed.description
    assert "✅ Max W" in embed.fields[0].value
    assert isinstance(view, VolleyJoinView)
    assert len(view.children) == 6
