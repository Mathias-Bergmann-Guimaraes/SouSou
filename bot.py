import discord
from discord import app_commands
import os
from dotenv import load_dotenv
from googleCalendar import getEventByDate
import datetime as dt

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

class SouSouBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()

    async def on_ready(self):
        print("GAE")
        
def format_time(date):
    try:
        
        event_date = dt.datetime.fromisoformat(date).time()
        return event_date.strftime("%H:%M")
    except ValueError:
        return "Invalid Time Format"

bot = SouSouBot()

@bot.tree.command(name="unimorgen")
async def test(interaction:discord.Interaction):
    today = dt.datetime.now().date() + dt.timedelta(days=1)
    events = getEventByDate(today)
    embed = discord.Embed(
        title=f"Schedule for {today}",
        description="test123",
    )
    for event in events:
        summary = event.get('summary', 'No Title')
        time = format_time(event.get('start', {}).get('dateTime'))
        place = event.get('location')
        embed.add_field(name=summary,value=f"um {time}\n {place}",inline=False)
    print(events)
    await interaction.response.send_message(embed=embed)
    
@bot.tree.command(name="test2")
async def test2(interaction:discord.Interaction):
    await interaction.response.send_message("test2")
bot.run(TOKEN)