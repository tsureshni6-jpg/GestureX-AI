import ctypes
import platform
import time
from pathlib import Path

import pyautogui


# ==========================================
# GESTUREX AI - COMMAND MANAGER
# ==========================================

class CommandManager:

    def __init__(self):

        # Safety settings
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.01

        # Control status
        self.enabled = False
        self.mode = "DISABLED"
        self.status = "Controls Disabled"

        # Gesture tracking
        self.last_triggered_gesture = None
        self.last_action_time = 0
        self.last_action = "No action"

        # Mouse settings
        self.mouse_smoothing = 0.30
        self.previous_mouse_x = None
        self.previous_mouse_y = None

        # Action timing
        self.action_cooldown = 0.5
        self.volume_cooldown = 1.0

        # Screenshot folder
        self.project_root = Path(__file__).resolve().parents[2]
        self.screenshot_folder = self.project_root / "screenshots"

        self.screenshot_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        print("GestureX AI Command Manager Initialized")
        print("Screenshot folder:", self.screenshot_folder)

    # ======================================
    # ENABLE CONTROLS
    # ======================================

    def enable(self):

        self.enabled = True
        self.mode = "LIMITED CONTROL MODE"
        self.status = "Controls Enabled"

        self.last_triggered_gesture = None
        self.last_action_time = 0

        print("Gesture controls enabled")

        return True

    # ======================================
    # DISABLE CONTROLS
    # ======================================

    def disable(self):

        self.enabled = False
        self.mode = "DISABLED"
        self.status = "Controls Disabled"

        self.last_triggered_gesture = None
        self.last_action_time = 0

        print("Gesture controls disabled")

        return True

    # ======================================
    # EMERGENCY STOP
    # ======================================

    def emergency_stop(self):

        self.disable()

        self.last_action = "Emergency Stop Activated"

        print("EMERGENCY STOP ACTIVATED")

        return True

    # ======================================
    # WINDOWS KEY FUNCTION
    # ======================================

    def send_windows_key(self, key_code):

        if platform.system() != "Windows":
            print("Windows key controls are not supported")
            return False

        try:

            user32 = ctypes.windll.user32

            # Key down
            user32.keybd_event(
                key_code,
                0,
                0,
                0
            )

            time.sleep(0.05)

            # Key up
            user32.keybd_event(
                key_code,
                0,
                2,
                0
            )

            return True

        except Exception as error:

            print("Keyboard Error:", error)

            return False

    # ======================================
    # PLAY / PAUSE
    # ======================================

    def play_pause(self):

        success = self.send_windows_key(0xB3)

        if success:

            self.last_action = "Media Play / Pause"

            print("Media Play / Pause")

        return success

    # ======================================
    # VOLUME UP
    # ======================================

    def volume_up(self):

        success = self.send_windows_key(0xAF)

        if success:

            self.last_action = "Volume Up"

            print("Volume Up")

        return success

    # ======================================
    # VOLUME DOWN
    # ======================================

    def volume_down(self):

        success = self.send_windows_key(0xAE)

        if success:

            self.last_action = "Volume Down"

            print("Volume Down")

        return success

    # ======================================
    # MOUSE MOVEMENT
    # ======================================

    def move_mouse(self, hand_position):

        if hand_position is None:
            return False

        try:

            normalized_x, normalized_y = hand_position

            screen_width, screen_height = pyautogui.size()

            target_x = int(normalized_x * screen_width)
            target_y = int(normalized_y * screen_height)

            # Keep cursor inside screen boundaries
            target_x = max(
                5,
                min(target_x, screen_width - 5)
            )

            target_y = max(
                5,
                min(target_y, screen_height - 5)
            )

            # Initialize previous position
            if self.previous_mouse_x is None:

                self.previous_mouse_x = target_x
                self.previous_mouse_y = target_y

            # Smooth movement
            smooth_x = int(
                self.previous_mouse_x
                + self.mouse_smoothing
                * (target_x - self.previous_mouse_x)
            )

            smooth_y = int(
                self.previous_mouse_y
                + self.mouse_smoothing
                * (target_y - self.previous_mouse_y)
            )

            pyautogui.moveTo(
                smooth_x,
                smooth_y,
                duration=0
            )

            self.previous_mouse_x = smooth_x
            self.previous_mouse_y = smooth_y

            self.last_action = "Mouse Movement"

            return True

        except Exception as error:

            print("Mouse Movement Error:", error)

            return False

    # ======================================
    # LEFT CLICK
    # ======================================

    def left_click(self):

        try:

            pyautogui.click(button="left")

            self.last_action = "Left Click"

            print("Left Click Executed")

            return True

        except Exception as error:

            print("Click Error:", error)

            return False

    # ======================================
    # SCREENSHOT
    # ======================================

    def take_screenshot(self):

        print("SCREENSHOT FUNCTION CALLED")

        try:

            # Ensure screenshot folder exists
            self.screenshot_folder.mkdir(
                parents=True,
                exist_ok=True
            )

            timestamp = time.strftime(
                "%Y%m%d_%H%M%S"
            )

            filename = f"GestureX_{timestamp}.png"

            filepath = self.screenshot_folder / filename

            # Capture screenshot
            screenshot = pyautogui.screenshot()

            # Save screenshot
            screenshot.save(str(filepath))

            self.last_action = "Screenshot Captured"
            self.status = "Action Executed"

            print("Screenshot Saved:", filepath)

            return True

        except Exception as error:

            self.status = "Screenshot Failed"

            print("Screenshot Error:", repr(error))

            return False

    # ======================================
    # NEXT SLIDE
    # ======================================

    def next_slide(self):

        success = self.send_windows_key(0x27)

        if success:

            self.last_action = "Next Slide"

            print("Next Slide")

        return success

    # ======================================
    # GESTURE NORMALIZATION
    # ======================================

    def normalize_gesture(self, gesture):

        if gesture is None:
            return ""

        gesture = str(gesture).strip().lower()

        gesture = gesture.replace(" ", "_")
        gesture = gesture.replace("-", "_")

        aliases = {

            "index_finger": "index",
            "index_finger_up": "index",

            "closed_fist": "fist",
            "fist_closed": "fist",

            "open_hand": "open_palm",

            "two_finger": "two_fingers",
            "two_finger_up": "two_fingers",
            "two_fingers_up": "two_fingers",

            "three_finger": "three_fingers",
            "three_finger_up": "three_fingers"

        }

        return aliases.get(gesture, gesture)

 
    # ======================================
    # MAIN GESTURE PROCESSING
    # ======================================

    def process_gesture(
        self,
        gesture,
        confidence,
        hand_position=None
    ):

        if gesture is None:
            return False

        gesture = self.normalize_gesture(gesture)

        print(
            f"[GESTURE DEBUG] Gesture: {gesture} | "
            f"Confidence: {confidence} | "
            f"Enabled: {self.enabled}"
        )

        try:
            confidence = float(confidence)

        except (TypeError, ValueError):
            print("Invalid confidence value:", confidence)
            return False

        # Confidence validation
        if confidence < 70:
            self.status = "Confidence Too Low"
            return False

        # Emergency stop
        if gesture == "fist":
            if self.enabled:
                self.emergency_stop()
            return False

        # Check whether controls are enabled
        if not self.enabled:
            self.status = "Controls Disabled"
            return False

        current_time = time.time()
   

        # ==================================
        # MOUSE MOVEMENT
        # ==================================

        if gesture == "index":

            self.last_triggered_gesture = gesture

            success = self.move_mouse(hand_position)

            if success:
                self.status = "Action Executed"

            return success

        # ==================================
        # VOLUME CONTROL
        # ==================================

        if gesture in ("thumbs_up", "thumbs_down"):

            if current_time - self.last_action_time < self.volume_cooldown:
                return False

            if gesture == "thumbs_up":

                success = self.volume_up()

            else:

                success = self.volume_down()

            if success:

                self.last_triggered_gesture = gesture
                self.last_action_time = current_time
                self.status = "Action Executed"

            return success

        # ==================================
        # ONE-TIME ACTIONS
        # ==================================
        print("LAST TRIGGERED GESTURE:", self.last_triggered_gesture)
        if gesture == self.last_triggered_gesture:
            return False

        if current_time - self.last_action_time < self.action_cooldown:
            return False

        print("GESTURE ACTION REQUEST:", gesture)

        success = False

        if gesture == "open_palm":

            success = self.play_pause()

        elif gesture == "pinch":

            success = self.left_click()

        elif gesture == "two_fingers":

            print("TWO FINGERS DETECTED - EXECUTING SCREENSHOT")

            success = self.take_screenshot()

            print("SCREENSHOT EXECUTION RESULT:", success)

        elif gesture == "three_fingers":

            success = self.next_slide()

        else:

            self.status = "Unknown Gesture"

            print("Unknown Gesture:", gesture)

            return False

        if success:

            self.last_triggered_gesture = gesture
            self.last_action_time = current_time
            self.status = "Action Executed"

        else:

            self.status = "Action Failed"

        return success