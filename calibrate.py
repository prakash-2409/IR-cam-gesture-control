"""
Gesture Calibration Utility
Interactive tool to test and calibrate gesture thresholds
"""

import cv2
import time
from vision.engine import HandTracker
from vision.preprocessor import IRPreprocessor
from core.gestures import GestureRecognizer
from core.history_buffer import LandmarkHistoryBuffer


class GestureCalibrator:
    """Interactive calibration tool for gesture thresholds."""
    
    def __init__(self):
        """Initialize calibration components."""
        print("=" * 60)
        print("LuminaTouch IR - Gesture Calibration Tool")
        print("=" * 60)
        print("\nInitializing components...")
        
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        self.preprocessor = IRPreprocessor()
        self.hand_tracker = HandTracker()
        self.gesture_recognizer = GestureRecognizer()
        self.history_buffer = LandmarkHistoryBuffer(max_size=30)
        
        # Calibration data
        self.pinch_distances = []
        self.swipe_velocities = []
        
        print("✓ Ready for calibration!\n")
    
    def calibrate_pinch(self):
        """Calibrate pinch gesture thresholds."""
        print("\n" + "=" * 60)
        print("PINCH CALIBRATION")
        print("=" * 60)
        print("Instructions:")
        print("1. Bring thumb and index finger together (pinch)")
        print("2. Separate them (release)")
        print("3. Repeat 5 times")
        print("4. Press 'Q' when done\n")
        
        min_distance = float('inf')
        max_distance = 0
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            processed = self.preprocessor.process(frame)
            annotated, landmarks_list = self.hand_tracker.find_hands(processed, draw=True)
            
            if landmarks_list:
                landmarks = landmarks_list[0]
                thumb_tip = landmarks['landmarks_px'][4]
                index_tip = landmarks['landmarks_px'][8]
                
                # Calculate distance
                import numpy as np
                distance = np.linalg.norm(np.array(thumb_tip) - np.array(index_tip))
                
                min_distance = min(min_distance, distance)
                max_distance = max(max_distance, distance)
                
                # Display distance
                cv2.putText(annotated, f"Distance: {distance:.1f}px", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(annotated, f"Min: {min_distance:.1f} | Max: {max_distance:.1f}", 
                            (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                
                # Draw line between thumb and index
                cv2.line(annotated, thumb_tip, index_tip, (0, 255, 255), 2)
            
            cv2.imshow('Pinch Calibration', annotated)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        # Recommend thresholds
        if min_distance != float('inf'):
            trigger = min_distance * 1.2  # 20% above minimum
            release = max_distance * 0.8  # 20% below maximum
            
            print(f"\n✓ Calibration Results:")
            print(f"  Minimum Distance: {min_distance:.1f}px")
            print(f"  Maximum Distance: {max_distance:.1f}px")
            print(f"\n📝 Recommended Settings:")
            print(f"  trigger_distance: {int(trigger)}")
            print(f"  release_distance: {int(release)}")
        else:
            print("\n✗ No hand detected during calibration")
        
        cv2.destroyWindow('Pinch Calibration')
    
    def calibrate_swipe(self):
        """Calibrate swipe gesture thresholds."""
        print("\n" + "=" * 60)
        print("SWIPE CALIBRATION")
        print("=" * 60)
        print("Instructions:")
        print("1. Show your hand to the camera")
        print("2. Swipe left and right naturally")
        print("3. Repeat swipes at different speeds")
        print("4. Press 'Q' when done\n")
        
        velocities = []
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            processed = self.preprocessor.process(frame)
            annotated, landmarks_list = self.hand_tracker.find_hands(processed, draw=True)
            
            if landmarks_list:
                current_time = time.time()
                self.history_buffer.add(landmarks_list[0], current_time)
                
                # Calculate velocity
                vx, vy, speed = self.history_buffer.calculate_velocity(0, window=10)
                velocities.append(abs(vx))
                
                # Display velocity
                cv2.putText(annotated, f"Horizontal Velocity: {abs(vx):.1f} px/s", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                if abs(vx) > 100:
                    direction = "RIGHT" if vx > 0 else "LEFT"
                    cv2.putText(annotated, f"Direction: {direction}", (10, 60),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            
            cv2.imshow('Swipe Calibration', annotated)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        # Recommend threshold
        if velocities:
            import numpy as np
            velocities = np.array(velocities)
            avg_velocity = np.mean(velocities[velocities > 50])  # Ignore near-zero velocities
            
            threshold = avg_velocity * 0.6  # 60% of average swipe speed
            
            print(f"\n✓ Calibration Results:")
            print(f"  Average Swipe Velocity: {avg_velocity:.1f} px/s")
            print(f"\n📝 Recommended Setting:")
            print(f"  velocity_threshold: {int(threshold)}")
        else:
            print("\n✗ No swipes detected during calibration")
        
        cv2.destroyWindow('Swipe Calibration')
    
    def test_gestures(self):
        """Test all gestures in real-time."""
        print("\n" + "=" * 60)
        print("GESTURE TESTING")
        print("=" * 60)
        print("Try all gestures and observe detection")
        print("Press 'Q' to quit\n")
        
        while True:
            ret, frame = self.cap.read()
            if not ret:
                break
            
            processed = self.preprocessor.process(frame)
            annotated, landmarks_list = self.hand_tracker.find_hands(processed, draw=True)
            
            gesture_text = "None"
            confidence = 0.0
            
            if landmarks_list:
                current_time = time.time()
                self.history_buffer.add(landmarks_list[0], current_time)
                
                # Recognize gesture
                result = self.gesture_recognizer.recognize_gesture(
                    landmarks_list[0],
                    self.history_buffer
                )
                
                gesture_text = result['gesture'].value.replace('_', ' ').title()
                confidence = result['confidence']
            
            # Display gesture
            color = (0, 255, 0) if confidence > 0.7 else (0, 255, 255)
            cv2.putText(annotated, f"Gesture: {gesture_text}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            cv2.putText(annotated, f"Confidence: {confidence*100:.0f}%", (10, 70),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            cv2.imshow('Gesture Testing', annotated)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cv2.destroyWindow('Gesture Testing')
    
    def run(self):
        """Run the calibration tool."""
        while True:
            print("\n" + "=" * 60)
            print("MAIN MENU")
            print("=" * 60)
            print("1. Calibrate Pinch Gesture")
            print("2. Calibrate Swipe Gesture")
            print("3. Test All Gestures")
            print("4. Exit")
            print()
            
            choice = input("Enter choice (1-4): ").strip()
            
            if choice == '1':
                self.calibrate_pinch()
            elif choice == '2':
                self.calibrate_swipe()
            elif choice == '3':
                self.test_gestures()
            elif choice == '4':
                print("\n👋 Goodbye!")
                break
            else:
                print("✗ Invalid choice. Try again.")
        
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources."""
        self.cap.release()
        self.hand_tracker.release()
        cv2.destroyAllWindows()


def main():
    """Entry point for calibration tool."""
    try:
        calibrator = GestureCalibrator()
        calibrator.run()
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
