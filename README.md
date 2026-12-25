<div align="center">

```text
███╗   ██╗██╗   ██╗██╗     ██╗ █████╗ 
████╗  ██║╚██╗ ██╔╝██║     ██║██╔══██╗
██╔██╗ ██║ ╚████╔╝ ██║     ██║███████║
██║╚██╗██║  ╚██╔╝  ██║     ██║██╔══██║
██║ ╚████║   ██║   ███████╗██║██║  ██║
╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚═╝╚═╝  ╚═╝
```

<h3>Nylia — All-in-One Discord Bot &amp; Web Management Dashboard</h3>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20|%203.14-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/discord.py-v2-5865F2?style=for-the-badge&logo=discord&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-Live%20API-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/Next.js-15-000000?style=for-the-badge&logo=nextdotjs&logoColor=white"/>
</p>

</div>

---

## ✦ Architecture & Workflow

```mermaid
flowchart LR
    U["Discord Users & Admins"] --> B["Nylia Bot (discord.py v2)"]
    W["Web Dashboard (Next.js 15)"] <-->|"Discord OAuth2 + REST"| A["FastAPI Backend (bot/api)"]
    B <--> A
    B <--> D[("SQLite Databases (bot/db)")]
    B --> T["Cloudflare Tunnel (Optional HTTPS)"]
```

- **Default Prefix:** `>` (customizable per server with `>prefix`)
- **Slash Commands:** `/` (99 global top-level slash commands — Discord's maximum limit of 100)
- **No-Prefix Mode:** Bot owners, team members, and granted users can run commands **without any prefix** (`ping`, `help`, `server`, etc.)

---

## ✦ Feature Modules & Shortcuts

| Module | Prefix / Shortcuts | What It Handles |
|---|---|---|
| **Security & Antinuke** | `>antinuke`, `>whitelist`, `>extraowner`, `>securityscore`, `>ancheck`, `>adminbudget`, `>botcheck` | Instant anti-nuke protection, trust tiers, bot-owner bypass, emergency lockdown, security scoring |
| **Automod & Moderation** | `>automod`, `>ban`, `>kick`, `>mute`, `>warn`, `>lock`, `>jail`, `>purge`, `>snipe` | Spam/caps/link/invite filtering, punishments, role/channel control |
| **Voice & VoiceMaster** | `>voice` / `>vc`, `>vcmod`, `>vcban`, `>voicerole` / `>vcr`, `>vm` | Member/everyone voice controls, VC mod roles, auto-disconnect voice bans, global & per-channel VC roles, VoiceMaster temp-VC interface |
| **Tickets & Applications** | `/ticket`, `>apply` | Persistent support tickets with transcripts, interactive modal application forms with Approve/Deny review |
| **Premium & Team** | `>premium`, `>np`, `>team`, `>stats` | User & Server Premium (lifetime default or timed), redeemable keys, 3-tier team & no-prefix manager |
| **Economy, Zoo & Games** | `>cash` / `>bal`, `>daily`, `>work`, `>hunt`, `>zoo`, `>sell`, `>shop`, `>buy`, `>cf`, `>hl`, `>trivia`, `>wyr`, `>tod` | Coins, shop, inventory, hunting/zoo, betting games, interactive button trivia, Would You Rather, Truth or Dare |
| **Social & Profile** | `>marry`, `>bioshow`, `>bioset`, `>cookie`, `>pray`, `>curse`, `>owoify`, `>boop`, `>hug`, `>starboard`, `>confession` | Marriage system, user profiles, RP actions & emotes, starboard, anonymous confessions |
| **Music & Playlists** | `>play`, `>queue`, `>filter`, `>playlist` | Lavalink v4 audio playback & saved SQLite playlists |
| **Roles & Engagement** | `>autorole`, `>customrole`, `>tagrole` / `>trole`, `>vanityroles`, `>reactionroles`, `>leveling`, `>giveaway`, `>welcome` | Automated roles, clan/tag roles, XP leaderboards, giveaways, welcomer & logging |
| **Utilities & Exports** | `>help`, `>server`, `>convert`, `>hashsum`, `>encodetext`, `>textutil`, `>todo`, `>dumproles`, `>dumpchannels`, `>genpassword` | Paginated help dashboard, server overview, unit converter, hashing, text tools, `.txt` server data exports |

---

## ✦ Live API Endpoints (`bot/api`)

When `API_ENABLED="true"` in `bot/.env`:

- `GET /health` — Health check
- `GET /api/v1/bot/status` — Live latency, guilds, users, shards
- `GET /api/v1/bot/info` — Bot identity & command totals
- `GET /api/v1/bot/commands` — Live searchable list of all loaded commands, subcommands, aliases & slash badges *(powers `/commands` on the dashboard)*
- `GET /api/v1/bot/servers` — Public summary of connected servers

---

## ✦ Hosting Setup

### 1. Bot Hosting (`bot-hosting.zip` — Python 3.10–3.14 / Pterodactyl)
1. Upload and extract **`bot-hosting.zip`** into `/home/container/`.
2. Set Startup Variables:
   - `PY_FILE` = `bot/CodeX.py`
   - `REQUIREMENTS_FILE` = `bot/requirements.txt`
   - `PY_PACKAGES` = *(empty)*
   - `AUTO_UPDATE` = `0`
3. Configure `bot/.env` (`TOKEN`, `OWNER_IDS`, `brand_name='Nylia'`, `EMOJI_SYNC="true"`, `API_ENABLED="true"`, `API_PORT="8000"`, `CORS_ORIGINS`).
4. Optional HTTPS API via **Cloudflare Tunnel**: point your public hostname to `http://localhost:8000`, then set `TUNNEL_ENABLED="true"`, `CF_TUNNEL_TOKEN`, and `CF_TUNNEL_URL` in `bot/.env`.

### 2. Dashboard Hosting (`website-dashboard.zip` — Vercel / Node.js 18.18+)
1. Import this repo (Root Directory = `dashboard`) or extract **`website-dashboard.zip`**.
2. Set environment variables:
   ```env
   NEXT_PUBLIC_API_URL=https://api.yourdomain.com/api/v1
   NEXTAUTH_URL=https://your-dashboard-domain.com
   NEXTAUTH_SECRET=a_long_random_secret_string
   DISCORD_CLIENT_ID=your_discord_client_id
   DISCORD_CLIENT_SECRET=your_discord_client_secret
   NEXT_PUBLIC_ADMIN_IDS=your_discord_user_id
   NEXT_PUBLIC_BRAND_NAME=Nylia
   NEXT_PUBLIC_BRAND_NAME_WORD=NY
   ```
3. Add `https://your-dashboard-domain.com/api/auth/callback/discord` in **Discord Developer Portal → OAuth2 → Redirects**.

---

## ✦ Running Locally

```bash
# 1. Start Bot + FastAPI Backend (port 8000)
cd bot
pip install -r requirements.txt
python CodeX.py

# 2. Start Next.js Dashboard (port 3001)
cd dashboard
npm install
npm run dev -- -p 3001
```

Open **http://localhost:3001** (Dashboard) and **http://localhost:3001/commands** (Live Commands Explorer).
