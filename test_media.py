import ctypes
import time

VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_KEYUP = 0x0002

user32 = ctypes.windll.user32

print("Sending Play/Pause command...")

user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 0, 0)

time.sleep(0.1)

user32.keybd_event(
    VK_MEDIA_PLAY_PAUSE,
    0,
    KEYEVENTF_KEYUP,
    0
)

print("Play/Pause command completed!")