"""Configuration file for gesture thresholds and system parameters."""

# Gesture Detection Thresholds
GESTURE_CONFIG = {
    'pinch': {
        'trigger_distance': 30,         # Pixels - distance to trigger pinch
        'release_distance': 50,         # Pixels - distance to release pinch
        'min_duration_ms': 100          # Milliseconds - debounce time
    },
    'swipe': {
        'velocity_threshold': 200,      # Pixels/second - minimum swipe speed
        'min_travel_distance': 150      # Pixels - minimum swipe distance
    },
    'wave': {
        'oscillation_count': 3,         # Number of direction changes
        'time_window_sec': 1.5,         # Time window to count oscillations
        'threshold_px': 20              # Minimum movement to count as oscillation
    }
}

# Vision Processing Parameters
VISION_CONFIG = {
    'camera': {
        'index': 0,                     # Camera device index
        'width': 640,                   # Frame width
        'height': 480,                  # Frame height
        'fps': 30                       # Target FPS
    },
    'preprocessing': {
        'clahe_clip_limit': 3.0,        # CLAHE contrast limit (1.0-5.0)
        'clahe_grid_size': (8, 8),      # CLAHE tile grid size
        'median_blur_ksize': 5          # Median blur kernel size (odd)
    },
    'mediapipe': {
        'min_detection_confidence': 0.7,  # Detection threshold (0.0-1.0)
        'min_tracking_confidence': 0.5,   # Tracking threshold (0.0-1.0)
        'max_num_hands': 1                # Maximum hands to track
    }
}

# System Control Parameters
CONTROL_CONFIG = {
    'smoothing_factor': 0.3,            # EMA smoothing (0.0-1.0)
    'screen_bounds_padding': 20,        # Safety padding in pixels
    'action_cooldown': 0.5,             # Seconds between same actions
    'enable_hud': True                  # Show HUD overlay
}

# History Buffer Settings
BUFFER_CONFIG = {
    'max_size': 30,                     # Maximum frames to store (1 sec @ 30fps)
    'velocity_window': 10,              # Frames for velocity calculation
    'oscillation_window': 45            # Frames for wave detection (1.5s @ 30fps)
}

# Advanced IR Optimization (Experimental)
IR_ADVANCED = {
    'enable_gamma_correction': False,   # Apply gamma correction
    'gamma_value': 1.2,                 # Gamma correction value
    'enable_bilateral_filter': False,   # Use bilateral filter instead of median
    'bilateral_d': 9,                   # Bilateral filter diameter
    'bilateral_sigma_color': 75,        # Bilateral color sigma
    'bilateral_sigma_space': 75         # Bilateral spatial sigma
}
