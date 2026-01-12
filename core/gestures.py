"""
Gesture Recognition and Heuristic Processing
Implements Pinch, Swipe, and Wave gesture detection based on landmark geometry
"""

import numpy as np
import time
from enum import Enum


class GestureState(Enum):
    """Enumeration of possible gesture states."""
    NONE = "none"
    PINCH_ACTIVE = "pinch_active"
    SWIPE_LEFT = "swipe_left"
    SWIPE_RIGHT = "swipe_right"
    WAVE_DETECTED = "wave_detected"
    HAND_CLOSED = "hand_closed"


class GestureRecognizer:
    """
    Main gesture recognition engine using geometric heuristics.
    
    Detects:
    - Pinch Zoom (Thumb tip to Index tip distance)
    - Horizontal Swipe (Wrist X velocity)
    - Wave (Fingertip oscillation)
    - Hand Closed (Fist for failsafe)
    """
    
    # Landmark indices (from MediaPipe)
    WRIST = 0
    THUMB_TIP = 4
    INDEX_TIP = 8
    MIDDLE_TIP = 12
    RING_TIP = 16
    PINKY_TIP = 20
    
    INDEX_MCP = 5
    MIDDLE_MCP = 9
    RING_MCP = 13
    PINKY_MCP = 17
    
    def __init__(self, config=None):
        """
        Initialize the gesture recognizer.
        
        Args:
            config (dict): Configuration dictionary with thresholds
        """
        # Default configuration (can be overridden)
        self.config = config or {
            'pinch': {
                'trigger_distance': 30,
                'release_distance': 50,
                'min_duration_ms': 100
            },
            'swipe': {
                'velocity_threshold': 200,
                'min_travel_distance': 150
            },
            'wave': {
                'oscillation_count': 3,
                'time_window_sec': 1.5,
                'threshold_px': 20
            }
        }
        
        # State tracking
        self.current_state = GestureState.NONE
        self.pinch_start_time = None
        self.swipe_start_position = None
        self.last_wave_time = 0
        
    def calculate_distance(self, point1, point2):
        """
        Calculate Euclidean distance between two points.
        
        Args:
            point1 (tuple): (x, y) coordinates
            point2 (tuple): (x, y) coordinates
            
        Returns:
            float: Distance in pixels
        """
        if point1 is None or point2 is None:
            return float('inf')
        return np.linalg.norm(np.array(point1) - np.array(point2))
    
    def detect_pinch(self, landmarks_dict):
        """
        Detect pinch gesture (thumb tip to index tip).
        
        Args:
            landmarks_dict (dict): Current frame landmarks
            
        Returns:
            tuple: (is_pinching, distance)
        """
        if not landmarks_dict or 'landmarks_px' not in landmarks_dict:
            return False, float('inf')
        
        thumb_tip = landmarks_dict['landmarks_px'][self.THUMB_TIP]
        index_tip = landmarks_dict['landmarks_px'][self.INDEX_TIP]
        
        distance = self.calculate_distance(thumb_tip, index_tip)
        
        trigger_dist = self.config['pinch']['trigger_distance']
        release_dist = self.config['pinch']['release_distance']
        
        # State machine for pinch
        if distance < trigger_dist:
            if self.pinch_start_time is None:
                self.pinch_start_time = time.time()
            
            # Check if pinch has been held long enough
            duration_ms = (time.time() - self.pinch_start_time) * 1000
            if duration_ms >= self.config['pinch']['min_duration_ms']:
                return True, distance
        elif distance > release_dist:
            self.pinch_start_time = None
        
        return False, distance
    
    def detect_swipe(self, history_buffer):
        """
        Detect horizontal swipe based on wrist velocity.
        
        Args:
            history_buffer (LandmarkHistoryBuffer): Landmark history
            
        Returns:
            str: 'left', 'right', or None
        """
        if history_buffer.is_empty():
            return None
        
        # Get wrist velocity
        vx, vy, speed = history_buffer.calculate_velocity(self.WRIST, window=10)
        
        velocity_threshold = self.config['swipe']['velocity_threshold']
        
        # Get travel distance
        trajectory = history_buffer.get_landmark_trajectory(self.WRIST, n=10, use_pixels=True)
        
        if len(trajectory) < 2:
            return None
        
        travel_distance = abs(trajectory[-1][0] - trajectory[0][0])
        min_travel = self.config['swipe']['min_travel_distance']
        
        # Detect swipe direction
        if abs(vx) > velocity_threshold and travel_distance > min_travel:
            if vx > 0:
                return 'right'
            else:
                return 'left'
        
        return None
    
    def detect_wave(self, history_buffer):
        """
        Detect wave gesture (oscillating hand with open fingers).
        
        Args:
            history_buffer (LandmarkHistoryBuffer): Landmark history
            
        Returns:
            bool: True if wave detected
        """
        if history_buffer.is_empty():
            return False
        
        # Check if hand is open (fingertips above MCPs)
        recent_frames = history_buffer.get_recent(n=5)
        if not recent_frames:
            return False
        
        latest = recent_frames[-1]
        if not latest or 'landmarks_px' not in latest:
            return False
        
        # Check if fingers are extended
        fingers_extended = all([
            latest['landmarks_px'][self.INDEX_TIP][1] < latest['landmarks_px'][self.INDEX_MCP][1],
            latest['landmarks_px'][self.MIDDLE_TIP][1] < latest['landmarks_px'][self.MIDDLE_MCP][1],
            latest['landmarks_px'][self.RING_TIP][1] < latest['landmarks_px'][self.RING_MCP][1],
            latest['landmarks_px'][self.PINKY_TIP][1] < latest['landmarks_px'][self.PINKY_MCP][1]
        ])
        
        if not fingers_extended:
            return False
        
        # Check for oscillation in index finger
        oscillation_count = history_buffer.get_oscillation_count(
            self.INDEX_TIP,
            axis='x',
            threshold=self.config['wave']['threshold_px'],
            window=int(self.config['wave']['time_window_sec'] * 30)  # Assuming 30fps
        )
        
        # Prevent double-triggering
        current_time = time.time()
        if oscillation_count >= self.config['wave']['oscillation_count']:
            if current_time - self.last_wave_time > 2.0:  # 2 second cooldown
                self.last_wave_time = current_time
                return True
        
        return False
    
    def detect_hand_closed(self, landmarks_dict):
        """
        Detect closed fist (failsafe gesture).
        
        Args:
            landmarks_dict (dict): Current frame landmarks
            
        Returns:
            bool: True if hand is closed
        """
        if not landmarks_dict or 'landmarks_px' not in landmarks_dict:
            return False
        
        # Check if all fingertips are below their MCPs (fingers folded)
        fingertips = [self.INDEX_TIP, self.MIDDLE_TIP, self.RING_TIP, self.PINKY_TIP]
        mcps = [self.INDEX_MCP, self.MIDDLE_MCP, self.RING_MCP, self.PINKY_MCP]
        
        all_closed = True
        for tip, mcp in zip(fingertips, mcps):
            tip_y = landmarks_dict['landmarks_px'][tip][1]
            mcp_y = landmarks_dict['landmarks_px'][mcp][1]
            
            # If fingertip is above MCP, finger is extended
            if tip_y < mcp_y - 10:  # 10px threshold
                all_closed = False
                break
        
        return all_closed
    
    def recognize_gesture(self, landmarks_dict, history_buffer):
        """
        Main recognition function that checks all gestures.
        
        Args:
            landmarks_dict (dict): Current frame landmarks
            history_buffer (LandmarkHistoryBuffer): Landmark history
            
        Returns:
            dict: {
                'gesture': GestureState,
                'confidence': float,
                'data': dict (gesture-specific data)
            }
        """
        result = {
            'gesture': GestureState.NONE,
            'confidence': 0.0,
            'data': {}
        }
        
        # Priority 1: Hand Closed (Failsafe)
        if self.detect_hand_closed(landmarks_dict):
            result['gesture'] = GestureState.HAND_CLOSED
            result['confidence'] = 1.0
            return result
        
        # Priority 2: Pinch
        is_pinching, pinch_distance = self.detect_pinch(landmarks_dict)
        if is_pinching:
            result['gesture'] = GestureState.PINCH_ACTIVE
            result['confidence'] = 0.9
            result['data']['distance'] = pinch_distance
            return result
        
        # Priority 3: Swipe
        swipe_direction = self.detect_swipe(history_buffer)
        if swipe_direction:
            result['gesture'] = (
                GestureState.SWIPE_LEFT if swipe_direction == 'left' 
                else GestureState.SWIPE_RIGHT
            )
            result['confidence'] = 0.85
            result['data']['direction'] = swipe_direction
            return result
        
        # Priority 4: Wave
        if self.detect_wave(history_buffer):
            result['gesture'] = GestureState.WAVE_DETECTED
            result['confidence'] = 0.8
            return result
        
        return result
