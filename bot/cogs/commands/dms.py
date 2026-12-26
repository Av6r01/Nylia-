# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

import discord
from discord.ui import LayoutView, TextDisplay, Separator, Container, Button, ActionRow
from discord.ext import commands
from utils.cv2 import CV2, build_container
from utils.config import STAFF_IDS


class SuccessView(LayoutView):
    def __init__(self, member):
        super().__init__(timeout=None)
        self.member = member

        self.add_item(
            build_container(
                TextDisplay("**Message Sent**"),
                Separator(visible=True),
                TextDisplay(
                    f"<:tick:1584642316575047690> Your message has been successfully sent to **{member.name}**"
                ),
            )
        )


class ErrorView(LayoutView):
    def __init__(self, member):
        super().__init__(timeout=None)
        self.member = member

        self.add_item(
            build_container(
                TextDisplay("**Delivery Failed**"),
                Separator(visible=True),
                TextDisplay(
                    f"<:cross:1584642130377310228> Could not send the message. **{member.name}** may have their DMs disabled."
                ),
            )
        )


class GenericErrorView(LayoutView):
    def __init__(self, error):
        super().__init__(timeout=None)
        self.error = error

        self.add_item(
            build_container(
                TextDisplay("**Error Occurred**"),
                Separator(visible=True),
                TextDisplay(f"🤔 Something went wrong. Error: {error}"),
            )
        )


class PermissionErrorView(LayoutView):
    def __init__(self):
        super().__init__(timeout=None)

        self.add_item(
            build_container(
                TextDisplay("**Permission Denied**"),
                Separator(visible=True),
                TextDisplay("<:cross:1584642130377310228> You do not have permission to use this command."),
            )
        )


class StaffDMCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="dmstaff")
    async def dm_staff(self, ctx, member: discord.Member, *, message: str):
        if ctx.author.id not in STAFF_IDS:
            view = PermissionErrorView()
            await ctx.reply(view=view)
            return

        try:
            embed = discord.Embed(
                title="📢 A Message from the Staff Team",
                description=message,
                color=0xFF0000,
            )
            embed.set_footer(text=f"This message was sent by {ctx.author.name}.")

            await member.send(embed=embed)

            view = SuccessView(member)
            await ctx.reply(view=view)

        except discord.Forbidden:
            view = ErrorView(member)
            await ctx.reply(view=view)
        except Exception as e:
            view = GenericErrorView(str(e))
            await ctx.reply(view=view)
            print(f"Error in dmstaff command: {e}")


    @commands.command(
        name="senddm",
        aliases=["msguser", "userdm"],
        help="Send a direct message to a user via the bot (Owner, Staff, or Admin).",
        usage="senddm <@user> <message>",
    )
    async def dm_user(self, ctx, member: discord.Member, *, message: str):
        is_admin = bool(
            ctx.guild and getattr(ctx.author, "guild_permissions", None) and ctx.author.guild_permissions.administrator
        )
        if ctx.author.id not in STAFF_IDS and not is_admin:
            await ctx.reply(view=PermissionErrorView(), mention_author=False)
            return

        try:
            embed = discord.Embed(
                title=f"📩 Message from {ctx.guild.name if ctx.guild else 'Staff'}",
                description=message,
                color=0x5865F2,
                timestamp=discord.utils.utcnow(),
            )
            if ctx.guild and ctx.guild.icon:
                embed.set_thumbnail(url=ctx.guild.icon.url)
            embed.set_footer(text=f"Sent by {ctx.author}", icon_url=ctx.author.display_avatar.url)
            await member.send(embed=embed)
            await ctx.reply(view=SuccessView(member), mention_author=False)
        except discord.Forbidden:
            await ctx.reply(view=ErrorView(member), mention_author=False)
        except Exception as e:
            await ctx.reply(view=GenericErrorView(str(e)), mention_author=False)


async def setup(bot):
    await bot.add_cog(StaffDMCog(bot))
