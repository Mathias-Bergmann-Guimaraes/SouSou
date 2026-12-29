from discord.ext import commands, tasks
from discord import app_commands
from views.volleyball_view import (Volley as VolleyBall, VolleyJoinView, NoSessionView, POLL_URL,
                                  JOINABLE_KEYS, name_key, join_embed, no_session_embed)
from utils.nuudel_utils import NuudelPoll, NuudelError
import discord
import aiohttp
import pandas
import os
import datetime as dt
from zoneinfo import ZoneInfo

# Weekly sign-up form: Wednesdays 08:00 German time (CET in winter, CEST in summer).
FORM_CHANNEL_ID = 1223347696811905258
FORM_TZ = ZoneInfo("Europe/Berlin")
FORM_WEEKDAY = 2  # Monday == 0
FORM_HOUR = 8
# 08:00 Berlin is 07:00 UTC in winter and 06:00 UTC in summer; wake at both and
# post only when it really is 08:00 in Berlin, so DST changes need no special handling.
FORM_CHECK_TIMES = [dt.time(6, 0, tzinfo=dt.timezone.utc), dt.time(7, 0, tzinfo=dt.timezone.utc)]


def form_test_at() -> dt.datetime | None:
    """One-off extra post for testing: VOLLEY_FORM_TEST_AT="YYYY-MM-DD HH:MM" (Berlin time) in .env.

    Read when the cog loads, so set it before (re)starting the bot. A full date, so a value
    left in .env never fires again.
    """
    value = os.getenv("VOLLEY_FORM_TEST_AT")
    if not value:
        return None
    try:
        return dt.datetime.strptime(value.strip(), "%Y-%m-%d %H:%M").replace(tzinfo=FORM_TZ)
    except ValueError:
        print(f"ignoring VOLLEY_FORM_TEST_AT={value!r}: expected YYYY-MM-DD HH:MM")
        return None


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

    async def cog_load(self):
        # Keep the buttons of earlier /volley_join forms working after a restart.
        self.bot.add_view(VolleyJoinView(self.poll))
        self.test_at = form_test_at()
        if self.test_at and self.test_at > dt.datetime.now(FORM_TZ):
            test_time = self.test_at.astimezone(dt.timezone.utc).timetz()
            self.weekly_form.change_interval(time=FORM_CHECK_TIMES + [test_time])
            print(f"weekly volleyball form: extra test post at {self.test_at:%Y-%m-%d %H:%M} Berlin")
        self.weekly_form.start()

    async def cog_unload(self):
        self.weekly_form.cancel()

    async def build_form(self) -> tuple[discord.Embed, discord.ui.View]:
        """The /volley_join form for the next date, or a "no session" card if there is none.

        Raises NuudelError/aiohttp.ClientError.
        """
        date, answers = await self.poll.overview()
        if date is None:
            return no_session_embed(), NoSessionView()
        names = [n for n in answers if name_key(n) in JOINABLE_KEYS]
        return join_embed(date, answers), VolleyJoinView(self.poll, names)

    @tasks.loop(time=FORM_CHECK_TIMES)
    async def weekly_form(self):
        now = dt.datetime.now(FORM_TZ)
        weekly = now.weekday() == FORM_WEEKDAY and now.hour == FORM_HOUR
        # Within a minute either way, in case the loop wakes a hair early or late.
        test = self.test_at is not None and abs((now - self.test_at).total_seconds()) < 60
        if not (weekly or test):
            return
        try:
            channel = self.bot.get_channel(FORM_CHANNEL_ID) or await self.bot.fetch_channel(FORM_CHANNEL_ID)
            embed, view = await self.build_form()
            await channel.send(embed=embed, view=view)
            print(f"weekly volleyball form posted to #{channel}")
        except (NuudelError, aiohttp.ClientError, discord.HTTPException) as e:
            print(f"weekly volleyball form failed: {e!r}")

    @weekly_form.before_loop
    async def before_weekly_form(self):
        await self.bot.wait_until_ready()
    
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
    @app_commands.command(name="volley_join", description="Sign-up form for the next volleyball date on nuudel")
    async def volley_join(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        try:
            embed, view = await self.build_form()
        except (NuudelError, aiohttp.ClientError) as e:
            await interaction.followup.send(embed=discord.Embed(
                title="Couldn't load the poll", description=str(e), color=discord.Color.red()))
            return
        await interaction.followup.send(embed=embed, view=view)
