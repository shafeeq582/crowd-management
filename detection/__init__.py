"""Detection modules."""
from .person_detector import PersonDetector
from .fire_smoke_detector import FireSmokeDetector
from .pose_detector import PoseDetector
from .hazard_detector import HazardDetector, HazardEvent

__all__ = [
    'PersonDetector',
    'FireSmokeDetector',
    'PoseDetector',
    'HazardDetector',
    'HazardEvent',
]
