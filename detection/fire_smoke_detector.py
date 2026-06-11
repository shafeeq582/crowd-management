"""Fire and smoke detector — YOLOv8 deep learning + HSV color fallback."""

import cv2
import numpy as np
import torch
from typing import List, Dict
from ultralytics import YOLO


class FireSmokeDetector:
    """
    Two-stage fire/smoke detector:
      1. YOLOv8 model (keremberke/yolov8n-fire-detection) on GPU
      2. HSV color-based fallback — always runs, catches fire the DL model misses

    Both results are merged and de-duplicated before returning.
    """

    HUGGINGFACE_REPO = "keremberke/yolov8n-fire-detection"
    MODEL_FILENAME   = "best.pt"

    # HSV thresholds for fire (upper range in BGR → H low=0, H high=25 & 160-180)
    _FIRE_HSV_LOWER1 = np.array([0,   120, 120], dtype=np.uint8)   # red-orange
    _FIRE_HSV_UPPER1 = np.array([25,  255, 255], dtype=np.uint8)
    _FIRE_HSV_LOWER2 = np.array([160, 120,  80], dtype=np.uint8)   # deep red wrap
    _FIRE_HSV_UPPER2 = np.array([180, 255, 255], dtype=np.uint8)
    _FIRE_MIN_AREA   = 800    # px² — ignore tiny blobs
    _FIRE_MIN_CONF   = 0.55   # HSV-derived pseudo-confidence floor

    def __init__(self, confidence_threshold: float = 0.20):
        self.confidence_threshold = confidence_threshold
        self.device  = "cuda" if torch.cuda.is_available() else "cpu"
        self.model   = None
        self.available = False
        self._class_names: Dict[int, str] = {}
        self._load_model()

    # ------------------------------------------------------------------
    # Model loading
    # ------------------------------------------------------------------

    def _load_model(self):
        print(f"🔥 Loading fire/smoke model from HuggingFace "
              f"({self.HUGGINGFACE_REPO})...")
        try:
            from huggingface_hub import hf_hub_download
            path = hf_hub_download(
                repo_id=self.HUGGINGFACE_REPO,
                filename=self.MODEL_FILENAME,
                force_download=False,
            )
            self.model = YOLO(path)
            self.model.to(self.device)
            self._class_names = self.model.names or {}
            self.available = True
            print(f"✅ Fire/Smoke ML model ready — classes: {self._class_names}")
            print(f"   Device: {self.device.upper()} | "
                  f"Conf threshold: {self.confidence_threshold:.0%}")
        except Exception as exc:
            print(f"⚠ ML model unavailable ({exc}). "
                  f"Using HSV color fire detection only.")
            self.model     = None
            self.available = False

    # ------------------------------------------------------------------
    # Class-name helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _is_fire(name: str) -> bool:
        n = name.lower()
        return "fire" in n

    @staticmethod
    def _is_smoke(name: str) -> bool:
        return "smoke" in name.lower()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def detect(self, frame: np.ndarray) -> List[Dict]:
        """
        Run fire/smoke detection. Merges ML model + HSV color results.

        Each detection dict:
            bbox        (x1,y1,x2,y2)
            confidence  float  0-1
            class       'fire' | 'smoke'
            source      'ml' | 'color'
            center      (cx,cy)
            area_px     int
        """
        results: List[Dict] = []

        # --- ML detections ---
        if self.available and self.model is not None:
            results.extend(self._detect_ml(frame))

        # --- HSV color fire detection (always runs) ---
        results.extend(self._detect_color_fire(frame))

        # De-duplicate overlapping boxes (IoU > 0.35)
        results = self._nms(results, iou_threshold=0.35)

        return results

    def detect_fire(self, frame: np.ndarray) -> List[Dict]:
        return [d for d in self.detect(frame) if d["class"] == "fire"]

    def detect_smoke(self, frame: np.ndarray) -> List[Dict]:
        return [d for d in self.detect(frame) if d["class"] == "smoke"]

    # ------------------------------------------------------------------
    # ML detection
    # ------------------------------------------------------------------

    def _detect_ml(self, frame: np.ndarray) -> List[Dict]:
        try:
            results = self.model(
                frame,
                conf=self.confidence_threshold,
                verbose=False,
                half=(self.device == "cuda"),
            )
        except Exception as exc:
            print(f"⚠ ML fire detection error: {exc}")
            return []

        detections: List[Dict] = []
        if results and results[0].boxes is not None and len(results[0].boxes):
            boxes   = results[0].boxes.xyxy.cpu().numpy()
            confs   = results[0].boxes.conf.cpu().numpy()
            classes = results[0].boxes.cls.cpu().numpy()
            names   = results[0].names

            for box, conf, cls in zip(boxes, confs, classes):
                raw = str(names[int(cls)])
                canonical = "fire" if self._is_fire(raw) else \
                            "smoke" if self._is_smoke(raw) else raw.lower()
                x1, y1, x2, y2 = map(int, box)
                detections.append(self._make_det(
                    x1, y1, x2, y2, float(conf), canonical, "ml"))

        return detections

    # ------------------------------------------------------------------
    # HSV color fire detection
    # ------------------------------------------------------------------

    def _detect_color_fire(self, frame: np.ndarray) -> List[Dict]:
        """
        Detect fire-coloured regions using HSV thresholding.
        Works on any camera — fire appears as bright red/orange/yellow.
        """
        blurred = cv2.GaussianBlur(frame, (5, 5), 0)
        hsv     = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

        mask1   = cv2.inRange(hsv, self._FIRE_HSV_LOWER1, self._FIRE_HSV_UPPER1)
        mask2   = cv2.inRange(hsv, self._FIRE_HSV_LOWER2, self._FIRE_HSV_UPPER2)
        mask    = cv2.bitwise_or(mask1, mask2)

        # Morphological cleanup
        kernel  = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        mask    = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
        mask    = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detections: List[Dict] = []
        frame_area = frame.shape[0] * frame.shape[1]

        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < self._FIRE_MIN_AREA:
                continue

            # Skip blobs that cover > 60% of frame (probably sunset/lightpoll)
            if area / frame_area > 0.60:
                continue

            x, y, w, h = cv2.boundingRect(cnt)

            # Confidence proxy: brightness × saturation of the blob
            roi_hsv      = hsv[y:y+h, x:x+w]
            mean_sat     = float(np.mean(roi_hsv[:, :, 1])) / 255.0
            mean_val     = float(np.mean(roi_hsv[:, :, 2])) / 255.0
            pseudo_conf  = min(mean_sat * mean_val * 1.4, 0.94)

            if pseudo_conf < self._FIRE_MIN_CONF:
                continue

            detections.append(self._make_det(
                x, y, x + w, y + h, pseudo_conf, "fire", "color"))

        return detections

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _make_det(x1, y1, x2, y2, conf, cls, source) -> Dict:
        return {
            "bbox":       (x1, y1, x2, y2),
            "confidence": conf,
            "class":      cls,
            "source":     source,
            "center":     ((x1+x2)//2, (y1+y2)//2),
            "area_px":    max(1, (x2-x1)*(y2-y1)),
        }

    @staticmethod
    def _iou(a: Dict, b: Dict) -> float:
        ax1, ay1, ax2, ay2 = a["bbox"]
        bx1, by1, bx2, by2 = b["bbox"]
        ix1 = max(ax1, bx1); iy1 = max(ay1, by1)
        ix2 = min(ax2, bx2); iy2 = min(ay2, by2)
        inter = max(0, ix2-ix1) * max(0, iy2-iy1)
        if inter == 0:
            return 0.0
        area_a = (ax2-ax1)*(ay2-ay1)
        area_b = (bx2-bx1)*(by2-by1)
        return inter / (area_a + area_b - inter)

    def _nms(self, dets: List[Dict], iou_threshold: float) -> List[Dict]:
        """Simple NMS to merge overlapping boxes."""
        if len(dets) <= 1:
            return dets
        dets = sorted(dets, key=lambda d: d["confidence"], reverse=True)
        kept: List[Dict] = []
        suppressed = [False] * len(dets)
        for i in range(len(dets)):
            if suppressed[i]:
                continue
            kept.append(dets[i])
            for j in range(i+1, len(dets)):
                if not suppressed[j] and self._iou(dets[i], dets[j]) > iou_threshold:
                    suppressed[j] = True
        return kept
