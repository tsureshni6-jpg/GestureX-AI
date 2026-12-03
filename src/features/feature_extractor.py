import numpy as np

def extract_features(hand_landmarks):
    """Return 63 normalized x/y/z values from MediaPipe's 21 hand landmarks."""
    points = np.array([[p.x, p.y, p.z] for p in hand_landmarks.landmark], dtype=np.float32)
    # Translate to wrist origin and scale by wrist-to-middle-MCP distance.
    points -= points[0]
    scale = float(np.linalg.norm(points[9, :2]))
    if scale > 1e-6:
        points /= scale
    return points.flatten().tolist()
