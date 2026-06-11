"""
Telegram Alert Module — Crowd Safety Monitoring System
=======================================================
Sends emergency photo alerts to a Telegram group whenever a hazard is
detected.  All network I/O is done on a background daemon thread so the
real-time video processing loop is never blocked.

Usage
-----
    from utils.telegram_alert import TelegramAlerter

    alerter = TelegramAlerter()

    # Inside your detection loop:
    alerter.send_telegram_alert(frame, hazard_event)
"""

from __future__ import annotations

import io
import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Optional

import cv2
import numpy as np

# ---------------------------------------------------------------------------
# ── Configuration ──────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

BOT_TOKEN: str = "8604858967:AAFDlZBSH1zi-mJbLE5L9wa0CjTNGYWKYgk"
CHAT_ID:   str = "-5266688175"

# Seconds between repeated alerts for the SAME hazard type
ALERT_COOLDOWN_SECONDS: int = 60

# Temporary frame file (written as fallback; also aids debugging)
FRAME_SAVE_PATH: str = "event_frame.jpg"

# Telegram API base
_API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"

# ---------------------------------------------------------------------------
# ── Emoji & action mapping per hazard type ─────────────────────────────────
# ---------------------------------------------------------------------------

_HAZARD_META = {
    "FIRE DETECTED":         {"emoji": "🔥", "lead": "🚒🚨 FIRE EMERGENCY",      "action": "Evacuate immediately — call Fire Services (999/112)"},
    "SMOKE DETECTED":        {"emoji": "💨", "lead": "🚨 SMOKE DETECTED",        "action": "Identify fire source — prepare evacuation"},
    "CROWD SURGE":           {"emoji": "🚨", "lead": "🚨 CROWD SURGE ALERT",     "action": "Halt entry — activate crowd control immediately"},
    "TRAMPLING RISK":        {"emoji": "🫷", "lead": "🚑🚨 TRAMPLING RISK",      "action": "Open all exits — reduce density NOW"},
    "FIGHT / PANIC":         {"emoji": "👊", "lead": "👮 FIGHT / PANIC ALERT",   "action": "Deploy security — clear the surrounding crowd"},
    "FIGHT / ALTERCATION":   {"emoji": "👊", "lead": "👮 ALTERCATION ALERT",     "action": "Deploy security — clear the surrounding crowd"},
    "UNSUPERVISED CHILDREN": {"emoji": "👶", "lead": "🚨 CHILD SAFETY ALERT",   "action": "PA announcement — locate guardian — escort to safety"},
    "EXIT BLOCKAGE":         {"emoji": "🚪", "lead": "🚨 EXIT BLOCKAGE",         "action": "Inspect & clear exit — redirect to alternate routes"},
    "MASS EVACUATION":       {"emoji": "🚨", "lead": "🚨🚒 MASS EVACUATION",     "action": "Activate full emergency plan — alert ALL services"},
    "COMPOUND EMERGENCY":    {"emoji": "☢️", "lead": "☢️🚨 COMPOUND EMERGENCY",  "action": "EVACUATE ZONE — call ALL emergency services NOW"},
}

_DEFAULT_META = {"emoji": "⚠️", "lead": "⚠️ HAZARD DETECTED", "action": "Take immediate action"}


# ---------------------------------------------------------------------------
# ── Main class ─────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

class TelegramAlerter:
    """
    Sends Telegram photo-alerts (with rich caption) to a configured group.

    Thread-safe: send_telegram_alert() dispatches each send to a daemon
    thread so the caller (video loop) is never blocked.

    Cooldown: one alert per hazard_type every ALERT_COOLDOWN_SECONDS.
    """

    def __init__(
        self,
        bot_token: str = BOT_TOKEN,
        chat_id: str = CHAT_ID,
        cooldown_seconds: int = ALERT_COOLDOWN_SECONDS,
    ) -> None:
        self._bot_token = bot_token
        self._chat_id = chat_id
        self._cooldown = cooldown_seconds
        self._last_sent: dict[str, datetime] = {}   # hazard_type → last send time
        self._lock = threading.Lock()

        self._logger = logging.getLogger(__name__)
        self._logger.setLevel(logging.INFO)
        if not self._logger.handlers:
            h = logging.StreamHandler()
            h.setFormatter(logging.Formatter("[TelegramAlerter] %(message)s"))
            self._logger.addHandler(h)

        self._logger.info("Telegram alerter ready (cooldown=%ds)", cooldown_seconds)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send_telegram_alert(self, frame: np.ndarray, hazard) -> None:
        """
        Non-blocking entry point.  Checks cooldown then fires a daemon thread.

        Parameters
        ----------
        frame   : current BGR video frame (numpy array)
        hazard  : HazardEvent object (must have .hazard_type, .zone_name,
                  .description, .severity, .icon, .timestamp attributes)
        """
        hazard_type: str = getattr(hazard, "hazard_type", "UNKNOWN")

        with self._lock:
            last = self._last_sent.get(hazard_type)
            now  = datetime.now()
            if last and (now - last).total_seconds() < self._cooldown:
                remaining = self._cooldown - (now - last).total_seconds()
                self._logger.info(
                    "Cooldown active for %s — %.0fs remaining, skipping.",
                    hazard_type, remaining
                )
                return
            # Mark as sent immediately (before the thread starts) to prevent
            # a race condition where multiple frames fire at the same instant
            self._last_sent[hazard_type] = now

        # Snapshot the frame — the array will change by the time the thread runs
        frame_copy = frame.copy()
        caption    = self._build_caption(hazard, now)

        t = threading.Thread(
            target=self._send,
            args=(frame_copy, caption, hazard_type),
            daemon=True,
        )
        t.start()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_caption(self, hazard, now: datetime) -> str:
        """Compose an emoji-rich emergency caption for the Telegram message."""
        hazard_type  = getattr(hazard, "hazard_type",  "UNKNOWN")
        zone         = getattr(hazard, "zone_name",     "Unknown Zone")
        description  = getattr(hazard, "description",  "No description")
        severity     = getattr(hazard, "severity",      "UNKNOWN")
        icon         = getattr(hazard, "icon",          "⚠️")
        timestamp_raw = getattr(hazard, "timestamp",    now.isoformat())

        # Parse the stored ISO timestamp (may be a string)
        try:
            ts = datetime.fromisoformat(str(timestamp_raw))
            ts_str = ts.strftime("%Y-%m-%d  %H:%M:%S")
        except (ValueError, TypeError):
            ts_str = now.strftime("%Y-%m-%d  %H:%M:%S")

        meta   = _HAZARD_META.get(hazard_type, _DEFAULT_META)
        lead   = meta["lead"]
        action = meta["action"]

        caption = (
            f"{lead}\n"
            f"{'─' * 30}\n"
            f"{icon}  *{hazard_type}*\n"
            f"\n"
            f"📍 *Location:*  {zone}\n"
            f"⚠️  *Severity:*  {severity}\n"
            f"🕐 *Time:*  {ts_str}\n"
            f"\n"
            f"📋 *Details:*\n"
            f"{description}\n"
            f"\n"
            f"{'─' * 30}\n"
            f"🛑 *Action Required:*\n"
            f"▶  {action}\n"
            f"\n"
            f"_— Crowd Safety Monitoring System_"
        )
        return caption

    def _send(self, frame: np.ndarray, caption: str, hazard_type: str) -> None:
        """Run in a background thread.  Sends photo; falls back to text."""
        try:
            import requests  # local import keeps module importable without requests installed
        except ImportError:
            self._logger.error("'requests' package not installed — cannot send Telegram alert.")
            return

        # ── 1. Encode frame to JPEG bytes ──────────────────────────────
        success, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not success:
            self._logger.warning("Frame encode failed — sending text-only alert.")
            self._send_text(requests, caption, hazard_type)
            return

        jpeg_bytes = buffer.tobytes()

        # Save to disk (best-effort, non-blocking)
        try:
            with open(FRAME_SAVE_PATH, "wb") as f:
                f.write(jpeg_bytes)
        except OSError as exc:
            self._logger.warning("Could not save event_frame.jpg: %s", exc)

        # ── 2. Send photo via Telegram sendPhoto ───────────────────────
        url = f"{_API_BASE}/sendPhoto"
        try:
            resp = requests.post(
                url,
                data={
                    "chat_id":    self._chat_id,
                    "caption":    caption,
                    "parse_mode": "Markdown",
                },
                files={"photo": ("event_frame.jpg", jpeg_bytes, "image/jpeg")},
                timeout=15,
            )
            if resp.status_code == 200 and resp.json().get("ok"):
                self._logger.info("📩 Alert sent to Telegram: %s", hazard_type)
                return
            else:
                self._logger.warning(
                    "sendPhoto failed (HTTP %d): %s",
                    resp.status_code, resp.text[:200]
                )
        except requests.exceptions.RequestException as exc:
            self._logger.warning("sendPhoto network error: %s", exc)

        # ── 3. Fallback: send text-only message ────────────────────────
        self._logger.info("Falling back to text-only Telegram alert.")
        self._send_text(requests, caption, hazard_type)

    def _send_text(self, requests_mod, caption: str, hazard_type: str) -> None:
        """Send a plain-text Telegram message as a fallback."""
        url = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        try:
            resp = requests_mod.post(
                url,
                data={
                    "chat_id":    self._chat_id,
                    "text":       caption,
                    "parse_mode": "Markdown",
                },
                timeout=15,
            )
            if resp.status_code == 200 and resp.json().get("ok"):
                self._logger.info("📩 Text-only alert sent to Telegram: %s", hazard_type)
            else:
                self._logger.error(
                    "sendMessage failed (HTTP %d): %s",
                    resp.status_code, resp.text[:200]
                )
        except Exception as exc:
            self._logger.error("sendMessage error: %s", exc)
