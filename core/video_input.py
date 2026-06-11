"""Video input handling."""
import cv2
import numpy as np
from typing import Optional, Tuple

class VideoLoader:
    """Handles video input from files or camera."""
    
    def __init__(self, source):
        self.source = source
        self.cap = None
        self.fps = 30.0
        self.width = 0
        self.height = 0
        self.is_camera = isinstance(source, int)
        
    def open(self) -> bool:
        try:
            self.cap = cv2.VideoCapture(self.source)
            if not self.cap.isOpened():
                return False
            
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30.0
            self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            print(f"✅ Video opened: {self.width}x{self.height} @ {self.fps:.1f} FPS")
            return True
        except:
            return False
    
    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        if self.cap is None:
            return False, None
        ret, frame = self.cap.read()
        return ret, frame if ret else None
    
    def release(self):
        if self.cap:
            self.cap.release()
            print("📹 Video released")
    
    def __enter__(self):
        self.open()
        return self
    
    def __exit__(self, *args):
        self.release()
