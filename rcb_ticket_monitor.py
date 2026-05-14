"""
RCB Ticket Monitor — Telegram + Docker Edition (v5)
====================================================
Uses plain HTTP requests instead of Playwright.
Faster, lighter, and harder for the site to block.
"""

import os
import sys
import time
import hashlib
import logging
import argparse
import requests
from datetime import datetime
from pathlib import Path

# ── CONFIG ────────────────────────────────────────────────────────────────────

TARGET_URL = "https://shop.royalchallengers.com/ticket"

BOT_TOKEN      = os.environ.get("BOT_TOKEN", "")
CHAT_ID        = os.environ.get("CHAT_ID", "")
CHECK_INTERVAL = int(os.environ.get("CHECK_INTERVAL", "30"))

NOT_AVAILABLE_PHRASES = [
    "tickets not available",
    "please await further announcements",
    "await further announcements",
]

LIVE_PHRASES = [
    "add to cart",
    "select seats",
    "choose seats",
    "proceed to checkout",
    "book tickets",
    "buy tickets",
    "sold out",
]

MIN_PAGE_LENGTH = 200  # lower threshold for raw HTML

# Rotate user agents to avoid detection
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]

# ── LOGGING ───────────────────────────────────────────────────────────────────

Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/rcb_monitor.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("RCBMonitor")

# ── TELEGRAM ──────────────────────────────────────────────────────────────────

def send_telegram(message: str) -> bool:
    if not BOT_TOKEN or not CHAT_ID:
        log.warning("  [TELEGRAM] BOT_TOKEN or CHAT_ID not set.")
        return False
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            json={
                "chat_id": CHAT_ID,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": False,
            },
            timeout=10,
        )
        data = resp.json()
        if data.get("ok"):
            log.info("  [TELEGRAM] Sent OK")
            return True
        else:
            log.error(f"  [TELEGRAM] Failed: {data}")
            desc = data.get("description", "")
            if "bots can't send messages to bots" in desc:
                log.error("  CHAT_ID is wrong — it's a bot ID, not your personal ID!")
                log.error(f"  Open in browser: https://api.telegram.org/bot{BOT_TOKEN}/getUpdates")
                log.error("  Find: \"chat\": {\"id\": 123456789, \"type\": \"private\"}")
            return False
    except Exception as e:
        log.error(f"  [TELEGRAM] Error: {e}")
        return False


def get_chat_id():
    print("\nFetching your Telegram Chat ID...\n")
    try:
        resp = requests.get(
            f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates",
            timeout=10
        )
        data = resp.json()
        if not data.get("ok"):
            print(f"Error: {data}")
            return
        updates = data.get("result", [])
        if not updates:
            print("No messages found. Send any message to your bot first, then retry.")
            return
        for u in updates[-5:]:
            msg  = u.get("message", {})
            chat = msg.get("chat", {})
            print(f"  Chat ID : {chat.get('id')}  ← paste this as CHAT_ID in .env")
            print(f"  Name    : {chat.get('first_name')} {chat.get('last_name', '')}")
            print(f"  Type    : {chat.get('type')}  (must be 'private')\n")
    except Exception as e:
        print(f"Error: {e}")

# ── SCRAPER ───────────────────────────────────────────────────────────────────

_ua_index = 0

def fetch_page() -> str | None:
    """Fetch page HTML using plain requests — fast and hard to block."""
    global _ua_index

    ua = USER_AGENTS[_ua_index % len(USER_AGENTS)]
    _ua_index += 1

    headers = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    }

    try:
        resp = requests.get(TARGET_URL, headers=headers, timeout=20)
        log.info(f"  HTTP {resp.status_code} — {len(resp.text)} chars")

        if resp.status_code != 200:
            log.warning(f"  Non-200 response: {resp.status_code}")
            return None

        if len(resp.text) < MIN_PAGE_LENGTH:
            log.warning(f"  Page too short ({len(resp.text)} chars) — skipping.")
            return None

        return resp.text.lower()

    except Exception as e:
        log.error(f"  Fetch error: {e}")
        return None

# ── DETECTION ─────────────────────────────────────────────────────────────────

def page_hash(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()

def check_status(text: str) -> str:
    not_avail = any(p in text for p in NOT_AVAILABLE_PHRASES)
    live      = any(p in text for p in LIVE_PHRASES)

    if not_avail:
        return "not_available"
    elif live:
        return "live"
    else:
        return "unknown"

# ── MAIN LOOP ─────────────────────────────────────────────────────────────────

def run():
    last_hash       = None
    alert_sent      = False
    check_count     = 0
    heartbeat_every = max(1, 3600 // CHECK_INTERVAL)

    log.info("=" * 55)
    log.info("  RCB Ticket Monitor v5 (requests + Telegram)")
    log.info(f"  URL      : {TARGET_URL}")
    log.info(f"  Interval : {CHECK_INTERVAL}s")
    log.info("=" * 55)

    send_telegram(
        "RCB Ticket Monitor v5 started!\n\n"
        f"Watching: {TARGET_URL}\n"
        f"Checking every {CHECK_INTERVAL} seconds.\n\n"
        "Current status: Tickets not available.\n"
        "Will alert you the moment they go live!\n\n"
        "Ee Sala Cup Namde!"
    )

    while True:
        check_count += 1
        now = datetime.now().strftime("%d %b %Y %H:%M:%S")
        log.info(f"[Check #{check_count}] {now}")

        try:
            page_text = fetch_page()

            if page_text is None:
                log.warning("  Skipping this check.")
                time.sleep(CHECK_INTERVAL)
                continue

            current_hash = page_hash(page_text)
            status = check_status(page_text)
            log.info(f"  Status: {status}")

            if status == "not_available":
                if alert_sent:
                    alert_sent = False
                log.info("  Tickets not available yet. Watching...")

            elif status == "live" and not alert_sent:
                alert_sent = True
                send_telegram(
                    "RCB TICKETS ARE LIVE!\n\n"
                    "The ticket page is now showing purchase options!\n\n"
                    f"BUY NOW: {TARGET_URL}\n\n"
                    f"Detected at: {now}"
                )
                log.warning("  TICKETS ARE LIVE — alert sent!")

            elif status == "live" and alert_sent:
                log.info("  Tickets still live — alert already sent.")

            elif status == "unknown":
                if last_hash and current_hash != last_hash:
                    log.info("  Page changed to unknown state — sending heads-up.")
                    send_telegram(
                        "RCB ticket page just changed!\n"
                        "Not sure if tickets are live yet.\n\n"
                        f"Check manually: {TARGET_URL}"
                    )

            last_hash = current_hash

            if check_count % heartbeat_every == 0:
                send_telegram(
                    f"Monitor heartbeat — check #{check_count}\n"
                    f"Status: {status}\n"
                    f"Still watching every {CHECK_INTERVAL}s..."
                )

        except Exception as e:
            log.error(f"  Error: {e}")
            send_telegram(f"Monitor error on check #{check_count}:\n{str(e)[:300]}")

        time.sleep(CHECK_INTERVAL)

# ── ENTRY POINT ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--get-chat-id", action="store_true")
    args = parser.parse_args()

    if args.get_chat_id:
        get_chat_id()
        sys.exit(0)

    if not BOT_TOKEN or not CHAT_ID:
        print("\nBOT_TOKEN and CHAT_ID must be set in your .env file.\n")
        sys.exit(1)

    run()