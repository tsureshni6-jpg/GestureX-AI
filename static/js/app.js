
const $ = id => document.getElementById(id);

let API = localStorage.getItem("gesturex_api") || "http://127.0.0.1:5000";
let pollTimer = null;
let emergencyStopped = false;
let cameraActive = false;

const mappings = [
    ["✋", "Open Palm", "Play/Pause preview"],
    ["✊", "Closed Fist", "Stop gesture commands"],
    ["👍", "Thumbs Up", "Volume up preview"],
    ["👎", "Thumbs Down", "Volume down preview"],
    ["☝️", "Index Finger", "Mouse movement preview"],
    ["🤏", "Pinch", "Left click preview"],
    ["✌️", "Two Fingers", "Screenshot preview"],
    ["🤟", "Three Fingers", "Next slide preview"]
];

// ==========================================
// 1. PAGE NAVIGATION
// ==========================================

function showPage(name) {
    document.querySelectorAll(".page").forEach(p =>
        p.classList.remove("show")
    );

    const page = $("page-" + name);

    if (page) page.classList.add("show");

    document.querySelectorAll(".nav").forEach(n =>
        n.classList.toggle("active", n.dataset.page === name)
    );

    const nav = document.querySelector(
        `.nav[data-page="${name}"]`
    );

    if (nav && $("pageTitle")) {
        $("pageTitle").textContent = nav.textContent.trim();
    }

    if (name === "training") refreshDataset();
    if (name === "history") refreshHistory();
    if (name === "model") refreshModel();
    if (name === "home") refreshDevices();
}

document.querySelectorAll(".nav").forEach(n => {
    n.addEventListener("click", () =>
        showPage(n.dataset.page)
    );
});

if ($("menuBtn")) {
    $("menuBtn").onclick = () =>
        $("sidebar").classList.toggle("open");
}

// ==========================================
// 2. API CONNECTION
// ==========================================

async function api(path, options = {}) {
    const response = await fetch(API + path, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({
        error: "Invalid server response"
    }));

    if (!response.ok) {
        throw new Error(
            data.error || `Request failed (${response.status})`
        );
    }

    return data;
}

// ==========================================
// 3. COMPUTER CONTROL UI
// ==========================================

function createControlPanel() {
    const pages = document.querySelectorAll(".page");

    pages.forEach(page => {
        const isLivePage = page.querySelector("#videoFeed");
        const isControlPage = page.querySelector("#mappingGrid");

        if (!isLivePage && !isControlPage) return;

        if (page.querySelector(".live-control-panel")) return;

        const panel = document.createElement("div");

        panel.className = "card live-control-panel";

        panel.style.marginTop = "20px";
        panel.style.padding = "20px";

        panel.innerHTML = `
            <h3>GestureX AI - Computer Control</h3>

            <p>Mode: <strong class="controlModeDisplay">TEST MODE</strong></p>

            <p>Recognized Gesture:
                <strong class="controlGestureDisplay">Waiting</strong>
            </p>

            <p>Confidence:
                <strong class="controlConfidenceDisplay">0%</strong>
            </p>

            <p>Assigned Computer Action:
                <strong class="controlActionDisplay">No action</strong>
            </p>

            <p>Control Status:
                <strong class="controlStatusDisplay">Waiting</strong>
            </p>

            <p class="controlSafetyMessage">
                SIMULATION ONLY - No actual laptop commands are executed.
            </p>
        `;

        if (isLivePage) {
            page.appendChild(panel);
        } else {
            const grid = page.querySelector("#mappingGrid");
            grid.parentElement.appendChild(panel);
        }
    });
}

// ==========================================
// 4. UPDATE COMPUTER CONTROL DISPLAY
// ==========================================

function updateControlDisplay(data) {
    createControlPanel();

    document.querySelectorAll(".live-control-panel").forEach(panel => {
        panel.querySelector(".controlGestureDisplay").textContent =
            data.gesture || "Waiting";

        panel.querySelector(".controlConfidenceDisplay").textContent =
            Number(data.confidence || 0).toFixed(1) + "%";

        panel.querySelector(".controlActionDisplay").textContent =
            data.control_action || "No action";

        panel.querySelector(".controlModeDisplay").textContent =
            data.control_mode || "TEST MODE";

        const status = panel.querySelector(".controlStatusDisplay");

        if (emergencyStopped) {
            status.textContent = "Emergency Stop Active";
        } else if (data.control_status === "success") {
            status.textContent = "Action Preview Ready";
        } else if (data.control_status === "low_confidence") {
            status.textContent = "Low Confidence - Waiting";
        } else {
            status.textContent = "Waiting for Gesture";
        }
    });
}

// ==========================================
// 5. BACKEND STATUS
// ==========================================

async function checkStatus() {
    try {
        const s = await api("/api/status");

        $("backendStatus").textContent = "Backend connected";
        $("backendPill").textContent = "Connected";
        $("backendPill").className = "pill";
        $("backendDetail").textContent = "Connected";

        $("cameraDetail").textContent =
            s.camera_running ? "Running" : "Stopped";

        $("modelDetail").textContent =
            s.model_trained ? "Trained" : "Not trained";

        $("modelStatus").textContent =
            s.model_trained ? "Trained" : "Not trained";

        cameraActive = Boolean(s.camera_running);

        if (s.latest) updateControlDisplay(s.latest);

        const dataset = await api("/api/dataset/summary");

        $("sampleTotal").textContent = dataset.total_samples;

        $("classTotal").textContent =
            Object.keys(dataset.labels).length;

        $("cameraPill").textContent =
            cameraActive ? "Camera running" : "Camera stopped";

        $("startCamera").disabled = cameraActive;
        $("stopCamera").disabled = !cameraActive;

    } catch (e) {
        $("backendStatus").textContent = "Backend disconnected";
        $("backendPill").textContent = "Disconnected";
        $("backendPill").className = "pill warning";
        $("backendDetail").textContent = "Disconnected";
        $("modelStatus").textContent = "Unavailable";
    }
}

// ==========================================
// 6. START / RESUME CAMERA
// ==========================================

async function startCamera() {
    try {
        $("startCamera").disabled = true;

        const d = await api("/api/camera/start", {
            method: "POST",
            body: "{}"
        });

        // Refresh camera stream
        $("videoFeed").src = "";

        $("videoFeed").src =
            API + d.stream + "?t=" + Date.now();

        $("videoFeed").hidden = false;
        $("videoPlaceholder").hidden = true;

        $("startCamera").disabled = true;
        $("stopCamera").disabled = false;

        $("cameraPill").textContent = "Camera running";

        cameraActive = true;
        emergencyStopped = false;

        // Restart gesture polling
        if (pollTimer) {
            clearInterval(pollTimer);
        }

        pollTimer = setInterval(updateCurrent, 600);

        await checkStatus();

    } catch (e) {
        $("startCamera").disabled = false;
        alert("Camera start failed: " + e.message);
    }
}

$("startCamera").onclick = startCamera;

// ==========================================
// 7. STOP CAMERA
// ==========================================

async function stopCamera() {
    try {
        await api("/api/camera/stop", {
            method: "POST",
            body: "{}"
        });

        cameraActive = false;

        $("videoFeed").src = "";
        $("videoFeed").hidden = true;

        $("videoPlaceholder").hidden = false;

        $("startCamera").disabled = false;
        $("stopCamera").disabled = true;

        $("cameraPill").textContent = "Camera stopped";

        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }

        await checkStatus();

    } catch (e) {
        alert("Camera stop failed: " + e.message);
    }
}

$("stopCamera").onclick = stopCamera;

// ==========================================
// 8. LIVE GESTURE RECOGNITION
// ==========================================

async function updateCurrent() {
    if (!cameraActive) return;

    try {
        const d = await api("/api/gesture/current");

        $("currentGesture").textContent = d.gesture;

        $("confidence").textContent =
            d.confidence
                ? `Confidence: ${d.confidence}%`
                : "Confidence: unavailable until model training";

        $("handDetected").textContent =
            d.hand_detected ? "Yes" : "No";

        $("landmarkCount").textContent = d.landmarks;

        updateControlDisplay(d);

    } catch (e) {
        console.error("Gesture update failed:", e);
    }
}

// ==========================================
// 9. GESTURE MAPPING
// ==========================================

$("mappingGrid").innerHTML = mappings.map(m => `
    <div class="mapping">
        <b>${m[0]} ${m[1]}</b>
        <span>${m[2]}</span>
    </div>
`).join("");

// ==========================================
// 10. EMERGENCY STOP
// ==========================================

$("emergencyStop").onclick = async () => {
    try {
        await api("/api/control/emergency-stop", {
            method: "POST",
            body: "{}"
        });

        emergencyStopped = true;

        updateControlDisplay({
            gesture: "Waiting",
            confidence: 0,
            control_action: "Controls disabled",
            control_status: "waiting"
        });

        alert("Emergency stop active.");

    } catch (e) {
        alert("Backend unavailable: " + e.message);
    }
};

// ==========================================
// 11. DATASET COLLECTION
// ==========================================

$("collectSample").onclick = async () => {
    const label = $("gestureLabel").value.trim();

    if (!label) {
        $("collectMessage").textContent =
            "Enter a gesture label first.";
        return;
    }

    try {
        const d = await api("/api/dataset/collect", {
            method: "POST",
            body: JSON.stringify({ label })
        });

        $("collectMessage").textContent =
            `Saved sample for ${d.label}. Total: ${d.samples_for_label}`;

        refreshDataset();

    } catch (e) {
        $("collectMessage").textContent = e.message;
    }
};

// ==========================================
// 12. REFRESH DATASET
// ==========================================

async function refreshDataset() {
    try {
        const d = await api("/api/dataset/summary");

        $("datasetTotal").innerHTML =
            `${d.total_samples} <small>samples</small>`;

        $("datasetLabels").innerHTML =
            Object.keys(d.labels).length
                ? Object.entries(d.labels).map(([k, v]) =>
                    `<span class="label-chip">${escapeHtml(k)} · ${v}</span>`
                ).join("")
                : "No samples collected yet.";

    } catch (e) {
        $("datasetLabels").textContent =
            "Backend disconnected. Start Flask to view dataset.";
    }
}

$("refreshDataset").onclick = refreshDataset;

// ==========================================
// 13. TRAIN MODEL
// ==========================================

$("trainModel").onclick = async () => {
    $("trainMessage").textContent = "Training…";

    try {
        const d = await api("/api/model/train", {
            method: "POST",
            body: "{}"
        });

        $("trainMessage").textContent =
            `Training complete. Test accuracy: ${d.accuracy}% (${d.samples} samples).`;

        refreshModel();
        checkStatus();

    } catch (e) {
        $("trainMessage").textContent = e.message;
    }
};

// ==========================================
// 14. MODEL PERFORMANCE
// ==========================================

async function refreshModel() {
    try {
        const d = await api("/api/model/performance");

        if (!d.trained) {
            $("modelPill").textContent = "Not trained";
            $("modelMessage").textContent = d.message;
            return;
        }

        $("modelPill").textContent = "Trained";

        $("accuracy").textContent = d.accuracy + "%";
        $("precision").textContent = d.precision + "%";
        $("recall").textContent = d.recall + "%";
        $("f1").textContent = d.f1_score + "%";

        $("metricSamples").textContent = d.samples;
        $("metricClasses").textContent = d.classes.join(", ");

        $("modelMessage").textContent =
            "Metrics are calculated from a held-out test split. Results depend on the quality and balance of your collected samples.";

    } catch (e) {
        $("modelMessage").textContent =
            "Backend disconnected. No model metrics available.";
    }
}

// ==========================================
// 15. GESTURE HISTORY
// ==========================================

async function refreshHistory() {
    try {
        const d = await api("/api/history");
        renderHistory(d.items);

    } catch (e) {
        $("historyBody").innerHTML =
            '<tr><td colspan="5">Backend disconnected.</td></tr>';
    }
}

function renderHistory(items) {
    const q = $("historySearch").value.toLowerCase();
    const mod = $("historyModule").value;

    const filtered = items.filter(x =>
        (x.gesture + " " + x.action).toLowerCase().includes(q)
        && (!mod || x.module === mod)
    );

    $("historyBody").innerHTML =
        filtered.length
            ? filtered.map(x => `
                <tr>
                    <td>${escapeHtml(x.gesture)}</td>
                    <td>${Number(x.confidence).toFixed(1)}%</td>
                    <td>${escapeHtml(x.action)}</td>
                    <td>${escapeHtml(x.module)}</td>
                    <td>${escapeHtml(x.time)}</td>
                </tr>
            `).join("")
            : '<tr><td colspan="5">No matching records.</td></tr>';
}

$("refreshHistory").onclick = refreshHistory;
$("historySearch").oninput = refreshHistory;
$("historyModule").onchange = refreshHistory;

// ==========================================
// 16. SMART HOME DEVICES
// ==========================================

async function refreshDevices() {
    try {
        const d = await api("/api/smart-home/devices");

        $("deviceGrid").innerHTML = d.devices.map(x => `
            <article class="card device-card">
                <div class="device-icon">
                    ${
                        ({
                            "Light": "💡",
                            "Fan": "🌀",
                            "Television": "📺",
                            "Air Conditioner": "❄️"
                        })[x.name]
                    }
                </div>

                <h3>${escapeHtml(x.name)}</h3>
                <p>SIMULATED · ${escapeHtml(x.state)}</p>

                <button
                    class="secondary"
                    data-device="${escapeHtml(x.name)}"
                    data-state="${x.state === "ON" ? "OFF" : "ON"}"
                >
                    Turn ${x.state === "ON" ? "OFF" : "ON"}
                </button>
            </article>
        `).join("");

        document.querySelectorAll("[data-device]").forEach(b => {
            b.onclick = async () => {
                try {
                    await api("/api/smart-home/control", {
                        method: "POST",
                        body: JSON.stringify({
                            device: b.dataset.device,
                            state: b.dataset.state
                        })
                    });

                    refreshDevices();

                } catch (e) {
                    alert(e.message);
                }
            };
        });

    } catch (e) {
        $("deviceGrid").innerHTML =
            '<article class="card">Backend disconnected. Simulated device state unavailable.</article>';
    }
}

// ==========================================
// 17. UTILITY FUNCTION
// ==========================================

function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    }[c]));
}

// ==========================================
// 18. SETTINGS
// ==========================================

$("saveSettings").onclick = () => {
    const url = $("apiUrl").value.trim();
    const threshold = Number($("threshold").value);
    const cooldown = Number($("cooldown").value);

    try {
        new URL(url);
    } catch (e) {
        $("settingsMessage").textContent =
            "Enter a valid backend URL.";
        return;
    }

    if (
        threshold < 50 ||
        threshold > 99 ||
        cooldown < 250 ||
        cooldown > 5000
    ) {
        $("settingsMessage").textContent =
            "Threshold must be 50–99 and cooldown 250–5000 ms.";
        return;
    }

    API = url.replace(/\/$/, "");

    localStorage.setItem("gesturex_api", API);
    localStorage.setItem("gesturex_threshold", threshold);
    localStorage.setItem("gesturex_cooldown", cooldown);

    $("settingsMessage").textContent =
        "Settings saved in this browser.";

    checkStatus();
};

// ==========================================
// 19. INITIALIZE APPLICATION
// ==========================================

$("apiUrl").value = API;

$("threshold").value =
    localStorage.getItem("gesturex_threshold") || 75;

$("cooldown").value =
    localStorage.getItem("gesturex_cooldown") || 1000;

createControlPanel();

window.addEventListener("beforeunload", () => {
    if (pollTimer) clearInterval(pollTimer);
});

checkStatus();
refreshDevices();
