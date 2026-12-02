import datetime as dt
import os

import aiohttp
import discord

from utils.nuudel_utils import NuudelPoll, NuudelError, YES, IF_NEED_BE, NO, BLANK, has_time

POLL_URL = os.getenv("VOLLEY_POLL_URL")

# The only poll rows anyone (devs included) may change from Discord.
JOINABLE = ["Max W", "Mathias B", "Alexander", "Nicholas B", "Zhiya", "Marian"]

LABELS = {YES: "✅ registered", IF_NEED_BE: "🤷 if need be", NO: "❌ can't go"}
ATTENDANCE = {YES: "✅", IF_NEED_BE: "🤷", NO: "❌", BLANK: "❓"}
NEEDED = 6  # players needed for a game


def name_key(name: str) -> str:
    """Ignore case, dots and extra spaces, so "max w." matches "Max W"."""
    return " ".join(name.replace(".", " ").split()).casefold()


JOINABLE_KEYS = {name_key(n) for n in JOINABLE}


def event_when(date: dt.datetime) -> str:
    """Discord timestamp, shown in each viewer's own timezone/locale, e.g. "📅 Friday, 27 November 2026 20:00 (in 3 hours)".

    Date-only slots get a date-only timestamp, and "relative" counts to the start of that day.
    Timestamps don't render in embed titles, so this goes in the description.
    """
    if has_time(date):
        return f"📅 {discord.utils.format_dt(date, 'F')} ({discord.utils.format_dt(date, 'R')})"
    return f"📅 {discord.utils.format_dt(date, 'D')} ({discord.utils.format_dt(date, 'R')})"


def join_embed(date: dt.datetime | None, answers: dict[str, str]) -> discord.Embed:
    """Sign-up form embed with the attendance of the whitelisted names for `date`."""
    instructions = "Pick your name below, then click 🙆 / 🤷 / 🙅 to answer for this date."
    embed = discord.Embed(
        title="Volley Ball",
        description=f"{event_when(date)}\n\n{instructions}" if date else instructions,
        color=discord.Color.blurple())
    if date is None:
        embed.add_field(name="No upcoming date", value="There is no volleyball planned in the poll.")
        return embed

    by_key = {name_key(n): n for n in answers}
    lines = []
    for name in JOINABLE:
        poll_name = by_key.get(name_key(name))
        if poll_name is None:
            lines.append(f"➖ {name} *(not in poll)*")
            continue
        answer = answers[poll_name]
        lines.append(f"{ATTENDANCE.get(answer, '❓')} {poll_name}")

    total_yes = sum(a == YES for a in answers.values())
    if total_yes >= NEEDED:
        status = f"**{total_yes}** registered in total, enough people for a game"
    else:
        status = f"**{total_yes}** registered in total, {NEEDED - total_yes} more needed"
    embed.add_field(name="Attendance", value="\n".join(lines), inline=False)
    embed.add_field(name="", value=status, inline=False)
    embed.set_footer(text="✅ yes  🤷 if need be  ❌ no  ❓ no answer")
    return embed


class Volley(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        button = discord.ui.Button(label='Register', style=discord.ButtonStyle.url, url=POLL_URL)
        self.add_item(button)


class NameSelect(discord.ui.Select):
    def __init__(self, names: list[str]):
        super().__init__(custom_id="volley_join:name", placeholder="Who are you?",
                         options=[discord.SelectOption(label=n, value=n) for n in names[:25]])

    async def callback(self, interaction: discord.Interaction):
        self.view.selected[interaction.user.id] = self.values[0]
        await interaction.response.defer()
        # Also picks up answers changed on the nuudel website since the form was posted.
        # Editing the message clears the menu's selection on screen (the pick itself is kept
        # in `selected`), so refresh() skips the edit when nothing changed, and when it did
        # change, tell the user their pick still counts.
        if await self.view.refresh(interaction):
            await interaction.followup.send(
                f"Answering as **{self.values[0]}**. The list was just updated, which resets the "
                f"menu, but your pick is saved: click 🙆 / 🤷 / 🙅 to answer.", ephemeral=True)


class VolleyJoinView(discord.ui.View):
    """Sign-up form for the next date. Persistent: survives bot restarts via fixed custom_ids."""

    def __init__(self, poll: NuudelPoll, names: list[str] | None = None):
        super().__init__(timeout=None)
        self.poll = poll
        self.selected: dict[int, str] = {}   # discord user id -> chosen poll name
        self.add_item(NameSelect(names or JOINABLE))
        for vote, emoji, label, style in [
            (YES, "🙆", "Yes", discord.ButtonStyle.success),
            (IF_NEED_BE, "🤷", "If need be", discord.ButtonStyle.secondary),
            # Not ❌: a red cross on the red (danger) button is barely visible.
            (NO, "🙅", "No", discord.ButtonStyle.danger),
        ]:
            button = discord.ui.Button(label=label, emoji=emoji, style=style,
                                       custom_id=f"volley_join:{vote}", row=1)
            button.callback = self._vote_callback(vote)
            self.add_item(button)
        if POLL_URL:
            self.add_item(discord.ui.Button(label="Open poll", style=discord.ButtonStyle.url,
                                            url=POLL_URL, row=1))

    def _vote_callback(self, vote: str):
        async def callback(interaction: discord.Interaction):
            await self.submit(interaction, vote)
        return callback

    async def submit(self, interaction: discord.Interaction, vote: str):
        name = self.selected.get(interaction.user.id) or interaction.user.display_name
        if name_key(name) not in JOINABLE_KEYS:
            await interaction.response.send_message(embed=discord.Embed(
                title="Pick your name first",
                description=f"**{name}** can't be changed from Discord. "
                            f"Choose one of: {', '.join(JOINABLE)}",
                color=discord.Color.red()), ephemeral=True)
            return

        # Deferred update: the interaction's "original response" is now the form message itself,
        # so refresh() can edit it with the interaction token. message.edit() would need the bot
        # to have View Channel there, and failed with 403 Missing Access.
        await interaction.response.defer()
        try:
            date, poll_name = await self.poll.vote_next(name, vote)
        except (NuudelError, aiohttp.ClientError) as e:
            await interaction.followup.send(embed=discord.Embed(
                title="Couldn't update the poll", description=str(e),
                color=discord.Color.red()), ephemeral=True)
            return

        await interaction.followup.send(embed=discord.Embed(
            title="Volley Ball",
            description=f"{event_when(date)}\n**{poll_name}** updated: {LABELS[vote]}",
            color=discord.Color.green()), ephemeral=True)
        await self.refresh(interaction)

    async def refresh(self, interaction: discord.Interaction) -> bool:
        """Redraw the attendance list on the form message from the poll's current state.

        Call only after interaction.response.defer() (a deferred update). Leaves the message
        alone if the list is unchanged. Returns True if the message was edited.
        """
        try:
            date, answers = await self.poll.overview()
            embed = join_embed(date, answers)
            shown = interaction.message.embeds if interaction.message else []
            if shown and _embed_text(shown[0]) == _embed_text(embed):
                return False
            await interaction.edit_original_response(embed=embed)
            return True
        except (NuudelError, aiohttp.ClientError, discord.HTTPException) as e:
            print(f"volleyball form refresh failed: {e!r}")
            return False


def _embed_text(embed: discord.Embed) -> tuple:
    return (embed.title, embed.description, [(f.name, f.value) for f in embed.fields])
