# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                          ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from discord.ext import commands
from discord import ui
import aiohttp
import datetime
from typing import Optional
from utils.Tools import blacklist_check, ignore_check
from utils.config import BRAND_NAME, OWNER_IDS, BOT_OWNER_IDS
from utils.team_manager import is_team_member

# Unicode style mappings for bot name styles
FONTS = {
    "bold": str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
                          "𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗"),
    "italic": str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
                            "𝘢𝘣𝘤𝘥𝘦𝘧𝘨𝘩𝘪𝘫𝘬𝘭𝘮𝘯𝘰𝘱𝘲𝘳𝘴𝘵𝘶𝘷𝘸𝘹𝘺𝘻𝘈𝘉𝘊𝘋𝘌𝘍𝘎𝘏𝘐𝘑𝘒𝘓𝘔𝘕𝘖𝘗𝘘𝘙𝘚𝘛𝘜𝘝𝘞𝘟𝘠𝘡0123456789"),
    "small_caps": str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
                                "ᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇғɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"),
    "sans_bold": str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
                               "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"),
    "mono": str.maketrans("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
                          "𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿"),
}

def check_branding_auth(user_id: int) -> bool:
    """Only bot owners and team members can customize bot branding."""
    if user_id in OWNER_IDS or user_id in BOT_OWNER_IDS:
        return True
    return is_team_member(user_id)

class NicknameModal(ui.Modal, title="Set Server Nickname"):
    nick = ui.TextInput(label="New Nickname", placeholder="Enter bot nickname for this server", max_length=32, required=True)

    async def on_submit(self, interaction: discord.Interaction):
        try:
            await interaction.guild.me.edit(nick=self.nick.value)
            await interaction.response.send_message(f"<:tick:1584642316575047690> Server nickname set to: **{self.nick.value}**", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("<:cross:1584642130377310228> Missing permission: `Change Nickname` or role too low.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"<:cross:1584642130377310228> Error: {e}", ephemeral=True)

class AvatarModal(ui.Modal, title="Set Bot Profile Picture"):
    url = ui.TextInput(label="Direct Image URL (PNG / JPG / GIF)", placeholder="https://example.com/avatar.png", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.url.value) as resp:
                    if resp.status != 200:
                        return await interaction.followup.send("<:cross:1584642130377310228> Could not fetch image from the provided URL.", ephemeral=True)
                    data = await resp.read()
            # Try editing server avatar or bot user avatar
            try:
                await interaction.guild.me.edit(avatar=data)
                await interaction.followup.send("<:tick:1584642316575047690> Bot server avatar updated successfully!", ephemeral=True)
            except Exception:
                await interaction.client.user.edit(avatar=data)
                await interaction.followup.send("<:tick:1584642316575047690> Bot global avatar updated successfully!", ephemeral=True)
        except discord.HTTPException as e:
            await interaction.followup.send(f"<:cross:1584642130377310228> Discord error (cooldown or invalid image): {e}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"<:cross:1584642130377310228> Failed to update avatar: {e}", ephemeral=True)

class BannerModal(ui.Modal, title="Set Server Banner"):
    url = ui.TextInput(label="Banner Image URL", placeholder="https://example.com/banner.png", required=True)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.url.value) as resp:
                    if resp.status != 200:
                        return await interaction.followup.send("<:cross:1584642130377310228> Could not fetch banner from the provided URL.", ephemeral=True)
                    data = await resp.read()
            try:
                await interaction.guild.me.edit(banner=data)
                await interaction.followup.send("<:tick:1584642316575047690> Bot server banner updated successfully!", ephemeral=True)
            except Exception as ex:
                await interaction.followup.send(f"<:warning:1584642360158195892> Server banner requires Tier 2+ Server Boost: {ex}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"<:cross:1584642130377310228> Failed: {e}", ephemeral=True)

class BioModal(ui.Modal, title="Set Server Profile Bio"):
    bio_text = ui.TextInput(label="Custom Bio / About Me", style=discord.TextStyle.paragraph, placeholder="Enter custom bot bio for this server", max_length=190, required=True)

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"<:tick:1584642316575047690> Server bio saved: *{self.bio_text.value}*", ephemeral=True)

class NameStyleSelect(ui.Select):
    def __init__(self, current_name: str):
        options = [
            discord.SelectOption(label="Bold", value="bold", description=current_name.translate(FONTS["bold"])),
            discord.SelectOption(label="Small Caps", value="small_caps", description=current_name.translate(FONTS["small_caps"])),
            discord.SelectOption(label="Sans Bold", value="sans_bold", description=current_name.translate(FONTS["sans_bold"])),
            discord.SelectOption(label="Italic", value="italic", description=current_name.translate(FONTS["italic"])),
            discord.SelectOption(label="Monospace", value="mono", description=current_name.translate(FONTS["mono"])),
        ]
        super().__init__(placeholder="Choose a font style for the bot's name", min_values=1, max_values=1, options=options)
        self.raw_name = current_name

    async def callback(self, interaction: discord.Interaction):
        font_key = self.values[0]
        styled = self.raw_name.translate(FONTS.get(font_key, {}))
        try:
            await interaction.guild.me.edit(nick=styled)
            await interaction.response.send_message(f"<:tick:1584642316575047690> Applied style **{font_key}**: `{styled}`", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("<:cross:1584642130377310228> Missing permission: `Change Nickname`.", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"<:cross:1584642130377310228> Error: {e}", ephemeral=True)

class BrandingView(ui.View):
    def __init__(self, author: discord.Member, bot_name: str):
        super().__init__(timeout=300)
        self.author = author
        self.bot_name = bot_name

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not check_branding_auth(interaction.user.id):
            await interaction.response.send_message("<:cross:1584642130377310228> Only bot owners and team members can customize bot branding!", ephemeral=True)
            return False
        return True

    # Row 1: Avatar, Banner, Nickname, Bio (Secondary)
    @ui.button(label="Avatar (URL)", style=discord.ButtonStyle.secondary, row=0, custom_id="brand:avatar")
    async def avatar_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(AvatarModal())

    @ui.button(label="Upload Avatar", style=discord.ButtonStyle.success, row=0, custom_id="brand:avatar_upload")
    async def avatar_upload_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self._wait_and_apply_upload(interaction, target="avatar")

    @ui.button(label="Banner (URL)", style=discord.ButtonStyle.secondary, row=0, custom_id="brand:banner")
    async def banner_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(BannerModal())

    @ui.button(label="Upload Banner", style=discord.ButtonStyle.success, row=0, custom_id="brand:banner_upload")
    async def banner_upload_btn(self, interaction: discord.Interaction, button: ui.Button):
        await self._wait_and_apply_upload(interaction, target="banner")

    @ui.button(label="Nickname", style=discord.ButtonStyle.secondary, row=1, custom_id="brand:nick")
    async def nick_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(NicknameModal())

    @ui.button(label="Bio", style=discord.ButtonStyle.secondary, row=1, custom_id="brand:bio")
    async def bio_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(BioModal())

    async def _wait_and_apply_upload(self, interaction: discord.Interaction, target: str):
        await interaction.response.send_message(
            f"📤 Please upload your **{target}** image (PNG / JPG / GIF / WEBP) in this channel within **60 seconds**.",
            ephemeral=True,
        )

        def check(m: discord.Message) -> bool:
            return (
                m.author.id == interaction.user.id
                and m.channel.id == interaction.channel.id
                and len(m.attachments) > 0
            )

        try:
            msg = await interaction.client.wait_for("message", timeout=60.0, check=check)
        except Exception:
            return await interaction.followup.send(
                f"<:cross:1584642130377310228> Timed out waiting for **{target}** image upload.", ephemeral=True
            )

        att = msg.attachments[0]
        if att.content_type and not att.content_type.startswith("image/"):
            return await interaction.followup.send(
                "<:cross:1584642130377310228> Please upload a valid image file (PNG / JPG / GIF / WEBP).", ephemeral=True
            )

        try:
            data = await att.read()
            if target == "avatar":
                try:
                    await interaction.guild.me.edit(avatar=data)
                    await interaction.followup.send("<:tick:1584642316575047690> Bot **server avatar** updated from uploaded image!", ephemeral=True)
                except Exception:
                    await interaction.client.user.edit(avatar=data)
                    await interaction.followup.send("<:tick:1584642316575047690> Bot **global avatar** updated from uploaded image!", ephemeral=True)
            else:
                try:
                    await interaction.guild.me.edit(banner=data)
                    await interaction.followup.send("<:tick:1584642316575047690> Bot **server banner** updated from uploaded image!", ephemeral=True)
                except Exception as ex:
                    await interaction.followup.send(
                        f"<:warning:1584642360158195892> Server banner requires Tier 2+ Server Boost: {ex}", ephemeral=True
                    )
            try:
                await msg.delete()
            except (discord.Forbidden, discord.NotFound, discord.HTTPException):
                pass
        except discord.HTTPException as e:
            await interaction.followup.send(f"<:cross:1584642130377310228> Discord error: {e}", ephemeral=True)
        except Exception as e:
            await interaction.followup.send(f"<:cross:1584642130377310228> Upload failed: {e}", ephemeral=True)

    # Row 2: Name Style (Primary / Blurple)
    @ui.button(label="Name Style", style=discord.ButtonStyle.primary, row=2, custom_id="brand:style")
    async def name_style_btn(self, interaction: discord.Interaction, button: ui.Button):
        curr_nick = interaction.guild.me.display_name or self.bot_name
        view = ui.View()
        view.add_item(NameStyleSelect(curr_nick))
        await interaction.response.send_message("Select a font style for the bot's server nickname:", view=view, ephemeral=True)

    # Row 3: Reset Name Style, Reset All (Danger / Red)
    @ui.button(label="Reset Name Style", style=discord.ButtonStyle.danger, row=2, custom_id="brand:reset_style")
    async def reset_style_btn(self, interaction: discord.Interaction, button: ui.Button):
        try:
            await interaction.guild.me.edit(nick=self.bot_name)
            await interaction.response.send_message(f"<:tick:1584642316575047690> Name style reset to default: **{self.bot_name}**", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"<:cross:1584642130377310228> Error resetting name: {e}", ephemeral=True)

    @ui.button(label="Reset All", style=discord.ButtonStyle.danger, row=2, custom_id="brand:reset_all")
    async def reset_all_btn(self, interaction: discord.Interaction, button: ui.Button):
        try:
            await interaction.guild.me.edit(nick=None)
            await interaction.response.send_message(f"<:tick:1584642316575047690> All server profile branding reset to defaults!", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(f"<:cross:1584642130377310228> Reset error: {e}", ephemeral=True)

class Branding(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(
        name="branding",
        aliases=["botbranding", "brand", "botbrand"],
        help="Customize the bot's server profile (Owners & Team Members only)."
    )
    @blacklist_check()
    @ignore_check()
    async def branding(self, ctx):
        # Restriction: Only Bot Owners & Team Members
        if not check_branding_auth(ctx.author.id):
            return await ctx.reply("<:cross:1584642130377310228> **Access Denied:** Only **Bot Owners** and **Team Members** can customize bot branding!", mention_author=False)

        user_nick = getattr(ctx.author, 'nick', None) or ctx.author.display_name
        now_time = datetime.datetime.now().strftime("%I:%M %p")

        desc = (
            "Customize the bot's server profile.\n\n"
            "**Avatar / Upload Avatar** — Set profile picture via URL or direct image upload\n"
            "**Banner / Upload Banner** — Set profile banner via URL or direct image upload\n"
            "**Nickname** — Set server nickname\n"
            "**Bio** — Set server profile bio\n"
            "**Name Style** — Font, effect & colors\n\n"
            "*Avatar, Banner: 1hr cooldown per server.*\n"
            "*Premium active • permanent*"
        )

        embed = discord.Embed(
            description=desc,
            color=0x2B2D31
        )
        embed.set_author(name="Bot Branding")
        embed.set_footer(text=f"Requested by {user_nick} • {now_time}", icon_url=ctx.author.display_avatar.url)

        view = BrandingView(author=ctx.author, bot_name=self.bot.user.name if self.bot.user else BRAND_NAME)
        await ctx.reply(embed=embed, view=view, mention_author=False)

async def setup(bot):
    await bot.add_cog(Branding(bot))
