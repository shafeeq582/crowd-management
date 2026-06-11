"""Heatmap rendering + hazard overlay + live threat indicators — professional HUD."""
import time
import cv2
import numpy as np
from typing import List, Optional, Dict
from datetime import datetime


# ---------------------------------------------------------------------------
# Colour tables (BGR)
# ---------------------------------------------------------------------------
_SEV_ACC = {          # left-accent strip colours (Red, Yellow, Blue)
    "MONITORING": (255, 100, 0),    # Blue
    "LOW":        (255, 150, 0),    # Light Blue
    "MEDIUM":     (0,   200, 255),  # Yellow
    "WARNING":    (0,   200, 255),  # Yellow
    "HIGH":       (0,   100, 255),  # Orange/Red
    "CRITICAL":   (0,   0,   220),  # Red
    "DANGER":     (0,   0,   255),  # Red
}

_SEV_TEXT = {
    "MONITORING": (255, 200, 100),  # Light Blue
    "LOW":        (255, 200, 100),  # Light Blue
    "MEDIUM":     (100, 220, 255),  # Light Yellow
    "WARNING":    (100, 220, 255),  # Light Yellow
    "HIGH":       (100, 150, 255),
    "CRITICAL":   (120, 80, 255),   # Light Red
    "DANGER":     (120, 80, 255),   # Light Red
}

_STATUS_ORDER = {'SAFE': 0, 'WARNING': 1, 'CRITICAL': 2, 'DANGER': 3}

# Zone border colours per status (BGR)
_ZONE_BORDER = {
    'SAFE':     (0, 200,   0),
    'WARNING':  (0, 200, 255),
    'CRITICAL': (0,  60, 255),
    'DANGER':   (0,   0, 200),
}

# Zone fill colours per status (BGR) — semi-transparent overlay
_ZONE_FILL = {
    'SAFE':     (30,  160,  30),   # green
    'WARNING':  (0,   180, 220),   # yellow/amber
    'CRITICAL': (0,    50, 210),   # red
    'DANGER':   (0,     0, 180),   # deep red
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _alpha_rect(frame, x1, y1, x2, y2, color, alpha=0.72):
    """Draw a semi-transparent filled rectangle."""
    # Ensure bounds
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(frame.shape[1], x2), min(frame.shape[0], y2)
    if x2 <= x1 or y2 <= y1: return
    
    roi    = frame[y1:y2, x1:x2]
    solid  = roi.copy()
    solid[:] = color
    cv2.addWeighted(solid, alpha, roi, 1 - alpha, 0, roi)
    frame[y1:y2, x1:x2] = roi


# ---------------------------------------------------------------------------
# Public render function
# ---------------------------------------------------------------------------

def render_heatmap(frame, zones, zone_stats, env_data=None,
                   active_hazards=None, new_hazards=None, fire_smoke_detections=None):
    """Render risk heatmap overlay with Multi-Hazard Intelligence HUD panels."""
    output = frame.copy()
    overlay = output.copy()
    active_hazards = active_hazards or []
    new_hazards = new_hazards or []
    
    # Determine the highest priority zone id from hazards
    highest_priority_zone = None
    if active_hazards:
        # they are pre-sorted by analyzer
        highest_priority_zone = active_hazards[0].zone_id

    # ── Zone polygons ──────────────────────────────────────────────────────
    for zone in zones:
        zone_id = zone['zone_id']
        stats   = zone_stats.get(zone_id, {})
        if not stats:
            continue

        status  = stats.get('status', 'SAFE')
        points  = np.array(zone['points'], dtype=np.int32)

        # Fill polygon with status-based colour (green/yellow/red)
        fill_col = _ZONE_FILL.get(status, (80, 80, 80))
        cv2.fillPoly(overlay, [points], fill_col)

        # Border logic
        border_col = _ZONE_BORDER.get(status, fill_col)
        border_w   = 1 if status == 'SAFE' else 2

        # Pulse red border for CRITICAL/DANGER or if this is the highest priority hazard zone
        is_highest_priority = (highest_priority_zone == zone_id)

        pulse = int(time.time() * 3) % 2 == 0
        if is_highest_priority:
            border_col = (0, 0, 255) if pulse else (0, 100, 255)
            border_w   = 4
        elif status in ('CRITICAL', 'DANGER'):
            border_col = (0, 0, 255) if pulse else (0, 0, 160)
            border_w   = 2

        cv2.polylines(output, [points], True, border_col, border_w)

        # Zone tag at centroid: "<Zone Name> | 3 PPL"
        pts      = np.array(zone['points'])
        cx       = int(np.mean(pts[:, 0]))
        cy       = int(np.mean(pts[:, 1]))
        cnt      = stats.get('count', 0)
        # Use actual zone name from stats (set by ZoneMapper) or fall back to zone config name
        zone_name_label = (stats.get('zone_name') or
                           zone.get('zone_name') or
                           f'Zone {zone_id}')
        tag  = f"{zone_name_label} | {cnt} PPL"
        font = cv2.FONT_HERSHEY_SIMPLEX
        (tw, th), _ = cv2.getTextSize(tag, font, 0.44, 1)

        # Name badge — slightly larger for readability
        name_scale = 0.50
        (ntw, nth), _ = cv2.getTextSize(zone_name_label, font, name_scale, 2)

        # Highlight tag if highest priority
        tag_bg = (0, 0, 150) if is_highest_priority and pulse else (10, 10, 10)

        # --- Zone Name badge (above centroid) ---
        name_y = cy - 10
        _alpha_rect(output,
                    cx - ntw//2 - 6, name_y - nth - 4,
                    cx + ntw//2 + 6, name_y + 4,
                    tag_bg, alpha=0.72)
        cv2.putText(output, zone_name_label,
                    (cx - ntw//2, name_y),
                    font, name_scale,
                    _ZONE_BORDER.get(status, (220, 220, 220)),
                    2 if is_highest_priority else 1)

        # --- People count badge (below zone name) ---
        count_str = f"{cnt} PPL"
        (ctw, cth), _ = cv2.getTextSize(count_str, font, 0.40, 1)
        count_y = cy + cth + 8
        _alpha_rect(output,
                    cx - ctw//2 - 4, count_y - cth - 2,
                    cx + ctw//2 + 4, count_y + 2,
                    (10, 10, 10), alpha=0.60)
        cv2.putText(output, count_str,
                    (cx - ctw//2, count_y),
                    font, 0.40,
                    (220, 220, 220), 1)

    # Blend zone fill
    output = cv2.addWeighted(overlay, 0.30, output, 0.70, 0)

    # ── Fire / Smoke bounding boxes ────────────────────────────────────────
    if fire_smoke_detections:
        _draw_fire_smoke_boxes(output, fire_smoke_detections)

    # ── New hazard short flashing border (visual notification) ─────────────
    if new_hazards:
        pulse_fast = int(time.time() * 8) % 2 == 0
        if pulse_fast:
            cv2.rectangle(output, (0, 0), (output.shape[1]-1, output.shape[0]-1), (0, 0, 255), 8)

    # ── Environment widget (top-right, compact) ────────────────────────────
    if env_data:
        _draw_env_widget(output, env_data)

    # ── Persistent Active Hazards Side Panel ───────────────────────────────
    if active_hazards:
        _draw_active_hazards_sidebar(output, active_hazards, new_hazards)

    # ── Critical flash banner ──────────────────────────────────────────────
    has_critical = any(h.severity in ('HIGH', 'CRITICAL', 'DANGER') for h in active_hazards)
    if has_critical:
        _draw_flash_banner(output, active_hazards)

    return output


# ---------------------------------------------------------------------------
# Fire / smoke bounding boxes
# ---------------------------------------------------------------------------

def _draw_fire_smoke_boxes(frame, detections):
    fh, fw = frame.shape[:2]
    sc     = max(0.6, min(fw / 1280.0, fh / 720.0))
    font   = cv2.FONT_HERSHEY_SIMPLEX
    fscale = 0.50 * sc
    thick  = max(1, int(2 * sc))

    for det in detections:
        x1, y1, x2, y2 = det['bbox']
        cls, conf = det['class'], det['confidence']

        if cls == 'fire':
            col   = (0, 50, 255)
            label = f"FIRE {conf:.0%}"
            cv2.rectangle(frame, (x1-2, y1-2), (x2+2, y2+2), (0, 0, 255), max(2, thick + 1))
            cv2.rectangle(frame, (x1, y1), (x2, y2), col, thick)
        else:
            col   = (160, 160, 160)
            label = f"SMOKE {conf:.0%}"
            cv2.rectangle(frame, (x1, y1), (x2, y2), col, thick)

        pad = max(3, int(4 * sc))
        (tw, th), _ = cv2.getTextSize(label, font, fscale, thick)
        cv2.rectangle(frame, (x1, y1 - th - pad * 2), (x1 + tw + pad * 2, y1), col, -1)
        cv2.putText(frame, label, (x1 + pad, y1 - pad),
                    font, fscale, (255, 255, 255), thick, cv2.LINE_AA)


# ---------------------------------------------------------------------------
# Persistent Active Hazards Sidebar (Replaces bottom strip & Threat sidebar)
# ---------------------------------------------------------------------------

def _draw_active_hazards_sidebar(frame, active_hazards, new_hazards):
    """
    Draw a persistent side panel listing all active hazards, sorted by severity.
    Red=Critical, Yellow=Warning, Blue=Monitoring.
    Fully resolution-independent: all sizes scale with frame dimensions.
    """
    h, w = frame.shape[:2]

    # Scale factor — same formula as pause overlay
    sc = max(0.6, min(w / 1280.0, h / 720.0))

    PAD     = max(6, int(8  * sc))
    ROW_H   = max(52, int(70 * sc))
    HDR_H   = max(24, int(32 * sc))
    PANEL_W = max(220, int(280 * sc))
    ACCENT  = max(4,  int(6  * sc))

    panel_h = min(HDR_H + len(active_hazards) * ROW_H, h - int(80 * sc))
    px      = w - PANEL_W
    py      = max(40, int(56 * sc))

    LT = cv2.LINE_AA  # anti-alias all text

    _alpha_rect(frame, px, py, w, py + panel_h, (5, 5, 12), alpha=0.88)
    cv2.line(frame, (px, py), (px, py + panel_h), (0, 0, 150), 2)

    # Header
    cv2.rectangle(frame, (px, py), (w, py + HDR_H), (0, 15, 60), -1)
    hz_count = len(active_hazards)
    htxt = f'ACTIVE HAZARDS  [{hz_count}]'
    cv2.putText(frame, htxt, (px + PAD, py + int(22 * sc)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52 * sc, (0, 210, 255),
                max(1, int(2 * sc)), LT)

    row_y  = py + HDR_H
    now_dt = datetime.now()

    new_hazard_ids = {hz.hazard_id for hz in new_hazards}

    for idx, hz in enumerate(active_hazards):
        if row_y + ROW_H > py + panel_h:
            break

        sev = hz.severity
        if sev in ("HIGH", "CRITICAL", "DANGER"):
            disp_sev = "CRITICAL"
        elif sev in ("MEDIUM", "WARNING"):
            disp_sev = "WARNING"
        else:
            disp_sev = "MONITORING"

        acc = _SEV_ACC.get(disp_sev,  (40, 40, 40))
        tc  = _SEV_TEXT.get(disp_sev, (255, 255, 255))

        is_new = hz.hazard_id in new_hazard_ids

        try:
            hd_time  = datetime.fromisoformat(hz.timestamp)
            time_str = hd_time.strftime("%H:%M:%S")
            age_secs = (now_dt - hd_time).total_seconds()
        except Exception:
            time_str = "Unknown"
            age_secs = 0

        bg_alpha = 0.70
        bg_col   = (10, 10, 20)
        pulse    = int(time.time() * 2) % 2 == 0

        if is_new and pulse:
            bg_col   = (20, 20, 60)
            bg_alpha = 0.88
        elif age_secs > 30 and pulse:
            bg_col = (15, 15, 30)

        _alpha_rect(frame, px, row_y, w, row_y + ROW_H - 1, bg_col, bg_alpha)

        # Left accent strip
        cv2.rectangle(frame, (px, row_y), (px + ACCENT, row_y + ROW_H), acc, -1)

        # Text y-positions relative to row (scaled)
        y1 = row_y + max(14, int(20 * sc))
        y2 = row_y + max(30, int(42 * sc))
        y3 = row_y + max(45, int(60 * sc))
        tx = px + ACCENT + PAD

        # Line 1: [SEV]  Hazard Type
        sev_label = f'[{disp_sev}]'
        fs1 = 0.44 * sc
        fs2 = 0.46 * sc
        th1 = max(1, int(2 * sc))
        cv2.putText(frame, sev_label, (tx, y1),
                    cv2.FONT_HERSHEY_SIMPLEX, fs1, tc, th1, LT)
        (sw, _), _ = cv2.getTextSize(sev_label, cv2.FONT_HERSHEY_SIMPLEX, fs1, th1)
        type_str = hz.hazard_type[:20]
        cv2.putText(frame, type_str, (tx + sw + max(4, int(8 * sc)), y1),
                    cv2.FONT_HERSHEY_SIMPLEX, fs2, (255, 255, 255),
                    th1 if disp_sev == "CRITICAL" else 1, LT)

        # Line 2: Zone | Status
        zone_str   = f'Zone {hz.zone_id}' if hz.zone_id is not None else "All Zones"
        status_str = "Escalated" if age_secs > 30 else "Active"
        if hz.hazard_type == "COMPOUND EMERGENCY":
            status_str = "Compound Alert"
        cv2.putText(frame, f'{zone_str} | Status: {status_str}', (tx, y2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.40 * sc, (180, 180, 200), 1, LT)

        # Line 3: Time detected
        dur_str = f"({int(age_secs)}s ago)"
        cv2.putText(frame, f'Detected: {time_str} {dur_str}', (tx, y3),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.36 * sc, (140, 140, 155), 1, LT)

        cv2.line(frame, (px, row_y + ROW_H - 1), (w, row_y + ROW_H - 1),
                 (30, 30, 50), 1)
        row_y += ROW_H


# ---------------------------------------------------------------------------
# Flash banner
# ---------------------------------------------------------------------------

def _draw_flash_banner(frame, active_hazards):
    h, w  = frame.shape[:2]
    sc    = max(0.6, min(w / 1280.0, h / 720.0))

    banner_h = max(20, int(28 * sc))
    pulse    = int(time.time() * 2) % 2 == 0
    col      = (0, 0, 200) if pulse else (0, 0, 130)
    cv2.rectangle(frame, (0, 0), (w, banner_h), col, -1)

    parts = []
    for hz in active_hazards:
        if hz.severity in ('HIGH', 'CRITICAL', 'DANGER'):
            parts.append(hz.hazard_type)
    text = '  |  '.join(parts) or 'HIGH SEVERITY ALERT'
    fscale = 0.48 * sc
    thick  = max(1, int(2 * sc))
    ty     = max(14, int(19 * sc))
    cv2.putText(frame, f'!! {text}', (max(6, int(10 * sc)), ty),
                cv2.FONT_HERSHEY_SIMPLEX, fscale, (255, 255, 255), thick, cv2.LINE_AA)


# ---------------------------------------------------------------------------
# Environment widget — compact horizontal row
# ---------------------------------------------------------------------------

def _draw_env_widget(frame, env_data):
    h, w   = frame.shape[:2]
    font   = cv2.FONT_HERSHEY_SIMPLEX
    SCALE  = 0.40
    PAD    = 10

    items = []
    if 'weather_data' in env_data:
        wd = env_data['weather_data']
        items = [
            f"  {wd['temperature_c']:.1f}C",
            f"  {wd['humidity_pct']:.0f}%",
            f"  {wd['rain_probability_pct']:.0f}%",
        ]
    elif 'ventilation_data' in env_data:
        vd = env_data['ventilation_data']
        items = [
            f"ACH {vd['ach']:.1f}",
            f"{vd['rating']}",
        ]

    if not items:
        return

    widths = []
    for it in items:
        (tw, _), _ = cv2.getTextSize(it, font, SCALE, 1)
        widths.append(tw + PAD * 2)

    total_w = sum(widths) + PAD
    x0      = w - total_w - 4
    y0      = 28 # Moved below flash banner
    bar_h   = 22

    _alpha_rect(frame, x0, y0, w - 2, y0 + bar_h, (10, 10, 18), alpha=0.78)

    cx = x0 + PAD
    for it, iw in zip(items, widths):
        cv2.putText(frame, it, (cx, y0 + 15),
                    font, SCALE, (200, 200, 210), 1)
        cx += iw
        if cx < x0 + total_w:
            cv2.line(frame, (cx - PAD//2, y0 + 4),
                     (cx - PAD//2, y0 + bar_h - 4),
                     (60, 60, 80), 1)
