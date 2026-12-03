import ctypes
import time

# Windows volume-up key
VK_VOLUME_UP = 0xAF
KEYEVENTF_KEYUP = 0x0002

print("Increasing laptop volume by one step...")

ctypes.windll.user32.keybd_event(
    VK_VOLUME_UP, 0, 0, 0
)

time.sleep(0.1)

ctypes.windll.user32.keybd_event(
    VK_VOLUME_UP, 0, KEYEVENTF_KEYUP, 0
)

print("Volume-up test completed!")