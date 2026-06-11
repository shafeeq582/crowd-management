"""Priority-based warning logger — saves hazards and zone alerts sorted by severity."""

import json
import os
from datetime import datetime
from typing import Dict, List, Any


# Priority order: higher number = higher priority
_SEVERITY_RANK = {
    'SAFE':     0,
    'LOW':      1,
    'WARNING':  2,
    'MEDIUM':   3,
    'HIGH':     4,
    'CRITICAL': 5,
    'DANGER':   6,
}


class PriorityLogger:
    """
    Collects hazard events and zone density alerts, sorts them by priority,
    and writes a live-updated JSON log file.

    Output files:
        data/logs/warnings_live.json      — always-current snapshot
        data/logs/warnings_YYYYMMDD.json  — daily append log
    """

    LOG_DIR = "data/logs"

    def __init__(self):
        os.makedirs(self.LOG_DIR, exist_ok=True)
        self._daily_log: List[Dict] = []
        self._daily_date = datetime.now().strftime('%Y%m%d')
        self._load_daily()
        print("📋 Priority Logger initialized")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def log(self, zone_stats: Dict, active_hazards: List, new_hazards: List):
        """
        Called every frame (or only when alerts change).
        Writes priority-sorted snapshot + appends new events to daily log.
        """
        now = datetime.now()

        # --- Build current warning entries ---
        entries: List[Dict] = []

        # Zone density alerts
        for zone_id, stats in zone_stats.items():
            status = stats.get('status', 'SAFE')
            if status == 'SAFE':
                continue
            entries.append({
                'source':    'density',
                'priority':  _SEVERITY_RANK.get(status, 0),
                'severity':  status,
                'zone_id':   zone_id,
                'zone_name': stats.get('zone_name', f'Zone {zone_id}'),
                'people':    stats.get('count', 0),
                'density':   round(stats.get('density', 0.0), 2),
                'capacity':  stats.get('safe_count', 0),
                'over_by':   max(0, stats.get('count', 0) - stats.get('safe_count', 0)),
                'action':    _density_action(status),
                'timestamp': now.isoformat(),
            })

        # Active hazards
        for hz in active_hazards:
            entries.append({
                'source':      'hazard',
                'priority':    _SEVERITY_RANK.get(hz.severity, 0),
                'severity':    hz.severity,
                'hazard_type': hz.hazard_type,
                'zone_name':   hz.zone_name or 'Multiple areas',
                'description': hz.description,
                'icon':        hz.icon,
                'action':      _hazard_action(hz.hazard_type),
                'timestamp':   now.isoformat(),
            })

        # Sort by priority descending (most critical first)
        entries.sort(key=lambda x: x['priority'], reverse=True)

        # --- Write live snapshot ---
        self._write_live(entries, now)

        # --- Append new hazard events to daily log ---
        if new_hazards:
            self._append_new_events(new_hazards, now)

    def get_summary(self) -> str:
        """Return a compact console summary of the current warnings."""
        live_file = os.path.join(self.LOG_DIR, 'warnings_live.json')
        try:
            with open(live_file) as f:
                data = json.load(f)
            entries = data.get('warnings', [])
            if not entries:
                return "✓ No active warnings"
            lines = [f"⚠ {len(entries)} active warning(s) — top priority:"]
            for e in entries[:3]:
                if e['source'] == 'density':
                    lines.append(f"  [{e['severity']}] {e['zone_name']} — "
                                 f"{e['people']} people, {e['density']} p/m²")
                else:
                    lines.append(f"  [{e['severity']}] {e.get('hazard_type','')} — "
                                 f"{e['description']}")
            return "\n".join(lines)
        except Exception:
            return ""

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _write_live(self, entries: List[Dict], now: datetime):
        """Overwrite the live snapshot file."""
        live_file = os.path.join(self.LOG_DIR, 'warnings_live.json')
        payload = {
            'updated_at': now.isoformat(),
            'total':      len(entries),
            'warnings':   entries,
        }
        try:
            with open(live_file, 'w') as f:
                json.dump(payload, f, indent=2)
        except Exception as exc:
            print(f"⚠ PriorityLogger: could not write live file: {exc}")

    def _append_new_events(self, new_hazards: List, now: datetime):
        """Append newly detected hazard events to the daily log."""
        today = now.strftime('%Y%m%d')
        if today != self._daily_date:
            # New day — start fresh
            self._daily_date = today
            self._daily_log = []

        for hz in new_hazards:
            self._daily_log.append({
                'timestamp':   now.isoformat(),
                'hazard_type': hz.hazard_type,
                'severity':    hz.severity,
                'priority':    _SEVERITY_RANK.get(hz.severity, 0),
                'zone_name':   hz.zone_name or 'Unknown',
                'description': hz.description,
                'icon':        hz.icon,
                'action':      _hazard_action(hz.hazard_type),
            })

        # Keep daily log sorted by priority then time
        self._daily_log.sort(key=lambda x: (-x['priority'], x['timestamp']))

        daily_file = os.path.join(self.LOG_DIR, f'warnings_{today}.json')
        try:
            with open(daily_file, 'w') as f:
                json.dump(self._daily_log, f, indent=2)
        except Exception as exc:
            print(f"⚠ PriorityLogger: could not write daily file: {exc}")

    def _load_daily(self):
        """Load today's existing daily log if present."""
        daily_file = os.path.join(
            self.LOG_DIR, f'warnings_{self._daily_date}.json')
        try:
            with open(daily_file) as f:
                self._daily_log = json.load(f)
        except FileNotFoundError:
            self._daily_log = []
        except Exception:
            self._daily_log = []


# ------------------------------------------------------------------
# Action lookup helpers
# ------------------------------------------------------------------

def _density_action(status: str) -> str:
    return {
        'WARNING':  'Monitor closely — alert on-site security team',
        'CRITICAL': 'Redirect crowd & activate crowd control NOW',
        'DANGER':   'EVACUATE ZONE — call emergency services immediately',
    }.get(status, 'Take appropriate action')


def _hazard_action(hazard_type: str) -> str:
    return {
        'FIRE DETECTED':         'Call fire services — initiate full evacuation',
        'SMOKE DETECTED':        'Check for fire — prepare for emergency evacuation',
        'FIGHT / ALTERCATION':   'Deploy security — clear surrounding crowd immediately',
        'TRAMPLING RISK':        'Open all exits — stop entry — reduce density NOW',
        'CROWD SURGE':           'Halt incoming crowd — access control to all gates',
        'UNSUPERVISED CHILDREN': 'PA announcement — locate guardian — escort to safety',
        'EXIT BLOCKAGE':         'Inspect & clear exit — redirect to alternate routes',
        'MASS EVACUATION':       'Activate emergency plan — alert ALL services',
    }.get(hazard_type, 'Take immediate action')
