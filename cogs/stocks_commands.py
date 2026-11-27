from discord.ext import commands
from discord import app_commands
import discord
import pandas as pd
from utils.stocks_utils import StocksUtils as stckutil
from utils.stocks.technical_analyzer import TechnicalAlayzer
from utils.stocks.output.discord_formatter import DiscordFormatter

class Stocks(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
 
    @app_commands.command(name="stock", description="test for yfinance")
    async def stock(self, interaction: discord.Interaction, stock_ticker:str):
        # sends a message to avoid 3s timout from discord
        message = await interaction.response.send_message("Fetching data...")
        if stckutil.is_valid_ticker(ticker=stock_ticker):

            technical_analysis = TechnicalAlayzer(stock_ticker)
            results = technical_analysis.results()
            formater = DiscordFormatter()
            embed = formater.format(results)
        else: 
            embed = self.invalid_ticker_error(stock_ticker)
        # edits message to bots answer
        await interaction.edit_original_response(content=None, embed=embed)
        
    def invalid_ticker_error(self, invalid_ticker):
        embed = discord.Embed(title=f"ERROR", color=discord.Color.red())
        embed.add_field(name=f"{invalid_ticker} is not valid or couldn't be found", value="", inline=False)
        return embed