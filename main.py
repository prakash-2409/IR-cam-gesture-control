"""
LuminaTouch IR - Main Application
Threaded gesture control system with real-time processing
"""

import cv2
import time
import threading
import sys
from collections import deque

# Import custom modules
from vision.engine import HandTracker
from vision.preprocessor import IRPreprocessor
from core.gestures import GestureRecognizer, GestureState
from core.history_buffer import LandmarkHistoryBuffer
from actuator.controller import SystemController


class GestureControlSystem:
    """
    Main gesture control system with threaded architecture.
    
    Separates vision processing from action execution to prevent lag.
    """
    
    def __init__(self, camera_index=0, enable_hud=True):
        """
        Initialize the gesture control system.
        
        Args:
            camera_index (int): Camera device index
            enable_hud (bool): Whether to show HUD overlay
        """
        print("=" * 60)
        print("LuminaTouch IR - Touchless Gesture Interface")
        print("=" * 60)
        
        # Initialize components
        print("\n[1/5] Initializing IR Camera...")
        self.cap = cv2.VideoCapture(camera_index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        if not self.cap.isOpened():
            raise RuntimeError(f"Failed to open camera {camera_index}")
        
        print("[2/5] Initializing Vision Pipeline...")
        self.preprocessor = IRPreprocessor(clip_limit=3.0, tile_grid_size=(8, 8), blur_ksize=5)
        self.hand_tracker = HandTracker(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        print("[3/5] Initializing Gesture Recognizer...")
        self.gesture_recognizer = GestureRecognizer()
        self.history_buffer = LandmarkHistoryBuffer(max_size=30)
        
        print("[4/5] Initializing System Controller...")
        self.controller = SystemController(mapping_file='mapping.json', smoothing_factor=0.3)
        
        print("[5/5] Setting up Threading...")
        self.enable_hud = enable_hud
        self.running = False
        self.frame_lock = threading.Lock()
        self.latest_frame = None
        self.latest_landmarks = None
        self.latest_gesture = None
        
        # Performance metrics
        self.fps_buffer = deque(maxlen=30)
        self.last_frame_time = time.time()
        
        print("\n✓ Initialization Complete!\n")
    
    def process_frame(self, frame):
        """
        Process a single frame through the vision pipeline.
        
        Args:
            frame (np.ndarray): Raw camera frame
            
        Returns:
            tuple: (annotated_frame, landmarks_list, gesture_result)
        """
        # Step 1: Preprocess for IR optimization
        processed_frame = self.preprocessor.process(frame)
        
        # Step 2: Detect hands and extract landmarks
        annotated_frame, landmarks_list = self.hand_tracker.find_hands(
            processed_frame, 
            draw=self.enable_hud
        )
        
        # Step 3: Gesture recognition
        gesture_result = {'gesture': GestureState.NONE, 'confidence': 0.0, 'data': {}}
        
        if landmarks_list:
            # Get first hand (max_num_hands=1)
            landmarks_dict = landmarks_list[0]
            
            # Add to history buffer
            current_time = time.time()
            self.history_buffer.add(landmarks_dict, current_time)
            
            # Recognize gesture
            gesture_result = self.gesture_recognizer.recognize_gesture(
                landmarks_dict, 
                self.history_buffer
            )
        else:
            # No hand detected, clear buffer
            self.history_buffer.clear()
        
        return annotated_frame, landmarks_list, gesture_result
    
    def draw_hud(self, frame, gesture_result, fps):
        """
        Draw Heads-Up Display with status information.
        
        Args:
            frame (np.ndarray): Frame to draw on
            gesture_result (dict): Current gesture recognition result
            fps (float): Current FPS
        """
        h, w, _ = frame.shape
        
        # Background overlay
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 80), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
        
        # Title
        cv2.putText(frame, "LuminaTouch IR", (10, 25), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 200), 2)
        
        # FPS
        cv2.putText(frame, f"FPS: {fps:.1f}", (10, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Gesture Status
        gesture_name = gesture_result['gesture'].value.replace('_', ' ').title()
        confidence = gesture_result['confidence']
        
        color = (0, 255, 0) if confidence > 0.7 else (0, 255, 255)
        cv2.putText(frame, f"Gesture: {gesture_name}", (10, 70), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        # Confidence bar
        bar_width = int(confidence * 200)
        cv2.rectangle(frame, (w - 220, 10), (w - 220 + bar_width, 30), color, -1)
        cv2.rectangle(frame, (w - 220, 10), (w - 20, 30), (255, 255, 255), 2)
        cv2.putText(frame, f"{confidence*100:.0f}%", (w - 210, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        # Instructions
        cv2.putText(frame, "Press 'Q' to quit | 'H' to toggle HUD", (10, h - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
    
    def vision_thread(self):
        """Vision processing thread (runs in background)."""
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                print("✗ Failed to read frame from camera")
                break
            
            # Process frame
            annotated_frame, landmarks_list, gesture_result = self.process_frame(frame)
            
            # Update shared state
            with self.frame_lock:
                self.latest_frame = annotated_frame
                self.latest_landmarks = landmarks_list
                self.latest_gesture = gesture_result
    
    def run(self):
        """Main execution loop."""
        print("Starting Gesture Control System...")
        print("━" * 60)
        print("Controls:")
        print("  - Pinch:      Zoom In (Ctrl++)")
        print("  - Swipe Left: Previous (←)")
        print("  - Swipe Right: Next (→)")
        print("  - Wave:       Custom Action (F10)")
        print("  - Fist:       Failsafe (No Action)")
        print("━" * 60)
        print("\n⚠ FAILSAFE: Move cursor to top-left corner to abort!")
        print("\nPress 'Q' to quit, 'H' to toggle HUD\n")
        
        self.running = True
        
        # Start vision processing thread
        vision_thread = threading.Thread(target=self.vision_thread, daemon=True)
        vision_thread.start()
        
        try:
            while self.running:
                # Get latest frame and gesture
                with self.frame_lock:
                    if self.latest_frame is None:
                        continue
                    
                    display_frame = self.latest_frame.copy()
                    gesture_result = self.latest_gesture
                
                # Execute gesture action
                if gesture_result and gesture_result['gesture'] != GestureState.NONE:
                    self.controller.execute_action(gesture_result, verbose=True)
                
                # Calculate FPS
                current_time = time.time()
                fps = 1.0 / (current_time - self.last_frame_time) if self.last_frame_time else 0
                self.fps_buffer.append(fps)
                avg_fps = sum(self.fps_buffer) / len(self.fps_buffer)
                self.last_frame_time = current_time
                
                # Draw HUD
                if self.enable_hud:
                    self.draw_hud(display_frame, gesture_result, avg_fps)
                
                # Display
                cv2.imshow('LuminaTouch IR - Gesture Control', display_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q') or key == ord('Q'):
                    print("\n\n⏹ Shutting down...")
                    break
                elif key == ord('h') or key == ord('H'):
                    self.enable_hud = not self.enable_hud
                    print(f"HUD: {'ON' if self.enable_hud else 'OFF'}")
        
        except KeyboardInterrupt:
            print("\n\n⏹ Interrupted by user")
        
        except Exception as e:
            print(f"\n✗ Error: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        print("\nCleaning up resources...")
        self.running = False
        
        if self.cap:
            self.cap.release()
        
        if self.hand_tracker:
            self.hand_tracker.release()
        
        cv2.destroyAllWindows()
        print("✓ Cleanup complete. Goodbye!\n")


def main():
    """Entry point for the application."""
    try:
        # Initialize and run the system
        system = GestureControlSystem(camera_index=0, enable_hud=True)
        system.run()
    
    except RuntimeError as e:
        print(f"\n✗ Error: {e}")
        print("\nTroubleshooting:")
        print("  1. Check if your camera is connected")
        print("  2. Run camera_test.py to verify camera access")
        print("  3. Try a different camera index (0, 1, 2, etc.)\n")
        sys.exit(1)
    
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
