from discord.ext import commands
from discord import app_commands
from views.volleyball_view import Volley as VolleyBall, POLL_URL
from utils.nuudel_utils import NuudelPoll, NuudelError, YES, IF_NEED_BE, NO, has_time
import discord
import aiohttp
import pandas
import os
import datetime as dt

# The only poll rows non-devs may change with /volley_join (DISCORD_DEV_ID1 may change any).
JOINABLE = ["Max W", "Mathias B", "Alexander", "Nicholas B", "Zhiya", "Marian"]


def _name_key(name: str) -> str:
    """Ignore case, dots and extra spaces, so "max w." matches "Max W"."""
    return " ".join(name.replace(".", " ").split()).casefold()


JOINABLE_KEYS = {_name_key(n) for n in JOINABLE}


class Volley(commands.Cog):
    losers = ["Max W.", "Nicholas B", "Alexander", "Mathias B"]
    translation ={
        "Ja": "✅ registered",
        "Unbekannt": "❓not registered",
        "Nein": "❌can\'t go"
    }

    def __init__(self, bot):
        self.bot = bot
        self.poll = NuudelPoll(POLL_URL)
    
    # /volley
    def volley_embed(self) -> discord. Embed:
        data_frame = pandas.read_csv(os.getenv("VOLLEY_CSV_DOWNLOAD_LINK"), index_col="Unnamed: 0")
        next_evnet_key = ""
        
        # gets next volley friday
        for key in data_frame.keys():
            # makes sure that event is a date
            try:
                event = dt.datetime.strptime(key, "%Y-%m-%d")
            except:
                # there seems to be a non date file at the end
                # this catches it
                pass
            if event.date() >= dt.datetime.now().date():
                next_evnet_key = key
                break           
        # if there is a date in the future
        
        formated_date = dt.datetime.strptime(next_evnet_key, "%Y-%m-%d").strftime("%d.%m.%y")
        embed = discord.Embed(title=f"Volley Ball am {formated_date}")
        if next_evnet_key:
            # customized message ammount of ppl who have registered
            registered = len(data_frame.index[data_frame[next_evnet_key] == "Ja"].tolist())
            if registered > 0 and registered < 6:
                embed.add_field(name="",value=f"overall **{registered}** persons have already registered\n{6-registered} still need to register", inline=False)
            elif registered > 6:
                embed.add_field(name="",value=f"overall **{registered}** persons have already registered\nenough people have registered", inline=False)
            else:
                embed.add_field(name="",value=f"nobody has registered yet. YoU caN Be THe fiRst :)", inline=False)
            
            for name in self.losers:
                cell = data_frame.at[name, next_evnet_key]
                embed.add_field(name=name, value=self.translation[cell], inline=False)
        # if there is no date in the future
        else:
            embed.add_field(name="Error:", value="looks like there is no Volley Ball planed in the future")
        return embed

    @app_commands.command(name="volley")
    async def volley(self, interaction: discord.Interaction):
        embed = self.volley_embed()
        await interaction.response.send_message(embed=embed, view=VolleyBall())

    # /volley_join
    @app_commands.command(name="volley_join", description="Sign up for the next volleyball date on nuudel")
    @app_commands.describe(name="Your existing name in the poll (defaults to your Discord display name)",
                           answer="What to vote for the next date")
    @app_commands.choices(answer=[
        app_commands.Choice(name="✅ yes", value=YES),
        app_commands.Choice(name="🤷 if need be", value=IF_NEED_BE),
        app_commands.Choice(name="❌ no", value=NO),
    ])
    async def volley_join(self, interaction: discord.Interaction, name: str | None = None,
                          answer: app_commands.Choice[str] | None = None):
        await interaction.response.defer(thinking=True)
        name = name or interaction.user.display_name
        vote = answer.value if answer else YES
        if not self.is_dev(interaction) and _name_key(name) not in JOINABLE_KEYS:
            await interaction.followup.send(embed=discord.Embed(
                title="Couldn't update the poll",
                description=f"**{name}** can't be changed from Discord. Allowed: {', '.join(JOINABLE)}",
                color=discord.Color.red()))
            return
        try:
            date, poll_name = await self.poll.vote_next(name, vote)
        except (NuudelError, aiohttp.ClientError) as e:
            await interaction.followup.send(embed=discord.Embed(
                title="Couldn't update the poll", description=str(e), color=discord.Color.red()))
            return
        label = {YES: "✅ registered", IF_NEED_BE: "🤷 if need be", NO: "❌ can't go"}[vote]
        day = "heute" if date.date() == dt.datetime.now(date.tzinfo).date() else f"am {date:%d.%m.%y}"
        title = f"Volley Ball {day}" + (f" um {date:%H:%M}" if has_time(date) else "")
        await interaction.followup.send(embed=discord.Embed(
            title=title,
            description=f"**{poll_name}** updated: {label}",
            color=discord.Color.green()), view=VolleyBall())

    @volley_join.autocomplete("name")
    async def volley_join_name(self, interaction: discord.Interaction, current: str):
        try:
            names = await self.poll.participants()
        except Exception:
            return []
        if not self.is_dev(interaction):
            names = [n for n in names if _name_key(n) in JOINABLE_KEYS]
        current = current.casefold()
        return [app_commands.Choice(name=n, value=n) for n in names if current in n.casefold()][:25]

    @staticmethod
    def is_dev(interaction: discord.Interaction) -> bool:
        return str(interaction.user.id) == (os.getenv("DISCORD_DEV_ID1") or "").strip()
