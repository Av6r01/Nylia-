from __future__ import annotations

import json
from pathlib import Path
import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "playlists.db"


class Playlist(commands.Cog):
    """Custom SQLite music playlists (merged from Arrkiii)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS playlists ("
                "user_id INTEGER, name TEXT, tracks TEXT DEFAULT '[]', "
                "PRIMARY KEY (user_id, name))"
            )
            await db.commit()

    @commands.hybrid_group(name="playlist", invoke_without_command=True, help="Create and manage saved playlists.")
    async def playlist(self, ctx: commands.Context):
        await self.pllist(ctx)

    @playlist.command(name="create", aliases=["plcreate"], help="Create a new saved playlist.")
    @app_commands.describe(name="Playlist name")
    async def plcreate(self, ctx: commands.Context, name: str):
        key = name.strip().lower()[:32]
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT OR IGNORE INTO playlists (user_id, name, tracks) VALUES (?, ?, '[]')",
                (ctx.author.id, key),
            )
            await db.commit()
        await ctx.send(f"🎵 Created playlist **`{key}`**.")

    @playlist.command(name="list", aliases=["pllist"], help="List your saved playlists.")
    async def pllist(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT name, tracks FROM playlists WHERE user_id = ?", (ctx.author.id,)) as cur:
                rows = await cur.fetchall()
        if not rows:
            return await ctx.send("You have no saved playlists yet. Use `/playlist create <name>`.")
        lines = [f"• **`{r[0]}`** — `{len(json.loads(r[1] or '[]'))}` track(s)" for r in rows]
        await ctx.send(embed=discord.Embed(title="🎶 Your Playlists", description="\n".join(lines), color=0x1DB954))

    @playlist.command(name="add", help="Add a track name or URL to a playlist.")
    async def pladd(self, ctx: commands.Context, name: str, *, track: str):
        key = name.strip().lower()[:32]
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT tracks FROM playlists WHERE user_id = ? AND name = ?", (ctx.author.id, key)) as cur:
                row = await cur.fetchone()
            if not row:
                return await ctx.send(f"Playlist `{key}` not found.")
            tracks = json.loads(row[0] or "[]")
            if len(tracks) >= 100:
                return await ctx.send("Playlist limit reached (100 tracks).")
            tracks.append(track.strip()[:200])
            await db.execute("UPDATE playlists SET tracks = ? WHERE user_id = ? AND name = ?", (json.dumps(tracks), ctx.author.id, key))
            await db.commit()
        await ctx.send(f"✅ Added `{track.strip()[:80]}` to **`{key}`**.")

    @playlist.command(name="info", aliases=["plinfo"], help="View tracks inside a playlist.")
    async def plinfo(self, ctx: commands.Context, name: str):
        key = name.strip().lower()[:32]
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT tracks FROM playlists WHERE user_id = ? AND name = ?", (ctx.author.id, key)) as cur:
                row = await cur.fetchone()
        if not row:
            return await ctx.send(f"Playlist `{key}` not found.")
        tracks = json.loads(row[0] or "[]")
        body = "\n".join(f"`{i+1}.` {t}" for i, t in enumerate(tracks[:20])) or "*Empty playlist*"
        await ctx.send(embed=discord.Embed(title=f"🎶 Playlist: {key}", description=body, color=0x1DB954))

    @playlist.command(name="delete", aliases=["pldelete"], help="Delete a saved playlist.")
    async def pldelete(self, ctx: commands.Context, name: str):
        key = name.strip().lower()[:32]
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM playlists WHERE user_id = ? AND name = ?", (ctx.author.id, key))
            await db.commit()
        await ctx.send(f"🗑️ Deleted playlist **`{key}`**.")


async def setup(bot: commands.Bot):
    await bot.add_cog(Playlist(bot))
