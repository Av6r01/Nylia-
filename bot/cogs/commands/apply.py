from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord import ui
from discord.ext import commands

from utils.config import BRAND_NAME, OWNER_IDS
from utils.emoji import SUCCESS, ERROR, ICON_THREAD, ICON_NICK, CELEBRATE

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "apply.db"


class ApplyReviewView(ui.View):
    def __init__(self, applicant_id: int, role_id: Optional[int]):
        super().__init__(timeout=None)
        self.applicant_id = applicant_id
        self.role_id = role_id

    @ui.button(label="Approve", style=discord.ButtonStyle.success, emoji=SUCCESS)
    async def approve(self, interaction: discord.Interaction, button: ui.Button):
        if not (interaction.user.id in OWNER_IDS or interaction.user.guild_permissions.manage_roles):
            return await interaction.response.send_message("Only staff can review applications.", ephemeral=True)
        member = interaction.guild.get_member(self.applicant_id) if interaction.guild else None
        note = ""
        if member and self.role_id:
            role = interaction.guild.get_role(self.role_id)
            if role:
                try:
                    await member.add_roles(role, reason=f"Application approved by {interaction.user}")
                    note = f"\nAssigned role: {role.mention}"
                except discord.HTTPException:
                    note = "\n*(Could not assign role — check hierarchy.)*"
        if member:
            try:
                await member.send(f"{CELEBRATE} Your application in **{interaction.guild.name}** was **approved**!{note}")
            except discord.HTTPException:
                pass
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content=f"{SUCCESS} **Approved** by {interaction.user.mention}{note}", view=self)

    @ui.button(label="Deny", style=discord.ButtonStyle.danger, emoji=ERROR)
    async def deny(self, interaction: discord.Interaction, button: ui.Button):
        if not (interaction.user.id in OWNER_IDS or interaction.user.guild_permissions.manage_roles):
            return await interaction.response.send_message("Only staff can review applications.", ephemeral=True)
        member = interaction.guild.get_member(self.applicant_id) if interaction.guild else None
        if member:
            try:
                await member.send(f"Your application in **{interaction.guild.name}** was **denied**.")
            except discord.HTTPException:
                pass
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(content=f"{ERROR} **Denied** by {interaction.user.mention}", view=self)


class ApplyModal(ui.Modal, title="Application Form"):
    def __init__(self, questions: list[str], review_ch_id: int, role_id: Optional[int]):
        super().__init__()
        self.questions = questions[:5] or ["Why do you want to apply?"]
        self.review_ch_id = review_ch_id
        self.role_id = role_id
        self.inputs: list[ui.TextInput] = []
        for q in self.questions:
            ti = ui.TextInput(label=q[:45], style=discord.TextStyle.paragraph, required=True, max_length=400)
            self.inputs.append(ti)
            self.add_item(ti)

    async def on_submit(self, interaction: discord.Interaction):
        ch = interaction.guild.get_channel(self.review_ch_id) if interaction.guild else None
        if not isinstance(ch, discord.TextChannel):
            return await interaction.response.send_message("Review channel is not configured properly.", ephemeral=True)
        embed = discord.Embed(
            title=f"{ICON_THREAD} New Application — {interaction.user.display_name}",
            description=f"**Applicant:** {interaction.user.mention} (`{interaction.user.id}`)",
            color=0x5865F2,
        )
        for q, ti in zip(self.questions, self.inputs):
            embed.add_field(name=q[:256], value=ti.value[:1024], inline=False)
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        await ch.send(embed=embed, view=ApplyReviewView(interaction.user.id, self.role_id))
        await interaction.response.send_message(f"{SUCCESS} Your application has been submitted for review!", ephemeral=True)


class ApplyButtonView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @ui.button(label="Apply Now", style=discord.ButtonStyle.primary, emoji=ICON_NICK, custom_id="nylia:apply:open")
    async def open_form(self, interaction: discord.Interaction, button: ui.Button):
        if not interaction.guild:
            return
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT review_channel_id, role_id, questions FROM apply_config WHERE guild_id = ?",
                (interaction.guild.id,),
            ) as cur:
                row = await cur.fetchone()
        if not row or not row[0]:
            return await interaction.response.send_message("Applications are not fully configured yet.", ephemeral=True)
        questions = json.loads(row[2] or "[]") or ["Why should we accept you?"]
        await interaction.response.send_modal(ApplyModal(questions, row[0], row[1]))


class Apply(commands.Cog):
    """Server application panel & review workflow (>apply)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS apply_config ("
                "guild_id INTEGER PRIMARY KEY, review_channel_id INTEGER, role_id INTEGER, "
                "title TEXT DEFAULT 'Staff Applications', "
                "description TEXT DEFAULT 'Click the button below to submit your application.', "
                "questions TEXT DEFAULT '[\"Why do you want to join?\", \"What experience do you have?\"]')"
            )
            await db.commit()
        self.bot.add_view(ApplyButtonView())

    @commands.group(name="apply", invoke_without_command=True, help="Configure and send application panels.")
    @commands.guild_only()
    async def apply(self, ctx: commands.Context):
        await self.apply_status(ctx)

    @apply.group(name="setup", invoke_without_command=True, help="Configure application settings.")
    @commands.guild_only()
    async def apply_setup(self, ctx: commands.Context):
        await self.apply_status(ctx)

    @apply_setup.command(name="review", help="Set the review channel for submitted applications.")
    @commands.guild_only()
    async def apply_review(self, ctx: commands.Context, channel: discord.TextChannel):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_guild):
            return await ctx.reply("You need **Manage Server** permission.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO apply_config (guild_id, review_channel_id) VALUES (?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET review_channel_id=excluded.review_channel_id",
                (ctx.guild.id, channel.id),
            )
            await db.commit()
        await ctx.reply(f"{SUCCESS} Application review channel set to {channel.mention}.", mention_author=False)

    @apply_setup.command(name="role", help="Set the role assigned on approval.")
    @commands.guild_only()
    async def apply_role(self, ctx: commands.Context, role: discord.Role):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_guild):
            return await ctx.reply("You need **Manage Server** permission.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO apply_config (guild_id, role_id) VALUES (?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET role_id=excluded.role_id",
                (ctx.guild.id, role.id),
            )
            await db.commit()
        await ctx.reply(f"{SUCCESS} Approval role set to {role.mention}.", mention_author=False)

    @apply_setup.command(name="questions", help="Set questions separated by | (max 5).")
    @commands.guild_only()
    async def apply_questions(self, ctx: commands.Context, *, questions: str):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_guild):
            return await ctx.reply("You need **Manage Server** permission.", mention_author=False)
        qs = [q.strip()[:45] for q in questions.split("|") if q.strip()][:5]
        if not qs:
            return await ctx.reply("Provide at least 1 question separated by `|`.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO apply_config (guild_id, questions) VALUES (?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET questions=excluded.questions",
                (ctx.guild.id, json.dumps(qs)),
            )
            await db.commit()
        await ctx.reply(f"{SUCCESS} Saved **{len(qs)}** question(s).", mention_author=False)

    @apply_setup.command(name="title", help="Set embed title and description separated by |.")
    @commands.guild_only()
    async def apply_title(self, ctx: commands.Context, *, text: str):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_guild):
            return await ctx.reply("You need **Manage Server** permission.", mention_author=False)
        parts = [p.strip() for p in text.split("|", 1)]
        title = parts[0][:200]
        desc = parts[1][:1000] if len(parts) > 1 else "Click the button below to apply."
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO apply_config (guild_id, title, description) VALUES (?, ?, ?) "
                "ON CONFLICT(guild_id) DO UPDATE SET title=excluded.title, description=excluded.description",
                (ctx.guild.id, title, desc),
            )
            await db.commit()
        await ctx.reply(f"{SUCCESS} Updated application panel title to **{title}**.", mention_author=False)

    @apply.command(name="status", help="View current application setup.")
    @commands.guild_only()
    async def apply_status(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT review_channel_id, role_id, title, description, questions FROM apply_config WHERE guild_id = ?",
                (ctx.guild.id,),
            ) as cur:
                row = await cur.fetchone()
        if not row:
            return await ctx.reply("Apply system not configured yet. Start with `>apply setup review #channel`.", mention_author=False)
        rev, role_id, title, desc, qs_raw = row
        qs = json.loads(qs_raw or "[]")
        embed = discord.Embed(title=f"{ICON_THREAD} {BRAND_NAME} Apply Config", color=0x5865F2)
        embed.add_field(name="Review Channel", value=f"<#{rev}>" if rev else "Not set", inline=True)
        embed.add_field(name="Approve Role", value=f"<@&{role_id}>" if role_id else "None", inline=True)
        embed.add_field(name="Title", value=title or "Staff Applications", inline=False)
        embed.add_field(name="Questions", value="\n".join(f"{i+1}. {q}" for i, q in enumerate(qs)) or "Default", inline=False)
        await ctx.reply(embed=embed, mention_author=False)

    @apply.group(name="embed", invoke_without_command=True, help="Send the application panel embed.")
    @commands.guild_only()
    async def apply_embed(self, ctx: commands.Context):
        await ctx.reply("Usage: `>apply embed send #channel`", mention_author=False)

    @apply_embed.command(name="send", help="Send the interactive application panel to a channel.")
    @commands.guild_only()
    async def apply_embed_send(self, ctx: commands.Context, channel: discord.TextChannel):
        if not (ctx.author.id in OWNER_IDS or ctx.author.guild_permissions.manage_guild):
            return await ctx.reply("You need **Manage Server** permission.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT title, description FROM apply_config WHERE guild_id = ?", (ctx.guild.id,)
            ) as cur:
                row = await cur.fetchone()
        title = row[0] if row and row[0] else "Staff Applications"
        desc = row[1] if row and row[1] else "Click the button below to submit your application."
        embed = discord.Embed(title=title, description=desc, color=0x5865F2)
        embed.set_footer(text=f"{BRAND_NAME} Applications")
        await channel.send(embed=embed, view=ApplyButtonView())
        await ctx.reply(f"{SUCCESS} Application panel sent to {channel.mention}.", mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(Apply(bot))
