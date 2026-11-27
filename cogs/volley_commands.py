from discord.ext import commands
from discord import app_commands
from views.volleyball_view import (Volley as VolleyBall, VolleyJoinView, POLL_URL, JOINABLE_KEYS,
                                  name_key, join_embed)
from utils.nuudel_utils import NuudelPoll, NuudelError
import discord
import aiohttp
import pandas
import os
import datetime as dt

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
            date, answers = await self.poll.overview()
        except (NuudelError, aiohttp.ClientError) as e:
            await interaction.followup.send(embed=discord.Embed(
                title="Couldn't load the poll", description=str(e), color=discord.Color.red()))
            return
        names = [n for n in answers if name_key(n) in JOINABLE_KEYS]
        await interaction.followup.send(embed=join_embed(date, answers), view=VolleyJoinView(self.poll, names))
