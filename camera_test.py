"""
Camera Test Utility
Verifies IR camera access and displays raw feed
"""

import cv2
import sys


def test_camera(camera_index=0):
    """
    Test camera access and display feed.
    
    Args:
        camera_index (int): Camera device index to test
    """
    print("=" * 60)
    print("LuminaTouch IR - Camera Test Utility")
    print("=" * 60)
    print(f"\nTesting camera index: {camera_index}")
    
    # Try to open camera
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"✗ Failed to open camera {camera_index}")
        print("\nAvailable options:")
        print("  - Try different indices: 0, 1, 2, etc.")
        print("  - Check if camera is connected")
        print("  - Verify camera permissions")
        return False
    
    # Get camera properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    
    print(f"\n✓ Camera opened successfully!")
    print(f"  - Resolution: {width}x{height}")
    print(f"  - FPS: {fps}")
    print(f"\nPress 'Q' to quit, 'S' to save snapshot\n")
    
    frame_count = 0
    
    try:
        while True:
            ret, frame = cap.read()
            
            if not ret:
                print("✗ Failed to read frame")
                break
            
            frame_count += 1
            
            # Add info overlay
            cv2.putText(frame, f"Camera {camera_index} - Frame: {frame_count}", 
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(frame, "Press 'Q' to quit | 'S' to save snapshot", 
                        (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 
                        0.5, (255, 255, 255), 1)
            
            # Display
            cv2.imshow(f'Camera Test - Index {camera_index}', frame)
            
            # Handle input
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q') or key == ord('Q'):
                break
            elif key == ord('s') or key == ord('S'):
                filename = f"camera_snapshot_{camera_index}.png"
                cv2.imwrite(filename, frame)
                print(f"✓ Saved snapshot: {filename}")
    
    except KeyboardInterrupt:
        print("\n⏹ Interrupted by user")
    
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print(f"\n✓ Camera test complete. Total frames: {frame_count}\n")
    
    return True


def scan_cameras(max_index=5):
    """
    Scan for available cameras.
    
    Args:
        max_index (int): Maximum camera index to check
    """
    print("=" * 60)
    print("Scanning for available cameras...")
    print("=" * 60)
    
    available_cameras = []
    
    for i in range(max_index):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            available_cameras.append(i)
            cap.release()
    
    if available_cameras:
        print(f"\n✓ Found {len(available_cameras)} camera(s): {available_cameras}")
        return available_cameras
    else:
        print("\n✗ No cameras found")
        return []


def main():
    """Entry point for camera test."""
    if len(sys.argv) > 1:
        try:
            camera_index = int(sys.argv[1])
            test_camera(camera_index)
        except ValueError:
            print("Usage: python camera_test.py [camera_index]")
            print("Example: python camera_test.py 0")
    else:
        # Scan for cameras first
        cameras = scan_cameras(max_index=5)
        
        if cameras:
            # Test the first available camera
            print(f"\nTesting camera {cameras[0]}...\n")
            test_camera(cameras[0])
        else:
            print("\nNo cameras available to test.")


if __name__ == "__main__":
    main()
