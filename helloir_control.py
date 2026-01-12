#!/usr/bin/env python3
"""
HelloIR-Control: Windows Hello IR Gesture Productivity System
==============================================================

A zero-latency gesture control system that leverages the Near-Infrared (NIR)
camera from Windows Hello sensors to control laptop functions in complete darkness.

Author: Senior Computer Vision & Systems Engineer
Python Version: 3.10+
License: MIT

Hardware Target: Windows Hello IR Sensor (NIR Stream)
Gestures: Pinch (Zoom), Swipe (Navigate), Wave (Answer), Scroll
"""

import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import sys
import time
from collections import deque
from typing import Optional, Tuple, List, Dict


# ============================================================================
# CONFIGURATION
# ============================================================================

class Config:
    """System configuration constants."""
    
    # Camera Settings
    MAX_CAMERA_INDEX = 4
    TARGET_WIDTH = 640
    TARGET_HEIGHT = 480
    TARGET_FPS = 30
    
    # Vision Settings
    MEDIAPIPE_COMPLEXITY = 1
    MIN_DETECTION_CONFIDENCE = 0.7
    MIN_TRACKING_CONFIDENCE = 0.5
    
    # Preprocessing (CLAHE)
    CLAHE_CLIP_LIMIT = 3.0
    CLAHE_TILE_GRID_SIZE = (8, 8)
    
    # Smoothing
    SMOOTHING_WINDOW_SIZE = 5
    
    # Gesture Thresholds (Normalized Coordinates 0-1)
    PINCH_THRESHOLD = 0.04
    SWIPE_THRESHOLD = 0.25
    SWIPE_TIME_WINDOW_MS = 150
    WAVE_OSCILLATION_THRESHOLD = 0.08
    WAVE_MIN_CYCLES = 2
    
    # Kill Switch (Top 10% of frame)
    KILL_ZONE_TOP_PERCENT = 0.10
    
    # PyAutoGUI
    PYAUTOGUI_FAILSAFE = True
    PYAUTOGUI_PAUSE = 0.0
    
    # UI Colors (BGR)
    COLOR_ACTIVE = (0, 165, 255)  # Orange
    COLOR_TRIGGERED = (0, 255, 0)  # Green
    COLOR_IDLE = (180, 180, 180)  # Gray


# ============================================================================
# CAMERA PROBER
# ============================================================================

class CameraProber:
    """Intelligent camera detection for Windows Hello IR sensors."""
    
    @staticmethod
    def detect_ir_camera() -> Optional[int]:
        """
        Probe camera indices 0-4 to identify the NIR stream.
        
        IR streams are typically:
        - Monochrome (single channel)
        - Lower resolution (340x340 or 640x480)
        - Different from the primary RGB camera
        
        Returns:
            int: Camera index if found, None otherwise
        """
        print("=" * 60)
        print("HelloIR-Control: Camera Prober")
        print("=" * 60)
        print("\nProbing camera indices for NIR stream...\n")
        
        candidates = []
        
        for idx in range(Config.MAX_CAMERA_INDEX + 1):
            cap = cv2.VideoCapture(idx)
            
            if not cap.isOpened():
                print(f"[Index {idx}] ✗ Not available")
                continue
            
            # Read test frame
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                print(f"[Index {idx}] ✗ Failed to read frame")
                continue
            
            # Analyze frame properties
            h, w = frame.shape[:2]
            channels = 1 if len(frame.shape) == 2 else frame.shape[2]
            
            # Check if it's monochrome or low saturation (IR characteristic)
            is_grayscale = channels == 1
            is_low_saturation = False
            
            if channels == 3:
                # Convert to HSV and check saturation
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                saturation = hsv[:, :, 1].mean()
                is_low_saturation = saturation < 30
            
            is_ir_candidate = is_grayscale or is_low_saturation
            
            print(f"[Index {idx}] ✓ {w}x{h}, {channels}ch, " +
                  f"{'Monochrome' if is_grayscale else f'Sat={saturation:.1f}'}")
            
            if is_ir_candidate:
                candidates.append((idx, w, h))
                print(f"           → IR CANDIDATE")
        
        if not candidates:
            print("\n✗ No IR camera detected")
            print("\nTroubleshooting:")
            print("  1. Ensure Windows Biometric Service is not locking the camera")
            print("  2. Log in first, then run this script")
            print("  3. Check Device Manager for camera status")
            return None
        
        # Prefer smaller resolutions (typical of IR sensors)
        candidates.sort(key=lambda x: x[1] * x[2])
        selected_idx = candidates[0][0]
        
        print(f"\n✓ Selected IR Camera: Index {selected_idx}")
        print("=" * 60)
        
        return selected_idx


# ============================================================================
# PREPROCESSING PIPELINE
# ============================================================================

class IRPreprocessor:
    """NIR frame preprocessing with CLAHE enhancement."""
    
    def __init__(self):
        self.clahe = cv2.createCLAHE(
            clipLimit=Config.CLAHE_CLIP_LIMIT,
            tileGridSize=Config.CLAHE_TILE_GRID_SIZE
        )
    
    def process(self, frame: np.ndarray) -> np.ndarray:
        """
        Process NIR frame for MediaPipe compatibility.
        
        Steps:
        1. Convert to grayscale if needed
        2. Apply CLAHE for contrast enhancement
        3. Replicate to 3 channels (BGR) for MediaPipe
        
        Args:
            frame: Input frame (monochrome or BGR)
            
        Returns:
            Processed BGR frame
        """
        # Step 1: Ensure grayscale
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame
        
        # Step 2: CLAHE enhancement
        enhanced = self.clahe.apply(gray)
        
        # Step 3: Convert to 3-channel BGR
        bgr = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
        
        return bgr


# ============================================================================
# LANDMARK SMOOTHER
# ============================================================================

class LandmarkSmoother:
    """Moving average filter for landmark stability."""
    
    def __init__(self, window_size: int = Config.SMOOTHING_WINDOW_SIZE):
        self.window_size = window_size
        self.buffers = {}  # landmark_id -> deque of (x, y, z)
    
    def smooth(self, landmarks: List) -> List:
        """
        Apply moving average smoothing to landmarks.
        
        Args:
            landmarks: List of MediaPipe landmarks (21 points)
            
        Returns:
            Smoothed landmarks
        """
        smoothed = []
        
        for idx, lm in enumerate(landmarks):
            if idx not in self.buffers:
                self.buffers[idx] = deque(maxlen=self.window_size)
            
            # Add current landmark
            self.buffers[idx].append((lm.x, lm.y, lm.z))
            
            # Calculate average
            avg_x = sum(p[0] for p in self.buffers[idx]) / len(self.buffers[idx])
            avg_y = sum(p[1] for p in self.buffers[idx]) / len(self.buffers[idx])
            avg_z = sum(p[2] for p in self.buffers[idx]) / len(self.buffers[idx])
            
            # Create smoothed landmark
            smoothed_lm = type(lm)()
            smoothed_lm.x = avg_x
            smoothed_lm.y = avg_y
            smoothed_lm.z = avg_z
            smoothed.append(smoothed_lm)
        
        return smoothed
    
    def reset(self):
        """Clear all buffers."""
        self.buffers.clear()


# ============================================================================
# GESTURE RECOGNIZER
# ============================================================================

class GestureRecognizer:
    """Heuristic-based gesture recognition engine."""
    
    def __init__(self):
        self.wrist_history = deque(maxlen=10)  # For swipe detection
        self.index_y_history = deque(maxlen=15)  # For wave detection
        self.last_gesture_time = {}
        self.cooldown_ms = 500  # Prevent gesture spam
    
    def recognize(self, landmarks: List) -> Dict:
        """
        Recognize gesture from hand landmarks.
        
        Args:
            landmarks: List of 21 hand landmarks (smoothed)
            
        Returns:
            Dict with keys: 'gesture', 'confidence', 'data'
        """
        current_time = time.time() * 1000  # milliseconds
        
        # Extract key landmarks
        wrist = landmarks[0]
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        middle_mcp = landmarks[9]
        
        # Track wrist for swipe
        self.wrist_history.append((wrist.x, current_time))
        
        # Track index Y for wave
        self.index_y_history.append(index_tip.y)
        
        # ===== KILL SWITCH (Highest Priority) =====
        if wrist.y < Config.KILL_ZONE_TOP_PERCENT:
            return {
                'gesture': 'KILL',
                'confidence': 1.0,
                'data': {'reason': 'Hand in kill zone (top 10%)'}
            }
        
        # ===== PINCH DETECTION =====
        pinch_dist = self._euclidean_distance(thumb_tip, index_tip)
        
        if pinch_dist < Config.PINCH_THRESHOLD:
            if self._check_cooldown('pinch', current_time):
                return {
                    'gesture': 'PINCH',
                    'confidence': 1.0 - (pinch_dist / Config.PINCH_THRESHOLD),
                    'data': {'distance': pinch_dist}
                }
        
        # ===== SWIPE DETECTION =====
        if len(self.wrist_history) >= 3:
            oldest = self.wrist_history[0]
            newest = self.wrist_history[-1]
            
            dx = newest[0] - oldest[0]
            dt = newest[1] - oldest[1]
            
            if dt > 0 and dt <= Config.SWIPE_TIME_WINDOW_MS:
                if abs(dx) > Config.SWIPE_THRESHOLD:
                    direction = 'RIGHT' if dx > 0 else 'LEFT'
                    
                    if self._check_cooldown(f'swipe_{direction}', current_time):
                        return {
                            'gesture': f'SWIPE_{direction}',
                            'confidence': min(abs(dx) / Config.SWIPE_THRESHOLD, 1.0),
                            'data': {'displacement': dx, 'time_ms': dt}
                        }
        
        # ===== WAVE DETECTION =====
        if len(self.index_y_history) >= 10:
            # Detect oscillation
            oscillations = 0
            going_up = None
            
            for i in range(1, len(self.index_y_history)):
                prev_y = self.index_y_history[i - 1]
                curr_y = self.index_y_history[i]
                delta = curr_y - prev_y
                
                if abs(delta) > Config.WAVE_OSCILLATION_THRESHOLD:
                    current_direction = delta > 0
                    
                    if going_up is not None and going_up != current_direction:
                        oscillations += 1
                    
                    going_up = current_direction
            
            if oscillations >= Config.WAVE_MIN_CYCLES:
                if self._check_cooldown('wave', current_time):
                    return {
                        'gesture': 'WAVE',
                        'confidence': min(oscillations / Config.WAVE_MIN_CYCLES, 1.0),
                        'data': {'oscillations': oscillations}
                    }
        
        # ===== SCROLL DETECTION =====
        # Check if only index finger is raised
        if self._is_index_only_raised(landmarks):
            scroll_amount = int((0.5 - index_tip.y) * 10)  # Map Y to scroll
            
            if abs(scroll_amount) > 1:
                return {
                    'gesture': 'SCROLL',
                    'confidence': 0.8,
                    'data': {'amount': scroll_amount, 'y_position': index_tip.y}
                }
        
        return {'gesture': 'NONE', 'confidence': 0.0, 'data': {}}
    
    def _euclidean_distance(self, lm1, lm2) -> float:
        """Calculate Euclidean distance between two landmarks."""
        return np.sqrt((lm1.x - lm2.x)**2 + (lm1.y - lm2.y)**2)
    
    def _is_index_only_raised(self, landmarks: List) -> bool:
        """Check if only index finger is raised."""
        # Simplified heuristic: index tip above index MCP, others below
        index_tip_y = landmarks[8].y
        index_mcp_y = landmarks[5].y
        middle_tip_y = landmarks[12].y
        middle_mcp_y = landmarks[9].y
        
        index_raised = index_tip_y < index_mcp_y
        middle_lowered = middle_tip_y > middle_mcp_y
        
        return index_raised and middle_lowered
    
    def _check_cooldown(self, gesture_key: str, current_time: float) -> bool:
        """Prevent gesture spam with cooldown."""
        if gesture_key not in self.last_gesture_time:
            self.last_gesture_time[gesture_key] = current_time
            return True
        
        if current_time - self.last_gesture_time[gesture_key] > self.cooldown_ms:
            self.last_gesture_time[gesture_key] = current_time
            return True
        
        return False


# ============================================================================
# SYSTEM CONTROLLER
# ============================================================================

class SystemController:
    """PyAutoGUI-based system action executor."""
    
    def __init__(self):
        pyautogui.FAILSAFE = Config.PYAUTOGUI_FAILSAFE
        pyautogui.PAUSE = Config.PYAUTOGUI_PAUSE
    
    def execute(self, gesture_result: Dict, verbose: bool = True):
        """
        Execute system action based on gesture.
        
        Args:
            gesture_result: Result from GestureRecognizer
            verbose: Print action to console
        """
        gesture = gesture_result['gesture']
        data = gesture_result['data']
        
        if gesture == 'KILL':
            if verbose:
                print(f"\n⚠ KILL SWITCH ACTIVATED: {data['reason']}")
                print("Exiting system...\n")
            sys.exit(0)
        
        elif gesture == 'PINCH':
            pyautogui.hotkey('ctrl', '+')
            if verbose:
                print(f"[PINCH] Zoom In (dist={data['distance']:.3f})")
        
        elif gesture == 'SWIPE_RIGHT':
            pyautogui.press('right')
            if verbose:
                print(f"[SWIPE] Next Slide (dx={data['displacement']:.2f})")
        
        elif gesture == 'SWIPE_LEFT':
            pyautogui.press('left')
            if verbose:
                print(f"[SWIPE] Previous Slide (dx={data['displacement']:.2f})")
        
        elif gesture == 'WAVE':
            pyautogui.press('f10')
            if verbose:
                print(f"[WAVE] Answer Call (oscillations={data['oscillations']})")
        
        elif gesture == 'SCROLL':
            pyautogui.scroll(data['amount'])
            # Don't print for scroll (too noisy)


# ============================================================================
# HUD RENDERER
# ============================================================================

class HUDRenderer:
    """OpenCV-based heads-up display."""
    
    @staticmethod
    def draw(frame: np.ndarray, landmarks_list, gesture_result: Dict, fps: float) -> np.ndarray:
        """
        Draw HUD overlay on frame.
        
        Args:
            frame: Input frame
            landmarks_list: MediaPipe hand landmarks (or None)
            gesture_result: Current gesture recognition result
            fps: Current frames per second
            
        Returns:
            Frame with HUD overlay
        """
        h, w, _ = frame.shape
        
        # Background bar
        cv2.rectangle(frame, (0, 0), (w, 100), (0, 0, 0), -1)
        cv2.rectangle(frame, (0, 0), (w, 100), (50, 50, 50), 2)
        
        # System status
        cv2.putText(frame, "SYSTEM: ACTIVE", (10, 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        cv2.putText(frame, "HARDWARE: IR SENSOR", (10, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 200, 255), 1)
        
        cv2.putText(frame, f"FPS: {fps:.1f}", (10, 75), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Gesture status
        gesture = gesture_result['gesture']
        confidence = gesture_result['confidence']
        
        if gesture != 'NONE':
            color = Config.COLOR_TRIGGERED
            status = f"GESTURE: {gesture}"
        else:
            color = Config.COLOR_ACTIVE
            status = "GESTURE: WAITING..."
        
        cv2.putText(frame, status, (w - 350, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        # Confidence bar
        if confidence > 0:
            bar_width = int(confidence * 200)
            cv2.rectangle(frame, (w - 220, 50), (w - 220 + bar_width, 70), color, -1)
        
        cv2.rectangle(frame, (w - 220, 50), (w - 20, 70), (255, 255, 255), 2)
        cv2.putText(frame, f"{confidence*100:.0f}%", (w - 210, 90), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        # Draw landmarks
        if landmarks_list:
            HUDRenderer._draw_landmarks(frame, landmarks_list, gesture != 'NONE')
        
        # Instructions
        cv2.putText(frame, "Move hand to top of frame to EXIT", 
                    (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 100, 100), 1)
        
        return frame
    
    @staticmethod
    def _draw_landmarks(frame: np.ndarray, landmarks_list, is_triggered: bool):
        """Draw hand landmarks with color coding."""
        h, w, _ = frame.shape
        
        color = Config.COLOR_TRIGGERED if is_triggered else Config.COLOR_ACTIVE
        
        for hand_landmarks in landmarks_list:
            # Draw connections
            connections = [
                (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
                (0, 5), (5, 6), (6, 7), (7, 8),  # Index
                (5, 9), (9, 10), (10, 11), (11, 12),  # Middle
                (9, 13), (13, 14), (14, 15), (15, 16),  # Ring
                (13, 17), (17, 18), (18, 19), (19, 20),  # Pinky
                (0, 17)  # Palm
            ]
            
            for conn in connections:
                start_idx, end_idx = conn
                start = hand_landmarks.landmark[start_idx]
                end = hand_landmarks.landmark[end_idx]
                
                start_point = (int(start.x * w), int(start.y * h))
                end_point = (int(end.x * w), int(end.y * h))
                
                cv2.line(frame, start_point, end_point, color, 2)
            
            # Draw points
            for lm in hand_landmarks.landmark:
                cx, cy = int(lm.x * w), int(lm.y * h)
                cv2.circle(frame, (cx, cy), 4, color, -1)
                cv2.circle(frame, (cx, cy), 6, (255, 255, 255), 1)


# ============================================================================
# MAIN SYSTEM
# ============================================================================

class HelloIRControl:
    """Main gesture control system."""
    
    def __init__(self, camera_index: Optional[int] = None):
        """
        Initialize HelloIR Control System.
        
        Args:
            camera_index: Camera index (auto-detect if None)
        """
        print("\n" + "="*60)
        print("HelloIR-Control: Windows Hello Gesture System")
        print("="*60 + "\n")
        
        # Step 1: Detect camera
        if camera_index is None:
            camera_index = CameraProber.detect_ir_camera()
            
            if camera_index is None:
                raise RuntimeError("No IR camera detected")
        
        # Step 2: Initialize camera with retry logic
        print("\n[1/5] Initializing IR Camera...")
        self.cap = self._init_camera_with_retry(camera_index)
        
        # Step 3: Initialize vision pipeline
        print("[2/5] Initializing Vision Pipeline...")
        self.preprocessor = IRPreprocessor()
        
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=Config.MEDIAPIPE_COMPLEXITY,
            min_detection_confidence=Config.MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=Config.MIN_TRACKING_CONFIDENCE
        )
        
        # Step 4: Initialize gesture engine
        print("[3/5] Initializing Gesture Engine...")
        self.smoother = LandmarkSmoother()
        self.recognizer = GestureRecognizer()
        
        # Step 5: Initialize system controller
        print("[4/5] Initializing System Controller...")
        self.controller = SystemController()
        
        # FPS tracking
        self.fps_history = deque(maxlen=30)
        self.last_time = time.time()
        
        print("[5/5] ✓ System Ready!\n")
    
    def _init_camera_with_retry(self, camera_index: int, max_retries: int = 3):
        """Initialize camera with retry logic for biometric service conflicts."""
        for attempt in range(max_retries):
            cap = cv2.VideoCapture(camera_index)
            
            if cap.isOpened():
                # Configure camera
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, Config.TARGET_WIDTH)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, Config.TARGET_HEIGHT)
                cap.set(cv2.CAP_PROP_FPS, Config.TARGET_FPS)
                
                # Test read
                ret, _ = cap.read()
                
                if ret:
                    return cap
                
                cap.release()
            
            if attempt < max_retries - 1:
                print(f"   ⚠ Camera busy (attempt {attempt+1}/{max_retries})")
                print("   → Waiting for Windows Biometric Service to release camera...")
                time.sleep(2)
        
        raise RuntimeError(
            f"Camera {camera_index} is locked by Windows Biometric Service.\n"
            "Solution: Ensure you are logged in, then disable biometric sign-in temporarily."
        )
    
    def run(self):
        """Main execution loop."""
        print("=" * 60)
        print("CONTROLS")
        print("=" * 60)
        print("🤏 Pinch:        Zoom In (Ctrl++)")
        print("👋 Swipe:        Navigate Slides (← / →)")
        print("✋ Wave:         Answer Call (F10)")
        print("☝ Index Scroll:  Scroll Documents")
        print("⚠ Kill Switch:  Move hand to top of frame")
        print("=" * 60)
        print("\nPress Ctrl+C to exit\n")
        
        try:
            while True:
                # Capture frame
                ret, frame = self.cap.read()
                
                if not ret:
                    print("✗ Failed to capture frame")
                    break
                
                # Preprocess
                processed_frame = self.preprocessor.process(frame)
                
                # Detect hands
                results = self.hands.process(processed_frame)
                
                gesture_result = {'gesture': 'NONE', 'confidence': 0.0, 'data': {}}
                landmarks_list = None
                
                if results.multi_hand_landmarks:
                    # Get first hand
                    hand_landmarks = results.multi_hand_landmarks[0]
                    
                    # Smooth landmarks
                    smoothed = self.smoother.smooth(hand_landmarks.landmark)
                    
                    # Recognize gesture
                    gesture_result = self.recognizer.recognize(smoothed)
                    
                    # Execute action
                    self.controller.execute(gesture_result, verbose=True)
                    
                    # Update landmarks for drawing
                    hand_landmarks.landmark[:] = smoothed
                    landmarks_list = results.multi_hand_landmarks
                else:
                    self.smoother.reset()
                
                # Calculate FPS
                current_time = time.time()
                fps = 1.0 / (current_time - self.last_time)
                self.fps_history.append(fps)
                avg_fps = sum(self.fps_history) / len(self.fps_history)
                self.last_time = current_time
                
                # Draw HUD
                display_frame = HUDRenderer.draw(
                    processed_frame.copy(),
                    landmarks_list,
                    gesture_result,
                    avg_fps
                )
                
                # Display
                cv2.imshow('HelloIR-Control', display_frame)
                
                # Handle keyboard
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        
        except KeyboardInterrupt:
            print("\n\n⏹ Shutting down...")
        
        except Exception as e:
            print(f"\n✗ Error: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Release resources."""
        print("\nCleaning up resources...")
        
        if self.cap:
            self.cap.release()
        
        if self.hands:
            self.hands.close()
        
        cv2.destroyAllWindows()
        print("✓ Goodbye!\n")


# ============================================================================
# ENTRY POINT
# ============================================================================

def main():
    """Application entry point."""
    try:
        # Allow manual camera index override
        camera_index = None
        if len(sys.argv) > 1:
            try:
                camera_index = int(sys.argv[1])
                print(f"Using manual camera index: {camera_index}")
            except ValueError:
                print("Usage: python helloir_control.py [camera_index]")
                sys.exit(1)
        
        # Initialize and run
        system = HelloIRControl(camera_index=camera_index)
        system.run()
    
    except RuntimeError as e:
        print(f"\n✗ Runtime Error: {e}\n")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
