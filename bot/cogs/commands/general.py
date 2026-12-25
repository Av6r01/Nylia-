# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/av6r01                       ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/av6r01                          ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import asyncio
import hashlib
import random
import re
import string
from typing import Optional, Union

import aiohttp
import discord
from discord import ButtonStyle
from discord.ext import commands
from discord.ext.commands.errors import BadArgument
from discord.ui import ActionRow, Button, LayoutView, MediaGallery, Separator, TextDisplay, View

from utils.Tools import blacklist_check, ignore_check
from utils.config import BotName
from utils.cv2 import CV2, build_container
from utils.emoji import CROSS, TICK, ZWARNING, NYLIACONNECTION, NYLIALINKS

lawda = [
    '8', '3821', '23', '21', '313', '43', '29', '76', '11', '9',
    '44', '470', '318', '26', '69',
]


class AvatarView(View):
    def __init__(self, user: discord.User, member: Union[discord.Member, discord.User], author_id: int, banner_url: Optional[str]):
        super().__init__()
        self.user = user
        self.member = member
        self.author_id = author_id
        self.banner_url = banner_url

        if self.user.avatar:
            if self.user.avatar.is_animated():
                self.add_item(Button(label='GIF', url=self.user.avatar.with_format('gif').url, style=ButtonStyle.link))
            self.add_item(Button(label='PNG', url=self.user.avatar.with_format('png').url, style=ButtonStyle.link))
            self.add_item(Button(label='JPEG', url=self.user.avatar.with_format('jpg').url, style=ButtonStyle.link))
            self.add_item(Button(label='WEBP', url=self.user.avatar.with_format('webp').url, style=ButtonStyle.link))
        else:
            self.add_item(Button(label='PNG', url=self.user.default_avatar.url, style=ButtonStyle.link))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "Uh oh! That message doesn't belong to you. You must run this command to interact with it.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(label='Server Avatar', style=ButtonStyle.success, custom_id='server_avatar_button')
    async def server_avatar(self, interaction: discord.Interaction, button: Button):
        if not isinstance(self.member, discord.Member) or not self.member.guild_avatar:
            await interaction.response.send_message(
                "This user doesn't have a different guild avatar.",
                ephemeral=True,
            )
            return
        if not interaction.message or not interaction.message.embeds:
            await interaction.response.send_message("Unable to update embed image.", ephemeral=True)
            return
        embed = interaction.message.embeds[0]
        embed.set_image(url=self.member.guild_avatar.url)
        await interaction.response.edit_message(embed=embed)

    @discord.ui.button(label='User Banner', style=ButtonStyle.success, custom_id='banner_button')
    async def banner(self, interaction: discord.Interaction, button: Button):
        if not self.banner_url:
            await interaction.response.send_message(
                "This user doesn't have a banner.",
                ephemeral=True,
            )
            return
        if not interaction.message or not interaction.message.embeds:
            await interaction.response.send_message("Unable to update embed image.", ephemeral=True)
            return
        embed = interaction.message.embeds[0]
        embed.set_image(url=self.banner_url)
        await interaction.response.edit_message(embed=embed)


class General(commands.Cog):
    def __init__(self, bot, *args, **kwargs):
        self.bot = bot
        self._session: Optional[aiohttp.ClientSession] = None
        self._URL_REGEX = r'(?P<url><[^: >]+:\/[^ >]+>|(?:https?|steam):\/\/[^\s<]+[^<.,:;"\'\\]\s])'
        self.color = 0xFF0000

    def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def cog_unload(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

    @commands.hybrid_command(
        usage="Avatar <member>",
        name='avatar',
        aliases=['av'],
        help="Get User avatar/Guild avatar & Banner of a user.",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def _user(self, ctx: commands.Context, member: Optional[Union[discord.Member, discord.User]] = None):
        try:
            target = member or ctx.author
            user = await self.bot.fetch_user(target.id)
            banner_url = user.banner.url if user.banner else None

            if user.avatar:
                description = (
                    f"[`PNG`]({user.avatar.with_format('png').url}) | "
                    f"[`JPG`]({user.avatar.with_format('jpg').url}) | "
                    f"[`WEBP`]({user.avatar.with_format('webp').url})"
                )
                if user.avatar.is_animated():
                    description += f" | [`GIF`]({user.avatar.with_format('gif').url})"
                image_url = user.avatar.url
            else:
                description = f"[`PNG`]({user.default_avatar.url})"
                image_url = user.default_avatar.url

            if banner_url:
                description += f" | [`Banner`]({banner_url})"

            embed = discord.Embed(color=self.color, description=description)
            embed.set_author(name=f"{target}", icon_url=target.display_avatar.url)
            embed.set_image(url=image_url)
            embed.set_footer(
                text=f"Requested By {ctx.author}",
                icon_url=ctx.author.display_avatar.url,
            )

            view = AvatarView(user, target, ctx.author.id, banner_url)
            await ctx.send(embed=embed, view=view)
        except Exception as e:
            await ctx.reply(view=CV2(f"{CROSS} Error", f"Could not fetch avatar: `{e}`"))

    @commands.hybrid_command(
        name="servericon",
        help="Get the server icon",
        usage="Servericon",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def servericon(self, ctx: commands.Context):
        server = ctx.guild
        if server is None:
            await ctx.reply(view=CV2(f"{CROSS} Error", "This command can only be used in a server."))
            return
        if server.icon is None:
            await ctx.reply(view=CV2(f"{CROSS} Error", "This server does not have an icon."))
            return

        webp = server.icon.with_format('webp')
        jpg = server.icon.with_format('jpg')
        png = server.icon.with_format('png')

        links = f"[`PNG`]({png}) | [`JPG`]({jpg}) | [`WEBP`]({webp})"
        if server.icon.is_animated():
            gif = server.icon.with_format('gif')
            links += f" | [`GIF`]({gif})"

        view = LayoutView(timeout=None)
        gallery = MediaGallery()
        gallery.add_item(media=server.icon.url)
        dl_btn = Button(label="Download Icon", url=server.icon.url, style=ButtonStyle.link)
        view.add_item(build_container(
            TextDisplay(f"**{server}'s Icon**"),
            Separator(visible=True),
            TextDisplay(links),
            gallery,
            ActionRow(dl_btn),
        ))
        await ctx.send(view=view)

    @commands.hybrid_command(
        name="membercount",
        help="Get total member count of the server",
        usage="membercount",
        aliases=["mc"],
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def membercount(self, ctx: commands.Context):
        if ctx.guild is None:
            await ctx.reply(view=CV2(f"{CROSS} Error", "This command can only be used in a server."))
            return

        total_members = len(ctx.guild.members)
        total_humans = sum(1 for m in ctx.guild.members if not m.bot)
        total_bots = sum(1 for m in ctx.guild.members if m.bot)

        online = sum(1 for m in ctx.guild.members if m.status == discord.Status.online)
        offline = sum(1 for m in ctx.guild.members if m.status == discord.Status.offline)
        idle = sum(1 for m in ctx.guild.members if m.status == discord.Status.idle)
        dnd = sum(1 for m in ctx.guild.members if m.status == discord.Status.do_not_disturb)

        stats_text = (
            f"**__Count Stats:__**\n"
            f"Total Members: {total_members}\nTotal Humans: {total_humans}\nTotal Bots: {total_bots}\n\n"
            f"**__Presence Stats:__**\n"
            f"Online: {online} | DND: {dnd} | Idle: {idle} | Offline: {offline}"
        )
        await ctx.send(view=CV2("Member Statistics", stats_text))

    @commands.hybrid_command(name="poll", usage="Poll <message>")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def poll(self, ctx: commands.Context, *, message: str):
        msg = await ctx.send(view=CV2(f"**Poll raised by {ctx.author}!**", message))
        await msg.add_reaction(TICK)
        await msg.add_reaction(CROSS)

    @commands.command(
        name="hack",
        help="hack someone's discord account",
        usage="Hack <member>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def hack(self, ctx: commands.Context, member: discord.Member):
        status_msg = await ctx.send(f"Processing to Hack {member.mention}...")
        await asyncio.sleep(2)
        random_pass = random.choice(lawda)
        random_pass2 = ''.join(random.choices(string.ascii_letters + string.digits, k=3))
        email_user = ''.join(c for c in member.name if c.isalnum())
        hack_text = (
            f"**User:** {member.mention}\n"
            f"**E-Mail:** {email_user}{random_pass}@gmail.com\n"
            f"**Account Password:** {member.name}@{random_pass2}"
        )
        await ctx.send(view=CV2(f"Hacked {member.display_name}!", hack_text))
        try:
            await status_msg.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass

    @commands.command(name="token", usage="Token <member>")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def token(self, ctx: commands.Context, user: Optional[discord.Member] = None):
        chars = [
            "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N",
            "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "_",
            "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n",
            "ñ", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z", "0",
            "1", "2", "3", "4", "5", "6", "7", "8", "9",
        ]
        generated = ''.join(random.choices(chars, k=59))
        target = user or ctx.author
        await ctx.send(view=CV2("🔐 Token", f"{target.mention}'s token: `{generated}`"))

    @commands.command(name="users", help=f"checks total users of {BotName}.")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def users(self, ctx: commands.Context):
        total_users = sum(g.member_count for g in self.bot.guilds if g.member_count is not None)
        guilds = len(self.bot.guilds)
        await ctx.send(view=CV2(f"{BotName} Users", f"❯ Total of __**{total_users}**__ Users in **{guilds}** Guilds"))

    @commands.command(name="wizz", usage="Wizz")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def wizz(self, ctx: commands.Context):
        if ctx.guild is None:
            await ctx.reply(view=CV2(f"{CROSS} Error", "This command can only be used in a server."))
            return

        messages = [
            await ctx.send(f"`Wizzing {ctx.guild.name}, will take 22 seconds to complete`"),
            await ctx.send("Changing all guild settings..."),
            await ctx.send(f"Deleting **{len(ctx.guild.roles)}** Roles..."),
        ]
        await asyncio.sleep(1)
        messages.append(await ctx.send(f"Deleting **{len(ctx.guild.channels)}** Channels..."))
        await asyncio.sleep(1)
        messages.append(await ctx.send("Deleting Webhooks..."))
        messages.append(await ctx.send("Deleting emojis"))
        await asyncio.sleep(1)
        messages.append(await ctx.send("Installing Ban Wave.."))
        await asyncio.sleep(1)

        for msg in messages:
            try:
                await msg.delete()
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass

        bot_name = self.bot.user.name if self.bot.user else BotName
        await ctx.send(view=CV2(bot_name, f"**{ZWARNING} Successfully Wizzed {ctx.guild.name}**"))

    @commands.hybrid_command(
        name="urban",
        description="Searches for specified phrase on urbandictionary",
        help="Get meaning of specified phrase",
        usage="Urban <phrase>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def urban(self, ctx: commands.Context, *, phrase: str):
        session = self._get_session()
        try:
            async with session.get(
                "https://api.urbandictionary.com/v0/define",
                params={"term": phrase},
            ) as urb:
                if urb.status != 200:
                    await ctx.reply(view=CV2(f"{CROSS} Error", "Urban Dictionary is currently unavailable."))
                    return
                data = await urb.json()
        except aiohttp.ClientError:
            await ctx.reply(view=CV2(f"{CROSS} Error", "Failed to reach Urban Dictionary."))
            return

        entries = data.get("list") or []
        if not entries:
            await ctx.reply(view=CV2(f"{CROSS} Not Found", f"No definition found for \"{phrase}\"."))
            return

        entry = entries[0]
        definition = entry.get('definition', '').replace('[', '').replace(']', '')
        example = entry.get('example', '').replace('[', '').replace(']', '')
        author = entry.get('author', 'Unknown').replace('[', '').replace(']', '')
        written_on = entry.get('written_on', 'Unknown').replace('[', '').replace(']', '')

        urban_text = (
            f"**__Definition:__**\n{definition}\n\n"
            f"**__Example:__**\n{example}\n\n"
            f"**__Author:__** {author}\n"
            f"**__Written On:__** {written_on}"
        )
        temp = await ctx.reply(view=CV2(f"Meaning of \"{phrase}\"", urban_text), mention_author=True)
        await asyncio.sleep(45)
        try:
            await temp.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass
        if ctx.interaction is None and ctx.message is not None:
            try:
                await ctx.message.delete()
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass

    @commands.command(
        name="rickroll",
        help="Detects if provided url is a rick-roll",
        usage="Rickroll <url>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def rickroll(self, ctx: commands.Context, *, url: str):
        if not re.match(self._URL_REGEX, url):
            raise BadArgument("Invalid URL")

        phrases = [
            "rickroll", "rick roll", "rick astley", "never gonna give you up",
        ]
        session = self._get_session()
        try:
            async with session.get(url, allow_redirects=True) as resp:
                raw = await resp.read()
        except aiohttp.ClientError as e:
            await ctx.reply(view=CV2(f"{CROSS} Error", f"Could not fetch URL: `{e}`"), mention_author=True)
            return

        source = raw.decode("utf-8", errors="ignore").lower()
        is_rickroll = bool(re.findall('|'.join(phrases), source, re.MULTILINE | re.IGNORECASE))
        title = "Rick Roll {} in webpage".format("was found" if is_rickroll else "was not found")
        await ctx.reply(
            view=CV2(title, "🎵 Never gonna give you up..." if is_rickroll else f"{TICK} Safe to click!"),
            mention_author=True,
        )

    @commands.command(
        name="hash",
        help="Hashes provided text with provided algorithm",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def hash(self, ctx: commands.Context, algorithm: str, *, message: str):
        encoded = message.encode("utf-8")
        algos: dict[str, str] = {
            "md5": hashlib.md5(encoded).hexdigest(),
            "sha1": hashlib.sha1(encoded).hexdigest(),
            "sha224": hashlib.sha224(encoded).hexdigest(),
            "sha3_224": hashlib.sha3_224(encoded).hexdigest(),
            "sha256": hashlib.sha256(encoded).hexdigest(),
            "sha3_256": hashlib.sha3_256(encoded).hexdigest(),
            "sha384": hashlib.sha384(encoded).hexdigest(),
            "sha3_384": hashlib.sha3_384(encoded).hexdigest(),
            "sha512": hashlib.sha512(encoded).hexdigest(),
            "sha3_512": hashlib.sha3_512(encoded).hexdigest(),
            "blake2b": hashlib.blake2b(encoded).hexdigest(),
            "blake2s": hashlib.blake2s(encoded).hexdigest(),
        }
        key = algorithm.lower()
        if key not in algos:
            hash_lines = "\n".join(f"**{algo}:** `{digest}`" for algo, digest in algos.items())
        else:
            hash_lines = f"**{algorithm}:** `{algos[key]}`"
        await ctx.reply(view=CV2(f"Hashed \"{message}\"", hash_lines), mention_author=True)

    @commands.command(
        name="invite",
        aliases=['invite-bot'],
        description="Get Support & Bot invite link!",
    )
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def invite(self, ctx: commands.Context):
        bot_id = ctx.bot.user.id if ctx.bot.user else 1396114795102470196
        invite_text = (
            "```Empower your server with blazing-fast features and 24/7 support!```\n"
            f"{NYLIALINKS} **Quick Actions**\n"
            f">>> **[Invite {BotName}](https://discord.com/oauth2/authorize?client_id={bot_id}&permissions=8&integration_type=0&scope=bot+applications.commands)**\n"
            "**[Support Server](https://discord.gg/nylia)**"
        )
        await ctx.send(view=CV2(f"{NYLIACONNECTION} {BotName} Integration Hub!", invite_text))

    async def _get_or_create_webhook(self, channel: discord.TextChannel, name: Optional[str] = None) -> Optional[discord.Webhook]:
        me = channel.guild.me
        if not me or not channel.permissions_for(me).manage_webhooks:
            return None
        wh_name = name or f"{BotName} Webhook"
        try:
            webhooks = await channel.webhooks()
            for wh in webhooks:
                if wh.name == wh_name and wh.token:
                    return wh
            avatar_bytes = None
            if self.bot.user:
                try:
                    avatar_bytes = await self.bot.user.display_avatar.read()
                except Exception:
                    avatar_bytes = None
            return await channel.create_webhook(name=wh_name, avatar=avatar_bytes, reason=f"{BotName} webhook delivery")
        except (discord.Forbidden, discord.HTTPException):
            return None

    @commands.command(
        name="say",
        aliases=["echo", "botmsg"],
        help="Make the bot repeat your exact message (preserves mentions) and delete your command.",
        usage="say <message>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.has_permissions(manage_messages=True)
    @commands.cooldown(1, 2, commands.BucketType.user)
    async def say(self, ctx: commands.Context, *, message: str):
        ref = ctx.message.reference if ctx.message else None
        allow_everyone = bool(
            ctx.guild and getattr(ctx.author, "guild_permissions", None) and ctx.author.guild_permissions.mention_everyone
        )
        mentions = discord.AllowedMentions(users=True, roles=True, everyone=allow_everyone, replied_user=False)
        try:
            if ctx.message is not None:
                await ctx.message.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass

        reply_target = None
        if ref and ref.message_id:
            try:
                reply_target = await ctx.channel.fetch_message(ref.message_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                reply_target = None

        if reply_target is not None:
            await reply_target.reply(message, allowed_mentions=mentions)
        else:
            await ctx.channel.send(message, allowed_mentions=mentions)

    @commands.command(
        name="whsay",
        aliases=["hooksay", "webhook"],
        help="Send a message via webhook (deletes your command message).",
        usage="whsay [#channel] <message>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    @commands.has_permissions(manage_webhooks=True)
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def whsay(self, ctx: commands.Context, channel: Optional[discord.TextChannel] = None, *, message: str):
        target_ch = channel or ctx.channel
        try:
            if ctx.message is not None:
                await ctx.message.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass

        allow_everyone = bool(
            getattr(ctx.author, "guild_permissions", None) and ctx.author.guild_permissions.mention_everyone
        )
        mentions = discord.AllowedMentions(users=True, roles=True, everyone=allow_everyone)

        wh = await self._get_or_create_webhook(target_ch, name=f"{BotName}")
        if wh is not None:
            avatar_url = self.bot.user.display_avatar.url if self.bot.user else None
            await wh.send(
                content=message,
                username=BotName,
                avatar_url=avatar_url,
                allowed_mentions=mentions,
            )
        else:
            await target_ch.send(message, allowed_mentions=mentions)

    @commands.command(
        name="announce",
        aliases=["ann", "whannounce"],
        help="Send a clean announcement via webhook (falls back to bot send if Manage Webhooks is missing).",
        usage="announce [#channel] <message>",
    )
    @blacklist_check()
    @ignore_check()
    @commands.guild_only()
    @commands.has_permissions(manage_messages=True)
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def announce(self, ctx: commands.Context, channel: Optional[discord.TextChannel] = None, *, message: str):
        target_ch = channel or ctx.channel
        try:
            if ctx.message is not None:
                await ctx.message.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass

        embed = discord.Embed(
            title=f"📢 {BotName} Announcement",
            description=message,
            color=0x5865F2,
            timestamp=discord.utils.utcnow(),
        )
        if ctx.guild.icon:
            embed.set_thumbnail(url=ctx.guild.icon.url)
        embed.set_footer(text=f"Announced by {ctx.author}", icon_url=ctx.author.display_avatar.url)

        wh = await self._get_or_create_webhook(target_ch, name=f"{BotName}")
        if wh is not None:
            avatar_url = self.bot.user.display_avatar.url if self.bot.user else None
            await wh.send(embed=embed, username=BotName, avatar_url=avatar_url)
        else:
            await target_ch.send(embed=embed)
