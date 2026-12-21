from __future__ import annotations

import os
import discord
from discord.ext import commands

from utils import sync_emojis as se
from utils.config import BRAND_NAME, OWNER_IDS


class EmojiSyncCmd(commands.Cog):
    """Live Discord command to sync application emojis (adapted from REM-AIO)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(name="emojisync", help="Sync all local icons to this bot's Application Emojis (Owner only).")
    async def emojisync(self, ctx: commands.Context):
        if ctx.author.id not in OWNER_IDS:
            return await ctx.send("Only bot owners can run emoji sync.", ephemeral=True)

        await ctx.defer()
        token = os.getenv("TOKEN", "")
        if not token:
            return await ctx.send("`TOKEN` is missing from `.env`.")

        orig_restart = se._restart
        orig_env = os.environ.get("EMOJI_SYNC")
        restarted_note = False

        def _no_restart():
            nonlocal restarted_note
            restarted_note = True

        se._restart = _no_restart
        os.environ["EMOJI_SYNC"] = "true"
        try:
            await se.run_sync(token)
        finally:
            se._restart = orig_restart
            if orig_env is None:
                os.environ.pop("EMOJI_SYNC", None)
            else:
                os.environ["EMOJI_SYNC"] = orig_env

        desc = (
            "Finished syncing local icons from `bot/assets/icons/` to this bot's Application Emojis "
            "and patched all `.py` files with active emoji IDs."
        )
        if restarted_note:
            desc += "\n\nNew icons were uploaded! Restart the bot to reload updated emoji constants."
        await ctx.send(embed=discord.Embed(
            title=f"✅ {BRAND_NAME} Emoji Sync Complete",
            description=desc,
            color=0x2ECC71,
        ))


async def setup(bot: commands.Bot):
    await bot.add_cog(EmojiSyncCmd(bot))
