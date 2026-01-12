import cv2
import numpy as np

class FrameCapture:
    def __init__(self, source=0, width=640, height=480):
        self.cap = cv2.VideoCapture(source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        
        if not self.cap.isOpened():
            raise ValueError(f"Could not open video source {source}")

    def read(self):
        ret, frame = self.cap.read()
        if not ret:
            return None
        return frame

    def release(self):
        self.cap.release()

class IRPreprocessor:
    def __init__(self):
        # Create CLAHE object (Contrast Limited Adaptive Histogram Equalization)
        # Clip limit: 2.0 (default is 40, but 2-4 is good for IR)
        # Grid size: 8x8
        self.clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

    def process(self, frame):
        """
        Input: BGR frame (standard webcam output)
        Output: Processed BGR frame optimized for IR tracking
        """
        # 1. Convert to Grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # 2. Apply CLAHE (Enhance contrast in low light)
        enhanced = self.clahe.apply(gray)

        # 3. Apply Median Blur (Remove salt-and-pepper noise)
        blurred = cv2.medianBlur(enhanced, 5)

        # 4. Convert back to BGR (for MediaPipe compatibility)
        processed_bgr = cv2.cvtColor(blurred, cv2.COLOR_GRAY2BGR)

        return processed_bgr
