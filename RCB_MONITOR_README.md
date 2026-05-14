# 🏏 RCB Ticket Monitor — Setup Guide

## What it does
Monitors `shop.royalchallengers.com/merchandise` every 60 seconds using a headless Chromium browser.
Sends a **desktop popup** (and optional email) the moment it detects ticket-related keywords or page changes.

---

## Quick Setup

### 1. Install dependencies
```bash
pip install playwright plyer requests
playwright install chromium
```

### 2. (Optional) Enable email alerts
Edit `rcb_ticket_monitor.py` and set:
```python
EMAIL_ENABLED  = True
EMAIL_FROM     = "you@gmail.com"
EMAIL_PASSWORD = "your_gmail_app_password"   # Not your real password — create at myaccount.google.com/apppasswords
EMAIL_TO       = "you@gmail.com"
```

### 3. Run it
```bash
python rcb_ticket_monitor.py
```

---

## Keeping it running 24/7

### Option A — tmux (recommended for Ubuntu/Raspberry Pi)
```bash
tmux new -s rcb
python rcb_ticket_monitor.py
# Detach: Ctrl+B then D
# Reattach later: tmux attach -t rcb
```

### Option B — nohup (background process)
```bash
nohup python rcb_ticket_monitor.py > rcb_monitor.log 2>&1 &
```

### Option C — systemd service (runs on boot)
Create `/etc/systemd/system/rcb-monitor.service`:
```ini
[Unit]
Description=RCB Ticket Monitor
After=network.target

[Service]
ExecStart=/usr/bin/python3 /path/to/rcb_ticket_monitor.py
Restart=always
User=your_username

[Install]
WantedBy=multi-user.target
```
Then:
```bash
sudo systemctl enable rcb-monitor
sudo systemctl start rcb-monitor
```

---

## Logs
All checks are logged to `rcb_monitor.log` in the same folder.
Watch live:
```bash
tail -f rcb_monitor.log
```

---

## Adjust check interval
In `rcb_ticket_monitor.py`, change:
```python
CHECK_INTERVAL_SECONDS = 60   # 60 = every minute, 30 = every 30 seconds
```
Don't go below 30s to avoid getting rate-limited/blocked.

---

## Ticket keywords monitored
The script watches for any of these words appearing on the page:
- ticket, match ticket, ipl ticket, home ticket
- stadium, chinnaswamy, m. chinnaswamy, stand
- gate pass, fan pass, match pass

You can add more keywords in the `TICKET_KEYWORDS` list inside the script.
