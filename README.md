# RCB Ticket Monitor — Docker + Telegram

Monitors `shop.royalchallengers.com/merchandise` 24/7 inside a Docker container
and sends you a Telegram message the instant tickets drop.

```
rcb-monitor/
├── Dockerfile
├── docker-compose.yml
├── rcb_ticket_monitor.py
├── requirements.txt
├── .env.example         ← copy to .env and fill in
├── .gitignore
└── logs/                ← auto-created, persists outside container
```

---

## Step 1 — Create your Telegram Bot (one time, 2 mins)

1. Open Telegram → search **@BotFather** → send `/newbot`
2. Give it any name (e.g. `RCB Watcher`)
3. BotFather gives you a token like `1234567890:ABCxyz...` — **copy it**
4. Search your new bot in Telegram and send it any message (e.g. `hello`)

---

## Step 2 — Get your Chat ID

```bash
pip install requests
BOT_TOKEN=<your_token> python rcb_ticket_monitor.py --get-chat-id
```

Copy the number printed as **Chat ID**.

---

## Step 3 — Configure .env

```bash
cp .env.example .env
```

Edit `.env`:
```
BOT_TOKEN=1234567890:ABCxyz...
CHAT_ID=987654321
CHECK_INTERVAL=60
```

---

## Step 4 — Build & Run

```bash
docker compose up -d --build
```

That's it. The container starts, auto-restarts on crash, and survives reboots.

---

## Useful commands

```bash
# See live logs
docker compose logs -f

# Check container status
docker compose ps

# Stop the monitor
docker compose down

# Restart
docker compose restart

# Rebuild after code changes
docker compose up -d --build
```

---

## Deploying to a free cloud (runs 24/7 without your PC)

### Option A — Oracle Cloud Free Tier (best, always free)
1. Sign up at cloud.oracle.com → create an **Always Free** VM (Ubuntu, 1 OCPU / 1GB RAM)
2. SSH in, install Docker:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-plugin
   sudo usermod -aG docker $USER && newgrp docker
   ```
3. Copy your project folder to the VM:
   ```bash
   scp -r rcb-monitor/ ubuntu@<VM_IP>:~/
   ```
4. SSH in and run:
   ```bash
   cd rcb-monitor
   docker compose up -d --build
   ```

### Option B — Railway.app (easiest)
1. Push this folder to a GitHub repo (`.env` is gitignored — set vars in Railway dashboard)
2. New project → Deploy from GitHub → add `BOT_TOKEN` and `CHAT_ID` as env vars → Deploy

### Option C — Render.com free tier
Same as Railway — connect GitHub repo, set env vars in dashboard, deploy.

---

## Logs

Logs are written to `./logs/rcb_monitor.log` (persisted via Docker volume).

```bash
tail -f logs/rcb_monitor.log
```

---

## What the Telegram messages look like

| Event | Message |
|---|---|
| Container starts | Startup confirmation |
| **Tickets detected** | ALERT with product names + buy link |
| Page changes (no ticket) | Heads-up to check manually |
| Every ~1 hour | Heartbeat "still watching" |
| Any error | Error text so you know it's down |
