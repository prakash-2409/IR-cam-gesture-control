"""
IR Frame Preprocessor Module
Handles CLAHE enhancement and noise reduction optimized for IR cameras
"""

import cv2
import numpy as np


class IRPreprocessor:
    """
    Preprocessor optimized for Infrared (IR) camera frames.
    
    Applies:
    - Contrast Limited Adaptive Histogram Equalization (CLAHE)
    - Median Blur for noise reduction
    - Grayscale to BGR conversion for MediaPipe compatibility
    """
    
    def __init__(self, clip_limit=3.0, tile_grid_size=(8, 8), blur_ksize=5):
        """
        Initialize the IR Preprocessor.
        
        Args:
            clip_limit (float): Threshold for contrast limiting in CLAHE (default 3.0 for IR)
            tile_grid_size (tuple): Grid size for CLAHE (default (8,8))
            blur_ksize (int): Kernel size for median blur (must be odd, default 5)
        """
        self.clip_limit = clip_limit
        self.tile_grid_size = tile_grid_size
        self.blur_ksize = blur_ksize
        
        # Create CLAHE object
        self.clahe = cv2.createCLAHE(
            clipLimit=self.clip_limit, 
            tileGridSize=self.tile_grid_size
        )
    
    def process(self, frame):
        """
        Process a single frame with IR optimizations.
        
        Args:
            frame (np.ndarray): Input frame (can be BGR or Grayscale)
            
        Returns:
            np.ndarray: Processed BGR frame ready for MediaPipe
        """
        # Handle both BGR and Grayscale inputs
        if len(frame.shape) == 3:
            # Convert BGR to Grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame
        
        # Step 1: Apply CLAHE for contrast enhancement
        enhanced = self.clahe.apply(gray)
        
        # Step 2: Apply Median Blur to reduce salt-and-pepper noise from IR sensor
        denoised = cv2.medianBlur(enhanced, self.blur_ksize)
        
        # Step 3: Convert back to BGR (MediaPipe requires 3-channel input)
        processed_bgr = cv2.cvtColor(denoised, cv2.COLOR_GRAY2BGR)
        
        return processed_bgr
    
    def update_params(self, clip_limit=None, tile_grid_size=None, blur_ksize=None):
        """
        Dynamically update preprocessing parameters.
        
        Args:
            clip_limit (float, optional): New clip limit for CLAHE
            tile_grid_size (tuple, optional): New grid size
            blur_ksize (int, optional): New kernel size for median blur
        """
        if clip_limit is not None:
            self.clip_limit = clip_limit
            self.clahe = cv2.createCLAHE(
                clipLimit=self.clip_limit,
                tileGridSize=self.tile_grid_size
            )
        
        if tile_grid_size is not None:
            self.tile_grid_size = tile_grid_size
            self.clahe = cv2.createCLAHE(
                clipLimit=self.clip_limit,
                tileGridSize=self.tile_grid_size
            )
        
        if blur_ksize is not None and blur_ksize % 2 == 1:
            self.blur_ksize = blur_ksize
