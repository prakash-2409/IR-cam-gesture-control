"""
Hand Tracking Engine using MediaPipe
Detects and tracks hand landmarks in real-time
"""

import cv2
import mediapipe as mp
import numpy as np


class HandTracker:
    """
    Wrapper around MediaPipe Hands for landmark detection.
    
    Optimized for IR camera input with configurable confidence thresholds.
    Returns 21 hand landmarks in normalized coordinates [0, 1].
    """
    
    # Landmark indices for reference
    WRIST = 0
    THUMB_CMC = 1
    THUMB_MCP = 2
    THUMB_IP = 3
    THUMB_TIP = 4
    INDEX_MCP = 5
    INDEX_PIP = 6
    INDEX_DIP = 7
    INDEX_TIP = 8
    MIDDLE_MCP = 9
    MIDDLE_PIP = 10
    MIDDLE_DIP = 11
    MIDDLE_TIP = 12
    RING_MCP = 13
    RING_PIP = 14
    RING_DIP = 15
    RING_TIP = 16
    PINKY_MCP = 17
    PINKY_PIP = 18
    PINKY_DIP = 19
    PINKY_TIP = 20
    
    def __init__(
        self,
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    ):
        """
        Initialize the HandTracker.
        
        Args:
            static_image_mode (bool): If False, treats input as video stream
            max_num_hands (int): Maximum number of hands to detect
            min_detection_confidence (float): Minimum confidence for detection
            min_tracking_confidence (float): Minimum confidence for tracking
        """
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_draw_styles = mp.solutions.drawing_styles
        
        self.hands = self.mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        
        self.results = None
        self.frame_shape = None
    
    def find_hands(self, frame, draw=True):
        """
        Detect hands and extract landmarks from a frame.
        
        Args:
            frame (np.ndarray): Input BGR frame (preprocessed)
            draw (bool): Whether to draw landmarks on the frame
            
        Returns:
            tuple: (annotated_frame, landmarks_list)
                - annotated_frame: Frame with drawn landmarks (if draw=True)
                - landmarks_list: List of landmark dictionaries, each containing:
                    - 'landmarks': List of 21 (x, y, z) tuples (normalized [0,1])
                    - 'landmarks_px': List of 21 (x, y) tuples (pixel coordinates)
                    - 'handedness': 'Left' or 'Right'
        """
        self.frame_shape = frame.shape
        
        # Convert BGR to RGB for MediaPipe
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process the frame
        self.results = self.hands.process(frame_rgb)
        
        annotated_frame = frame.copy()
        landmarks_list = []
        
        # If hands detected
        if self.results.multi_hand_landmarks:
            for hand_idx, hand_landmarks in enumerate(self.results.multi_hand_landmarks):
                # Draw landmarks if requested
                if draw:
                    self.mp_draw.draw_landmarks(
                        annotated_frame,
                        hand_landmarks,
                        self.mp_hands.HAND_CONNECTIONS,
                        self.mp_draw_styles.get_default_hand_landmarks_style(),
                        self.mp_draw_styles.get_default_hand_connections_style()
                    )
                
                # Extract landmarks
                h, w, c = frame.shape
                landmarks_normalized = []
                landmarks_pixel = []
                
                for lm in hand_landmarks.landmark:
                    # Normalized coordinates [0, 1]
                    landmarks_normalized.append((lm.x, lm.y, lm.z))
                    
                    # Pixel coordinates
                    px_x = int(lm.x * w)
                    px_y = int(lm.y * h)
                    landmarks_pixel.append((px_x, px_y))
                
                # Get handedness (Left/Right)
                handedness = "Unknown"
                if self.results.multi_handedness:
                    handedness = self.results.multi_handedness[hand_idx].classification[0].label
                
                landmarks_list.append({
                    'landmarks': landmarks_normalized,
                    'landmarks_px': landmarks_pixel,
                    'handedness': handedness
                })
        
        return annotated_frame, landmarks_list
    
    def get_landmark(self, landmarks_dict, landmark_id):
        """
        Get a specific landmark by ID.
        
        Args:
            landmarks_dict (dict): Landmark dictionary from find_hands()
            landmark_id (int): Landmark index (0-20)
            
        Returns:
            tuple: (x, y, z) normalized coordinates or None
        """
        if landmarks_dict and 'landmarks' in landmarks_dict:
            if 0 <= landmark_id < len(landmarks_dict['landmarks']):
                return landmarks_dict['landmarks'][landmark_id]
        return None
    
    def get_landmark_px(self, landmarks_dict, landmark_id):
        """
        Get a specific landmark in pixel coordinates.
        
        Args:
            landmarks_dict (dict): Landmark dictionary from find_hands()
            landmark_id (int): Landmark index (0-20)
            
        Returns:
            tuple: (x, y) pixel coordinates or None
        """
        if landmarks_dict and 'landmarks_px' in landmarks_dict:
            if 0 <= landmark_id < len(landmarks_dict['landmarks_px']):
                return landmarks_dict['landmarks_px'][landmark_id]
        return None
    
    def release(self):
        """Release MediaPipe resources."""
        if self.hands:
            self.hands.close()
