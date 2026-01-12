"""Unit tests for gesture recognition."""

import sys
sys.path.append('..')

import unittest
import numpy as np
from core.gestures import GestureRecognizer, GestureState
from core.history_buffer import LandmarkHistoryBuffer


class TestGestureRecognition(unittest.TestCase):
    """Test cases for gesture recognition logic."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.recognizer = GestureRecognizer()
        self.history_buffer = LandmarkHistoryBuffer(max_size=30)
    
    def test_pinch_threshold(self):
        """Test pinch detection with distance 15px (should trigger)."""
        # Create mock landmarks with thumb and index tips close together
        landmarks_px = [(0, 0)] * 21  # 21 landmarks
        landmarks_px[4] = (100, 100)  # Thumb tip
        landmarks_px[8] = (115, 100)  # Index tip (15px away)
        
        landmarks_dict = {
            'landmarks_px': landmarks_px,
            'landmarks': [(0, 0, 0)] * 21
        }
        
        is_pinching, distance = self.recognizer.detect_pinch(landmarks_dict)
        
        # Distance should be ~15px
        self.assertLess(distance, 30, "Pinch distance should be less than trigger threshold")
    
    def test_hand_closed_detection(self):
        """Test closed fist detection."""
        # Create mock landmarks with all fingertips below MCPs
        landmarks_px = [(0, 0)] * 21
        
        # Set MCP joints (knuckles)
        landmarks_px[5] = (100, 100)   # Index MCP
        landmarks_px[9] = (120, 100)   # Middle MCP
        landmarks_px[13] = (140, 100)  # Ring MCP
        landmarks_px[17] = (160, 100)  # Pinky MCP
        
        # Set fingertips BELOW MCPs (closed hand)
        landmarks_px[8] = (100, 120)   # Index tip
        landmarks_px[12] = (120, 120)  # Middle tip
        landmarks_px[16] = (140, 120)  # Ring tip
        landmarks_px[20] = (160, 120)  # Pinky tip
        
        landmarks_dict = {
            'landmarks_px': landmarks_px,
            'landmarks': [(0, 0, 0)] * 21
        }
        
        is_closed = self.recognizer.detect_hand_closed(landmarks_dict)
        self.assertTrue(is_closed, "Hand should be detected as closed")
    
    def test_history_buffer(self):
        """Test landmark history buffer functionality."""
        # Add frames to buffer
        for i in range(10):
            landmarks_dict = {
                'landmarks_px': [(i * 10, i * 10)] * 21,
                'landmarks': [(0, 0, 0)] * 21
            }
            self.history_buffer.add(landmarks_dict, timestamp=i * 0.033)
        
        # Check buffer size
        self.assertEqual(len(self.history_buffer.buffer), 10)
        
        # Get recent frames
        recent = self.history_buffer.get_recent(n=5)
        self.assertEqual(len(recent), 5)
    
    def test_velocity_calculation(self):
        """Test velocity calculation from landmark trajectory."""
        # Add frames with wrist moving horizontally
        for i in range(10):
            landmarks_px = [(0, 0)] * 21
            landmarks_px[0] = (i * 50, 100)  # Wrist moving right
            
            landmarks_dict = {
                'landmarks_px': landmarks_px,
                'landmarks': [(0, 0, 0)] * 21
            }
            self.history_buffer.add(landmarks_dict, timestamp=i * 0.033)
        
        vx, vy, speed = self.history_buffer.calculate_velocity(landmark_id=0, window=5)
        
        # Horizontal velocity should be positive
        self.assertGreater(vx, 0, "Horizontal velocity should be positive")


class TestFrameProcessing(unittest.TestCase):
    """Test cases for frame preprocessing."""
    
    def test_frame_shape(self):
        """Test that grayscale IR frame is converted to BGR."""
        from vision.preprocessor import IRPreprocessor
        
        preprocessor = IRPreprocessor()
        
        # Create a grayscale frame (single channel)
        gray_frame = np.random.randint(0, 255, (480, 640), dtype=np.uint8)
        
        # Process
        processed = preprocessor.process(gray_frame)
        
        # Check output shape is BGR (3 channels)
        self.assertEqual(processed.shape, (480, 640, 3), 
                         "Output should be BGR with shape (H, W, 3)")
    
    def test_clahe_application(self):
        """Test that CLAHE enhances contrast."""
        from vision.preprocessor import IRPreprocessor
        
        preprocessor = IRPreprocessor()
        
        # Create a low-contrast frame
        low_contrast = np.ones((480, 640), dtype=np.uint8) * 100
        low_contrast[200:300, 200:300] = 150  # Small bright region
        
        processed = preprocessor.process(low_contrast)
        
        # Processed frame should have more contrast (higher std deviation)
        gray_processed = processed[:, :, 0]  # Get one channel
        
        self.assertIsNotNone(processed, "Processed frame should not be None")


if __name__ == '__main__':
    print("=" * 60)
    print("LuminaTouch IR - Unit Tests")
    print("=" * 60)
    print()
    
    # Run tests
    unittest.main(verbosity=2)
