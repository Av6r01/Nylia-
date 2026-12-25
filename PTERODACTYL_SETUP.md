# Nylia — Pterodactyl + Web Dashboard Setup

This archive keeps the Discord bot in `bot/` and the Next.js dashboard in `dashboard/`.
The dashboard source and its visual components are retained.

## 1. Upload the project to Pterodactyl

Extract the contents of the project folder into `/home/container/` so the server has:

```text
/home/container/
├── bot/
│   ├── CodeX.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── config.yml
│   ├── db/
│   └── ...
└── dashboard/
    ├── package.json
    ├── .env.example
    └── ...
```

Do not upload an extra nested `ZyroX-CV2-AIO-With-Dashboard-main/` directory above `bot/` unless you also adjust the startup paths.

## 2. Pterodactyl Startup variables

Use the Python 3.10+ egg and set:

| Variable | Value |
|---|---|
| `PY_FILE` | `bot/CodeX.py` |
| `REQUIREMENTS_FILE` | `bot/requirements.txt` |
| `PY_PACKAGES` | leave empty |
| `AUTO_UPDATE` | `0` unless this server is intentionally deployed from Git |

The stock egg startup can continue to run the bot directly. The archive includes `/home/container/.pip/pip.conf`, which disables pip download caching and bytecode compilation for the stock egg's install command. This reduces temporary and persistent disk use.

If your host lets you edit the Startup Command, the recommended low-disk command is:

```bash
bash /home/container/bot/start.sh
```

That script clears only pip's disposable cache, installs the core requirements without `-U` or caching, and then starts the bot. It does not delete databases, bot data, or user files.

The bot now changes its working directory to `/home/container/bot` before importing cogs, so relative database/config/resource paths resolve from the correct directory. It also creates `bot/db/` if it is absent.

## 3. Configure the bot environment

Copy `bot/.env.example` to `bot/.env`. The sample keeps the original Nylia fields, comments, order, and demo values; edit the values there rather than replacing the template with a different variable layout.

- Replace `TOKEN_HERE` with your Discord bot token.
- Keep the supplied comma-separated `OWNER_IDS` list, or edit it to your owner/staff Discord IDs.
- Replace the sample `DASHBOARD_API_KEY` before exposing trusted server-to-server API access.
- `API_ENABLED` is `false` in the sample. Set it to `true` when you deploy and connect the web dashboard.
- `TUNNEL_ENABLED` and its Cloudflare fields are retained exactly as in your sample. The bot safely skips the tunnel while the API is disabled or the token is still `xxx_xxxx`.
- Set `CF_TUNNEL_TOKEN` and `CF_TUNNEL_URL` to your real Cloudflare tunnel values before enabling the tunnel for production.
- `API_PORT` must match the port allocated to this Pterodactyl server if the dashboard API is enabled.
- `API_PORT` must match the port allocated to this Pterodactyl server. If you expose the API via Cloudflare Tunnel, configure the tunnel service to point to `http://localhost:YOUR_ALLOCATED_PORT`.
- `DASHBOARD_API_KEY` is reserved for trusted server-to-server integrations. The dashboard itself now uses the signed-in user's Discord OAuth token and does not need a copy of this secret.
- Keep `EMOJI_SYNC=false` unless you specifically intend to synchronize application emojis.
- Keep `TUNNEL_ENABLED=false` until you have a real Cloudflare Tunnel token and URL. Set it to `true` only after configuring `CF_TUNNEL_TOKEN` and `CF_TUNNEL_URL`.
- Add optional API keys such as `GROQ_API_KEY` only for the features you use.
- Gemini's Google SDK is intentionally separated into `bot/requirements-ai.txt` because it pulls the large `grpcio` dependency. The core bot does not install it unless you choose Gemini features. To enable those features, run `python -m pip install --no-cache-dir --no-compile --prefix /home/container/.local -r /home/container/bot/requirements-ai.txt`.

- `CMD_WEBHOOK_URL` is the active command-logging webhook field. `WEBHOOK_URL` is retained as a legacy placeholder for reference; the current code does not read it.
- `NEXT_PUBLIC_BRAND_NAME` and `NEXT_PUBLIC_BRAND_NAME_WORD` belong in `dashboard/.env.local`, not `bot/.env`.
- The old `NEXT_PUBLIC_DASHBOARD_API_KEY` dashboard field is intentionally deprecated because `NEXT_PUBLIC_*` values are exposed to browser JavaScript. Dashboard API requests now authenticate with the signed-in Discord OAuth session; keep `DASHBOARD_API_KEY` only in the bot's server-side environment for trusted integrations.

Never upload your real `.env` file into a public repository or share your bot token/API keys.

## 4. Configure the dashboard

Deploy the `dashboard/` folder as a separate Next.js 15 application (for example, set the project root to `dashboard/` on Vercel). Copy `dashboard/.env.example` to `.env.local` or add the values in your hosting provider:

```env
NEXT_PUBLIC_API_URL=https://YOUR-PUBLIC-BOT-API/api/v1
NEXTAUTH_URL=https://YOUR-DASHBOARD-DOMAIN
NEXTAUTH_SECRET=GENERATE_A_RANDOM_SECRET
DISCORD_CLIENT_ID=YOUR_DISCORD_APPLICATION_CLIENT_ID
DISCORD_CLIENT_SECRET=YOUR_DISCORD_APPLICATION_CLIENT_SECRET
NEXT_PUBLIC_ADMIN_IDS=YOUR_DISCORD_USER_ID
NEXT_PUBLIC_BRAND_NAME=Nylia
NEXT_PUBLIC_BRAND_NAME_WORD=ZX
```

In the Discord Developer Portal, add this OAuth redirect URI:

```text
https://YOUR-DASHBOARD-DOMAIN/api/auth/callback/discord
```

The Discord OAuth scope is `identify guilds`. The signed-in user must own the Discord server or have Manage Server / Administrator permission. The bot must also be in the server for it to appear in the dashboard. In the Discord Developer Portal, enable the Server Members Intent, Presence Intent, and Message Content Intent if the features you use require them; this bot requests all intents.

`NEXT_PUBLIC_ADMIN_IDS` controls admin UI visibility. It must match `ADMIN_IDS` in `bot/.env` (or the bot owners in `OWNER_IDS` if `ADMIN_IDS` is omitted).

## 5. Run the dashboard

From the `dashboard/` directory:

```bash
npm install
npm run build
npm start
```

Use Node.js 18.18+ (Node.js 20 LTS or later is recommended for this Next.js 15.5.28 project). These commands apply to the dashboard host, not the Python bot container.

## 6. First-start checks

1. Confirm `bot/CodeX.py` exists at `/home/container/bot/CodeX.py`.
2. Confirm the console reports the FastAPI API starting on the chosen port.
3. Confirm Discord OAuth sign-in succeeds.
4. Confirm the signed-in account can see only bot servers it can manage.
5. Test one harmless dashboard setting read before attempting a write.

If startup fails, use the first Python traceback in the Pterodactyl console; later daemon restart messages are consequences of that first exception.

## Audit and verification note

The Python source files were syntax-compiled and the bundled SQLite databases were integrity-checked. The dashboard source was statically reviewed and its API/auth adapters were updated. A live Discord login, full pip installation, and production Next.js build could not be executed in this environment because no bot/OAuth credentials were supplied and package-network access was unavailable.

## 7. Disk-space recovery

The error `OSError: [Errno 28] No space left on device` is the Pterodactyl server's storage quota being full; it is not a Discord-token or Python-code error. Before reinstalling, stop the server and remove old ZIP uploads and duplicate extracted project folders that you no longer use. Keep the active `bot/db/`, `bot/jsondb/`, `bot/data/`, and `.local/` folders. Do not delete those databases or user data to make room. If the disk still reports 100% usage after removing old archives and pip cache, the host must increase the server's disk allocation.
