# Remap Studios — Server

Production backend for Remap Studios desktop app.

## Quick Deploy (AWS)

```bash
# 1. Clone or copy this folder to your server
scp -r ./* ubuntu@13.204.245.212:~/remap-server/

# 2. SSH in and run setup
ssh ubuntu@13.204.245.212
cd ~/remap-server
bash scripts/setup.sh

# 3. Edit .env with real credentials
nano .env
# Then restart: pm2 restart remap-server
```

## One-Command Release Deploy (local Mac → AWS)

From your Mac, builds all platforms and ships them to AWS:

```bash
cd server
npm run deploy:apps              # build mac+win+linux → stage → scp → verify
# or directly:
./scripts/deploy-all.sh
```

Just build + stage into `server/osapps/` (no upload)? One command:

```bash
cd server
npm run build:apps               # or: bash ../apps/desktop/scripts/build-apps.sh
```

`build-apps.sh` builds the mac/windows/linux apps, **deletes every older
installer in `server/osapps/{mac,windows,linux}/`**, and copies only the latest
builds in — so those folders always contain exactly the current artifacts.

Useful flags (both scripts):

| Flag | Effect |
|------|--------|
| `--platforms mac,win` | Build/stage/upload only those platforms (mac\|win\|linux) |
| `--skip-build` | Reuse builds already in `osapps/`, just stage/upload |
| `--skip-stage` | Build into `apps/dist/` only, don't touch `osapps/` |
| `--skip-upload` | Build + stage locally only (deploy-all.sh) |
| `--pull` | Also `git pull` on AWS (updates server code) |
| `--restart` | `pm2 restart remapstudios` after upload |
| `--no-clean` | Keep old versioned builds in `osapps/` |

Uploads go via **scp** (not git) because GitHub rejects files > 100 MB.

## What It Does

- **Razorpay Subscriptions** — Pro (₹999/mo) and Business (₹2,999/mo)
- **Firebase Auth** — Token verification for user identity
- **Supabase** — Database for users, subscriptions, payments, settings sync
- **Build Distribution** — Hosts desktop app builds for download
- **Auto-Update** — Desktop app checks for new versions on startup

## API Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/health` | GET | No | Server status |
| `/api/plans` | GET | No | List subscription plans |
| `/api/subscription` | GET | Yes | Current user's subscription |
| `/api/subscription/create` | POST | Yes | Create Razorpay subscription |
| `/api/subscription/cancel` | POST | Yes | Cancel subscription |
| `/api/subscription/sync` | POST | Yes | Sync subscription status from Razorpay (polling fallback) |
| `/api/payments` | GET | Yes | Payment history |
| `/api/webhooks/razorpay` | POST | No | Razorpay webhook handler |
| `/api/user/profile` | GET | Yes | User profile |
| `/api/update/check` | GET | No | Check for app updates |
| `/api/update/publish` | POST | No | Publish new version |
| `/api/downloads` | GET | No | List installers grouped by platform |
| `/api/downloads/:platform` | GET | No | List one platform's installers |
| `/api/builds/upload` | POST | Token | Upload a build |
| `/api/builds/:platform/:filename` | DELETE | Token | Remove a build |
| `/download` | GET | No | Download page (queries the API) |
| `/osapps/:platform/:file` | GET | No | Direct installer download |
| `/api/sync/settings` | GET/POST | Yes | Cross-device settings sync |
| `/api/sync/unlearn-history` | GET/POST | Yes | Cross-device history sync |

## Website Downloads Page

`apps/web/src/app/downloads/page.tsx` fetches this server's `GET /api/downloads`
at request time and renders a card only when a real installer exists. Point it at
the public server with an environment variable on the website host:

```bash
DOWNLOAD_API_URL=https://your-release-host.example.com
# or NEXT_PUBLIC_DOWNLOAD_API_URL (same value, also exposed to the client)
```

If neither is set it defaults to `http://13.204.245.212:3001`. The page also
filters non-installer files itself, so it stays correct even against an older
server that still lists `README.md`.

> **Serve the release server over HTTPS in production.** A page served from
> `https://` can have its download blocked as insecure mixed content when the
> installer URL is `http://` (and auth tokens must never travel in plaintext).
> Set `SERVER_URL` to the public HTTPS origin and put a TLS proxy in front of
> this service before launch.

## Upload a Build

Manual single-file upload (auto-detects mac/windows/linux from filename):

```bash
./scripts/upload-build.sh "../apps/desktop/dist/mac/Remap Studios-1.0.0-arm64.dmg"
```

## Environment Variables

Copy `.env.example` to `.env` and fill in:

- `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` — from Razorpay Dashboard
- `RAZORPAY_WEBHOOK_SECRET` — from Razorpay webhook settings
- `RAZORPAY_PLAN_PRO_MONTHLY` / `RAZORPAY_PLAN_BUSINESS_MONTHLY` — plan IDs from Razorpay
- `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` — from Supabase Dashboard
- `UPLOAD_TOKEN` — protects the build upload endpoint
