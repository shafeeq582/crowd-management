"""YOLOv8 person detector."""
import cv2
import numpy as np
import torch
from ultralytics import YOLO
from typing import List, Tuple

class PersonDetector:
    """GPU-accelerated YOLOv8 person detector."""
    
    def __init__(self, model_size='n', confidence_threshold=0.5):
        self.confidence_threshold = confidence_threshold
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        
        print(f"Loading YOLOv8{model_size} on {self.device.upper()}...")
        self.model = YOLO(f'yolov8{model_size}.pt')
        self.model.to(self.device)
        print("✅ Person detector ready")
        
    def detect(self, frame: np.ndarray) -> List[Tuple[int, int, int, int, float]]:
        results = self.model(frame, conf=self.confidence_threshold, 
                            classes=[0], verbose=False,
                            half=(self.device=='cuda'))
        
        detections = []
        if len(results) > 0 and results[0].boxes is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            confs = results[0].boxes.conf.cpu().numpy()
            
            for box, conf in zip(boxes, confs):
                x1, y1, x2, y2 = map(int, box)
                detections.append((x1, y1, x2, y2, float(conf)))
        
        return detections
    
    def detect_with_centers(self, frame: np.ndarray):
        dets = self.detect(frame)
        centers = [((x1+x2)//2, (y1+y2)//2) for x1,y1,x2,y2,_ in dets]
        return dets, centers
