from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Optional

import aiosqlite
import discord
from discord.ext import commands

from utils.config import BRAND_NAME

DB_PATH = Path(__file__).resolve().parents[2] / "db" / "economy.db"

ANIMALS = [
    ("🐛", "Bug", "common", 10),
    ("🐭", "Mouse", "common", 15),
    ("🐸", "Frog", "common", 20),
    ("🐰", "Rabbit", "uncommon", 45),
    ("🦊", "Fox", "uncommon", 60),
    ("🐺", "Wolf", "rare", 120),
    ("🦁", "Lion", "rare", 160),
    ("🐉", "Dragon", "legendary", 500),
    ("🦄", "Unicorn", "mythic", 900),
]

SHOP_ITEMS = {
    "ring": ("💍", "Wedding Ring", 2500),
    "lootbox": ("📦", "Lootbox", 800),
    "shield": ("🛡️", "Lucky Shield", 1200),
    "ticket": ("🎟️", "Lottery Ticket", 500),
    "crown": ("👑", "Royal Crown", 10000),
}


class Economy(commands.Cog):
    """Economy, Zoo/Hunt, Shop, and Gambling commands (OwO-inspired)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "CREATE TABLE IF NOT EXISTS wallets ("
                "user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 1000, "
                "last_daily INTEGER DEFAULT 0, last_work INTEGER DEFAULT 0, last_hunt INTEGER DEFAULT 0)"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS zoo ("
                "user_id INTEGER, animal TEXT, count INTEGER DEFAULT 0, PRIMARY KEY (user_id, animal))"
            )
            await db.execute(
                "CREATE TABLE IF NOT EXISTS items ("
                "user_id INTEGER, item TEXT, count INTEGER DEFAULT 0, PRIMARY KEY (user_id, item))"
            )
            await db.commit()

    async def _ensure_wallet(self, db: aiosqlite.Connection, user_id: int):
        await db.execute("INSERT OR IGNORE INTO wallets (user_id, balance) VALUES (?, 1000)", (user_id,))

    async def _get_bal(self, user_id: int) -> int:
        async with aiosqlite.connect(DB_PATH) as db:
            await self._ensure_wallet(db, user_id)
            await db.commit()
            async with db.execute("SELECT balance FROM wallets WHERE user_id = ?", (user_id,)) as cur:
                row = await cur.fetchone()
                return row[0] if row else 0

    async def _add_bal(self, user_id: int, delta: int) -> int:
        async with aiosqlite.connect(DB_PATH) as db:
            await self._ensure_wallet(db, user_id)
            await db.execute("UPDATE wallets SET balance = MAX(0, balance + ?) WHERE user_id = ?", (delta, user_id))
            await db.commit()
            async with db.execute("SELECT balance FROM wallets WHERE user_id = ?", (user_id,)) as cur:
                row = await cur.fetchone()
                return row[0] if row else 0

    @commands.command(name="cash", aliases=["bal", "cowoncy", "balance"], help="Check your coin balance.")
    async def cash(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        bal = await self._get_bal(target.id)
        await ctx.reply(f"💰 **{target.display_name}** has **`{bal:,}`** coins.", mention_author=False)

    @commands.command(name="daily", help="Claim your daily coin reward (24h cooldown).")
    async def daily(self, ctx: commands.Context):
        now = int(time.time())
        async with aiosqlite.connect(DB_PATH) as db:
            await self._ensure_wallet(db, ctx.author.id)
            async with db.execute("SELECT last_daily FROM wallets WHERE user_id = ?", (ctx.author.id,)) as cur:
                last = (await cur.fetchone())[0] or 0
            if now - last < 86400:
                rem = 86400 - (now - last)
                hrs, mins = divmod(rem // 60, 60)
                return await ctx.reply(f"⏳ Come back in **`{hrs}h {mins}m`** for your next daily reward.", mention_author=False)
            reward = random.randint(500, 1200)
            await db.execute("UPDATE wallets SET balance = balance + ?, last_daily = ? WHERE user_id = ?", (reward, now, ctx.author.id))
            await db.commit()
        await ctx.reply(f"🎁 You claimed your daily **`{reward:,}`** coins!", mention_author=False)

    @commands.command(name="work", help="Work a quick job to earn coins.")
    async def work(self, ctx: commands.Context):
        now = int(time.time())
        async with aiosqlite.connect(DB_PATH) as db:
            await self._ensure_wallet(db, ctx.author.id)
            async with db.execute("SELECT last_work FROM wallets WHERE user_id = ?", (ctx.author.id,)) as cur:
                last = (await cur.fetchone())[0] or 0
            if now - last < 600:
                rem = 600 - (now - last)
                return await ctx.reply(f"⏳ Rest a bit! Try again in **`{rem // 60}m {rem % 60}s`**.", mention_author=False)
            reward = random.randint(120, 400)
            await db.execute("UPDATE wallets SET balance = balance + ?, last_work = ? WHERE user_id = ?", (reward, now, ctx.author.id))
            await db.commit()
        jobs = ["coded a bot", "streamed on Twitch", "moderated chat", "fixed a server bug", "designed icons"]
        await ctx.reply(f"💼 You {random.choice(jobs)} and earned **`{reward:,}`** coins!", mention_author=False)

    @commands.command(name="pay", aliases=["givecoins"], help="Send coins to another member.")
    async def pay(self, ctx: commands.Context, member: discord.Member, amount: int):
        if member.id == ctx.author.id or member.bot or amount <= 0:
            return await ctx.reply("Invalid recipient or amount.", mention_author=False)
        bal = await self._get_bal(ctx.author.id)
        if bal < amount:
            return await ctx.reply(f"Not enough coins! You have **`{bal:,}`**.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await self._ensure_wallet(db, member.id)
            await db.execute("UPDATE wallets SET balance = balance - ? WHERE user_id = ?", (amount, ctx.author.id))
            await db.execute("UPDATE wallets SET balance = balance + ? WHERE user_id = ?", (amount, member.id))
            await db.commit()
        await ctx.reply(f"💸 Sent **`{amount:,}`** coins to {member.mention}.", mention_author=False)

    @commands.command(name="ecotop", aliases=["rich"], help="View the richest users leaderboard.")
    async def ecotop(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT user_id, balance FROM wallets ORDER BY balance DESC LIMIT 10") as cur:
                rows = await cur.fetchall()
        lines = [f"`#{i}` <@{u}> — **`{b:,}`** coins" for i, (u, b) in enumerate(rows, 1)]
        await ctx.reply(embed=discord.Embed(title=f"🏆 {BRAND_NAME} Economy Top", description="\n".join(lines) or "No data yet.", color=0xF1C40F), mention_author=False)

    @commands.command(name="shop", help="Browse the item shop.")
    async def shop(self, ctx: commands.Context):
        lines = [f"{emoji} **{name}** (`{key}`) — **`{price:,}`** coins" for key, (emoji, name, price) in SHOP_ITEMS.items()]
        await ctx.reply(embed=discord.Embed(title=f"🛒 {BRAND_NAME} Shop", description="\n".join(lines), color=0x3498DB), mention_author=False)

    @commands.command(name="buy", help="Buy an item from the shop (>buy <item> [qty]).")
    async def buy(self, ctx: commands.Context, item: str, qty: int = 1):
        key = item.lower().strip()
        if key not in SHOP_ITEMS or qty <= 0 or qty > 50:
            return await ctx.reply("Invalid item or quantity. Check `>shop`.", mention_author=False)
        emoji, name, price = SHOP_ITEMS[key]
        cost = price * qty
        bal = await self._get_bal(ctx.author.id)
        if bal < cost:
            return await ctx.reply(f"You need **`{cost:,}`** coins, but have **`{bal:,}`**.", mention_author=False)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE wallets SET balance = balance - ? WHERE user_id = ?", (cost, ctx.author.id))
            await db.execute(
                "INSERT INTO items (user_id, item, count) VALUES (?, ?, ?) "
                "ON CONFLICT(user_id, item) DO UPDATE SET count = count + excluded.count",
                (ctx.author.id, key, qty),
            )
            await db.commit()
        await ctx.reply(f"✅ Bought **`{qty}x` {emoji} {name}** for **`{cost:,}`** coins.", mention_author=False)

    @commands.command(name="inventory", aliases=["bag"], help="View your purchased items.")
    async def inv(self, ctx: commands.Context):
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT item, count FROM items WHERE user_id = ? AND count > 0", (ctx.author.id,)) as cur:
                rows = await cur.fetchall()
        lines = [f"{SHOP_ITEMS.get(k, ('•', k, 0))[0]} **{SHOP_ITEMS.get(k, ('', k, 0))[1]}** × `{c}`" for k, c in rows]
        await ctx.reply(embed=discord.Embed(title=f"🎒 {ctx.author.display_name}'s Inventory", description="\n".join(lines) or "*Empty inventory.*", color=0x9B59B6), mention_author=False)

    @commands.command(name="hunt", help="Hunt for random animals to add to your zoo!")
    async def hunt(self, ctx: commands.Context):
        now = int(time.time())
        async with aiosqlite.connect(DB_PATH) as db:
            await self._ensure_wallet(db, ctx.author.id)
            async with db.execute("SELECT last_hunt FROM wallets WHERE user_id = ?", (ctx.author.id,)) as cur:
                last = (await cur.fetchone())[0] or 0
            if now - last < 15:
                return await ctx.reply(f"⏳ Wait **`{15 - (now - last)}s`** before hunting again.", mention_author=False)
            weights = [35, 30, 25, 16, 12, 6, 4, 1.5, 0.5]
            emoji, name, rarity, val = random.choices(ANIMALS, weights=weights, k=1)[0]
            await db.execute("UPDATE wallets SET last_hunt = ? WHERE user_id = ?", (now, ctx.author.id))
            await db.execute(
                "INSERT INTO zoo (user_id, animal, count) VALUES (?, ?, 1) "
                "ON CONFLICT(user_id, animal) DO UPDATE SET count = count + 1",
                (ctx.author.id, name),
            )
            await db.commit()
        await ctx.reply(f"🏹 You caught a {emoji} **{name}** (`{rarity}`, worth `{val}` coins)!", mention_author=False)

    @commands.command(name="zoo", help="View all animals in your zoo.")
    async def zoo(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        emoji_map = {n: e for e, n, _, _ in ANIMALS}
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT animal, count FROM zoo WHERE user_id = ? AND count > 0", (target.id,)) as cur:
                rows = await cur.fetchall()
        desc = "  ".join(f"{emoji_map.get(a, '🐾')} `{c}`" for a, c in rows) or "*Your zoo is empty! Run `>hunt`.*"
        await ctx.reply(embed=discord.Embed(title=f"🦁 {target.display_name}'s Zoo", description=desc, color=0x2ECC71), mention_author=False)

    @commands.command(name="sell", help="Sell all animals in your zoo for coins.")
    async def sell(self, ctx: commands.Context):
        val_map = {n: v for _, n, _, v in ANIMALS}
        async with aiosqlite.connect(DB_PATH) as db:
            async with db.execute("SELECT animal, count FROM zoo WHERE user_id = ? AND count > 0", (ctx.author.id,)) as cur:
                rows = await cur.fetchall()
            if not rows:
                return await ctx.reply("You have no animals to sell! Use `>hunt`.", mention_author=False)
            total = sum(val_map.get(a, 10) * c for a, c in rows)
            await db.execute("DELETE FROM zoo WHERE user_id = ?", (ctx.author.id,))
            await self._ensure_wallet(db, ctx.author.id)
            await db.execute("UPDATE wallets SET balance = balance + ? WHERE user_id = ?", (total, ctx.author.id))
            await db.commit()
        await ctx.reply(f"💰 Sold all your animals for **`{total:,}`** coins!", mention_author=False)

    @commands.command(name="cf", aliases=["betflip"], help="Flip a coin and bet coins (>cf <amount> [heads|tails]).")
    async def cf(self, ctx: commands.Context, amount: int, side: str = "heads"):
        if amount <= 0:
            return await ctx.reply("Bet must be positive.", mention_author=False)
        bal = await self._get_bal(ctx.author.id)
        if bal < amount:
            return await ctx.reply(f"You only have **`{bal:,}`** coins.", mention_author=False)
        pick = "heads" if side.lower().startswith("h") else "tails"
        result = random.choice(["heads", "tails"])
        if pick == result:
            nb = await self._add_bal(ctx.author.id, amount)
            await ctx.reply(f"🪙 Landed on **{result}**! You won **`+{amount:,}`** coins (balance: `{nb:,}`).", mention_author=False)
        else:
            nb = await self._add_bal(ctx.author.id, -amount)
            await ctx.reply(f"🪙 Landed on **{result}**! You lost **`-{amount:,}`** coins (balance: `{nb:,}`).", mention_author=False)

    @commands.command(name="highlow", aliases=["hl"], help="Guess higher or lower against a random number (1-100).")
    async def highlow(self, ctx: commands.Context, amount: int = 100):
        if amount <= 0:
            return await ctx.reply("Bet must be positive.", mention_author=False)
        bal = await self._get_bal(ctx.author.id)
        if bal < amount:
            return await ctx.reply(f"You only have **`{bal:,}`** coins.", mention_author=False)
        base = random.randint(15, 85)
        secret = random.randint(1, 100)
        msg = await ctx.reply(f"🎲 Is the secret number **higher** or **lower** than **`{base}`**? Reply `high` or `low`!", mention_author=False)
        try:
            reply = await self.bot.wait_for(
                "message",
                timeout=20.0,
                check=lambda m: m.author == ctx.author and m.channel == ctx.channel and m.content.lower() in ("high", "low", "h", "l"),
            )
        except Exception:
            return await msg.reply("⏰ Timed out!")
        chose_high = reply.content.lower().startswith("h")
        won = (chose_high and secret > base) or (not chose_high and secret < base)
        if won:
            nb = await self._add_bal(ctx.author.id, amount)
            await ctx.reply(f"🎉 Secret was **`{secret}`**! You won **`+{amount:,}`** (balance: `{nb:,}`).", mention_author=False)
        else:
            nb = await self._add_bal(ctx.author.id, -amount)
            await ctx.reply(f"💔 Secret was **`{secret}`**! You lost **`-{amount:,}`** (balance: `{nb:,}`).", mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(Economy(bot))
