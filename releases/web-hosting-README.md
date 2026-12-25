# Website Hosting ZIP — deployment

Archive: `website-dashboard.zip` (repo root). Contents: the Next.js 15
dashboard source at the archive root (app/, components/, lib/, types/,
`package.json`, `pnpm-lock.yaml`, `vercel.json`, `.env.example`). No
`.env`, `node_modules`, or `.next` are included.

## Deploy on Vercel (existing account)

Option A — Git (preferred): import the GitHub repo
`Av6r01/Nylia-` with **Root Directory = `dashboard`**. `dashboard/vercel.json`
already sets framework `nextjs`, install `pnpm install`, build `pnpm build`.

Option B — ZIP: in Vercel, create a project and upload/deploy this ZIP
(contents at root are the project root).

## Environment variables (Vercel → Settings → Environment Variables)

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | `https://<your-api-host>/api/v1` (Cloudflare Tunnel hostname → bot API on the bot host's allocated port) |
| `NEXTAUTH_URL` | `https://<your-vercel-domain>` |
| `NEXTAUTH_SECRET` | long random secret |
| `DISCORD_CLIENT_ID` / `DISCORD_CLIENT_SECRET` | Discord Developer Portal → OAuth2 |
| `NEXT_PUBLIC_DISCORD_CLIENT_ID` | same client id (landing-page invite button) |
| `NEXT_PUBLIC_ADMIN_IDS` | your Discord user id (must match bot `ADMIN_IDS`/`OWNER_IDS`) |
| `NEXT_PUBLIC_BRAND_NAME` / `NEXT_PUBLIC_BRAND_NAME_WORD` | `Nylia` / `NY` |

Add `https://<your-vercel-domain>/api/auth/callback/discord` under
Discord Developer Portal → OAuth2 → Redirects. Redeploy after env/redirect
changes. Never put bot-token/API secrets in `NEXT_PUBLIC_*` variables.

## Local verification already done

`pnpm build` and `pnpm lint` pass; production server serves `/`,
`/commands`, `/docs`, `/api/auth/providers` with 200. Discord OAuth
sign-in itself needs the real client id/secret + redirect above.
