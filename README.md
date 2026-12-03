# GestureX AI

A local-first hand gesture recognition starter project using Flask, OpenCV, MediaPipe and a Random Forest classifier.

## Important status and safety

- The app begins in **TEST MODE**.
- This starter does **not** execute mouse, keyboard, volume or other operating-system commands.
- Smart-home devices are simulated in SQLite. No physical appliance is controlled.
- Camera access begins only when you click **Start camera**.
- ML metrics are unavailable until you collect real samples and train the model. No fake metrics or fabricated samples are included.

## Requirements

- Windows 10/11 recommended
- Python 3.10 or 3.11 recommended for smoother MediaPipe compatibility
- A working webcam
- VS Code (optional)

## Setup on Windows PowerShell

Open a terminal in the `GestureX_AI` folder:

```powershell
python --version
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

If MediaPipe installation fails, check that you are using 64-bit Python 3.10 or 3.11, then recreate the virtual environment with that interpreter.

## Run

```powershell
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## Collect your dataset

1. Open **Live Detection** and click **Start camera**.
2. Open **Gesture Training**.
3. Enter a label such as `Open Palm`.
4. Keep your hand visible and click **Capture one sample**.
5. Repeat with varied hand positions, distances and lighting.
6. Collect at least 30 samples across at least two labels before training. For better generalization, aim for 100–200 or more varied samples per gesture.
7. Click **Train model**.

Do not collect all samples from one identical pose/frame. Vary your hand orientation, position, and distance while preserving the intended gesture.

## Current gesture mappings

The Computer Control page shows suggested mappings only. Real laptop commands are intentionally not implemented in this starter build. The Emergency Stop endpoint returns the application to TEST MODE.

## Project structure

- `app.py` — Flask routes and webcam stream
- `src/detection` — MediaPipe hand detection
- `src/features` — normalized 63-value landmark features
- `src/dataset` — CSV dataset collection
- `src/training` — Random Forest training and held-out evaluation
- `src/control` — safe test-mode command manager
- `src/database` — SQLite history and simulated devices
- `templates` and `static` — dashboard UI

## Troubleshooting

### Camera does not open
- Close other apps using the webcam.
- Check Windows Settings → Privacy & security → Camera.
- Confirm desktop apps are allowed to access the camera.
- If you have multiple cameras, the starter currently tries camera index `0`.

### Browser shows backend disconnected
- Keep `python app.py` running.
- Use `http://127.0.0.1:5000` rather than opening the HTML file directly.
- Check whether another app is already using port 5000.

### No gesture prediction
The app reports hand presence until a real model is trained. Collect labeled samples for at least two classes and train the model.

### Model training asks for more samples
Collect at least 30 total samples across two or more labels. A larger, balanced dataset is strongly recommended.

## Limitations / next development steps

This is a functional first version of the core pipeline. It currently supports one detected hand and static gestures. It does not yet provide dynamic gesture recognition, robust multi-user calibration, a full custom gesture-to-command editor, ESP32/MQTT hardware control, or real operating-system control. These should be added and tested separately after the recognition model is reliable.
