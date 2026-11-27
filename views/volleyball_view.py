import os
import discord

POLL_URL = os.getenv("VOLLEY_POLL_URL")


class Volley(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        button = discord.ui.Button(label='Register', style=discord.ButtonStyle.url, url=POLL_URL)
        self.add_item(button)


