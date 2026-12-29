import discord
from discord.ext import commands

class _nickname(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    """Nicknames commands"""

    def help_custom(self):
        emoji = "<:tag:1586635893324648540>"
        label = "Nicknames"
        description = "Manage nicknames, requests, rules, and locks"
        return emoji, label, description

    @commands.group()
    async def __Nicknames__(self, ctx: commands.Context):
        """
        `nick set` , `nick clear` , `nick lock` , `nick unlock` , `nick view`\n\n**Nickname Channel**\n`nick channel set` , `nick channel disable` , `nick channel config`\n\n**Nickname Restrictions**\n`nick restriction add` , `nick restriction remove` , `nick restriction length` , `nick restriction view`
        """

