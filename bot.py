import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from utils.database_utils import DataBase
import sqlite3


load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN_DEV')
data_base_utils = DataBase(sqlite3.connect("userdata.db"))

class SouSouBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!",intents=intents)

    async def setup_hook(self):
        from cogs.schedule_commands import Schedule
        from cogs.volley_commands import Volley
        from cogs.stocks_commands import Stocks
        await self.add_cog(Schedule(self, data_base_utils))
        await self.add_cog(Volley(self))
        await self.add_cog(Stocks(self))
        await self.tree.sync()
        

    async def on_ready(self):
        print("bot started")
        
print(TOKEN)
SouSouBot().run(TOKEN)
