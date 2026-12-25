# Bot Hosting ZIP — deployment

Archive: `bot-hosting.zip` (repo root). Contents: `.pip/pip.conf` + `bot/`
(source, requirements, `config.yml`, `.env.example`, SQLite data under
`bot/db/` + `bot/j2c_data.db`). No `.env` is included.

## Install on the existing bot host (Pterodactyl-family panel)

1. Back up the live server's `bot/.env` and `bot/db/` first.
2. Upload `bot-hosting.zip`, extract into `/home/container/` so the layout is
   `/home/container/bot/CodeX.py`.
3. Startup variables: `PY_FILE=bot/CodeX.py`,
   `REQUIREMENTS_FILE=bot/requirements.txt`, `PY_PACKAGES=` (empty),
   `AUTO_UPDATE=0`. Custom startup command (if editable):
   `bash /home/container/bot/start.sh`.
4. Restore your real `bot/.env` (from `bot/.env.example`) with `TOKEN`,
   `OWNER_IDS`, `API_ENABLED=true`, `API_PORT` = the allocated port,
   `CORS_ORIGINS` = your Vercel domain. Never commit `.env`.
5. Start the server. Expect: "Loaded N cogs" (one cog failing is logged and
   skipped, it no longer kills the rest), `Synced ... Slash Commands`
   (98 registered), then `Loaded & Online!`.
6. Smoke test in Discord: `>help`, mention the bot, `/help`, `/play`.

## Notes

- Python 3.10–3.13 recommended (verified on 3.13). Lavalink is optional;
  music commands need a reachable Lavalink v4 node (`LAVALINK_*` in `.env`).
- Message Content Intent must be enabled for the bot in the Discord
  Developer Portal (the bot requests all intents).
- Slash sync is hash-cached (`bot/db/slash_sync_hash.txt`); use
  `>syncslash` (owner) or `FORCE_SLASH_SYNC=true` to force.
