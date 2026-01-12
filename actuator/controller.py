"""
System Controller with Safety Features
Executes system-level actions based on gesture recognition
"""

import pyautogui
import json
import os
from core.gestures import GestureState


class SystemController:
    """
    Actuator layer that translates gestures into OS-level actions.
    
    Features:
    - Configurable gesture-to-action mapping
    - Failsafe mechanism (move cursor to top-left corner to abort)
    - Screen bounds safety padding
    - Coordinate smoothing to prevent jitter
    - Action cooldown to prevent spam
    """
    
    def __init__(self, mapping_file='mapping.json', smoothing_factor=0.3):
        """
        Initialize the System Controller.
        
        Args:
            mapping_file (str): Path to gesture mapping configuration
            smoothing_factor (float): Exponential moving average factor (0-1)
        """
        # Enable PyAutoGUI failsafe (move to top-left corner to abort)
        pyautogui.FAILSAFE = True
        
        # Smoothing and safety
        self.smoothing_factor = smoothing_factor
        self.screen_bounds_padding = 20
        
        # State tracking
        self.last_action_time = {}
        self.action_cooldown = 0.5  # 500ms cooldown between same actions
        
        # Smoothed cursor position
        self.smoothed_x = 0
        self.smoothed_y = 0
        
        # Load gesture mappings
        self.mapping_file = mapping_file
        self.load_mappings()
    
    def load_mappings(self):
        """Load gesture-to-action mappings from JSON file."""
        if os.path.exists(self.mapping_file):
            with open(self.mapping_file, 'r') as f:
                self.mappings = json.load(f)
        else:
            # Default mappings
            self.mappings = {
                'pinch_active': {
                    'action': 'hotkey',
                    'keys': ['ctrl', '+'],
                    'description': 'Zoom In'
                },
                'swipe_left': {
                    'action': 'press',
                    'keys': ['left'],
                    'description': 'Previous Slide/Page'
                },
                'swipe_right': {
                    'action': 'press',
                    'keys': ['right'],
                    'description': 'Next Slide/Page'
                },
                'wave_detected': {
                    'action': 'press',
                    'keys': ['f10'],
                    'description': 'Answer Call (Custom Mapping)'
                },
                'hand_closed': {
                    'action': 'none',
                    'keys': [],
                    'description': 'Failsafe - No Action'
                }
            }
            self.save_mappings()
    
    def save_mappings(self):
        """Save current mappings to JSON file."""
        with open(self.mapping_file, 'w') as f:
            json.dump(self.mappings, f, indent=2)
    
    def update_mapping(self, gesture_name, action, keys, description=''):
        """
        Update a gesture mapping.
        
        Args:
            gesture_name (str): Name of the gesture (e.g., 'pinch_active')
            action (str): Action type ('press', 'hotkey', 'click', 'none')
            keys (list): List of keys to execute
            description (str): Human-readable description
        """
        self.mappings[gesture_name] = {
            'action': action,
            'keys': keys,
            'description': description
        }
        self.save_mappings()
    
    def smooth_coordinates(self, x, y):
        """
        Apply exponential moving average to smooth cursor movement.
        
        Args:
            x (int): Raw x coordinate
            y (int): Raw y coordinate
            
        Returns:
            tuple: (smoothed_x, smoothed_y)
        """
        alpha = self.smoothing_factor
        self.smoothed_x = int(alpha * x + (1 - alpha) * self.smoothed_x)
        self.smoothed_y = int(alpha * y + (1 - alpha) * self.smoothed_y)
        
        # Apply screen bounds safety
        screen_width, screen_height = pyautogui.size()
        self.smoothed_x = max(self.screen_bounds_padding, 
                              min(self.smoothed_x, screen_width - self.screen_bounds_padding))
        self.smoothed_y = max(self.screen_bounds_padding,
                              min(self.smoothed_y, screen_height - self.screen_bounds_padding))
        
        return self.smoothed_x, self.smoothed_y
    
    def can_execute(self, action_name):
        """
        Check if action can be executed (cooldown check).
        
        Args:
            action_name (str): Name of the action
            
        Returns:
            bool: True if enough time has passed since last execution
        """
        import time
        current_time = time.time()
        
        if action_name not in self.last_action_time:
            return True
        
        time_since_last = current_time - self.last_action_time[action_name]
        return time_since_last >= self.action_cooldown
    
    def execute_action(self, gesture_result, verbose=True):
        """
        Execute the action mapped to a detected gesture.
        
        Args:
            gesture_result (dict): Result from GestureRecognizer.recognize_gesture()
            verbose (bool): Whether to print action execution
            
        Returns:
            bool: True if action was executed
        """
        gesture_state = gesture_result['gesture']
        
        # Convert GestureState enum to string key
        gesture_name = gesture_state.value
        
        # Check if gesture has a mapping
        if gesture_name not in self.mappings:
            return False
        
        mapping = self.mappings[gesture_name]
        action_type = mapping['action']
        
        # Check cooldown
        if not self.can_execute(gesture_name):
            return False
        
        # Execute action based on type
        try:
            if action_type == 'press':
                pyautogui.press(mapping['keys'])
                if verbose:
                    print(f"✓ Executed: {mapping['description']} - Press {mapping['keys']}")
            
            elif action_type == 'hotkey':
                pyautogui.hotkey(*mapping['keys'])
                if verbose:
                    print(f"✓ Executed: {mapping['description']} - Hotkey {'+'.join(mapping['keys'])}")
            
            elif action_type == 'click':
                pyautogui.click()
                if verbose:
                    print(f"✓ Executed: {mapping['description']} - Mouse Click")
            
            elif action_type == 'none':
                if verbose:
                    print(f"⚠ Failsafe Gesture Detected: {mapping['description']}")
                return False
            
            # Update last action time
            import time
            self.last_action_time[gesture_name] = time.time()
            return True
        
        except Exception as e:
            print(f"✗ Error executing action for {gesture_name}: {e}")
            return False
    
    def move_cursor(self, wrist_position, frame_width, frame_height):
        """
        Move the cursor based on wrist position (optional cursor control).
        
        Args:
            wrist_position (tuple): (x, y) pixel coordinates of wrist
            frame_width (int): Width of the camera frame
            frame_height (int): Height of the camera frame
        """
        screen_width, screen_height = pyautogui.size()
        
        # Map frame coordinates to screen coordinates
        cursor_x = int((wrist_position[0] / frame_width) * screen_width)
        cursor_y = int((wrist_position[1] / frame_height) * screen_height)
        
        # Apply smoothing
        smooth_x, smooth_y = self.smooth_coordinates(cursor_x, cursor_y)
        
        # Move cursor
        pyautogui.moveTo(smooth_x, smooth_y, duration=0.05)
