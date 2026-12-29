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
import random
import os
import io
import asyncio
import aiohttp
import urllib.parse
from typing import Optional
from utils.Tools import blacklist_check, ignore_check
from utils.cv2 import CV2

# Curated fallback action GIFs (fast, reliable CDN links)
FALLBACK_GIFS = {
    "hug": [
        "https://cdn.weeb.sh/images/Hyec0U3Z-.gif",
        "https://cdn.weeb.sh/images/Sk-xxs3C-.gif",
        "https://media.tenor.com/kCZvsN305zkAAAAC/hug-anime.gif"
    ],
    "kiss": [
        "https://cdn.weeb.sh/images/ry94V1tbM.gif",
        "https://cdn.weeb.sh/images/B1V4u651z.gif",
        "https://media.tenor.com/F02Ep3b2qJgAAAAC/cute-kawaii.gif"
    ],
    "pat": [
        "https://cdn.weeb.sh/images/H1sCollective-.gif",
        "https://cdn.weeb.sh/images/r1Te8s3wb.gif",
        "https://media.tenor.com/DCMuJ1kJW94AAAAC/pat-anime.gif"
    ],
    "slap": [
        "https://cdn.weeb.sh/images/ByHUMtPwf.gif",
        "https://cdn.weeb.sh/images/rJ651kFwb.gif",
        "https://media.tenor.com/Ws6Dm1ZW_vMAAAAC/girl-slap.gif"
    ],
    "tickle": [
        "https://cdn.weeb.sh/images/rJgV8s2v-.gif",
        "https://media.tenor.com/3wZ3c4q-190AAAAC/tickle-anime.gif"
    ],
    "cuddle": [
        "https://cdn.weeb.sh/images/BkTeG5lwb.gif",
        "https://media.tenor.com/2v3b_k5y-48AAAAC/cuddle-anime.gif"
    ],
    "spank": [
        "https://media.tenor.com/spank-anime.gif",
        "https://media.tenor.com/d_spank.gif"
    ],
    "poke": ["https://nekos.best/api/v2/poke/85c835dc-d895-4dc6-bed4-d2f6153d986a.gif"],
    "punch": ["https://nekos.best/api/v2/punch/1b82d44d-9005-4aa8-abe3-e0f83e09102b.gif"],
    "bite": ["https://nekos.best/api/v2/bite/d8cecef7-fa9e-404f-8349-15275c616699.gif"],
    "lick": ["https://cdn.otakugifs.xyz/gifs/lick/e7796447a4db880"],
    "cry": ["https://nekos.best/api/v2/cry/abd14c45-b660-43c9-9c57-6a19421b9e88.gif"],
    "dance": ["https://nekos.best/api/v2/dance/4b43019f-b9e4-4478-97d9-5db62dd05578.gif"],
    "laugh": ["https://nekos.best/api/v2/laugh/4d0a90e2-94e9-4fa5-a746-c81426b0d849.gif"],
    "wave": ["https://nekos.best/api/v2/wave/f67ffe5d-ef7b-48c5-a0f3-f967f9971b9f.gif"],
    "handhold": ["https://nekos.best/api/v2/handhold/20da2917-32f6-4399-b387-0e16f920cb92.gif"],
}

TRUTH_QUESTIONS = [
    "What is the most embarrassing thing in your search history?",
    "Who is your secret Discord crush?",
    "What is the biggest lie you have ever told without getting caught?",
    "If you could delete one person from your life, who would it be?",
    "What is something you pretend to like just to fit in?",
    "Have you ever ghosted someone and why?",
    "What is your biggest fear that nobody knows about?",
    "What is the most childish thing you still do daily?",
    "If your friends saw your DMs right now, would you get cancelled?",
    "What is the weirdest dream you have ever had?"
]

DARE_CHALLENGES = [
    "Send a message to your 3rd recent DM saying 'I need to tell you something...' and leave it on unread for 5 minutes!",
    "Change your server nickname to 'Certified Clown' for the next 1 hour!",
    "Type a full message in your native language explaining why cats are superior to humans!",
    "Send a voice note singing the chorus of your favorite song in the channel!",
    "Confess your love to a completely random user in this server!",
    "Put your profile status as 'Thinking about life choices...' for 24 hours!",
    "Send the most cursed meme from your gallery into the chat!",
    "Ping a server moderator and say 'Have a nice day!' then do not explain why!",
    "Talk only in rhymes for your next 3 messages in this server!"
]

class Fun(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def fetch_action_gif(self, action: str) -> Optional[str]:
        """Fetch an action GIF from otakugifs.xyz (reliable, no auth needed)."""
        try:
            url = f"https://api.otakugifs.xyz/gif?reaction={action}"
            timeout = aiohttp.ClientTimeout(total=5)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        gif = data.get("reaction") or data.get("url")
                        if gif:
                            return gif
        except Exception:
            pass
        # Fallback: nekos.best API
        try:
            url2 = f"https://nekos.best/api/v2/{action}"
            timeout2 = aiohttp.ClientTimeout(total=5)
            async with aiohttp.ClientSession(timeout=timeout2) as session2:
                async with session2.get(url2) as resp2:
                    if resp2.status == 200:
                        data2 = await resp2.json()
                        results = data2.get("results", [])
                        if results:
                            return results[0].get("url")
        except Exception:
            pass
        return None

    async def send_action(self, ctx, user: discord.Member, action: str, verb: str):
        if user == ctx.author:
            return await ctx.send(f"You cannot {action} yourself, silly! <:cross:1586635597894914220>")

        gif_url = await self.fetch_action_gif(action)
        if not gif_url and FALLBACK_GIFS.get(action):
            gif_url = random.choice(FALLBACK_GIFS[action])
        embed = discord.Embed(
            description=f"**{ctx.author.mention}** {verb} **{user.mention}**! ✨",
            color=0xFF0000
        )
        if gif_url:
            embed.set_image(url=gif_url)
        embed.set_footer(text=f"Requested by {ctx.author.display_name}")
        await ctx.send(embed=embed)

    async def send_self_action(self, ctx, action: str, verb: str, member=None):
        """Self (or optional-target) actions: cry/dance/laugh/wave."""
        gif_url = await self.fetch_action_gif(action)
        if not gif_url and FALLBACK_GIFS.get(action):
            gif_url = random.choice(FALLBACK_GIFS[action])
        if member is not None and member != ctx.author:
            desc = f"**{ctx.author.mention}** {verb} **{member.mention}**! ✨"
        elif member is not None:
            desc = f"**{ctx.author.mention}** {verb} themselves! ✨"
        else:
            desc = f"**{ctx.author.mention}** {verb}! ✨"
        embed = discord.Embed(description=desc, color=0xFF0000)
        if gif_url:
            embed.set_image(url=gif_url)
        embed.set_footer(text=f"Requested by {ctx.author.display_name}")
        await ctx.send(embed=embed)

    async def send_fictional_action(self, ctx, user: discord.Member, verb: str):
        """Playful, non-graphic fictional interactions (kill/stab/bully)."""
        if user == ctx.author:
            return await ctx.send(f"You cannot do that to yourself, silly! <:cross:1586635597894914220>")
        embed = discord.Embed(
            description=f"**{ctx.author.mention}** {verb} **{user.mention}**! 💥",
            color=0xFF0000,
        )
        embed.set_footer(text="Playful fictional interaction • Requested by " + ctx.author.display_name)
        await ctx.send(embed=embed)

    # ── Matchmaking / Ship ──────────────────────────────────────────────────────────
    @commands.command(name="ship", aliases=["shipp", "love"])
    @blacklist_check()
    @ignore_check()
    async def ship(self, ctx, user1: discord.Member, user2: Optional[discord.Member] = None):
        """Calculate the love compatibility percentage between two users."""
        if user2 is None:
            user2 = user1
            user1 = ctx.author

        percentage = random.randint(0, 100)
        filled = int(percentage / 10)
        bar = "█" * filled + "░" * (10 - filled)

        if percentage >= 85:
            verdict = "💖 **Soulmates!** Wedding bells are ringing!"
        elif percentage >= 65:
            verdict = "💕 **Great Match!** Lots of sparks flying here!"
        elif percentage >= 40:
            verdict = "👀 **Casual Friends!** Might work out with effort."
        elif percentage >= 20:
            verdict = "😬 **Awkward...** Better off as distant acquaintances."
        else:
            verdict = "☠️ **Disaster!** Keep them away from each other!"

        desc = (
            f"**{user1.mention}**  ❤️  **{user2.mention}**\n\n"
            f"**Compatibility:** `{bar}` **{percentage}%**\n\n"
            f"{verdict}"
        )
        await ctx.send(view=CV2("💘 Love Matchmaker", desc))

    # ── Action Commands ───────────────────────────────────────────────────────────
    @commands.command(name="hug")
    @blacklist_check()
    @ignore_check()
    async def hug(self, ctx, user: discord.Member):
        """Give someone a warm, loving hug!"""
        await self.send_action(ctx, user, "hug", "gives a warm hug to")

    @commands.command(name="kiss")
    @blacklist_check()
    @ignore_check()
    async def kiss(self, ctx, user: discord.Member):
        """Give someone a sweet kiss!"""
        await self.send_action(ctx, user, "kiss", "kisses")

    @commands.command(name="pat")
    @blacklist_check()
    @ignore_check()
    async def pat(self, ctx, user: discord.Member):
        """Gently pat someone on the head!"""
        await self.send_action(ctx, user, "pat", "pats the head of")

    @commands.command(name="cuddle")
    @blacklist_check()
    @ignore_check()
    async def cuddle(self, ctx, user: discord.Member):
        """Snuggle and cuddle up with someone!"""
        await self.send_action(ctx, user, "cuddle", "cuddles close with")

    @commands.command(name="slap")
    @blacklist_check()
    @ignore_check()
    async def slap(self, ctx, user: discord.Member):
        """Slap someone across the face!"""
        await self.send_action(ctx, user, "slap", "slaps")

    @commands.command(name="tickle")
    @blacklist_check()
    @ignore_check()
    async def tickle(self, ctx, user: discord.Member):
        """Tickle someone until they laugh!"""
        await self.send_action(ctx, user, "tickle", "tickles")

    @commands.command(name="spank")
    @blacklist_check()
    @ignore_check()
    async def spank(self, ctx, user: discord.Member):
        """Spank someone!"""
        await self.send_action(ctx, user, "spank", "spanks")

    @commands.command(name="poke")
    @blacklist_check()
    @ignore_check()
    async def poke(self, ctx, user: discord.Member):
        """Poke someone!"""
        await self.send_action(ctx, user, "poke", "pokes")

    @commands.command(name="punch")
    @blacklist_check()
    @ignore_check()
    async def punch(self, ctx, user: discord.Member):
        """Playfully punch someone!"""
        await self.send_action(ctx, user, "punch", "playfully punches")

    @commands.command(name="bite")
    @blacklist_check()
    @ignore_check()
    async def bite(self, ctx, user: discord.Member):
        """Bite someone (playfully)!"""
        await self.send_action(ctx, user, "bite", "bites")

    @commands.command(name="lick")
    @blacklist_check()
    @ignore_check()
    async def lick(self, ctx, user: discord.Member):
        """Lick someone!"""
        await self.send_action(ctx, user, "lick", "licks")

    @commands.command(name="hold", aliases=["holdhands"])
    @blacklist_check()
    @ignore_check()
    async def hold(self, ctx, user: discord.Member):
        """Hold hands with someone!"""
        await self.send_action(ctx, user, "handhold", "holds hands with")

    @commands.command(name="cry")
    @blacklist_check()
    @ignore_check()
    async def cry(self, ctx, member: Optional[discord.Member] = None):
        """Cry your heart out!"""
        await self.send_self_action(ctx, "cry", "is crying", member)

    @commands.command(name="dance")
    @blacklist_check()
    @ignore_check()
    async def dance(self, ctx, member: Optional[discord.Member] = None):
        """Dance!"""
        await self.send_self_action(ctx, "dance", "is dancing with", member)

    @commands.command(name="laugh", aliases=["lol"])
    @blacklist_check()
    @ignore_check()
    async def laugh(self, ctx, member: Optional[discord.Member] = None):
        """Laugh out loud!"""
        await self.send_self_action(ctx, "laugh", "laughs with", member)

    @commands.command(name="kill")
    @blacklist_check()
    @ignore_check()
    async def kill(self, ctx, user: discord.Member):
        """Playfully defeat someone in a cartoon duel (fictional)!"""
        await self.send_fictional_action(ctx, user, "playfully defeats in a cartoon duel")

    @commands.command(name="stab")
    @blacklist_check()
    @ignore_check()
    async def stab(self, ctx, user: discord.Member):
        """Playfully bonk someone with a foam sword (fictional)!"""
        await self.send_fictional_action(ctx, user, "playfully bonks with a foam sword")

    @commands.command(name="bully")
    @blacklist_check()
    @ignore_check()
    async def bully(self, ctx, user: discord.Member):
        """Playfully tease someone (fictional, friendly)!"""
        await self.send_fictional_action(ctx, user, "playfully teases")

    # ── Animals & Media ───────────────────────────────────────────────────────────
    @commands.command(name="mydog", aliases=["dog", "doggo", "puppy"])
    @blacklist_check()
    @ignore_check()
    async def mydog(self, ctx):
        """Get a cute, random dog picture!"""
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.get("https://dog.ceo/api/breeds/image/random") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        embed = discord.Embed(title="🐶 Woof! Here is your puppy!", color=0xFF0000)
                        embed.set_image(url=data.get("message"))
                        embed.set_footer(text=f"Requested by {ctx.author.display_name}")
                        return await ctx.send(embed=embed)
        except Exception:
            pass
        await ctx.send(view=CV2("<:cross:1586635597894914220> Error", "Could not fetch a dog image right now. Try again later!"))

    @commands.command(name="gif", aliases=["searchgif"])
    @blacklist_check()
    @ignore_check()
    async def gif(self, ctx, *, query: str):
        """Search or get an animated GIF by keyword!"""
        # Clean query
        q_clean = query.strip().lower()
        gif_url = await self.fetch_action_gif(q_clean)
        embed = discord.Embed(title=f"🎬 GIF: {query.title()}", color=0xFF0000)
        embed.set_image(url=gif_url)
        embed.set_footer(text=f"Requested by {ctx.author.display_name}")
        await ctx.send(embed=embed)

    # ── AI & Chat ─────────────────────────────────────────────────────────────────
    @commands.command(name="chat", aliases=["askai", "talk"])
    @blacklist_check()
    @ignore_check()
    async def chat(self, ctx, *, message: str):
        """Talk and chat directly with AI!"""
        # Try Ai cog if available
        ai_cog = self.bot.get_cog("Ai")
        if ai_cog and hasattr(ai_cog, "_get_response"):
            try:
                resp = await ai_cog._get_response(message, [], ctx.guild.id, ctx.author.id)
                if resp:
                    return await ctx.send(resp[:2000])
            except Exception:
                pass

        # Fast direct Pollinations AI fallback
        try:
            prompt_enc = urllib.parse.quote(message)
            url = f"https://text.pollinations.ai/{prompt_enc}"
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url) as r:
                    if r.status == 200:
                        txt = await r.text()
                        return await ctx.send(txt[:2000])
        except Exception as e:
            pass
        await ctx.send(view=CV2("<:cross:1586635597894914220> AI Unavailable", "AI is currently thinking. Please try again in a few moments."))

    # ── Utility Lookups ───────────────────────────────────────────────────────────
    @commands.command(name="iplookup", aliases=["ipinfo", "whoisip"])
    @blacklist_check()
    @ignore_check()
    async def iplookup(self, ctx, ip: str):
        """Lookup public geographic and ISP info of an IP address."""
        try:
            timeout = aiohttp.ClientTimeout(total=5)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"http://ip-api.com/json/{ip}") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if data.get("status") == "success":
                            desc = (
                                f"**IP Address:** `{data.get('query')}`\n"
                                f"**Country:** {data.get('country')} ({data.get('countryCode')})\n"
                                f"**Region / State:** {data.get('regionName')}\n"
                                f"**City:** {data.get('city')}\n"
                                f"**ISP Provider:** {data.get('isp')}\n"
                                f"**Organization:** {data.get('org')}\n"
                                f"**Timezone:** {data.get('timezone')}"
                            )
                            return await ctx.send(view=CV2("<:channel:1586635541762543788> IP Lookup Result", desc))
        except Exception:
            pass
        await ctx.send(view=CV2("<:cross:1586635597894914220> Lookup Failed", f"Could not fetch public details for IP `{ip}`."))

    @commands.command(name="weather")
    @blacklist_check()
    @ignore_check()
    async def weather(self, ctx, *, city: str):
        """Check live weather conditions for any city worldwide."""
        try:
            city_enc = urllib.parse.quote(city)
            timeout = aiohttp.ClientTimeout(total=6)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"https://wttr.in/{city_enc}?format=j1") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        current = data["current_condition"][0]
                        temp_c = current.get("temp_C")
                        temp_f = current.get("temp_F")
                        feels_c = current.get("FeelsLikeC")
                        desc = current.get("weatherDesc", [{}])[0].get("value", "N/A")
                        humidity = current.get("humidity")
                        wind = current.get("windspeedKmph")

                        content = (
                            f"**City:** `{city.title()}`\n"
                            f"**Condition:** {desc}\n"
                            f"**Temperature:** **{temp_c}°C** ({temp_f}°F)\n"
                            f"**Feels Like:** **{feels_c}°C**\n"
                            f"**Humidity:** **{humidity}%**\n"
                            f"**Wind Speed:** **{wind} km/h**"
                        )
                        return await ctx.send(view=CV2(f"🌤️ Weather • {city.title()}", content))
        except Exception:
            pass
        await ctx.send(view=CV2("<:cross:1586635597894914220> Weather Error", f"Could not find weather reports for `{city}`."))

    # ── Meters & Fun Rates ────────────────────────────────────────────────────────
    @commands.command(name="howgay", aliases=["gayrate"])
    @blacklist_check()
    @ignore_check()
    async def howgay(self, ctx, user: Optional[discord.Member] = None):
        """How gay are you or your friend?"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("🏳️‍🌈 Gay Meter", f"**{user.mention}** is **{rate}%** Gay! 🌈"))

    @commands.command(name="gay", aliases=["gaymeter", "gaylevel"])
    @blacklist_check()
    @ignore_check()
    async def gay(self, ctx, user: Optional[discord.Member] = None):
        """Check the gay percentage!"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("🏳️\u200d🌈 Gay Meter", f"**{user.mention}** is **{rate}%** Gay! 🌈"))

    @commands.command(name="lesbian", aliases=["lesbianrate"])
    @blacklist_check()
    @ignore_check()
    async def lesbian(self, ctx, user: Optional[discord.Member] = None):
        """Check the lesbian percentage!"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("🏳️‍🌈 Lesbian Meter", f"**{user.mention}** is **{rate}%** Lesbian! 🌸"))

    @commands.command(name="cute", aliases=["cuteness", "cuterate"])
    @blacklist_check()
    @ignore_check()
    async def cute(self, ctx, user: Optional[discord.Member] = None):
        """How cute are you?"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("✨ Cuteness Meter", f"**{user.mention}** is **{rate}%** Cute! 🥰"))

    @commands.command(name="intelligence", aliases=["iqrate"])
    @blacklist_check()
    @ignore_check()
    async def intelligence(self, ctx, user: Optional[discord.Member] = None):
        """Measure someone's brain power!"""
        user = user or ctx.author
        rate = random.randint(50, 200)
        await ctx.send(view=CV2("🧠 Intelligence Meter", f"**{user.mention}** has an IQ of **{rate}**!"))

    @commands.command(name="chutiya", aliases=["chutiyarate"])
    @blacklist_check()
    @ignore_check()
    async def chutiya(self, ctx, user: Optional[discord.Member] = None):
        """How chutiya is someone?"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("🤡 Chutiya Meter", f"**{user.mention}** is **{rate}%** Chutiya! 😂"))

    @commands.command(name="horny", aliases=["hornyrate"])
    @blacklist_check()
    @ignore_check()
    async def horny(self, ctx, user: Optional[discord.Member] = None):
        """Check the horny jail level!"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("🔥 Horny Meter", f"**{user.mention}** is **{rate}%** Horny! 🚨"))

    @commands.command(name="tharki", aliases=["tharkirate"])
    @blacklist_check()
    @ignore_check()
    async def tharki(self, ctx, user: Optional[discord.Member] = None):
        """How tharki is your friend?"""
        user = user or ctx.author
        rate = random.randint(0, 100)
        await ctx.send(view=CV2("😏 Tharki Meter", f"**{user.mention}** is **{rate}%** Tharki! 👀"))

    # ── Games & Questions ─────────────────────────────────────────────────────────
    @commands.command(name="8ball", aliases=["eightball"])
    @blacklist_check()
    @ignore_check()
    async def eight_ball(self, ctx, *, question: str):
        """Ask the mystical magic 8ball a question!"""
        responses = [
            "It is certain.", "Without a doubt.", "You may rely on it.",
            "Ask again later.", "Better not tell you now.",
            "Don't count on it.", "My sources say no.", "Outlook not so good.",
            "Signs point to yes.", "Very doubtful."
        ]
        desc = f"**Question:** {question}\n**Answer:** {random.choice(responses)}"
        await ctx.send(view=CV2("🎱 Magic 8-Ball", desc))

    @commands.command(name="truth")
    @blacklist_check()
    @ignore_check()
    async def truth(self, ctx):
        """Get an honest Truth question!"""
        q = random.choice(TRUTH_QUESTIONS)
        await ctx.send(view=CV2("🤫 Truth Question", f"**{ctx.author.mention}**, your truth is:\n\n👉 *{q}*"))

    @commands.command(name="dare")
    @blacklist_check()
    @ignore_check()
    async def dare(self, ctx):
        """Get a bold Dare challenge!"""
        d = random.choice(DARE_CHALLENGES)
        await ctx.send(view=CV2("🔥 Dare Challenge", f"**{ctx.author.mention}**, your dare is:\n\n👉 *{d}*"))

    @commands.command(name="coinflip", aliases=["flip"])
    @blacklist_check()
    @ignore_check()
    async def coinflip(self, ctx):
        """Flip a coin!"""
        result = random.choice(["Heads", "Tails"])
        await ctx.send(view=CV2("🪙 Coin Flip", f"The coin landed on: **{result}**!"))

    @commands.command(name="dice", aliases=["roll"])
    @blacklist_check()
    @ignore_check()
    async def dice(self, ctx):
        """Roll a 6-sided die!"""
        result = random.randint(1, 6)
        await ctx.send(view=CV2("🎲 Dice Roll", f"You rolled a **{result}**!"))

    @commands.command(name="roast")
    @blacklist_check()
    @ignore_check()
    async def roast(self, ctx, user: discord.Member):
        """Roast someone jokingly!"""
        roasts = [
            f"{user.mention} you are the reason shampoo bottles have instructions!",
            f"{user.mention} you have something on your chin... no, the third one down!",
            f"{user.mention} your secrets are safe with me. I don't even listen when you speak.",
            f"{user.mention} somewhere out there, a tree is working hard to produce oxygen for you. Go apologize to it."
        ]
        await ctx.send(view=CV2("🔥 Sizzling Roast", random.choice(roasts)))

async def setup(bot):
    await bot.add_cog(Fun(bot))
