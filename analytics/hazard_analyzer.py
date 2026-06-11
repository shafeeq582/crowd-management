"""Hazard analyzer — aggregates hazard events with per-type cooldowns."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from detection.hazard_detector import HazardDetector, HazardEvent


class HazardAnalyzer:
    """
    Wraps HazardDetector and manages:
      - Active hazard registry (deduplication by hazard_id)
      - Per-type cooldown so the same hazard doesn't spam alerts
      - Automatic expiry of hazards no longer being detected
    """

    # Cooldown (seconds) before same hazard ID can fire again
    TYPE_COOLDOWNS: Dict[str, int] = {
        "FIRE DETECTED":          5,
        "SMOKE DETECTED":        10,
        "FIGHT / ALTERCATION":   15,
        "TRAMPLING RISK":         5,
        "CROWD SURGE":           10,
        "UNSUPERVISED CHILDREN": 20,
        "EXIT BLOCKAGE":         15,
        "MASS EVACUATION":        8,
    }

    # How many cooldown periods of inactivity before a hazard expires
    EXPIRY_MULTIPLIER = 2

    def __init__(self):
        self._detector = HazardDetector()
        self._active: Dict[str, HazardEvent] = {}        # hazard_id → event
        self._last_seen: Dict[str, datetime] = {}        # hazard_id → timestamp
        self._new_this_frame: List[HazardEvent] = []     # events first seen this frame
        self.total_hazard_events = 0

        print("⚠  Hazard Analyzer initialized")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(
        self,
        detections: List,
        person_centers: List,
        zone_stats: Dict,
        zone_configs: List,
        fire_smoke_detections: Optional[List] = None,
        pose_detections: Optional[List] = None,
    ) -> List[HazardEvent]:
        """
        Analyse one frame.  Returns the current list of active hazards.
        New hazards (first detected this frame) are accessible via .new_hazards.
        """
        self._new_this_frame = []
        now = datetime.now()

        raw_events = self._detector.analyze(
            detections=detections,
            person_centers=person_centers,
            zone_stats=zone_stats,
            zone_configs=zone_configs,
            fire_smoke_detections=fire_smoke_detections,
            pose_detections=pose_detections,
        )

        seen_ids = set()

        for event in raw_events:
            key = event.hazard_id
            cooldown = self.TYPE_COOLDOWNS.get(event.hazard_type, 10)
            last = self._last_seen.get(key)

            is_new = last is None
            eligible = is_new or (now - last).total_seconds() >= cooldown

            if eligible:
                if is_new:
                    self._new_this_frame.append(event)
                    self.total_hazard_events += 1

                self._active[key] = event
                self._last_seen[key] = now

            seen_ids.add(key)

        # Expire stale hazards
        to_remove = []
        for key, event in self._active.items():
            cooldown = self.TYPE_COOLDOWNS.get(event.hazard_type, 10)
            expiry_secs = cooldown * self.EXPIRY_MULTIPLIER
            last = self._last_seen.get(key, now)
            if (now - last).total_seconds() > expiry_secs:
                to_remove.append(key)

        for key in to_remove:
            del self._active[key]

        # ---- Compound Hazard Detection & Sorting ----
        output_events = []
        skip_keys = set()
        
        # Group by zone
        zone_to_hazards = {}
        for key, event in self._active.items():
            zid = str(event.zone_id) if event.zone_id is not None else "ALL"
            if zid not in zone_to_hazards:
                zone_to_hazards[zid] = []
            zone_to_hazards[zid].append((key, event))
            
        for zid, hlist in zone_to_hazards.items():
            has_fire = any("FIRE" in e.hazard_type for k, e in hlist)
            has_panic = any(e.hazard_type in ("CROWD SURGE", "TRAMPLING RISK", "MASS EVACUATION") for k, e in hlist)
            
            if has_fire and has_panic:
                compound_keys = [k for k, e in hlist if "FIRE" in e.hazard_type or e.hazard_type in ("CROWD SURGE", "TRAMPLING RISK", "MASS EVACUATION")]
                fire_ev = next(e for k, e in hlist if "FIRE" in e.hazard_type)
                
                # We need the timestamp of the oldest related event to show Time Detected accurately
                ts = fire_ev.timestamp
                
                comp = HazardEvent(
                    hazard_id=f"COMPOUND_{zid}",
                    hazard_type="COMPOUND EMERGENCY",
                    icon="☢",
                    severity="CRITICAL",
                    description=f"Cascading Event: Fire + Crowd Surge/Panic in {fire_ev.zone_name}",
                    color=(0, 0, 255),
                    zone_id=fire_ev.zone_id,
                    zone_name=fire_ev.zone_name,
                    timestamp=ts,
                    details={"causes": "Fire + Crowd Panic"}
                )
                output_events.append(comp)
                skip_keys.update(compound_keys)
                
        for key, event in self._active.items():
            if key not in skip_keys:
                output_events.append(event)
                
        # Sort by severity (CRITICAL first, then HIGH, etc)
        sev_map = {"LOW": 0, "MEDIUM": 1, "WARNING": 2, "HIGH": 3, "CRITICAL": 4, "DANGER": 4}
        output_events.sort(key=lambda x: sev_map.get(x.severity, 0), reverse=True)

        return output_events

    @property
    def new_hazards(self) -> List[HazardEvent]:
        """Events detected for the first time in the last analyze() call."""
        return list(self._new_this_frame)

    @property
    def active_hazards(self) -> List[HazardEvent]:
        """Current active hazard list (same as last analyze() return value)."""
        return list(self._active.values())

    def get_summary(self) -> str:
        if not self._active:
            return "✓ No active hazards"
        lines = [f"⚠  {len(self._active)} ACTIVE HAZARD(S):"]
        for ev in self._active.values():
            lines.append(f"  {ev.icon} [{ev.severity}] {ev.hazard_type} — {ev.description}")
        return "\n".join(lines)
