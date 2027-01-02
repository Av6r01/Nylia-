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

import os
import discord
from utils.emoji import CROSS, TICK
from discord.ext import commands, tasks
from discord import ui
import asyncio
from utils.Tools import *
from utils import embed_builder as eb
import re


class EmbedBuilder(ui.LayoutView):
    def __init__(self, ctx):
        super().__init__(timeout=180)
        self.ctx = ctx
        self.message = None
        self.embed_data = {
            "title": "Edit your Embed!",
            "description": "Select Options from the menu below to customize.",
            "color": 0xFF0000,
            "thumbnail": None,
            "image": None,
            "footer_text": None,
            "footer_icon": None,
            "author_text": None,
            "author_icon": None,
            "fields": []
        }
        self.container = ui.Container(accent_color=None)
        self._build_view()
        self.add_item(self.container)

    def _get_preview(self):
        d = self.embed_data
        lines = []
        if d["title"]:
            lines.append(f"**Title:** {d['title']}")
        if d["description"]:
            lines.append(f"**Description:** {d['description']}")
        if d["color"]:
            lines.append(f"**Color:** `#{d['color']:06X}`")
        if d["thumbnail"]:
            lines.append(f"**Thumbnail:** [Set]({d['thumbnail']})")
        if d["image"]:
            lines.append(f"**Image:** [Set]({d['image']})")
        if d["footer_text"]:
            lines.append(f"**Footer:** {d['footer_text']}")
        if d["footer_icon"]:
            lines.append(f"**Footer Icon:** [Set]({d['footer_icon']})")
        if d["author_text"]:
            lines.append(f"**Author:** {d['author_text']}")
        if d["author_icon"]:
            lines.append(f"**Author Icon:** [Set]({d['author_icon']})")
        if d["fields"]:
            for i, f in enumerate(d["fields"]):
                lines.append(f"**Field {i+1}:** {f['name']} — {f['value']}")
        return "\n".join(lines) if lines else "No properties set yet."

    def _build_view(self):
        self.container.clear_items()

        self.container.add_item(ui.TextDisplay("# Embed Builder"))
        self.container.add_item(ui.Separator())
        self.container.add_item(ui.TextDisplay(self._get_preview()))
        self.container.add_item(ui.Separator())
        self.container.add_item(ui.TextDisplay("*Select an option to edit. Respond within 30 seconds.*"))

        # Select menu
        select = ui.Select(
            placeholder="Choose an option to edit the Embed",
            min_values=1, max_values=1,
            options=[
                discord.SelectOption(label="Title", description="Edit the title"),
                discord.SelectOption(label="Description", description="Edit the description"),
                discord.SelectOption(label="Add Field", description="Add a field"),
                discord.SelectOption(label="Color", description="Edit the color (hex)"),
                discord.SelectOption(label="Thumbnail", description="Set thumbnail URL"),
                discord.SelectOption(label="Image", description="Set image URL"),
                discord.SelectOption(label="Footer Text", description="Edit footer text"),
                discord.SelectOption(label="Footer Icon", description="Set footer icon URL"),
                discord.SelectOption(label="Author Text", description="Edit author text"),
                discord.SelectOption(label="Author Icon", description="Set author icon URL"),
            ]
        )
        select.callback = self._select_callback
        self.container.add_item(ui.ActionRow(select))

        # Buttons
        send_btn = ui.Button(label="Send Embed", emoji=TICK, style=discord.ButtonStyle.success)
        send_btn.callback = self._send_callback
        cancel_btn = ui.Button(label="Cancel Setup", emoji=CROSS, style=discord.ButtonStyle.danger)
        cancel_btn.callback = self._cancel_callback
        self.container.add_item(ui.ActionRow(send_btn, cancel_btn))

    def _build_embed(self):
        """Build a real discord.Embed from stored data"""
        d = self.embed_data
        embed = discord.Embed(
            title=d["title"],
            description=d["description"],
            color=d["color"]
        )
        if d["thumbnail"]:
            embed.set_thumbnail(url=d["thumbnail"])
        if d["image"]:
            embed.set_image(url=d["image"])
        if d["footer_text"] or d["footer_icon"]:
            embed.set_footer(text=d["footer_text"] or "", icon_url=d["footer_icon"] or None)
        if d["author_text"] or d["author_icon"]:
            embed.set_author(name=d["author_text"] or "", icon_url=d["author_icon"] or None)
        for field in d["fields"]:
            embed.add_field(name=field["name"], value=field["value"], inline=False)
        return embed

    async def _select_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("This builder doesn't belong to you.", ephemeral=True)
            return
        await interaction.response.defer()

        value = interaction.data["values"][0]

        def chk(m):
            return m.channel.id == self.ctx.channel.id and m.author.id == self.ctx.author.id

        prompts = {
            "Title": "Enter the **Title** of the embed:",
            "Description": "Enter the **Description** of the embed:",
            "Color": "Enter the color as a hex value (e.g., `#FF0000`):",
            "Thumbnail": "Enter the **Thumbnail URL**:",
            "Image": "Enter the **Image URL**:",
            "Footer Text": "Enter the **Footer text**:",
            "Footer Icon": "Enter the **Footer icon URL**:",
            "Author Text": "Enter the **Author text**:",
            "Author Icon": "Enter the **Author icon URL**:",
            "Add Field": "Enter the **Field title**:",
        }

        await self.ctx.send(prompts.get(value, "Enter a value:"))

        try:
            msg = await self.ctx.bot.wait_for("message", timeout=30, check=chk)

            if value == "Title":
                self.embed_data["title"] = msg.content
            elif value == "Description":
                self.embed_data["description"] = msg.content
            elif value == "Color":
                try:
                    self.embed_data["color"] = int(msg.content.strip("#"), 16)
                except ValueError:
                    await self.ctx.send("Invalid hex color. Please try again.")
                    return
            elif value == "Thumbnail":
                if not msg.content.startswith("http"):
                    await self.ctx.send("Invalid URL format.")
                    return
                self.embed_data["thumbnail"] = msg.content
            elif value == "Image":
                if not msg.content.startswith("http"):
                    await self.ctx.send("Invalid URL format.")
                    return
                self.embed_data["image"] = msg.content
            elif value == "Footer Text":
                self.embed_data["footer_text"] = msg.content
            elif value == "Footer Icon":
                if not msg.content.startswith("http"):
                    await self.ctx.send("Invalid URL format.")
                    return
                self.embed_data["footer_icon"] = msg.content
            elif value == "Author Text":
                self.embed_data["author_text"] = msg.content
            elif value == "Author Icon":
                if not msg.content.startswith("http"):
                    await self.ctx.send("Invalid URL format.")
                    return
                self.embed_data["author_icon"] = msg.content
            elif value == "Add Field":
                field_name = msg.content
                await self.ctx.send("Enter the **Field value**:")
                val_msg = await self.ctx.bot.wait_for("message", timeout=30, check=chk)
                self.embed_data["fields"].append({"name": field_name, "value": val_msg.content})

            # Rebuild and update
            self._build_view()
            await self.message.edit(view=self)

        except asyncio.TimeoutError:
            await self.ctx.send("Timed Out.")

    async def _send_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("This builder doesn't belong to you.", ephemeral=True)
            return
        await interaction.response.defer()

        await self.ctx.send("Mention the **channel** where you want to send this embed:")

        def chk(m):
            return m.channel.id == self.ctx.channel.id and m.author.id == self.ctx.author.id

        try:
            msg = await self.ctx.bot.wait_for("message", timeout=30, check=chk)
            chnl = msg.channel_mentions[0]
            embed = self._build_embed()
            await chnl.send(embed=embed)

            # Show success
            self.container.clear_items()
            self.container.add_item(ui.TextDisplay(f"# {TICK} Embed Sent"))
            self.container.add_item(ui.Separator())
            self.container.add_item(ui.TextDisplay(f"Successfully sent the embed to {chnl.mention}"))
            await self.message.edit(view=self)

        except asyncio.TimeoutError:
            await self.ctx.send("Timed Out.")
        except (IndexError, AttributeError):
            await self.ctx.send("Please mention a valid channel.")

    async def _cancel_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("This builder doesn't belong to you.", ephemeral=True)
            return
        self.container.clear_items()
        self.container.add_item(ui.TextDisplay("# Embed Builder"))
        self.container.add_item(ui.Separator())
        self.container.add_item(ui.TextDisplay(f"{CROSS} Embed setup cancelled."))
        await interaction.response.edit_message(view=self)
        self.stop()

    async def on_timeout(self):
        try:
            self.container.clear_items()
            self.container.add_item(ui.TextDisplay("# Embed Builder"))
            self.container.add_item(ui.Separator())
            self.container.add_item(ui.TextDisplay("⏰ Builder timed out. Use the command again."))
            await self.message.edit(view=self)
        except:
            pass


class Embed(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def cog_load(self):
        self._publish_due_schedules.start()

    def cog_unload(self):
        self._publish_due_schedules.cancel()

    @tasks.loop(seconds=20)
    async def _publish_due_schedules(self):
        try:
            due = eb.due_schedules()
        except Exception as exc:
            print(f"[Embed] schedule fetch failed: {type(exc).__name__}: {exc}")
            return
        for row in due:
            guild = self.bot.get_guild(int(row["guild_id"]))
            if guild is None:
                eb.mark_schedule(row["id"], "failed", error="guild not found")
                continue
            channel = guild.get_channel(int(row["channel_id"]))
            if not isinstance(channel, discord.TextChannel):
                eb.mark_schedule(row["id"], "failed", error="channel not found")
                continue
            me = guild.me
            perms = channel.permissions_for(me) if me else None
            if perms is None or not perms.send_messages or not perms.embed_links:
                eb.mark_schedule(row["id"], "failed", error="missing send/embed permissions")
                continue
            actor = None
            if row.get("created_by"):
                try:
                    actor = guild.get_member(int(row["created_by"]))
                except Exception:
                    actor = None
            context = eb.guild_context(guild, user=actor or self.bot.user, channel=channel)
            context["_custom"] = eb.list_custom_variables(guild.id)
            try:
                embed = eb.build_embed(row["embed"], context)
                message = await channel.send(embed=embed)
                eb.mark_schedule(row["id"], "sent", message_id=message.id)
                eb.record_publication(
                    guild.id, channel.id, message.id, eb.validate_embed(row["embed"], context),
                    created_by=int(row["created_by"]) if row.get("created_by") else None,
                    template_id=row.get("template_id"),
                )
            except Exception as exc:
                eb.mark_schedule(row["id"], "failed", error=f"{type(exc).__name__}: {exc}")

    @commands.hybrid_command(name="embed")
    @blacklist_check()
    @ignore_check()
    @commands.cooldown(1, 7, commands.BucketType.user)
    @commands.has_permissions(manage_messages=True)
    async def _embed(self, ctx):
        view = EmbedBuilder(ctx)
        view.message = await ctx.send(view=view)