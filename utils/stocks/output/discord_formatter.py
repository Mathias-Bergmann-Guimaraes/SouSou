from utils.stocks.technical_analysis import TechnicalAnalysis
from discord import Embed
import discord 
import datetime as dt

class DiscordFormatter:
    def format(self, results:TechnicalAnalysis) -> Embed:
        ticker = results.get_ticker()
        action = results.get_action()
        price = "%.2f" % results.get_price()
        buy_signals = results.get_buy_signals()
        sell_signals = results.get_sell_signals()

        recommendation={
            0:"Strong Sell",
            1:"Weak Sell",
            2:"Hold",
            3:"Weak Buy",
            4:"Strong Buy"
        }
        
        embed_title = f"{ticker.upper()}"
        
        url=f"https://www.tradingview.com/chart/?symbol={ticker.upper()}"
        
        # determines color
        color:discord.Colour
        if action == 0:
            color = discord.Colour.red()
        elif action == 4:
            color = discord.Colour.green()
        elif action == 2:
            color = discord.Colour.light_grey()
        else:
            color = discord.Colour.orange()

        embed = Embed(title=f"{embed_title}: {price}", color=color, url=url, timestamp=dt.datetime.now())



        # =======SIGNALS=======
        embed.add_field(name="Buy Indicators:", value="\n".join(map(lambda obj: obj.get_name(), buy_signals)), inline=True)
        embed.add_field(name="Sell Indicators:", value="\n".join(map(lambda obj: obj.get_name(), sell_signals)), inline=True)

        # =======TL:DR=======
        embed.add_field(name="TL:DR", value=f"total buy signals: {len(buy_signals)}\n total sell signals: {len(sell_signals)}", inline=False)
        # =======RECOMMENDATION=======
        embed.add_field(name="Recommendation", value=recommendation.get(action), inline=False)
        return embed