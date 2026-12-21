from __future__ import annotations

import base64
import hashlib
import urllib.parse

import discord
from discord import app_commands
from discord.ext import commands


LENGTH_TO_M = {
    "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
    "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,
}
WEIGHT_TO_KG = {
    "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,
    "oz": 0.0283495, "lb": 0.453592, "st": 6.35029,
}
DATA_TO_B = {
    "b": 1.0, "kb": 1e3, "mb": 1e6, "gb": 1e9, "tb": 1e12,
    "kib": 1024.0, "mib": 1024.0**2, "gib": 1024.0**3, "tib": 1024.0**4,
}


class Toolbox(commands.Cog):
    """Unified unit converter, hashing, encoding, and text utilities (merged from Pogy-Bot)."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(name="convert", help="Convert length, weight, data, or temperature units.")
    @app_commands.describe(value="Number to convert", from_unit="e.g. km, mi, kg, lb, mb, gb, c, f, k", to_unit="Target unit")
    async def convert(self, ctx: commands.Context, value: float, from_unit: str, to_unit: str):
        u1 = from_unit.strip().lower()
        u2 = to_unit.strip().lower()
        result = None

        if u1 in LENGTH_TO_M and u2 in LENGTH_TO_M:
            result = value * LENGTH_TO_M[u1] / LENGTH_TO_M[u2]
        elif u1 in WEIGHT_TO_KG and u2 in WEIGHT_TO_KG:
            result = value * WEIGHT_TO_KG[u1] / WEIGHT_TO_KG[u2]
        elif u1 in DATA_TO_B and u2 in DATA_TO_B:
            result = value * DATA_TO_B[u1] / DATA_TO_B[u2]
        elif u1 in ("c", "f", "k") and u2 in ("c", "f", "k"):
            c = value if u1 == "c" else ((value - 32) * 5 / 9 if u1 == "f" else value - 273.15)
            result = c if u2 == "c" else (c * 9 / 5 + 32 if u2 == "f" else c + 273.15)

        if result is None:
            return await ctx.send(
                "Unsupported unit pair.\n"
                "• **Length:** `mm, cm, m, km, in, ft, yd, mi`\n"
                "• **Weight:** `mg, g, kg, t, oz, lb, st`\n"
                "• **Data:** `b, kb, mb, gb, tb, kib, mib, gib, tib`\n"
                "• **Temp:** `c, f, k`"
            )

        await ctx.send(embed=discord.Embed(
            title="📐 Unit Conversion",
            description=f"**{value:g} {u1}** = **`{result:.6g} {u2}`**",
            color=0x3498DB,
        ))

    @commands.command(name="hashsum", help="Hash text using md5, sha1, sha256, or sha512.")
    @app_commands.describe(algorithm="md5, sha1, sha256, or sha512", text="Text to hash")
    async def hash_text(self, ctx: commands.Context, algorithm: str, *, text: str):
        algo = algorithm.strip().lower()
        if algo not in ("md5", "sha1", "sha224", "sha256", "sha384", "sha512"):
            return await ctx.send("Supported algorithms: `md5`, `sha1`, `sha224`, `sha256`, `sha384`, `sha512`.")
        digest = hashlib.new(algo, text.encode("utf-8")).hexdigest()
        await ctx.send(embed=discord.Embed(
            title=f"🔐 {algo.upper()} Hash",
            description=f"```\n{digest}\n```",
            color=0x2ECC71,
        ))

    @commands.command(name="encodetext", help="Encode or decode Base64 and URL text.")
    @app_commands.describe(mode="b64enc, b64dec, urlenc, or urldec", text="Input text")
    async def encode_text(self, ctx: commands.Context, mode: str, *, text: str):
        m = mode.strip().lower()
        try:
            if m == "b64enc":
                out = base64.b64encode(text.encode()).decode()
            elif m == "b64dec":
                out = base64.b64decode(text.encode()).decode()
            elif m == "urlenc":
                out = urllib.parse.quote(text)
            elif m == "urldec":
                out = urllib.parse.unquote(text)
            else:
                return await ctx.send("Mode must be `b64enc`, `b64dec`, `urlenc`, or `urldec`.")
        except Exception as exc:
            return await ctx.send(f"Conversion error: `{exc}`")
        await ctx.send(f"```\n{out[:1900]}\n```")

    @commands.command(name="textutil", help="Transform or analyze text (upper, lower, title, reverse, stats).")
    @app_commands.describe(mode="upper, lower, title, swap, reverse, snake, slug, or stats", text="Input text")
    async def textutil(self, ctx: commands.Context, mode: str, *, text: str):
        m = mode.strip().lower()
        if m == "upper":
            out = text.upper()
        elif m == "lower":
            out = text.lower()
        elif m == "title":
            out = text.title()
        elif m == "swap":
            out = text.swapcase()
        elif m == "reverse":
            out = text[::-1]
        elif m == "snake":
            out = "_".join(text.lower().split())
        elif m == "slug":
            out = "-".join(text.lower().split())
        elif m == "stats":
            words = len(text.split())
            chars = len(text)
            no_spaces = len(text.replace(" ", ""))
            lines = text.count("\n") + 1
            return await ctx.send(embed=discord.Embed(
                title="📝 Text Stats",
                description=f"**Words:** `{words}` • **Characters:** `{chars}` • **No Spaces:** `{no_spaces}` • **Lines:** `{lines}`",
                color=0x9B59B6,
            ))
        else:
            return await ctx.send("Mode must be `upper`, `lower`, `title`, `swap`, `reverse`, `snake`, `slug`, or `stats`.")
        await ctx.send(f"```\n{out[:1900]}\n```")


async def setup(bot: commands.Bot):
    await bot.add_cog(Toolbox(bot))
