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
from discord import app_commands, ui
import sqlite3
from datetime import datetime
import asyncio
import io
import os
import re
from typing import Optional, List
from utils.config import BRAND_NAME
from utils.Tools import blacklist_check, ignore_check
from utils.emoji import (
    TICKET, LOCK, UNLOCK, HANDSHAKE, ERROR, SUCCESS, WARNING, TIME,
    ICON_DELETE, ICON_SYNC, ICON_THREAD, ICON_TAG, ICON_CHANNEL, ICON_CHAT,
    ICONS_PLUS, SYSTEM, ZROCKET,
)

# Config & Default Assets
EMBED_COLOR = 0x2B2D31
DEFAULT_BANNER = "https://cdn.discordapp.com/attachments/1403014653214330951/1403022431303630900/images_2.jpg"

# Icons (central Nylia application emojis — see utils.emoji / EMOJI-PLACEMENT-MAP)
E_TICKET = TICKET
E_LOCK = LOCK
E_UNLOCK = UNLOCK
E_CLAIM = HANDSHAKE
E_CLOSE = ERROR
E_DELETE = ICON_DELETE
E_REOPEN = ICON_SYNC
E_TRANSCRIPT = ICON_THREAD
E_STAFF = ICON_TAG

from pathlib import Path
DB_DIR = str(Path(__file__).resolve().parents[2] / "db")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "ticket.db")
TICKET_LIMIT_PER_USER = 5

class TicketDatabase:
    def __init__(self, path):
        self.path = path
        self._init_db()

    def _get_conn(self):
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS guild_configs (
                    guild_id INTEGER PRIMARY KEY,
                    panel_channel_id INTEGER,
                    logging_channel_id INTEGER,
                    panel_message_id INTEGER,
                    panel_type TEXT DEFAULT 'button',
                    embed_title TEXT,
                    embed_description TEXT,
                    embed_color INTEGER,
                    embed_image_url TEXT,
                    embed_thumbnail_url TEXT,
                    closed_category_id INTEGER,
                    staff_role_ids TEXT
                )
            """)

            # Migration for pre-existing databases
            try:
                conn.execute("ALTER TABLE guild_configs ADD COLUMN staff_role_ids TEXT")
            except sqlite3.OperationalError:
                pass  # Column already exists
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ticket_categories (
                    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER,
                    name TEXT NOT NULL,
                    emoji TEXT,
                    notified_roles TEXT,
                    button_style INTEGER DEFAULT 1,
                    discord_category_id INTEGER
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS open_tickets (
                    channel_id INTEGER PRIMARY KEY,
                    ticket_number INTEGER,
                    guild_id INTEGER,
                    creator_id INTEGER NOT NULL,
                    category_db_id INTEGER,
                    created_at TEXT NOT NULL,
                    closed_by_id INTEGER,
                    closed_at TEXT,
                    is_locked BOOLEAN DEFAULT FALSE,
                    is_claimed BOOLEAN DEFAULT FALSE,
                    claimed_by_id INTEGER
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS user_ticket_counts (
                    guild_id INTEGER,
                    user_id INTEGER,
                    ticket_count INTEGER DEFAULT 0,
                    PRIMARY KEY (guild_id, user_id)
                )
            """)
            conn.commit()

    def execute(self, q, p=()):
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(q, p)
            conn.commit()
            return cur

    def fetchone(self, q, p=()):
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(q, p)
            return cur.fetchone()

    def fetchall(self, q, p=()):
        with self._get_conn() as conn:
            cur = conn.cursor()
            cur.execute(q, p)
            return cur.fetchall()

class TicketPanelButton(ui.Button):
    def __init__(self, cog, cat_id: int, label: str, emoji: Optional[str], style: discord.ButtonStyle):
        super().__init__(
            label=label,
            emoji=emoji,
            style=style,
            custom_id=f"create_ticket_{cat_id}"
        )
        self.cog = cog
        self.cat_id = cat_id

    async def callback(self, interaction: discord.Interaction):
        await self.cog.create_ticket_flow(interaction, self.cat_id)

class TicketPanelSelect(ui.Select):
    def __init__(self, cog, categories):
        self.cog = cog
        options = []
        for cat in categories:
            options.append(
                discord.SelectOption(
                    label=cat["name"],
                    value=str(cat["category_id"]),
                    emoji=cat["emoji"] or E_TICKET,
                    description=f"Open a ticket for {cat['name']}"
                )
            )
        super().__init__(
            placeholder="Select a category to open a ticket...",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="ticket_panel_select"
        )

    async def callback(self, interaction: discord.Interaction):
        cat_id = int(self.values[0])
        await self.cog.create_ticket_flow(interaction, cat_id)

class TicketPanelView(ui.View):
    def __init__(self, cog, guild_id: int):
        super().__init__(timeout=None)
        self.cog = cog
        self.guild_id = guild_id
        self._build_controls()

    def _build_controls(self):
        config = self.cog.db.fetchone("SELECT panel_type FROM guild_configs WHERE guild_id=?", (self.guild_id,))
        categories = self.cog.db.fetchall("SELECT * FROM ticket_categories WHERE guild_id=?", (self.guild_id,))
        if not categories:
            return

        panel_type = config["panel_type"] if config else "button"
        if panel_type == "dropdown":
            self.add_item(TicketPanelSelect(self.cog, categories))
        else:
            for cat in categories:
                btn_style = discord.ButtonStyle(cat["button_style"]) if cat["button_style"] else discord.ButtonStyle.secondary
                self.add_item(
                    TicketPanelButton(
                        cog=self.cog,
                        cat_id=cat["category_id"],
                        label=cat["name"],
                        emoji=cat["emoji"],
                        style=btn_style
                    )
                )

class TicketActionsView(ui.View):
    def __init__(self, cog, ch_id: int, cat_id: int):
        super().__init__(timeout=None)
        self.cog = cog
        self.ch_id = ch_id
        self.cat_id = cat_id

    @ui.button(label="Lock", emoji=E_LOCK, style=discord.ButtonStyle.secondary, custom_id="t_act:lock")
    async def lock_btn(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.cog._is_ticket_staff(interaction):
            return await interaction.response.send_message(
                "Only ticket staff (chosen during `/ticket setup`) can manage tickets.", ephemeral=True
            )
        ticket = self.cog.db.fetchone("SELECT * FROM open_tickets WHERE channel_id=?", (self.ch_id,))
        if not ticket:
            return await interaction.response.send_message("Ticket not found in database.", ephemeral=True)
        everyone_role = interaction.guild.default_role
        await interaction.channel.set_permissions(everyone_role, send_messages=False, view_channel=True)
        self.cog.db.execute("UPDATE open_tickets SET is_locked=1 WHERE channel_id=?", (self.ch_id,))
        await interaction.response.send_message(f"{E_LOCK} Ticket locked by {interaction.user.mention}.")
        await self.cog._log_ticket_event(
            interaction.guild, f"{E_LOCK} Ticket #{ticket['ticket_number']:04d} Locked",
            f"> **Locked by:** {interaction.user.mention} (`{interaction.user.id}`)\n> **Channel:** {interaction.channel.mention}",
            0xFEE75C, self.ch_id
        )

    @ui.button(label="Unlock", emoji=E_UNLOCK, style=discord.ButtonStyle.secondary, custom_id="t_act:unlock")
    async def unlock_btn(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.cog._is_ticket_staff(interaction):
            return await interaction.response.send_message(
                "Only ticket staff (chosen during `/ticket setup`) can manage tickets.", ephemeral=True
            )
        ticket = self.cog.db.fetchone("SELECT * FROM open_tickets WHERE channel_id=?", (self.ch_id,))
        if not ticket:
            return await interaction.response.send_message("Ticket not found in database.", ephemeral=True)
        everyone_role = interaction.guild.default_role
        await interaction.channel.set_permissions(everyone_role, send_messages=True, view_channel=True)
        self.cog.db.execute("UPDATE open_tickets SET is_locked=0 WHERE channel_id=?", (self.ch_id,))
        await interaction.response.send_message(f"{E_UNLOCK} Ticket unlocked by {interaction.user.mention}.")
        await self.cog._log_ticket_event(
            interaction.guild, f"{E_UNLOCK} Ticket #{ticket['ticket_number']:04d} Unlocked",
            f"> **Unlocked by:** {interaction.user.mention} (`{interaction.user.id}`)\n> **Channel:** {interaction.channel.mention}",
            0x57F287, self.ch_id
        )

    @ui.button(label="Claim", emoji=E_CLAIM, style=discord.ButtonStyle.primary, custom_id="t_act:claim")
    async def claim_btn(self, interaction: discord.Interaction, button: ui.Button):
        ticket = self.cog.db.fetchone("SELECT * FROM open_tickets WHERE channel_id=?", (self.ch_id,))
        if not ticket:
            return await interaction.response.send_message("Ticket not found in database.", ephemeral=True)

        # Only ticket staff (roles chosen during /ticket setup) or members
        # with Manage Channels can claim tickets.
        staff_role_ids: List[int] = []
        try:
            import json as _json
            cfg = self.cog.db.fetchone("SELECT staff_role_ids FROM guild_configs WHERE guild_id=?", (interaction.guild.id,))
            if cfg and cfg["staff_role_ids"]:
                staff_role_ids = [int(rid) for rid in _json.loads(cfg["staff_role_ids"])]
        except Exception:
            staff_role_ids = []

        user_roles = {r.id for r in getattr(interaction.user, "roles", [])}
        is_staff = interaction.user.guild_permissions.manage_channels or any(rid in user_roles for rid in staff_role_ids)
        if not is_staff:
            return await interaction.response.send_message(
                "You need the staff role or **Manage Channels** permission to claim tickets.", ephemeral=True
            )

        if ticket["is_claimed"]:
            return await interaction.response.send_message(f"Ticket is already claimed by <@{ticket['claimed_by_id']}>.", ephemeral=True)
        self.cog.db.execute("UPDATE open_tickets SET is_claimed=1, claimed_by_id=? WHERE channel_id=?", (interaction.user.id, self.ch_id))
        await interaction.response.send_message(f"{E_CLAIM} Ticket claimed by {interaction.user.mention}! They will assist you.")

        # Log the claim
        import json as _json
        try:
            cfg = self.cog.db.fetchone("SELECT logging_channel_id FROM guild_configs WHERE guild_id=?", (interaction.guild.id,))
            log_ch = interaction.guild.get_channel(cfg["logging_channel_id"]) if cfg and cfg["logging_channel_id"] else None
            if log_ch:
                log_embed = discord.Embed(
                    title=f"{E_CLAIM} Ticket #{ticket['ticket_number']:04d} Claimed",
                    description=(
                        f"> **Claimed by:** {interaction.user.mention} (`{interaction.user.id}`)\n"
                        f"> **Channel:** {interaction.channel.mention}"
                    ),
                    color=0xFEE75C,
                    timestamp=datetime.now()
                )
                log_embed.set_footer(text=f"Ticket ID: {self.ch_id}")
                await log_ch.send(embed=log_embed)
        except Exception:
            pass

    @ui.button(label="Close", emoji=E_CLOSE, style=discord.ButtonStyle.danger, custom_id="t_act:close")
    async def close_btn(self, interaction: discord.Interaction, button: ui.Button):
        # Ticket staff, the ticket creator, or Manage Channels may close.
        ticket = self.cog.db.fetchone("SELECT * FROM open_tickets WHERE channel_id=?", (self.ch_id,))
        if not ticket:
            return await interaction.response.send_message("Ticket not found in database.", ephemeral=True)
        is_creator = interaction.user.id == ticket["creator_id"]
        if not is_creator and not await self.cog._is_ticket_staff(interaction):
            return await interaction.response.send_message(
                "Only ticket staff or the ticket creator can close this ticket.", ephemeral=True
            )
        await interaction.response.defer()
        creator = interaction.guild.get_member(ticket["creator_id"])
        if creator:
            await interaction.channel.set_permissions(creator, view_channel=False, send_messages=False)
            self.cog.db.execute("UPDATE user_ticket_counts SET ticket_count=MAX(0, ticket_count-1) WHERE guild_id=? AND user_id=?", (interaction.guild.id, creator.id))
        self.cog.db.execute("UPDATE open_tickets SET closed_by_id=?, closed_at=? WHERE channel_id=?", (interaction.user.id, datetime.now().isoformat(), self.ch_id))

        embed = discord.Embed(
            title="Ticket Closed",
            description=f"Ticket closed by {interaction.user.mention}.\nUse the controls below to generate a transcript or delete the ticket channel.",
            color=0x2B2D31
        )
        await interaction.channel.send(embed=embed, view=ClosedTicketView(self.cog, self.ch_id))
        await self.cog._log_ticket_event(
            interaction.guild, f"{E_CLOSE} Ticket #{ticket['ticket_number']:04d} Closed",
            f"> **Closed by:** {interaction.user.mention} (`{interaction.user.id}`)\n> **Channel:** {interaction.channel.mention}",
            0xED4245, self.ch_id
        )

class ClosedTicketView(ui.View):
    def __init__(self, cog, ch_id: int):
        super().__init__(timeout=None)
        self.cog = cog
        self.ch_id = ch_id

    @ui.button(label="Transcript", emoji=E_TRANSCRIPT, style=discord.ButtonStyle.secondary, custom_id="t_close:trans")
    async def transcript_btn(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)
        ch = interaction.guild.get_channel(self.ch_id)
        if not ch: return await interaction.followup.send("Channel not found.", ephemeral=True)
        messages = [m async for m in ch.history(limit=500, oldest_first=True)]
        out = f"Transcript for {ch.name} in {interaction.guild.name}\n\n"
        for m in messages:
            out += f"[{m.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {m.author.display_name}: {m.clean_content}\n"
        file = discord.File(io.BytesIO(out.encode()), filename=f"transcript-{ch.name}.txt")
        try:
            await interaction.user.send(f"Here is your ticket transcript for **{ch.name}**:", file=file)
            await interaction.followup.send("Transcript delivered to your DMs!", ephemeral=True)
        except Exception:
            await interaction.followup.send(file=file, ephemeral=True)

    @ui.button(label="Delete", emoji=E_DELETE, style=discord.ButtonStyle.danger, custom_id="t_close:del")
    async def delete_btn(self, interaction: discord.Interaction, button: ui.Button):
        if not await self.cog._is_ticket_staff(interaction):
            return await interaction.response.send_message(
                "Only ticket staff (chosen during `/ticket setup`) can delete tickets.", ephemeral=True
            )
        await interaction.response.send_message("Deleting ticket in 5 seconds...")
        ticket = self.cog.db.fetchone("SELECT * FROM open_tickets WHERE channel_id=?", (self.ch_id,))
        if ticket:
            await self.cog._log_ticket_event(
                interaction.guild, f"{E_DELETE} Ticket #{ticket['ticket_number']:04d} Deleted",
                f"> **Deleted by:** {interaction.user.mention} (`{interaction.user.id}`)\n"
                f"> **Created by:** <@{ticket['creator_id']}> (`{ticket['creator_id']}`)",
                0xED4245, None
            )
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete(reason="Ticket Deleted")
            self.cog.db.execute("DELETE FROM open_tickets WHERE channel_id=?", (self.ch_id,))
        except Exception:
            pass

class AddCategoryModal(ui.Modal, title="Add Ticket Category Button"):
    cat_name = ui.TextInput(label="Button Label / Category Name", placeholder="e.g. Staff Application, Support", max_length=32, required=True)
    cat_emoji = ui.TextInput(label="Emoji (Optional)", placeholder="e.g. 🏷️, 🎫, 🎁", max_length=10, required=False)

    def __init__(self, setup_view):
        super().__init__()
        self.setup_view = setup_view

    async def on_submit(self, interaction: discord.Interaction):
        emoji_val = self.cat_emoji.value.strip() if self.cat_emoji.value else E_TICKET
        self.setup_view.categories.append({
            "name": self.cat_name.value.strip(),
            "emoji": emoji_val,
            "style": discord.ButtonStyle.secondary.value
        })
        self.setup_view.refresh_components()
        await interaction.response.edit_message(embed=self.setup_view.get_preview_embed(), view=self.setup_view)

class EditEmbedModal(ui.Modal, title="Customize Panel Embed"):
    p_title = ui.TextInput(label="Panel Title", placeholder="e.g. Apply for Staff in SHOHOR", max_length=100, required=True)
    p_desc = ui.TextInput(label="Panel Description", style=discord.TextStyle.paragraph, placeholder="Become a part of the team...", max_length=1000, required=True)
    p_banner = ui.TextInput(label="Banner Image URL (Optional)", placeholder="https://example.com/banner.png", required=False)

    def __init__(self, setup_view):
        super().__init__()
        self.setup_view = setup_view
        self.p_title.default = setup_view.title
        self.p_desc.default = setup_view.description
        self.p_banner.default = setup_view.banner_url

    async def on_submit(self, interaction: discord.Interaction):
        self.setup_view.title = self.p_title.value
        self.setup_view.description = self.p_desc.value
        if self.p_banner.value and self.p_banner.value.strip().lower() != "none":
            self.setup_view.banner_url = self.p_banner.value.strip()
        else:
            self.setup_view.banner_url = ""
        await interaction.response.edit_message(embed=self.setup_view.get_preview_embed(), view=self.setup_view)

class RemoveCategorySelect(ui.Select):
    def __init__(self, setup_view):
        self.setup_view = setup_view
        options = []
        if setup_view.categories:
            for idx, c in enumerate(setup_view.categories):
                options.append(discord.SelectOption(label=c["name"], value=str(idx), emoji=c.get("emoji") or E_TICKET))
        else:
            options.append(discord.SelectOption(label="No buttons added yet", value="none"))
        super().__init__(placeholder="Select a category button to remove...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        if self.values[0] != "none":
            idx = int(self.values[0])
            if 0 <= idx < len(self.setup_view.categories):
                self.setup_view.categories.pop(idx)
        self.setup_view.refresh_components()
        await interaction.response.edit_message(embed=self.setup_view.get_preview_embed(), view=self.setup_view)

class StaffRoleSelect(ui.RoleSelect):
    """Pick the staff role(s) that can claim and manage tickets."""
    def __init__(self, setup_view):
        self.setup_view = setup_view
        super().__init__(
            placeholder="Staff Roles (who can claim/manage tickets)...",
            min_values=1, max_values=3, row=2
        )

    async def callback(self, interaction: discord.Interaction):
        self.setup_view.staff_roles = list(self.values)
        self.setup_view.refresh_components()
        await interaction.response.edit_message(embed=self.setup_view.get_preview_embed(), view=self.setup_view)

class LogChannelSelect(ui.ChannelSelect):
    """Optional channel where ticket events are logged."""
    def __init__(self, setup_view):
        self.setup_view = setup_view
        super().__init__(
            placeholder="Log Channel (ticket logs, optional)...",
            channel_types=[discord.ChannelType.text],
            min_values=0, max_values=1, row=3
        )

    async def callback(self, interaction: discord.Interaction):
        self.setup_view.log_channel = self.values[0] if self.values else None
        self.setup_view.refresh_components()
        await interaction.response.edit_message(embed=self.setup_view.get_preview_embed(), view=self.setup_view)

class TicketCategorySelect(ui.ChannelSelect):
    """Announcement/text channel where tickets open. Leave empty to auto-create 'Tickets'."""
    def __init__(self, setup_view):
        self.setup_view = setup_view
        super().__init__(
            placeholder="Ticket Category (where ticket channels open)...",
            channel_types=[discord.ChannelType.category],
            min_values=0, max_values=1, row=4
        )

    async def callback(self, interaction: discord.Interaction):
        self.setup_view.ticket_discord_category = self.values[0] if self.values else None
        self.setup_view.refresh_components()
        await interaction.response.edit_message(embed=self.setup_view.get_preview_embed(), view=self.setup_view)

class SetupView(ui.View):
    def __init__(self, cog, guild: discord.Guild, target_channel: discord.TextChannel):
        super().__init__(timeout=600)
        self.cog = cog
        self.guild = guild
        self.target_channel = target_channel
        self.title = f"Apply for Staff in {guild.name}"
        self.description = (
            f"Become a part of the team that keeps {guild.name} active and growing!\n\n"
            f"> {ICON_THREAD} **Application:** Open a ticket and answer the questions honestly.\n"
            f"> {TIME} **Review:** Wait patiently for our staff to respond.\n"
            f"> {WARNING} **Rules:** Be honest, respectful, and avoid duplicate tickets.\n"
            f"> {ICON_CHAT} **Questions:** Ask us in your application ticket.\n\n"
            f"Thank you for your interest in joining the {guild.name} Team!"
        )
        self.banner_url = DEFAULT_BANNER
        self.panel_type = "button"  # or 'dropdown'
        self.staff_roles: List[discord.Role] = []
        self.log_channel: Optional[discord.TextChannel] = None
        self.ticket_discord_category: Optional[discord.CategoryChannel] = None
        self.categories = [
            {"name": "Staff Application", "emoji": E_STAFF, "style": discord.ButtonStyle.secondary.value}
        ]
        # Pre-load existing saved configuration so re-running setup keeps it
        existing = cog.db.fetchone("SELECT * FROM guild_configs WHERE guild_id=?", (guild.id,))
        if existing:
            import json as _json
            if existing["staff_role_ids"]:
                try:
                    self.staff_roles = [
                        r for r in (guild.get_role(int(rid)) for rid in _json.loads(existing["staff_role_ids"])) if r
                    ]
                except Exception:
                    self.staff_roles = []
            if existing["logging_channel_id"]:
                self.log_channel = guild.get_channel(existing["logging_channel_id"])
            if existing["closed_category_id"]:
                self.ticket_discord_category = guild.get_channel(existing["closed_category_id"])
        self.refresh_components()

    def get_preview_embed(self) -> discord.Embed:
        embed = discord.Embed(
            title=self.title,
            description=self.description,
            color=0x2B2D31
        )
        embed.set_author(name=f"{self.guild.name.upper()} STAFF APPLICATION", icon_url=self.guild.icon.url if self.guild.icon else None)
        if self.banner_url:
            embed.set_image(url=self.banner_url)
        cats_str = ", ".join([f"{c['emoji']} {c['name']}" for c in self.categories]) if self.categories else "None"
        staff_str = ", ".join(r.mention for r in self.staff_roles) if self.staff_roles else "Not set"
        log_str = self.log_channel.mention if self.log_channel else "Not set"
        cat_str = self.ticket_discord_category.name if self.ticket_discord_category else "Auto-create 'Tickets'"
        embed.add_field(name=f"{E_TICKET} Categories", value=cats_str, inline=False)
        embed.add_field(name=f"{E_CLAIM} Can Claim (Staff)", value=staff_str, inline=True)
        embed.add_field(name=f"{E_TRANSCRIPT} Log Channel", value=log_str, inline=True)
        embed.add_field(name=f"{ICON_CHANNEL} Ticket Category", value=cat_str, inline=True)
        embed.set_footer(text=f"Mode: {self.panel_type.upper()} | Click {ZROCKET} Deploy when ready")
        return embed

    def refresh_components(self):
        self.clear_items()
        # Row 0: Customize Embed, Add Button, Switch Mode, Deploy
        b_edit = ui.Button(label="Customize Text & Banner", style=discord.ButtonStyle.primary, row=0)
        b_edit.callback = self._on_edit_text
        self.add_item(b_edit)

        b_add = ui.Button(label="Add Button", style=discord.ButtonStyle.success, emoji=ICONS_PLUS, row=0)
        b_add.callback = self._on_add_button
        self.add_item(b_add)

        mode_label = "Switch to Dropdown" if self.panel_type == "button" else "Switch to Buttons"
        b_mode = ui.Button(label=mode_label, style=discord.ButtonStyle.secondary, emoji=SYSTEM, row=0)
        b_mode.callback = self._on_switch_mode
        self.add_item(b_mode)

        b_deploy = ui.Button(label="Deploy Panel", style=discord.ButtonStyle.success, emoji=ZROCKET, row=0)
        b_deploy.callback = self._on_deploy
        self.add_item(b_deploy)

        # Row 1: Remove button dropdown
        self.add_item(RemoveCategorySelect(self))

        # Row 2: Staff roles (who can claim)
        self.add_item(StaffRoleSelect(self))

        # Row 3: Ticket log channel (optional)
        self.add_item(LogChannelSelect(self))

        # Row 4: Ticket Discord category (where ticket channels open)
        self.add_item(TicketCategorySelect(self))

    async def _on_edit_text(self, interaction: discord.Interaction):
        await interaction.response.send_modal(EditEmbedModal(self))

    async def _on_add_button(self, interaction: discord.Interaction):
        await interaction.response.send_modal(AddCategoryModal(self))

    async def _on_switch_mode(self, interaction: discord.Interaction):
        self.panel_type = "dropdown" if self.panel_type == "button" else "button"
        self.refresh_components()
        await interaction.response.edit_message(embed=self.get_preview_embed(), view=self)

    async def _on_deploy(self, interaction: discord.Interaction):
        if not self.categories:
            return await interaction.response.send_message("You must add at least one button/category before deploying!", ephemeral=True)
        await interaction.response.defer(ephemeral=True)

        guild_id = self.guild.id
        import json as _json
        self.cog.db.execute("DELETE FROM ticket_categories WHERE guild_id=?", (guild_id,))

        # Ticket Discord category: use the one selected in setup, otherwise
        # find or create a dedicated category channel for ticket channels.
        discord_cat = self.ticket_discord_category
        if discord_cat is None:
            discord_cat = discord.utils.get(self.guild.categories, name="Tickets")
            if not discord_cat:
                try:
                    discord_cat = await self.guild.create_category("Tickets")
                except Exception:
                    discord_cat = None

        for c in self.categories:
            self.cog.db.execute(
                "INSERT INTO ticket_categories (guild_id, name, emoji, button_style, discord_category_id, notified_roles) VALUES (?,?,?,?,?,?)",
                (
                    guild_id,
                    c["name"],
                    c.get("emoji"),
                    c.get("style", 2),
                    discord_cat.id if discord_cat else None,
                    _json.dumps([r.id for r in self.staff_roles]),
                )
            )

        self.cog.db.execute(
            """INSERT INTO guild_configs (guild_id, panel_channel_id, panel_type, embed_title, embed_description, embed_image_url, logging_channel_id, closed_category_id, staff_role_ids)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(guild_id) DO UPDATE SET panel_channel_id=excluded.panel_channel_id, panel_type=excluded.panel_type,
               embed_title=excluded.embed_title, embed_description=excluded.embed_description, embed_image_url=excluded.embed_image_url,
               logging_channel_id=excluded.logging_channel_id, closed_category_id=excluded.closed_category_id, staff_role_ids=excluded.staff_role_ids""",
            (
                guild_id, self.target_channel.id, self.panel_type, self.title, self.description, self.banner_url,
                self.log_channel.id if self.log_channel else None,
                discord_cat.id if discord_cat else None,
                _json.dumps([r.id for r in self.staff_roles]),
            )
        )

        final_embed = discord.Embed(title=self.title, description=self.description, color=0x2B2D31)
        final_embed.set_author(name=f"{self.guild.name.upper()} STAFF APPLICATION", icon_url=self.guild.icon.url if self.guild.icon else None)
        if self.banner_url:
            final_embed.set_image(url=self.banner_url)

        panel_view = TicketPanelView(self.cog, guild_id)
        msg = await self.target_channel.send(embed=final_embed, view=panel_view)
        self.cog.db.execute("UPDATE guild_configs SET panel_message_id=? WHERE guild_id=?", (msg.id, guild_id))

        await interaction.followup.send(
            f"{SUCCESS} Ticket panel deployed to {self.target_channel.mention}!\n"
            f"> {E_CLAIM} Staff (can claim): {', '.join(r.mention for r in self.staff_roles) if self.staff_roles else 'only members with Manage Channels'}\n"
            f"> {ICON_CHANNEL} Ticket category: {discord_cat.name if discord_cat else 'Not set'}\n"
            f"> {E_TRANSCRIPT} Log channel: {self.log_channel.mention if self.log_channel else 'Not set'}",
            ephemeral=True
        )
        self.stop()

class TicketCog(commands.Cog, name="Ticket System"):
    def __init__(self, bot):
        self.bot = bot
        self.db = TicketDatabase(DB_PATH)
        asyncio.get_running_loop().create_task(self.load_views())

    async def _is_ticket_staff(self, interaction: discord.Interaction) -> bool:
        """True if the user is ticket staff (roles picked in /ticket setup)
        or has Manage Channels permission."""
        user_roles = {r.id for r in getattr(interaction.user, "roles", [])}
        if interaction.user.guild_permissions.manage_channels:
            return True
        try:
            import json as _json
            cfg = self.db.fetchone("SELECT staff_role_ids FROM guild_configs WHERE guild_id=?", (interaction.guild.id,))
            if cfg and cfg["staff_role_ids"]:
                staff_ids = {int(rid) for rid in _json.loads(cfg["staff_role_ids"])}
                if user_roles & staff_ids:
                    return True
        except Exception:
            pass
        return False

    async def _log_ticket_event(self, guild: discord.Guild, title: str, description: str,
                                color: int, ticket_channel_id: Optional[int]):
        """Send a ticket event to the configured ticket log channel, if any."""
        try:
            import json as _json
            cfg = self.db.fetchone("SELECT logging_channel_id FROM guild_configs WHERE guild_id=?", (guild.id,))
            log_ch = guild.get_channel(cfg["logging_channel_id"]) if cfg and cfg["logging_channel_id"] else None
            if not log_ch:
                return
            embed = discord.Embed(
                title=title,
                description=description,
                color=color,
                timestamp=datetime.now()
            )
            if ticket_channel_id:
                embed.set_footer(text=f"Ticket ID: {ticket_channel_id}")
            await log_ch.send(embed=embed)
        except Exception:
            pass

    async def load_views(self):
        await self.bot.wait_until_ready()
        try:
            configs = self.db.fetchall("SELECT guild_id, panel_message_id FROM guild_configs WHERE panel_message_id IS NOT NULL")
            for c in configs:
                view = TicketPanelView(self, c["guild_id"])
                self.bot.add_view(view, message_id=c["panel_message_id"])
        except Exception:
            pass

    async def create_ticket_flow(self, interaction: discord.Interaction, cat_id: int):
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        user = interaction.user

        cat = self.db.fetchone("SELECT * FROM ticket_categories WHERE category_id=?", (cat_id,))
        cat_name = cat["name"] if cat else "support"

        # Check user limits
        uc = self.db.fetchone("SELECT ticket_count FROM user_ticket_counts WHERE guild_id=? AND user_id=?", (guild.id, user.id))
        if uc and uc["ticket_count"] >= TICKET_LIMIT_PER_USER:
            return await interaction.followup.send(f"You have reached the limit of {TICKET_LIMIT_PER_USER} open tickets.", ephemeral=True)

        # Discord category
        discord_cat = None
        if cat and cat["discord_category_id"]:
            discord_cat = guild.get_channel(cat["discord_category_id"])
        if not discord_cat:
            discord_cat = discord.utils.get(guild.categories, name="Tickets")
            if not discord_cat:
                try: discord_cat = await guild.create_category("Tickets")
                except: pass

        t_num = (self.db.fetchone("SELECT MAX(ticket_number) as n FROM open_tickets WHERE guild_id=?", (guild.id,))["n"] or 0) + 1
        clean_name = f"ticket-{t_num:04d}-{user.name.lower()[:10]}"

        # Staff roles from setup (who can claim/manage this ticket)
        staff_role_ids: List[int] = []
        try:
            import json as _json
            cfg = self.db.fetchone("SELECT staff_role_ids, logging_channel_id FROM guild_configs WHERE guild_id=?", (guild.id,))
            if cfg and cfg["staff_role_ids"]:
                staff_role_ids = [int(rid) for rid in _json.loads(cfg["staff_role_ids"])]
            log_channel_id = cfg["logging_channel_id"] if cfg else None
        except Exception:
            log_channel_id = None

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)
        }
        for rid in staff_role_ids:
            role = guild.get_role(rid)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True)

        try:
            ch = await guild.create_text_channel(name=clean_name, category=discord_cat, overwrites=overwrites)
        except Exception as e:
            return await interaction.followup.send(f"Could not create channel: {e}", ephemeral=True)

        self.db.execute("INSERT INTO open_tickets VALUES (?,?,?,?,?,?,?,?,?,?,?)", (ch.id, t_num, guild.id, user.id, cat_id, datetime.now().isoformat(), None, None, False, False, None))
        self.db.execute("INSERT INTO user_ticket_counts VALUES (?,?,1) ON CONFLICT(guild_id,user_id) DO UPDATE SET ticket_count=ticket_count+1", (guild.id, user.id))

        staff_mentions = " ".join(f"<@&{rid}>" for rid in staff_role_ids if guild.get_role(rid))
        welcome_embed = discord.Embed(
            title=f"Welcome to your Ticket ( #{t_num:04d} )",
            description=(
                f"Hello {user.mention}, welcome to your **{cat_name}** ticket!\n"
                "Our team has been notified and will assist you shortly.\n\n"
                "Please describe your questions or requirements in detail while you wait."
            ),
            color=0x2B2D31
        )
        if DEFAULT_BANNER:
            welcome_embed.set_image(url=DEFAULT_BANNER)

        await ch.send(
            content=f"{user.mention} {staff_mentions}".strip(),
            embed=welcome_embed,
            view=TicketActionsView(self, ch.id, cat_id),
            allowed_mentions=discord.AllowedMentions(roles=True, users=True, everyone=False),
        )
        await interaction.followup.send(f"Your ticket has been created: {ch.mention}", ephemeral=True)

        # Ticket log — send the creation event to the configured log channel
        if log_channel_id:
            log_ch = guild.get_channel(log_channel_id)
            if log_ch:
                log_embed = discord.Embed(
                    title=f"{E_TICKET} Ticket #{t_num:04d} Created",
                    description=(
                        f"> **Category:** {cat_name}\n"
                        f"> **Opened by:** {user.mention} (`{user.id}`)\n"
                        f"> **Channel:** {ch.mention}"
                    ),
                    color=0x57F287,
                    timestamp=datetime.now()
                )
                log_embed.set_footer(text=f"Ticket ID: {ch.id}")
                try:
                    await log_ch.send(embed=log_embed)
                except Exception:
                    pass

    @commands.group(name="ticket", invoke_without_command=True, help="Ticket support system commands.")
    @commands.guild_only()
    async def ticket(self, ctx):
        await ctx.send_help(ctx.command)

    @ticket.command(name="setup", help="Launch the interactive ticket panel builder.")
    @commands.has_permissions(administrator=True)
    async def ticket_setup(self, ctx, channel: Optional[discord.TextChannel] = None):
        target = channel or ctx.channel
        view = SetupView(self, ctx.guild, target)
        await ctx.reply(embed=view.get_preview_embed(), view=view, mention_author=False)

    @ticket.command(name="demo", help="Instantly deploy a Staff Application ticket panel demo.")
    @commands.has_permissions(administrator=True)
    async def ticket_demo(self, ctx, channel: Optional[discord.TextChannel] = None):
        target = channel or ctx.channel
        guild_id = ctx.guild.id

        # Setup categories in DB
        self.db.execute("DELETE FROM ticket_categories WHERE guild_id=?", (guild_id,))
        discord_cat = discord.utils.get(ctx.guild.categories, name="Tickets")
        if not discord_cat:
            try: discord_cat = await ctx.guild.create_category("Tickets")
            except: pass

        self.db.execute(
            "INSERT INTO ticket_categories (guild_id, name, emoji, button_style, discord_category_id) VALUES (?,?,?,?,?)",
            (guild_id, "Staff Application", E_STAFF, discord.ButtonStyle.secondary.value, discord_cat.id if discord_cat else None)
        )

        title = f"Apply for Staff in {ctx.guild.name}"
        description = (
            f"Become a part of the team that keeps {ctx.guild.name} active and growing!\n\n"
            f"> {ICON_THREAD} **Application:** Open a ticket and answer the questions honestly.\n"
            f"> {TIME} **Review:** Wait patiently for our staff to respond.\n"
            f"> {WARNING} **Rules:** Be honest, respectful, and avoid duplicate tickets.\n"
            f"> {ICON_CHAT} **Questions:** Ask us in your application ticket.\n\n"
            f"Thank you for your interest in joining the {ctx.guild.name} Team!"
        )

        self.db.execute(
            """INSERT INTO guild_configs (guild_id, panel_channel_id, panel_type, embed_title, embed_description, embed_image_url)
               VALUES (?,?,?,?,?,?)
               ON CONFLICT(guild_id) DO UPDATE SET panel_channel_id=excluded.panel_channel_id, panel_type=excluded.panel_type,
               embed_title=excluded.embed_title, embed_description=excluded.embed_description, embed_image_url=excluded.embed_image_url""",
            (guild_id, target.id, "button", title, description, DEFAULT_BANNER)
        )

        embed = discord.Embed(title=title, description=description, color=0x2B2D31)
        embed.set_author(name=f"{ctx.guild.name.upper()} STAFF APPLICATION", icon_url=ctx.guild.icon.url if ctx.guild.icon else None)
        embed.set_image(url=DEFAULT_BANNER)

        panel_view = TicketPanelView(self, guild_id)
        msg = await target.send(embed=embed, view=panel_view)
        self.db.execute("UPDATE guild_configs SET panel_message_id=? WHERE guild_id=?", (msg.id, guild_id))

        await ctx.reply(f"{SUCCESS} Demo Staff Application panel deployed to {target.mention} for everyone to see!", mention_author=False)

    @ticket.command(name="close", help="Close the current ticket.")
    @commands.has_permissions(manage_channels=True)
    async def ticket_close(self, ctx):
        ticket = self.db.fetchone("SELECT * FROM open_tickets WHERE channel_id=?", (ctx.channel.id,))
        if not ticket:
            return await ctx.reply("This is not an active ticket channel.")
        creator = ctx.guild.get_member(ticket["creator_id"])
        if creator:
            await ctx.channel.set_permissions(creator, view_channel=False, send_messages=False)
            self.db.execute("UPDATE user_ticket_counts SET ticket_count=MAX(0, ticket_count-1) WHERE guild_id=? AND user_id=?", (ctx.guild.id, creator.id))
        self.db.execute("UPDATE open_tickets SET closed_by_id=?, closed_at=? WHERE channel_id=?", (ctx.author.id, datetime.now().isoformat(), ctx.channel.id))
        embed = discord.Embed(title="Ticket Closed", description=f"Ticket closed by {ctx.author.mention}.\nUse the controls below to generate a transcript or delete the channel.", color=0x2B2D31)
        await ctx.send(embed=embed, view=ClosedTicketView(self, ctx.channel.id))
        await self._log_ticket_event(
            ctx.guild, f"{E_CLOSE} Ticket #{ticket['ticket_number']:04d} Closed",
            f"> **Closed by:** {ctx.author.mention} (`{ctx.author.id}`)\n> **Channel:** {ctx.channel.mention}",
            0xED4245, ctx.channel.id
        )

async def setup(bot):
    await bot.add_cog(TicketCog(bot))
