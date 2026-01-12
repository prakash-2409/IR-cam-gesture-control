"""
Landmark History Buffer
Maintains a circular buffer to track landmark positions over time for gesture detection
"""

from collections import deque
import numpy as np


class LandmarkHistoryBuffer:
    """
    Circular buffer to store landmark history for temporal gesture analysis.
    
    Used for tracking velocity, distance changes, and oscillations over time.
    """
    
    def __init__(self, max_size=30):
        """
        Initialize the history buffer.
        
        Args:
            max_size (int): Maximum number of frames to store (default 30 = 1 sec at 30fps)
        """
        self.max_size = max_size
        self.buffer = deque(maxlen=max_size)
        self.timestamps = deque(maxlen=max_size)
    
    def add(self, landmarks_dict, timestamp):
        """
        Add a new landmark frame to the buffer.
        
        Args:
            landmarks_dict (dict): Landmark data from HandTracker
            timestamp (float): Current timestamp in seconds
        """
        self.buffer.append(landmarks_dict)
        self.timestamps.append(timestamp)
    
    def get_recent(self, n=10):
        """
        Get the most recent n landmark frames.
        
        Args:
            n (int): Number of recent frames to retrieve
            
        Returns:
            list: List of recent landmark dictionaries
        """
        if len(self.buffer) < n:
            return list(self.buffer)
        return list(self.buffer)[-n:]
    
    def get_landmark_trajectory(self, landmark_id, n=10, use_pixels=True):
        """
        Get the trajectory of a specific landmark over the last n frames.
        
        Args:
            landmark_id (int): Landmark index (0-20)
            n (int): Number of frames to look back
            use_pixels (bool): If True, returns pixel coords; else normalized
            
        Returns:
            np.ndarray: Array of shape (n, 2) containing (x, y) positions
        """
        recent_frames = self.get_recent(n)
        trajectory = []
        
        key = 'landmarks_px' if use_pixels else 'landmarks'
        
        for frame in recent_frames:
            if frame and key in frame:
                if 0 <= landmark_id < len(frame[key]):
                    pos = frame[key][landmark_id]
                    trajectory.append(pos[:2])  # Only x, y (ignore z)
        
        return np.array(trajectory) if trajectory else np.array([])
    
    def calculate_velocity(self, landmark_id, window=5):
        """
        Calculate the velocity of a landmark over a time window.
        
        Args:
            landmark_id (int): Landmark index
            window (int): Number of frames to calculate velocity over
            
        Returns:
            tuple: (vx, vy, speed) where speed is the magnitude
        """
        trajectory = self.get_landmark_trajectory(landmark_id, n=window, use_pixels=True)
        
        if len(trajectory) < 2:
            return 0.0, 0.0, 0.0
        
        # Calculate displacement
        displacement = trajectory[-1] - trajectory[0]
        
        # Calculate time delta
        if len(self.timestamps) >= window:
            dt = self.timestamps[-1] - self.timestamps[-window]
        else:
            dt = 0.001  # Avoid division by zero
        
        if dt == 0:
            return 0.0, 0.0, 0.0
        
        vx = displacement[0] / dt
        vy = displacement[1] / dt
        speed = np.linalg.norm(displacement) / dt
        
        return vx, vy, speed
    
    def get_oscillation_count(self, landmark_id, axis='x', threshold=20, window=15):
        """
        Count the number of oscillations (direction changes) in a landmark's movement.
        
        Args:
            landmark_id (int): Landmark index
            axis (str): 'x' or 'y'
            threshold (int): Minimum movement in pixels to count as oscillation
            window (int): Number of frames to analyze
            
        Returns:
            int: Number of oscillations detected
        """
        trajectory = self.get_landmark_trajectory(landmark_id, n=window, use_pixels=True)
        
        if len(trajectory) < 3:
            return 0
        
        axis_idx = 0 if axis == 'x' else 1
        positions = trajectory[:, axis_idx]
        
        # Find peaks and valleys
        direction_changes = 0
        prev_direction = 0
        
        for i in range(1, len(positions)):
            delta = positions[i] - positions[i-1]
            
            # Only count significant movements
            if abs(delta) > threshold:
                current_direction = 1 if delta > 0 else -1
                
                if prev_direction != 0 and current_direction != prev_direction:
                    direction_changes += 1
                
                prev_direction = current_direction
        
        return direction_changes
    
    def clear(self):
        """Clear the buffer."""
        self.buffer.clear()
        self.timestamps.clear()
    
    def is_empty(self):
        """Check if buffer is empty."""
        return len(self.buffer) == 0
    
    def is_full(self):
        """Check if buffer is at max capacity."""
        return len(self.buffer) == self.max_size
