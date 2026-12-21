<div align="center">

```text
███╗   ██╗██╗   ██╗██╗     ██╗ █████╗ 
████╗  ██║╚██╗ ██╔╝██║     ██║██╔══██╗
██╔██╗ ██║ ╚████╔╝ ██║     ██║███████║
██║╚██╗██║  ╚██╔╝  ██║     ██║██╔══██║
██║ ╚████║   ██║   ███████╗██║██║  ██║
╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚═╝╚═╝  ╚═╝
```

<h3>Nylia — Unified All-in-One Discord Bot & Next.js Dashboard</h3>

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20|%203.14-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/discord.py-v2-5865F2?style=for-the-badge&logo=discord&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/Next.js-15-000000?style=for-the-badge&logo=nextdotjs&logoColor=white"/>
</p>

</div>

---

## ✦ Project Merge Workflow

**Nylia** combines the strongest features and design ideas from four codebases into one clean, unified **Python (`discord.py v2` + `FastAPI`) + Next.js 15 Dashboard** project:

```mermaid
flowchart LR
    A["ZyroX / ZEINX (Core Python + Next.js Dashboard)"] --> N["Nylia AIO Bot + Dashboard"]
    B["REM-AIO (Python)"] -->|"ship, emojisync, icon sync"| N
    C["Arrkiii (Node.js)"] -->|"User & Server Premium + Key System"| N
    D["Pogy-Bot (Node.js + Dashboard)"] -->|"Marry/Social + Dashboard inspiration"| N
```

| Source | Language | What Was Kept / Adapted into Nylia |
|---|---|---|
| **Existing ZyroX / ZEINX** | Python + Next.js | Core Antinuke, Automod, Moderation, Music (Lavalink), AI, Leveling, Tickets, Giveaways, J2C, Verification, Logging, No-Prefix Team system (`np.py`), FastAPI backend (`bot/api/`), Next.js dashboard (`dashboard/`) |
| **REM-AIO** | Python | `ship` love compatibility hybrid command, `emojisync` live owner command, enhanced icon/emoji sync approach |
| **Arrkiii** | Node.js | **User & Server Premium system** ported natively to Python + SQLite (`bot/cogs/commands/premium.py`) with redeemable license keys (`NYLIA-XXXX-XXXX-XXXX`) |
| **Pogy-Bot** | Node.js + React | **Marriage / Social system** (`bot/cogs/commands/marry.py`) with interactive Accept/Decline buttons & dashboard UI branding polish |

> **Backups:** Before any changes, snapshots of the original project were saved in `backups/` (`backup-existing-bot.zip`, `backup-existing-dashboard.zip`, `backup-existing-docs.zip`).

---

## ✦ Key Features

- **🛡️ Security & Protection:** Full Antinuke (anti-ban, kick, channel/role flood, webhook abuse, bot-add, prune, member update), Whitelist/Unwhitelist, Emergency Lockdown, Automod (spam, caps, links, invites, mass mentions, emoji spam)
- **💎 Premium System (`premium.py`):** User & Server Premium tiers, durations (`30d`, `12h`, `3m`, `1y`, `lifetime`), license key generation & redemption (`>premium` / `/premium`)
- **⚡ No-Prefix & Team System (`np.py`):** Role-based team management, timed/permanent no-prefix access, partner booster auto-NP
- **✨ Automatic Emoji & Icon Sync (`sync_emojis.py` + `emojisync.py`):**
  - **182** local PNG/GIF icons in `bot/assets/icons/`
  - Automatically uploads missing icons to any new bot's Discord Application on startup
  - Automatically patches **every `.py` file** (including `emoji.py`, `help.py`, and all 34 cog files with hardcoded IDs)
  - Also triggerable live via `/emojisync` or `>emojisync` (Owner only)
- **📚 Upgraded Help Dashboard (`help.py`):**
  - Works as both **`/help`** (slash) and **`>help`** (prefix)
  - Clean dropdown categories (**Main Features**, **Extra & Premium Features**, **Social**, **EmojiSync**)
  - **Multi-page pagination** (`◀ Prev`, `🏠 Home`, `Next ▶`) with 10 commands per page and one-line descriptions
  - Shows both `/` (slash) and `>` (prefix) badges on hybrid commands
- **💞 Social & Fun:** `ship`, `marry`, `divorce`, `partner`, mini-games, birthday tracker, leveling, AI chat
- **🎵 Music:** Lavalink v4 playback with queue, loop, autoplay, shuffle, filters, seek controls
- **🌐 Web Dashboard (`dashboard/`):** Next.js 15 + Tailwind CSS + Discord OAuth2

---

## ✦ Easy Hosting Setup (2 Ready-to-Upload ZIPs)

### 1. Bot Hosting — `bot-hosting.zip` (Pterodactyl / Python 3.10–3.14)
1. Upload and extract **`bot-hosting.zip`** directly into `/home/container/` (no extra nested folder).
2. In **Pterodactyl → Startup → Variables**, set:
   | Variable | Value |
   |---|---|
   | `PY_FILE` | `bot/CodeX.py` |
   | `REQUIREMENTS_FILE` | `bot/requirements.txt` |
   | `PY_PACKAGES` | *(leave empty)* |
   | `AUTO_UPDATE` | `0` |
   | `USER_UPLOAD` | `0` |
3. Edit `bot/.env` with your bot's:
   - `TOKEN` — Discord bot token
   - `OWNER_IDS` — Comma-separated owner Discord user IDs
   - `brand_name='Nylia'`
   - `EMOJI_SYNC="true"` (auto-uploads all 182 icons and patches all `.py` files on first boot)
   - `API_ENABLED="true"` & `API_PORT` — Match your host's allocated port (e.g. `8000`)
   - `CORS_ORIGINS` — Your dashboard URL (e.g. `https://your-dashboard.vercel.app`)
4. **Optional HTTPS API via Cloudflare Tunnel** *(no files uploaded to Cloudflare)*:
   - Create a tunnel at [one.dash.cloudflare.com](https://one.dash.cloudflare.com) → **Networks → Tunnels**
   - Point a Public Hostname (e.g. `api.yourdomain.com`) to `http://localhost:8000`
   - Paste `TUNNEL_ENABLED="true"`, `CF_TUNNEL_TOKEN="..."`, and `CF_TUNNEL_URL="https://api.yourdomain.com"` into `bot/.env`.
5. Start the server!

### 2. Website / Dashboard Hosting — `website-dashboard.zip` (Vercel or Node.js 18.18+/20+)
1. Upload **`website-dashboard.zip`** to your website host (or push `dashboard/` to GitHub and connect to **Vercel** with Root Directory = `dashboard`).
2. Add these **Environment Variables** in your hosting panel (or `.env.local`):
   ```env
   NEXT_PUBLIC_API_URL=https://api.yourdomain.com/api/v1
   NEXTAUTH_URL=https://your-dashboard-domain.com
   NEXTAUTH_SECRET=a_long_random_secret_string
   DISCORD_CLIENT_ID=your_discord_application_client_id
   DISCORD_CLIENT_SECRET=your_discord_application_client_secret
   NEXT_PUBLIC_ADMIN_IDS=your_discord_user_id
   NEXT_PUBLIC_BRAND_NAME=Nylia
   NEXT_PUBLIC_BRAND_NAME_WORD=NY
   ```
3. In the **Discord Developer Portal → OAuth2 → Redirects**, add:
   ```text
   https://your-dashboard-domain.com/api/auth/callback/discord
   ```
   *(For local testing: `http://localhost:3001/api/auth/callback/discord`)*
4. Deploy (or run `npm install && npm run build && npm start` on a Node.js host).

---

## ✦ Running Locally

```bash
# Terminal 1 — Bot + FastAPI Backend (port 8000)
cd bot
pip install -r requirements.txt
python CodeX.py

# Terminal 2 — Next.js Dashboard (port 3001)
cd dashboard
npm install
npm run dev -- -p 3001
```

---

## ✦ Troubleshooting

| Issue | Solution |
|---|---|
| `ModuleNotFoundError: No module named 'dotenv'` on Pterodactyl | Set `REQUIREMENTS_FILE` to `bot/requirements.txt` in Startup → Variables and restart. |
| Emojis show as `:zSafe:` | Set `EMOJI_SYNC="true"` in `bot/.env` and restart (or run `/emojisync`). The upgraded `sync_emojis.py` patches all `.py` files including `help.py`. |
| Dashboard login fails | Verify `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `NEXTAUTH_URL`, and the OAuth2 redirect URI in Discord Developer Portal. |
| Dashboard can't reach bot API | Confirm `API_ENABLED="true"`, Cloudflare Tunnel is running, and `NEXT_PUBLIC_API_URL` ends with `/api/v1`. |
