"""Alert notification system — console + file logging ONLY. No popups."""

import json
import os
from datetime import datetime
from typing import Dict, List


_COOLDOWN = {
    'WARNING':  30,   # seconds between repeat alerts per zone
    'CRITICAL': 20,
    'DANGER':   5,
}

_ACTIONS = {
    'WARNING':              'Alert on-site security; monitor zone closely',
    'CRITICAL':             'Redirect crowd NOW; activate crowd control',
    'DANGER':               'EVACUATE ZONE — call emergency services',
    'FIRE DETECTED':        'Call fire services — initiate full evacuation',
    'SMOKE DETECTED':       'Check for fire — prepare emergency evacuation',
    'FIGHT / ALTERCATION':  'Deploy security — clear surrounding crowd',
    'TRAMPLING RISK':       'Open exits — stop entry — reduce density',
    'CROWD SURGE':          'Halt incoming crowd — access control to gates',
    'UNSUPERVISED CHILDREN':'PA announcement — locate guardian',
    'EXIT BLOCKAGE':        'Inspect & clear exit — redirect to alternates',
    'MASS EVACUATION':      'Activate emergency plan — alert all services',
}


class AlertNotificationSystem:
    """Logs density and hazard alerts to console and file. Zero popups."""

    LOG_DIR = "data/logs"

    def __init__(self):
        os.makedirs(self.LOG_DIR, exist_ok=True)
        self.active_alerts:    Dict = {}
        self.alert_count:      int  = 0
        self.last_alert_time:  Dict = {}
        print("🚨 Alert Notification System initialized (no-popup mode)")

    # ------------------------------------------------------------------
    # Density alerts
    # ------------------------------------------------------------------

    def send_alert(self, zone_id: int, zone_name: str, status: str,
                   count: int, density: float, capacity: int) -> bool:
        """Log a zone density alert. No popup."""
        if status not in ('WARNING', 'CRITICAL', 'DANGER'):
            if zone_id in self.active_alerts:
                self._clear_alert(zone_id, zone_name)
            return False

        # Cooldown check
        cooldown = _COOLDOWN.get(status, 30)
        now = datetime.now()
        if zone_id in self.last_alert_time:
            elapsed = (now - self.last_alert_time[zone_id]).total_seconds()
            if elapsed < cooldown:
                return False

        alert_data = {
            'alert_id':        f"A{now.strftime('%H%M%S')}{zone_id:02d}",
            'timestamp':       now.isoformat(),
            'zone_id':         zone_id,
            'zone_name':       zone_name,
            'status':          status,
            'people_count':    count,
            'density_per_m2':  density,
            'safe_capacity':   capacity,
            'over_capacity':   max(0, count - capacity),
            'action':          _ACTIONS.get(status, ''),
        }

        self.active_alerts[zone_id]   = alert_data
        self.last_alert_time[zone_id] = now
        self.alert_count += 1

        # Console (brief)
        over = alert_data['over_capacity']
        print(f"⚠  [{status}] {zone_name} — {count} ppl | "
              f"{density:.2f} p/m²"
              + (f" | +{over} over cap" if over else "")
              + f"  →  {alert_data['action']}")

        self._log_json(
            f"alerts_{now.strftime('%Y%m%d')}.json",
            alert_data,
        )
        return True

    # ------------------------------------------------------------------
    # Hazard alerts
    # ------------------------------------------------------------------

    def send_hazard_alert(self, hazard_event) -> bool:
        """Log a hazard event. No popup."""
        try:
            self._log_hazard(hazard_event)
            return True
        except Exception as exc:
            print(f"⚠ Could not log hazard: {exc}")
            return False

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _clear_alert(self, zone_id: int, zone_name: str = ''):
        name = zone_name or self.active_alerts.get(zone_id, {}).get('zone_name', '')
        if zone_id in self.active_alerts:
            del self.active_alerts[zone_id]
        if name:
            print(f"✅ {name} returned to SAFE — alert cleared")

    def _log_json(self, filename: str, entry: dict):
        path = os.path.join(self.LOG_DIR, filename)
        try:
            try:
                with open(path) as f:
                    logs = json.load(f)
            except FileNotFoundError:
                logs = []
            logs.append(entry)
            with open(path, 'w') as f:
                json.dump(logs, f, indent=2)
        except Exception as exc:
            print(f"⚠ Log write failed ({filename}): {exc}")

    def _log_hazard(self, hz):
        now = datetime.now()
        entry = {
            'timestamp':   now.isoformat(),
            'hazard_type': hz.hazard_type,
            'severity':    hz.severity,
            'description': hz.description,
            'zone_name':   getattr(hz, 'zone_name', ''),
            'icon':        hz.icon,
            'action':      _ACTIONS.get(hz.hazard_type, 'Take immediate action'),
            'details':     getattr(hz, 'details', {}),
        }
        self._log_json(f"hazards_{now.strftime('%Y%m%d')}.json", entry)

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def get_active_alerts(self) -> List[Dict]:
        return list(self.active_alerts.values())

    def get_alert_summary(self) -> str:
        if not self.active_alerts:
            return "✓ All zones safe"
        lines = [f"⚠ {len(self.active_alerts)} active alert(s):"]
        for a in self.active_alerts.values():
            lines.append(f"  [{a['status']}] {a['zone_name']} — {a['people_count']} ppl")
        return "\n".join(lines)
