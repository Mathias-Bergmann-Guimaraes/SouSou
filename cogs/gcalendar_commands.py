# these commads are deprecated and will not get updated / supported in the future
# this command may be deleted in the future

import discord
from discord.ext import commands
from discord import app_commands
from googleCalendar import get_event_by_date
import datetime as dt

class GCalendar(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def format_time(self, date):
        try:
            
            event_date = dt.datetime.fromisoformat(date).time()
            return event_date.strftime("%H:%M")
        except ValueError:
            return "Invalid Time Format"

    def get_schedule_from_date(self, interaction: discord.Interaction, date):
        
        events = get_event_by_date(date)
        # creats a discord embed
        embed = discord.Embed(
            title=f"Schedule for {date.strftime('%a, %d.%m.%y')}",
        )
        # gets information from all the events
        for event in events:
            summary = event.get('summary', 'No Title')
            time = self.format_time(event.get('start', {}).get('dateTime'))
            place = event.get('location')
            embed.add_field(name=summary,value=f"um {time}\n {place}",inline=False)
        
        return embed

    @app_commands.command(name="uniheute", description="displays todays schedule")
    async def uni_heute(self, interaction:discord.Interaction):
        today = dt.datetime.now().date()
        embed = self.get_schedule_from_date(interaction=interaction, date=today)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="unimorgen", description="displays todays schedule")
    async def uni_morgen(self, interaction:discord.Interaction):
        tomorrow = dt.datetime.now().date() + dt.timedelta(days=1)
        embed = self.get_schedule_from_date(interaction=interaction, date=tomorrow)
        await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    await bot.tree.sync()
    await bot.add_cog(GCalendar(bot))