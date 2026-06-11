"""
Hazard detection engine — orchestrates all hazard rules.

Uses:
  - fire/smoke bounding boxes from FireSmokeDetector
  - pose keypoints from PoseDetector
  - existing zone density/count stats and frame history
  to produce a list of HazardEvent objects each frame.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class HazardEvent:
    """A single detected hazard event."""
    hazard_id: str           # unique key for deduplication
    hazard_type: str         # human-readable type label
    icon: str                # emoji icon
    severity: str            # LOW | MEDIUM | HIGH | CRITICAL
    description: str         # one-line details
    color: Tuple[int, int, int]   # BGR colour for rendering
    zone_id: Optional[int]
    zone_name: Optional[str]
    timestamp: str
    details: Dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Colour palettes
# ---------------------------------------------------------------------------

HAZARD_COLORS: Dict[str, Tuple] = {
    "FIRE":         (0,   50,  255),   # red-orange
    "SMOKE":        (160, 160, 160),   # grey
    "FIGHT":        (0,   20,  200),   # deep red
    "TRAMPLING":    (0,   0,   180),   # dark red
    "CHILDREN":     (0,  165,  255),   # orange
    "EXIT_BLOCKAGE":(0,   80,  200),   # red-orange
    "CROWD_SURGE":  (0,  160,  255),   # amber
    "EVACUATION":   (200,  50,   50),  # blue-ish (panic)
}

SEVERITY_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


# ---------------------------------------------------------------------------
# Main detector
# ---------------------------------------------------------------------------

class HazardDetector:
    """
    Rule-based hazard detector that processes one frame at a time.

    Call analyze() each frame with the outputs of:
      - PersonDetector  → detections, person_centers
      - FireSmokeDetector → fire_smoke_detections  (may be [])
      - PoseDetector    → pose_detections           (may be [])
      - ZoneMapper/density calculator → zone_stats, zone_configs

    Returns a list of HazardEvent objects.
    """

    HISTORY_SIZE = 30   # frames of rolling history

    def __init__(self):
        # Rolling history buffers
        self._density_hist: deque = deque(maxlen=self.HISTORY_SIZE)
        self._count_hist: deque   = deque(maxlen=self.HISTORY_SIZE)
        self._pose_hist: deque    = deque(maxlen=10)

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
        """Run all hazard rules and return the full list of events."""

        # Update history
        self._density_hist.append(
            {zid: s["density"] for zid, s in zone_stats.items()}
        )
        self._count_hist.append(
            {zid: s["count"] for zid, s in zone_stats.items()}
        )
        if pose_detections is not None:
            self._pose_hist.append(pose_detections)

        events: List[HazardEvent] = []

        # 1. Fire / Smoke  (dedicated model)
        if fire_smoke_detections:
            events.extend(self._check_fire_smoke(
                fire_smoke_detections, zone_configs, zone_stats))

        # 2. Fight / Altercation  (pose keypoints)
        if pose_detections and len(pose_detections) >= 2:
            events.extend(self._check_fight(pose_detections, zone_stats))

        # 3. Trampling risk  (density + box overlap)
        events.extend(self._check_trampling(detections, zone_stats))

        # 4. Crowd surge  (density history)
        events.extend(self._check_crowd_surge(zone_stats))

        # 5. Unsupervised children  (pose height heuristic in danger zones)
        if pose_detections:
            events.extend(self._check_children(pose_detections, zone_stats))

        # 6. Exit blockage  (count unchanged despite DANGER)
        events.extend(self._check_exit_blockage(zone_stats))

        # 7. Mass evacuation pattern  (density drop across all zones)
        events.extend(self._check_evacuation(zone_stats))

        return events

    # ------------------------------------------------------------------
    # 1. Fire / Smoke
    # ------------------------------------------------------------------

    def _check_fire_smoke(
        self,
        detections: List,
        zone_configs: Optional[List] = None,
        zone_stats:   Optional[Dict] = None,
    ) -> List[HazardEvent]:
        events: List[HazardEvent] = []

        fires  = [d for d in detections if d["class"] == "fire"]
        smokes = [d for d in detections if d["class"] == "smoke"]

        def _zone_for(cx: int, cy: int) -> tuple:
            """Return (zone_id, zone_name) of the zone containing (cx,cy)."""
            if not zone_configs:
                return None, "Video Area"
            # Try polygon containment first
            for zc in zone_configs:
                pts = np.array(zc.get('points', []), dtype=np.int32)
                if len(pts) >= 3:
                    inside = cv2.pointPolygonTest(
                        pts.reshape(-1, 1, 2), (float(cx), float(cy)), False)
                    if inside >= 0:
                        zid  = zc.get('zone_id')
                        name = (zone_stats or {}).get(
                            zid, {}).get('zone_name',
                            zc.get('zone_name', f'Zone {zid}'))
                        return zid, name
            # Fallback: closest zone center
            best_zid, best_name, best_dist = None, "Video Area", float('inf')
            for zc in zone_configs:
                pts = np.array(zc.get('points', []), dtype=np.int32)
                if len(pts) == 0:
                    continue
                zcx = int(np.mean(pts[:, 0]))
                zcy = int(np.mean(pts[:, 1]))
                d   = (cx - zcx)**2 + (cy - zcy)**2
                if d < best_dist:
                    best_dist  = d
                    best_zid   = zc.get('zone_id')
                    best_name  = (zone_stats or {}).get(
                        best_zid, {}).get('zone_name',
                        zc.get('zone_name', f'Zone {best_zid}'))
            return best_zid, best_name

        if fires:
            max_conf = max(d["confidence"] for d in fires)
            severity = "CRITICAL" if max_conf >= 0.70 else "HIGH"
            # Find zone using the highest-confidence detection's center
            best_fire = max(fires, key=lambda d: d["confidence"])
            cx, cy    = best_fire['center']
            zid, zname = _zone_for(cx, cy)
            events.append(HazardEvent(
                hazard_id="FIRE_001",
                hazard_type="FIRE DETECTED",
                icon="🔥",
                severity=severity,
                description=(
                    f"Fire detected — {len(fires)} source(s), "
                    f"confidence {max_conf:.0%}"
                ),
                color=HAZARD_COLORS["FIRE"],
                zone_id=zid,
                zone_name=zname,
                timestamp=datetime.now().isoformat(),
                details={"sources": len(fires), "max_conf": max_conf,
                         "bboxes": [d["bbox"] for d in fires]},
            ))

        if smokes:
            max_conf = max(d["confidence"] for d in smokes)
            severity = "HIGH" if max_conf >= 0.60 else "MEDIUM"
            best_smoke = max(smokes, key=lambda d: d["confidence"])
            cx, cy     = best_smoke['center']
            zid, zname = _zone_for(cx, cy)
            events.append(HazardEvent(
                hazard_id="SMOKE_001",
                hazard_type="SMOKE DETECTED",
                icon="💨",
                severity=severity,
                description=(
                    f"Smoke detected — {len(smokes)} area(s), "
                    f"confidence {max_conf:.0%}"
                ),
                color=HAZARD_COLORS["SMOKE"],
                zone_id=zid,
                zone_name=zname,
                timestamp=datetime.now().isoformat(),
                details={"sources": len(smokes), "max_conf": max_conf,
                         "bboxes": [d["bbox"] for d in smokes]},
            ))

        return events

    # ------------------------------------------------------------------
    # 2. Fight / Altercation (pose keypoints)
    # ------------------------------------------------------------------

    def _check_fight(
        self, poses: List, zone_stats: Dict
    ) -> List[HazardEvent]:
        events: List[HazardEvent] = []
        reported = set()

        for i, pose_a in enumerate(poses):
            if i in reported:
                continue

            close_group = [pose_a]
            for j, pose_b in enumerate(poses):
                if j == i or j in reported:
                    continue
                avg_h = (pose_a["height"] + pose_b["height"]) / 2
                dist = np.linalg.norm(
                    np.array(pose_a["center"]) - np.array(pose_b["center"])
                )
                if dist < avg_h * 1.3:
                    close_group.append(pose_b)

            # Fight criteria: 2–6 people very close + at least one wrist raised
            if 1 < len(close_group) <= 6:
                wrist_up = any(p["wrists_raised"] for p in close_group)
                if wrist_up:
                    for g_idx, gp in enumerate(close_group):
                        person_idx = poses.index(gp)
                        reported.add(person_idx)

                    cx = int(np.mean([p["center"][0] for p in close_group]))
                    cy = int(np.mean([p["center"][1] for p in close_group]))

                    events.append(HazardEvent(
                        hazard_id=f"FIGHT_{i:03d}",
                        hazard_type="FIGHT / PANIC",
                        icon="👊",
                        severity="HIGH",
                        description=(
                            f"Altercation detected — "
                            f"{len(close_group)} people in close confrontation"
                        ),
                        color=HAZARD_COLORS["FIGHT"],
                        zone_id=None,
                        zone_name="Unspecified",
                        timestamp=datetime.now().isoformat(),
                        details={
                            "people_involved": len(close_group),
                            "location": (cx, cy),
                        },
                    ))

        return events

    # ------------------------------------------------------------------
    # 3. Trampling risk
    # ------------------------------------------------------------------

    def _check_trampling(
        self, detections: List, zone_stats: Dict
    ) -> List[HazardEvent]:
        events: List[HazardEvent] = []

        for zone_id, stats in zone_stats.items():
            if stats["density"] < 3.0:
                continue

            overlap_ratio = 0.0
            if detections:
                overlap_count = self._count_overlapping_boxes(detections)
                overlap_ratio = overlap_count / max(len(detections), 1)

            if overlap_ratio >= 0.25 or stats["density"] >= 4.0:
                zone_name = stats.get("zone_name", f"Zone {zone_id}")
                severity = "CRITICAL" if stats["density"] >= 5.0 else "HIGH"

                # Also check for fallen poses in this zone
                fallen_note = ""
                if self._pose_hist:
                    latest_poses = self._pose_hist[-1]
                    fallen = [p for p in latest_poses if p.get("is_fallen")]
                    if fallen:
                        fallen_note = f" — {len(fallen)} fallen person(s) detected"

                events.append(HazardEvent(
                    hazard_id=f"TRAMPLE_{zone_id}",
                    hazard_type="TRAMPLING RISK",
                    icon="🫷",
                    severity=severity,
                    description=(
                        f"{zone_name}: Extreme density "
                        f"{stats['density']:.1f} p/m²"
                        f"{fallen_note}"
                    ),
                    color=HAZARD_COLORS["TRAMPLING"],
                    zone_id=zone_id,
                    zone_name=zone_name,
                    timestamp=datetime.now().isoformat(),
                    details={
                        "density": stats["density"],
                        "overlap_ratio": round(overlap_ratio, 2),
                    },
                ))

        return events

    # ------------------------------------------------------------------
    # 4. Crowd surge
    # ------------------------------------------------------------------

    def _check_crowd_surge(self, zone_stats: Dict) -> List[HazardEvent]:
        events: List[HazardEvent] = []
        if len(self._density_hist) < 10:
            return events

        old = self._density_hist[-10]

        for zone_id, stats in zone_stats.items():
            old_density = old.get(zone_id, 0.0)
            cur_density = stats["density"]

            if old_density < 0.1:
                continue

            pct_increase = (cur_density - old_density) / old_density * 100

            if pct_increase >= 60:
                zone_name = stats.get("zone_name", f"Zone {zone_id}")
                severity = "CRITICAL" if pct_increase >= 100 else "HIGH"

                events.append(HazardEvent(
                    hazard_id=f"SURGE_{zone_id}",
                    hazard_type="CROWD SURGE",
                    icon="🆘",
                    severity=severity,
                    description=(
                        f"{zone_name}: Density surged "
                        f"+{pct_increase:.0f}% in 10 frames "
                        f"({old_density:.2f} → {cur_density:.2f} p/m²)"
                    ),
                    color=HAZARD_COLORS["CROWD_SURGE"],
                    zone_id=zone_id,
                    zone_name=zone_name,
                    timestamp=datetime.now().isoformat(),
                    details={
                        "pct_increase": round(pct_increase, 1),
                        "old_density": round(old_density, 2),
                        "new_density": round(cur_density, 2),
                    },
                ))

        return events

    # ------------------------------------------------------------------
    # 5. Unsupervised children
    # ------------------------------------------------------------------

    def _check_children(
        self, poses: List, zone_stats: Dict
    ) -> List[HazardEvent]:
        events: List[HazardEvent] = []

        heights = [p["height"] for p in poses if p["height"] > 20]
        if not heights:
            return events

        avg_h = float(np.mean(heights))
        child_thresh = avg_h * 0.65
        potential_children = [p for p in poses if p["height"] < child_thresh]

        if not potential_children:
            return events

        # Only alert if at least one danger/critical zone
        danger_zone_ids = [
            zid for zid, s in zone_stats.items()
            if s["status"] in ("CRITICAL", "DANGER")
        ]

        if danger_zone_ids:
            zone_id = danger_zone_ids[0]
            zone_name = zone_stats[zone_id].get("zone_name", f"Zone {zone_id}")
            events.append(HazardEvent(
                hazard_id="CHILDREN_001",
                hazard_type="UNSUPERVISED CHILDREN",
                icon="👶",
                severity="HIGH",
                description=(
                    f"{len(potential_children)} child(ren) detected "
                    f"in high-density zone"
                ),
                color=HAZARD_COLORS["CHILDREN"],
                zone_id=zone_id,
                zone_name=zone_name,
                timestamp=datetime.now().isoformat(),
                details={
                    "child_count": len(potential_children),
                    "avg_adult_height_px": round(avg_h),
                    "child_threshold_px": round(child_thresh),
                },
            ))

        return events

    # ------------------------------------------------------------------
    # 6. Exit blockage
    # ------------------------------------------------------------------

    def _check_exit_blockage(self, zone_stats: Dict) -> List[HazardEvent]:
        events: List[HazardEvent] = []
        if len(self._count_hist) < 20:
            return events

        old = self._count_hist[-20]

        for zone_id, stats in zone_stats.items():
            if stats["status"] != "DANGER":
                continue

            old_count = old.get(zone_id, 0)
            cur_count = stats["count"]

            # Exit blocked if count not decreasing despite DANGER
            if cur_count >= old_count and old_count > 0:
                zone_name = stats.get("zone_name", f"Zone {zone_id}")
                events.append(HazardEvent(
                    hazard_id=f"EXIT_BLOCK_{zone_id}",
                    hazard_type="EXIT BLOCKAGE",
                    icon="🚪",
                    severity="CRITICAL",
                    description=(
                        f"{zone_name}: Exit may be blocked — "
                        f"count unchanged ({cur_count}) despite DANGER level"
                    ),
                    color=HAZARD_COLORS["EXIT_BLOCKAGE"],
                    zone_id=zone_id,
                    zone_name=zone_name,
                    timestamp=datetime.now().isoformat(),
                    details={
                        "current_count": cur_count,
                        "count_20_frames_ago": old_count,
                    },
                ))

        return events

    # ------------------------------------------------------------------
    # 7. Mass evacuation / panic pattern
    # ------------------------------------------------------------------

    def _check_evacuation(self, zone_stats: Dict) -> List[HazardEvent]:
        events: List[HazardEvent] = []
        if len(self._density_hist) < 6:
            return events

        old = self._density_hist[-6]
        total = len(zone_stats)
        if total == 0:
            return events

        losing = 0
        for zone_id, stats in zone_stats.items():
            old_d = old.get(zone_id, 0.0)
            if old_d < 0.3:
                continue
            drop_pct = (old_d - stats["density"]) / old_d * 100
            if drop_pct >= 40:
                losing += 1

        if losing / total >= 0.6:
            events.append(HazardEvent(
                hazard_id="EVACUATION_001",
                hazard_type="MASS EVACUATION",
                icon="🚨",
                severity="HIGH",
                description=(
                    f"Rapid crowd exodus across {losing}/{total} zones "
                    f"— possible panic or unseen hazard"
                ),
                color=HAZARD_COLORS["EVACUATION"],
                zone_id=None,
                zone_name="Multiple Zones",
                timestamp=datetime.now().isoformat(),
                details={"zones_evacuating": losing, "total_zones": total},
            ))

        return events

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _count_overlapping_boxes(self, detections: List) -> int:
        """Count bounding boxes that overlap ≥1 other box."""
        count = 0
        for i in range(len(detections)):
            for j in range(i + 1, len(detections)):
                if self._iou(detections[i][:4], detections[j][:4]) >= 0.12:
                    count += 1
                    break
        return count

    @staticmethod
    def _iou(b1, b2) -> float:
        x1 = max(b1[0], b2[0])
        y1 = max(b1[1], b2[1])
        x2 = min(b1[2], b2[2])
        y2 = min(b1[3], b2[3])
        if x2 <= x1 or y2 <= y1:
            return 0.0
        inter = (x2 - x1) * (y2 - y1)
        a1 = max(1, (b1[2] - b1[0]) * (b1[3] - b1[1]))
        a2 = max(1, (b2[2] - b2[0]) * (b2[3] - b2[1]))
        return inter / (a1 + a2 - inter)
