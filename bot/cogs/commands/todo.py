from __future__ import annotations

from pathlib import Path
import aiosqlite
import discord
from discord import app_commands
from discord.ext import commands

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "todo.db"


class Todo(commands.Cog):
    """Personal todo list manager (merged from Pogy-Bot)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS todos ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, task TEXT, done INTEGER DEFAULT 0)"
            )
            await db.commit()

    @commands.hybrid_group(name="todo", invoke_without_command=True, help="Manage your personal todo list.")
    async def todo(self, ctx: commands.Context):
        await self.todo_list(ctx)

    @todo.command(name="add", help="Add a task to your todo list.")
    @app_commands.describe(task="Task description")
    async def todo_add(self, ctx: commands.Context, *, task: str):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT INTO todos (user_id, task, done) VALUES (?, ?, 0)", (ctx.author.id, task.strip()[:200]))
            await db.commit()
        await ctx.send(f"✅ Added task: `{task.strip()[:200]}`", ephemeral=True)

    @todo.command(name="list", help="View your todo list.")
    async def todo_list(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute(
                "SELECT id, task, done FROM todos WHERE user_id = ? ORDER BY id ASC", (ctx.author.id,)
            ) as cur:
                rows = await cur.fetchall()
        if not rows:
            return await ctx.send("Your todo list is empty! Use `/todo add <task>` to add one.")
        lines = [f"`#{r[0]}` {'✅' if r[2] else '⬜'} {r[1]}" for r in rows[:25]]
        await ctx.send(embed=discord.Embed(
            title=f"📝 {ctx.author.display_name}'s Todo List",
            description="\n".join(lines),
            color=0x3498DB,
        ))

    @todo.command(name="done", help="Mark a task as done by ID.")
    async def todo_done(self, ctx: commands.Context, task_id: int):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE todos SET done = 1 WHERE id = ? AND user_id = ?", (task_id, ctx.author.id))
            await db.commit()
        await ctx.send(f"✅ Marked task `#{task_id}` as done.")

    @todo.command(name="remove", aliases=["delete"], help="Delete a task by ID.")
    async def todo_remove(self, ctx: commands.Context, task_id: int):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM todos WHERE id = ? AND user_id = ?", (task_id, ctx.author.id))
            await db.commit()
        await ctx.send(f"🗑️ Removed task `#{task_id}`.")

    @todo.command(name="clear", help="Clear all tasks from your todo list.")
    async def todo_clear(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM todos WHERE user_id = ?", (ctx.author.id,))
            await db.commit()
        await ctx.send("🧹 Cleared all tasks from your todo list.")


async def setup(bot: commands.Bot):
    await bot.add_cog(Todo(bot))
