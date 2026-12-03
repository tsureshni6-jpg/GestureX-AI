from flask import Flask, jsonify, request, Response, render_template
from flask_cors import CORS
from pathlib import Path
import threading
import time

import cv2
import joblib
import numpy as np

from src.detection.hand_detector import HandDetector
from src.features.feature_extractor import extract_features
from src.dataset.collector import DatasetCollector
from src.training.train_model import train_model
from src.control.command_manager import CommandManager
from src.database.db_manager import Database


# ==========================================
# 1. APPLICATION CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

CORS(
    app,
    origins=[
        "http://127.0.0.1:5000",
        "http://localhost:5000"
    ]
)


# ==========================================
# 2. INITIALIZE COMPONENTS
# ==========================================

detector = HandDetector()

collector = DatasetCollector(
    ROOT / "data" / "raw" / "gestures.csv"
)

db = Database(
    ROOT / "instance" / "gesturex.db"
)

commands = CommandManager()

camera_lock = threading.Lock()

camera = None
camera_running = False

latest = {
    "gesture": "Waiting",
    "confidence": 0.0,
    "hand_detected": False,
    "landmarks": 0,
    "control_action": "No action",
    "control_status": "waiting",
    "control_mode": commands.mode,
    "executed": False
}

model = None

model_path = ROOT / "models" / "gesture_model.joblib"

HISTORY_CONFIDENCE_THRESHOLD = 70.0

last_saved_gesture = None


# ==========================================
# 3. LOAD TRAINED MODEL
# ==========================================

if model_path.exists():

    try:
        model = joblib.load(model_path)
        print("GestureX AI model loaded successfully.")

    except Exception as e:
        model = None
        print("Model loading failed:", e)

else:
    print("No trained model found. Train a model first.")


# ==========================================
# 4. GESTURE ACTION MAPPING
# ==========================================

GESTURE_ACTIONS = {

    "open_palm": "Play/Pause Video",
    "Open Palm": "Play/Pause Video",

    "fist": "Stop Gesture Commands",
    "Closed Fist": "Stop Gesture Commands",

    "thumbs_up": "Volume Up",
    "Thumbs Up": "Volume Up",

    "thumbs_down": "Volume Down",
    "Thumbs Down": "Volume Down",

    "index": "Mouse Movement",
    "Index Finger": "Mouse Movement",

    "pinch": "Left Click Preview",
    "Pinch": "Left Click Preview",

    "two_fingers": "Screenshot Preview",
    "Two Fingers": "Screenshot Preview",

    "three_fingers": "Next Slide Preview",
    "Three Fingers": "Next Slide Preview"
}


def get_gesture_action(gesture):

    return GESTURE_ACTIONS.get(
        gesture,
        f"{gesture} - Preview"
    )


# ==========================================
# 5. CAMERA MANAGEMENT
# ==========================================

def get_camera():

    global camera

    with camera_lock:

        if camera is None or not camera.isOpened():

            camera = cv2.VideoCapture(0)

            camera.set(
                cv2.CAP_PROP_FRAME_WIDTH,
                640
            )

            camera.set(
                cv2.CAP_PROP_FRAME_HEIGHT,
                480
            )

            camera.set(
                cv2.CAP_PROP_BUFFERSIZE,
                1
            )

        return camera


# ==========================================
# 6. SAVE GESTURE HISTORY
# ==========================================

def save_gesture_history(gesture, confidence):

    action = get_gesture_action(gesture)

    try:

        db.add(
            gesture,
            float(confidence),
            action,
            "recognition"
        )

        app.logger.info(
            f"History saved: {gesture} ({confidence:.1f}%)"
        )

        return True

    except Exception:

        app.logger.exception(
            "Could not save gesture history"
        )

        return False


# ==========================================
# 7. LIVE CAMERA PROCESSING
# ==========================================

def camera_frames():

    global camera_running
    global latest
    global model
    global camera
    global last_saved_gesture

    cap = get_camera()

    if cap is None or not cap.isOpened():

        app.logger.error("Webcam could not be opened.")
        camera_running = False
        return

    camera_running = True

    try:

        while camera_running:

            # Read webcam frame
            ok, frame = cap.read()

            if not ok:

                app.logger.warning(
                    "Could not read webcam frame."
                )

                time.sleep(0.05)
                continue

            # Mirror webcam image
            frame = cv2.flip(frame, 1)

            # Detect hand
            result = detector.process(frame)

            if result and result.multi_hand_landmarks:

                hand = result.multi_hand_landmarks[0]

                # Extract ML features
                features = extract_features(hand)

                detector.draw(frame, hand)

                gesture = "Detected - model not trained"
                confidence = 0.0

                control_result = {
                    "status": "waiting",
                    "action": "No action",
                    "executed": False
                }

                # ==================================
                # ML PREDICTION
                # ==================================

                if model is not None:

                    try:

                        probabilities = model.predict_proba(
                            [features]
                        )[0]

                        index = int(
                            np.argmax(probabilities)
                        )

                        gesture = str(
                            model.classes_[index]
                        )

                        confidence = (
                            float(probabilities[index]) * 100
                        )

                        # ==================================
                        # INDEX FINGER POSITION
                        # ==================================

                        index_tip = hand.landmark[8]

                        hand_position = (
                            float(index_tip.x),
                            float(index_tip.y)
                        )

                        # ==================================
                        # PROCESS GESTURE
                        # ==================================

                        control_executed = commands.process_gesture(
                            gesture,
                            confidence,
                            hand_position
                        )

                        # CommandManager returns Boolean.
                        # Dashboard requires a dictionary.

                        control_result = {

                            "action": (
                                commands.last_action
                                if control_executed
                                else "No action"
                            ),

                            "status": commands.status,

                            "executed": bool(control_executed)
                        }

                    except Exception:

                        gesture = "Prediction error"
                        confidence = 0.0

                        control_result = {
                            "action": "No action",
                            "status": "error",
                            "executed": False
                        }

                        app.logger.exception(
                            "Gesture prediction failed"
                        )

                # ==================================
                # UPDATE LATEST PREDICTION
                # ==================================

                latest = {

                    "gesture": gesture,

                    "confidence": round(
                        confidence, 1
                    ),

                    "hand_detected": True,

                    "landmarks": 21,

                    "control_action": control_result.get(
                        "action", "No action"
                    ),

                    "control_status": control_result.get(
                        "status", "waiting"
                    ),

                    "control_mode": commands.mode,

                    "executed": control_result.get(
                        "executed", False
                    )
                }

                # ==================================
                # AUTOMATIC HISTORY STORAGE
                # ==================================

                if (
                    model is not None
                    and confidence >= HISTORY_CONFIDENCE_THRESHOLD
                    and gesture not in [
                        "Prediction error",
                        "Detected - model not trained"
                    ]
                    and gesture != last_saved_gesture
                ):

                    saved = save_gesture_history(
                        gesture,
                        confidence
                    )

                    if saved:
                        last_saved_gesture = gesture

                # ==================================
                # DISPLAY PREDICTION
                # ==================================

                cv2.putText(
                    frame,
                    f"{gesture} {confidence:.1f}%",
                    (15, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (80, 255, 180),
                    2
                )

            else:

                latest = {

                    "gesture": "No hand detected",

                    "confidence": 0.0,

                    "hand_detected": False,

                    "landmarks": 0,

                    "control_action": "No action",

                    "control_status": "waiting",

                    "control_mode": commands.mode,

                    "executed": False
                }

                # Allow the same gesture to be saved again
                # after the hand disappears.

                last_saved_gesture = None

                # Reset one-time gesture trigger
                commands.last_triggered_gesture = None
                commands.last_action_time = 0

            # ==================================
            # STREAM FRAME TO BROWSER
            # ==================================

            success, buffer = cv2.imencode(
                ".jpg",
                frame
            )

            if success:

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + buffer.tobytes()
                    + b"\r\n"
                )

    except GeneratorExit:

        app.logger.info("Camera stream closed.")

    except Exception:

        app.logger.exception(
            "Camera streaming failed"
        )

    finally:

        # ==================================
        # CAMERA CLEANUP
        # ==================================

        if not camera_running:

            with camera_lock:

                if camera is cap:

                    camera.release()
                    camera = None


# ==========================================
# 8. DASHBOARD
# ==========================================

@app.route("/")
def index():

    return render_template("index.html")


# ==========================================
# 9. APPLICATION STATUS
# ==========================================

@app.get("/api/status")
def status():

    return jsonify({

        "backend": "connected",

        "camera_running": camera_running,

        "model_trained": model is not None,

        "control_mode": commands.mode,

        "latest": latest
    })


# ==========================================
# 10. START CAMERA
# ==========================================

@app.post("/api/camera/start")
def start_camera():

    global camera_running

    cap = get_camera()

    if cap is None or not cap.isOpened():

        return jsonify({
            "error": "Could not open webcam. Check camera permission."
        }), 503

    camera_running = True

    # Automatically enable Limited Control Mode
    commands.enable()

    # Update dashboard status
    latest.update({
        "gesture": "Waiting for hand",
        "confidence": 0.0,
        "hand_detected": False,
        "landmarks": 0,
        "control_action": "No action",
        "control_status": commands.status,
        "control_mode": commands.mode,
        "executed": False
    })

    return jsonify({
        "status": "camera ready",
        "stream": "/video_feed",
        "control_mode": commands.mode,
        "message": "Camera started. Limited Control Mode enabled automatically."
    })


# ==========================================
# 11. STOP CAMERA
# ==========================================

@app.post("/api/camera/stop")
def stop_camera():

    global camera_running
    global last_saved_gesture

    camera_running = False

    last_saved_gesture = None

    commands.disable()

    return jsonify({

        "status": "camera stopped",

        "control_mode": commands.mode
    })


# ==========================================
# 12. VIDEO STREAM
# ==========================================

@app.get("/video_feed")
def video_feed():

    if not camera_running:

        return jsonify({

            "error": "Start the camera first"

        }), 409

    return Response(
        camera_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


# ==========================================
# 13. CURRENT GESTURE
# ==========================================

@app.get("/api/gesture/current")
def current_gesture():

    return jsonify(latest)
# ==========================================
# 14. DATASET COLLECTION
# ==========================================

@app.post("/api/dataset/collect")
def collect_sample():

    payload = request.get_json(silent=True) or {}

    label = str(
        payload.get("label", "")
    ).strip()

    if not label or len(label) > 40:

        return jsonify({

            "error": "Enter a gesture name."

        }), 400

    if not camera_running:

        return jsonify({

            "error": "Start the camera before collecting samples."

        }), 409

    cap = get_camera()

    ok, frame = cap.read()

    if not ok:

        return jsonify({

            "error": "Could not read webcam frame."

        }), 503

    frame = cv2.flip(frame, 1)

    result = detector.process(frame)

    if not result or not result.multi_hand_landmarks:

        return jsonify({

            "error": "No hand detected."

        }), 422

    features = extract_features(
        result.multi_hand_landmarks[0]
    )

    count = collector.add(
        label,
        features
    )

    return jsonify({

        "status": "sample saved",

        "label": label,

        "samples_for_label": count
    })


# ==========================================
# 15. DATASET SUMMARY
# ==========================================

@app.get("/api/dataset/summary")
def dataset_summary():

    return jsonify(
        collector.summary()
    )


# ==========================================
# 16. RANDOM FOREST TRAINING
# ==========================================

@app.post("/api/model/train")
def model_train():

    global model

    try:

        result = train_model(
            collector.path,
            model_path
        )

        model = joblib.load(model_path)

        return jsonify(result)

    except ValueError as e:

        return jsonify({

            "error": str(e)

        }), 400

    except Exception as e:

        app.logger.exception(
            "Training failed"
        )

        return jsonify({

            "error": f"Training failed: {e}"

        }), 500


# ==========================================
# 17. MODEL PERFORMANCE
# ==========================================

@app.get("/api/model/performance")
def model_performance():

    from src.training.train_model import read_metrics

    metrics_path = (
        ROOT / "models" / "metrics.json"
    )

    if model is None or not metrics_path.exists():

        return jsonify({

            "trained": False,

            "message": "Collect samples and train a model first."
        })

    return jsonify({

        "trained": True,

        **read_metrics(metrics_path)
    })


# ==========================================
# 18. COMPUTER CONTROL MODE
# ==========================================

@app.post("/api/control/mode")
def control_mode():

    payload = request.get_json(silent=True) or {}

    mode = payload.get("mode")

    if mode == "test":

        commands.disable()

        latest["control_mode"] = commands.mode
        latest["control_status"] = commands.status
        latest["control_action"] = "No action"
        latest["executed"] = False

        return jsonify({

            "mode": "TEST MODE",

            "message": "Laptop commands are disabled."
        })

    if mode == "live":

        if not camera_running:

            return jsonify({

                "error": "Start the camera before enabling limited controls."

            }), 409

        commands.enable()

        latest["control_mode"] = commands.mode
        latest["control_status"] = commands.status
        latest["control_action"] = "No action"
        latest["executed"] = False

        return jsonify({

            "mode": commands.mode,

            "message": "Limited gesture controls enabled."
        })

    return jsonify({

        "error": "Mode must be test or live."

    }), 400


# ==========================================
# 19. EMERGENCY STOP
# ==========================================

@app.post("/api/control/emergency-stop")
def emergency_stop():

    commands.disable()

    latest["control_mode"] = commands.mode
    latest["control_status"] = commands.status
    latest["control_action"] = "Emergency Stop Activated"
    latest["executed"] = False

    return jsonify({

        "status": "Emergency stop active",

        "mode": "TEST MODE"
    })


# ==========================================
# 20. GESTURE HISTORY
# ==========================================

@app.get("/api/history")
def history():

    try:

        return jsonify({

            "items": db.recent()
        })

    except Exception:

        app.logger.exception(
            "Could not retrieve gesture history"
        )

        return jsonify({

            "error": "Could not load gesture history",

            "items": []

        }), 500


# ==========================================
# 21. MANUAL HISTORY ENTRY
# ==========================================

@app.post("/api/history")
def add_history():

    payload = request.get_json(silent=True) or {}

    try:

        gesture = str(
            payload.get("gesture", "Unknown")
        )

        confidence = float(
            payload.get("confidence", 0)
        )

        action = str(
            payload.get("action", "No action")
        )

        db.add(
            gesture,
            confidence,
            action,
            "recognition"
        )

        return jsonify({
            "saved": True
        })

    except Exception:

        app.logger.exception(
            "Manual history save failed"
        )

        return jsonify({

            "error": "Could not save history"

        }), 500


# ==========================================
# 22. SMART HOME DEVICES
# ==========================================

@app.get("/api/smart-home/devices")
def devices():

    return jsonify({

        "simulated": True,

        "devices": db.devices()
    })


# ==========================================
# 23. SMART HOME CONTROL
# ==========================================

@app.post("/api/smart-home/control")
def device_control():

    payload = request.get_json(silent=True) or {}

    name = payload.get("device")

    state = payload.get("state")

    allowed_devices = {

        "Light",
        "Fan",
        "Television",
        "Air Conditioner"
    }

    if (
        name not in allowed_devices
        or state not in {"ON", "OFF"}
    ):

        return jsonify({

            "error": "Invalid simulated device or state."

        }), 400

    db.set_device(
        name,
        state
    )

    return jsonify({

        "simulated": True,

        "device": name,

        "state": state
    })


# ==========================================
# 24. HEALTH CHECK
# ==========================================

@app.get("/api/health")
def health():

    return jsonify({

        "ok": True,

        "app": "GestureX AI"
    })


# ==========================================
# 25. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    print("----------------------------------")
    print("       GestureX AI")
    print("----------------------------------")

    print("Gesture recognition: Local ML")
    print("History storage: SQLite")
    print("Computer control: LIMITED CONTROL MODE")

    print("----------------------------------")

    print(
        "Running at http://127.0.0.1:5000"
    )

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )