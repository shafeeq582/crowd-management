"""YOLOv8-pose detector for body keypoint extraction."""

import numpy as np
import torch
from typing import List, Dict, Optional, Tuple
from ultralytics import YOLO


# COCO keypoint indices (17 points)
class KP:
    NOSE = 0
    LEFT_EYE = 1
    RIGHT_EYE = 2
    LEFT_EAR = 3
    RIGHT_EAR = 4
    LEFT_SHOULDER = 5
    RIGHT_SHOULDER = 6
    LEFT_ELBOW = 7
    RIGHT_ELBOW = 8
    LEFT_WRIST = 9
    RIGHT_WRIST = 10
    LEFT_HIP = 11
    RIGHT_HIP = 12
    LEFT_KNEE = 13
    RIGHT_KNEE = 14
    LEFT_ANKLE = 15
    RIGHT_ANKLE = 16


class PoseDetector:
    """
    GPU-accelerated YOLOv8-pose detector.

    Detects people and extracts 17 COCO body keypoints per person.
    Model (yolov8n-pose.pt) is auto-downloaded by Ultralytics on first use.

    Each detection dict contains:
        bbox     : (x1, y1, x2, y2)
        keypoints: np.ndarray of shape (17, 2) — (x, y) in pixels, 0 = invisible
        conf_kp  : np.ndarray of shape (17,)  — per-keypoint confidence (if available)
        confidence: float — box confidence
        height   : int   — bounding-box pixel height
        width    : int   — bounding-box pixel width
        center   : (cx, cy)
        aspect   : float — height / width  (>2 → standing, <1 → fallen / horizontal)
        wrists_raised : bool  — True if either wrist above shoulder level
    """

    MODEL_NAME = "yolov8n-pose.pt"

    def __init__(self, confidence_threshold: float = 0.40):
        self.confidence_threshold = confidence_threshold
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

        print(f"🏃 Loading YOLOv8-pose ({self.MODEL_NAME}) on {self.device.upper()}...")
        self.model = YOLO(self.MODEL_NAME)
        self.model.to(self.device)
        print("✅ Pose detector ready")

    # ------------------------------------------------------------------
    # Detection
    # ------------------------------------------------------------------

    def detect(self, frame: np.ndarray) -> List[Dict]:
        """Run pose estimation on a frame and return structured pose data."""
        try:
            results = self.model(
                frame,
                conf=self.confidence_threshold,
                verbose=False,
                half=(self.device == "cuda"),
            )
        except Exception as exc:
            print(f"⚠ Pose detection error: {exc}")
            return []

        poses: List[Dict] = []

        if not results or results[0].boxes is None:
            return poses

        boxes_xyxy = results[0].boxes.xyxy.cpu().numpy()
        box_confs = results[0].boxes.conf.cpu().numpy()

        # Keypoints may not be present on every model variant
        kp_data = None
        kp_conf_data = None
        if results[0].keypoints is not None:
            kp_data = results[0].keypoints.xy.cpu().numpy()       # (N, 17, 2)
            if results[0].keypoints.conf is not None:
                kp_conf_data = results[0].keypoints.conf.cpu().numpy()  # (N, 17)

        for idx, (box, conf) in enumerate(zip(boxes_xyxy, box_confs)):
            x1, y1, x2, y2 = map(int, box)
            height = max(1, y2 - y1)
            width = max(1, x2 - x1)
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            aspect = height / width

            # Keypoints for this person
            kp = kp_data[idx] if (kp_data is not None and idx < len(kp_data)) else np.zeros((17, 2))
            kp_conf = (
                kp_conf_data[idx]
                if (kp_conf_data is not None and idx < len(kp_conf_data))
                else np.zeros(17)
            )

            # Derived: are wrists raised above shoulder level?
            wrists_raised = self._check_wrists_raised(kp)

            # Derived: pose angle — is the person horizontal / fallen?
            is_fallen = self._check_fallen(kp, aspect)

            poses.append({
                "bbox": (x1, y1, x2, y2),
                "keypoints": kp,
                "conf_kp": kp_conf,
                "confidence": float(conf),
                "height": height,
                "width": width,
                "center": (cx, cy),
                "aspect": aspect,
                "wrists_raised": wrists_raised,
                "is_fallen": is_fallen,
            })

        return poses

    # ------------------------------------------------------------------
    # Derived features
    # ------------------------------------------------------------------

    def _check_wrists_raised(self, kp: np.ndarray) -> bool:
        """True if one or both wrists are above (lower y-pixel) the shoulders."""
        if kp.shape[0] < 11:
            return False

        def _visible(idx):
            return kp[idx][0] > 0 or kp[idx][1] > 0

        l_shoulder_y = kp[KP.LEFT_SHOULDER][1] if _visible(KP.LEFT_SHOULDER) else None
        r_shoulder_y = kp[KP.RIGHT_SHOULDER][1] if _visible(KP.RIGHT_SHOULDER) else None
        l_wrist_y = kp[KP.LEFT_WRIST][1] if _visible(KP.LEFT_WRIST) else None
        r_wrist_y = kp[KP.RIGHT_WRIST][1] if _visible(KP.RIGHT_WRIST) else None

        left_raised = (
            l_wrist_y is not None
            and l_shoulder_y is not None
            and l_wrist_y < l_shoulder_y  # higher on screen = lower y
        )
        right_raised = (
            r_wrist_y is not None
            and r_shoulder_y is not None
            and r_wrist_y < r_shoulder_y
        )

        return left_raised or right_raised

    def _check_fallen(self, kp: np.ndarray, aspect: float) -> bool:
        """True if the bounding box is wide (aspect < 0.6) = person may be fallen."""
        return aspect < 0.6
