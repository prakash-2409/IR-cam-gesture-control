# 🚀 Quick Start Guide - LuminaTouch IR

## Prerequisites

- **Python 3.9+** installed
- **IR Camera** (or standard webcam for testing)
- **Windows/Linux/macOS**

---

## Installation (5 minutes)

### Step 1: Install Dependencies

```bash
cd "IR cam gesture control"
pip install -r requirements.txt
```

**What gets installed:**
- `opencv-python` - Camera access and image processing
- `mediapipe` - Hand landmark detection
- `pyautogui` - System automation
- `numpy` - Matrix operations

---

## Verification & Testing

### Step 2: Test Your Camera

```bash
python camera_test.py
```

**Expected Output:**
```
✓ Camera opened successfully!
  - Resolution: 640x480
  - FPS: 30
```

**If camera fails:**
- Try different camera indices: `python camera_test.py 1` or `python camera_test.py 2`
- Check camera permissions
- Verify camera is not in use by another application

---

### Step 3: Calibrate Gestures (Optional but Recommended)

```bash
python calibrate.py
```

**Menu Options:**
1. **Calibrate Pinch** - Determines optimal trigger/release distances
2. **Calibrate Swipe** - Measures your natural swipe velocity
3. **Test All Gestures** - Real-time gesture detection preview

**Tip:** Use calibration to tune thresholds for your specific camera and lighting.

---

## Running the Application

### Step 4: Start LuminaTouch IR

```bash
python main.py
```

**On First Run:**
```
===========================
LuminaTouch IR - Touchless Gesture Interface
===========================

[1/5] Initializing IR Camera...
[2/5] Initializing Vision Pipeline...
[3/5] Initializing Gesture Recognizer...
[4/5] Initializing System Controller...
[5/5] Setting up Threading...

✓ Initialization Complete!
```

---

## Using the Gestures

### 🤏 Pinch (Zoom In)
1. Face your hand toward the camera (30-60cm away)
2. Bring thumb and index finger together
3. Hold for 100ms
4. **Action:** Ctrl++ (Zoom In)

### ⬅️ Swipe Left (Previous)
1. Show your hand
2. Move hand quickly to the left
3. Minimum 150px travel distance
4. **Action:** Left Arrow Key

### ➡️ Swipe Right (Next)
1. Show your hand
2. Move hand quickly to the right
3. Minimum 150px travel distance
4. **Action:** Right Arrow Key

### 👋 Wave (Custom Action)
1. Open your hand (fingers extended)
2. Wave side-to-side 3 times
3. Complete within 1.5 seconds
4. **Action:** F10 (customizable)

### ✊ Closed Fist (Failsafe)
1. Make a fist
2. All gestures will stop
3. **Action:** None (safety feature)

---

## Keyboard Controls

| Key | Action |
|-----|--------|
| **Q** | Quit application |
| **H** | Toggle HUD (Heads-Up Display) |
| **Move cursor to top-left corner** | Emergency abort (PyAutoGUI failsafe) |

---

## Customizing Gestures

### Edit Gesture Mappings

Open `mapping.json`:

```json
{
  "pinch_active": {
    "action": "hotkey",
    "keys": ["ctrl", "+"],
    "description": "Zoom In"
  }
}
```

**Change the action:**
```json
{
  "pinch_active": {
    "action": "press",
    "keys": ["volumeup"],
    "description": "Volume Up"
  }
}
```

**Action Types:**
- `press` - Single key: `["space"]`, `["enter"]`, `["volumeup"]`
- `hotkey` - Multiple keys: `["ctrl", "c"]`, `["alt", "tab"]`
- `click` - Mouse click
- `none` - Disable gesture

### Common Key Names

- Arrow keys: `left`, `right`, `up`, `down`
- Media: `volumeup`, `volumedown`, `volumemute`, `playpause`
- Function: `f1`, `f2`, ... `f12`
- Special: `space`, `enter`, `esc`, `tab`

---

## Troubleshooting

### Issue: "No hand detected"
**Solutions:**
- Move hand closer (30-60cm from camera)
- Ensure good lighting or use IR illuminator
- Lower `min_detection_confidence` in `config.py`

### Issue: "Gestures not triggering"
**Solutions:**
- Run `calibrate.py` to test gesture detection
- Check `mapping.json` for correct key names
- Adjust thresholds in `config.py`

### Issue: "Low FPS / Laggy"
**Solutions:**
- Close other camera applications
- Reduce frame size in `config.py` (e.g., 320x240)
- Disable HUD with 'H' key

### Issue: "Actions executing repeatedly"
**Solutions:**
- Increase `action_cooldown` in `config.py` (default 0.5s)
- Hold gesture steady to avoid double-triggering

---

## Advanced Configuration

### Adjust Gesture Thresholds

Edit `config.py`:

```python
GESTURE_CONFIG = {
    'pinch': {
        'trigger_distance': 30,      # Lower = more sensitive
        'release_distance': 50,      # Higher = less flickering
    },
    'swipe': {
        'velocity_threshold': 200,   # Lower = easier swipes
        'min_travel_distance': 150   # Shorter swipes allowed
    },
    'wave': {
        'oscillation_count': 3,      # More waves needed
        'time_window_sec': 1.5       # Time to complete wave
    }
}
```

### Optimize for IR Camera

```python
VISION_CONFIG = {
    'preprocessing': {
        'clahe_clip_limit': 4.0,     # Higher = more contrast
        'median_blur_ksize': 7       # Larger = more smoothing
    }
}
```

---

## Running Unit Tests

```bash
cd tests
python test_gestures.py
```

**Expected Output:**
```
test_frame_shape ... ok
test_hand_closed_detection ... ok
test_history_buffer ... ok
test_pinch_threshold ... ok
test_velocity_calculation ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.234s

OK
```

---

## Performance Tips

1. **Lighting:** Bright, even lighting improves detection
2. **Camera Distance:** 30-60cm is optimal
3. **Hand Orientation:** Palm facing camera works best
4. **Background:** Plain background reduces noise
5. **Camera Quality:** Higher resolution = better accuracy

---

## Next Steps

1. ✅ Test camera with `camera_test.py`
2. ✅ Run calibration with `calibrate.py`
3. ✅ Try default gestures with `main.py`
4. ✅ Customize mappings in `mapping.json`
5. ✅ Fine-tune thresholds in `config.py`
6. ✅ Share feedback and improvements!

---

## Getting Help

- **README.md** - Full documentation
- **TASKS.md** - Development roadmap
- **config.py** - All tunable parameters
- **tests/** - Example usage and validation

---

**Happy Gesture Controlling! 👋**
