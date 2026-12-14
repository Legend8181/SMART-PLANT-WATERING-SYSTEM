"""Smart Plant Watering System: Flask API with safe simulation and Arduino modes."""
import json
import os
import random
import threading
import time
from collections import deque
from datetime import datetime

from flask import Flask, jsonify, render_template, request
import serial
from serial.tools import list_ports

app = Flask(__name__)
SIMULATION_MODE = os.getenv("SIMULATION_MODE", "true").strip().lower() in {"1", "true", "yes", "on"}
SERIAL_PORT = os.getenv("ARDUINO_PORT", "COM3")
BAUD_RATE = int(os.getenv("ARDUINO_BAUD", "9600"))
MOISTURE_THRESHOLD = int(os.getenv("MOISTURE_THRESHOLD", "40"))
SAMPLE_INTERVAL = max(1, float(os.getenv("SAMPLE_INTERVAL_SECONDS", "2")))

serial_connection = None
serial_lock = threading.Lock()
state_lock = threading.Lock()
latest = {
    "moisture": 58 if SIMULATION_MODE else None,
    "temperature": 25.0 if SIMULATION_MODE else None,
    "pump": "OFF", "mode": "AUTO", "connected": SIMULATION_MODE,
    "simulation": SIMULATION_MODE,
    "updated": "Starting simulation" if SIMULATION_MODE else "Waiting for Arduino",
    "error": None
}
history = deque(maxlen=60)
if SIMULATION_MODE:
    history.append({"time": datetime.now().strftime("%H:%M:%S"), "moisture": 58})

_worker_started = False
_worker_start_lock = threading.Lock()


def start_background_worker():
    """Start one telemetry worker per application process (also under Gunicorn)."""
    global _worker_started
    with _worker_start_lock:
        if _worker_started:
            return
        worker = simulation_worker if SIMULATION_MODE else serial_reader
        threading.Thread(target=worker, daemon=True, name="watering-background-worker").start()
        _worker_started = True


@app.before_request
def ensure_background_worker():
    start_background_worker()


def send_command(command):
    try:
        with serial_lock:
            if not serial_connection or not serial_connection.is_open:
                return False
            serial_connection.write((command + "\n").encode("utf-8"))
            serial_connection.flush()
        return True
    except (serial.SerialException, OSError):
        with state_lock:
            latest["connected"] = False
        return False


def connect_arduino():
    global serial_connection
    try:
        with serial_lock:
            if serial_connection and serial_connection.is_open:
                return True
            serial_connection = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            time.sleep(2)
        with state_lock:
            latest.update(connected=True, error=None)
        return True
    except (serial.SerialException, OSError) as exc:
        with state_lock:
            latest.update(connected=False, error=str(exc))
        return False


def simulation_worker():
    moisture = 58.0
    temperature = 25.0
    while True:
        time.sleep(SAMPLE_INTERVAL)
        with state_lock:
            mode = latest["mode"]
            pump = latest["pump"]
            if mode == "AUTO":
                pump = "ON" if moisture < MOISTURE_THRESHOLD else "OFF"
            # Simulated moisture rises while watering and slowly falls otherwise.
            moisture += random.uniform(2.0, 4.0) if pump == "ON" else random.uniform(-1.3, -0.2)
            moisture = max(12.0, min(88.0, moisture))
            temperature += random.uniform(-0.25, 0.25)
            temperature = max(21.0, min(31.0, temperature))
            now = datetime.now().strftime("%H:%M:%S")
            latest.update({
                "moisture": round(moisture), "temperature": round(temperature, 1),
                "pump": pump, "connected": True, "simulation": True,
                "updated": now, "error": None
            })
            history.append({"time": now, "moisture": round(moisture)})


def serial_reader():
    global serial_connection
    while True:
        if not serial_connection or not serial_connection.is_open:
            connect_arduino()
            time.sleep(2)
            continue
        try:
            with serial_lock:
                line = serial_connection.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            payload = json.loads(line)
            moisture = int(payload["moisture"])
            if not 0 <= moisture <= 100:
                continue
            temperature = payload.get("temperature")
            if temperature is not None:
                temperature = float(temperature)
            now = datetime.now().strftime("%H:%M:%S")
            reading = {
                "moisture": moisture, "temperature": temperature,
                "pump": "ON" if payload.get("pump") == "ON" else "OFF",
                "mode": "MANUAL" if payload.get("mode") == "MANUAL" else "AUTO"
            }
            with state_lock:
                latest.update(reading, connected=True, simulation=False, updated=now, error=None)
                history.append({"time": now, "moisture": moisture})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            continue
        except (serial.SerialException, OSError) as exc:
            with state_lock:
                latest.update(connected=False, error=str(exc))
            try:
                if serial_connection:
                    serial_connection.close()
            except OSError:
                pass
            serial_connection = None
            time.sleep(2)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def api_health():
    return jsonify({"ok": True, "simulation": SIMULATION_MODE})


@app.get("/api/data")
def api_data():
    with state_lock:
        data = dict(latest)
        data["history"] = list(history)
        data["threshold"] = MOISTURE_THRESHOLD
    return jsonify(data)


@app.post("/api/mode")
def api_mode():
    body = request.get_json(silent=True) or {}
    mode = str(body.get("mode", "")).upper()
    if mode not in {"AUTO", "MANUAL"}:
        return jsonify({"ok": False, "error": "Mode must be AUTO or MANUAL"}), 400
    if not SIMULATION_MODE and not send_command(mode):
        return jsonify({"ok": False, "error": "Arduino is not connected"}), 503
    with state_lock:
        latest["mode"] = mode
        if mode == "AUTO":
            latest["pump"] = "OFF"
    return jsonify({"ok": True, "mode": mode})


@app.post("/api/pump")
def api_pump():
    body = request.get_json(silent=True) or {}
    action = str(body.get("action", "")).upper()
    if action not in {"ON", "OFF"}:
        return jsonify({"ok": False, "error": "Action must be ON or OFF"}), 400
    with state_lock:
        mode = latest["mode"]
        connected = latest["connected"]
    if not connected:
        return jsonify({"ok": False, "error": "Arduino is not connected"}), 503
    if mode != "MANUAL":
        return jsonify({"ok": False, "error": "Switch to MANUAL mode first"}), 409
    if not SIMULATION_MODE and not send_command("PUMP_ON" if action == "ON" else "PUMP_OFF"):
        return jsonify({"ok": False, "error": "Could not send command to Arduino"}), 503
    with state_lock:
        latest["pump"] = action
    return jsonify({"ok": True, "pump": action, "simulation": SIMULATION_MODE})


@app.get("/api/ports")
def api_ports():
    return jsonify({"ports": [port.device for port in list_ports.comports()]})


if __name__ == "__main__":
    start_background_worker()
    app.run(host=os.getenv("FLASK_HOST", "127.0.0.1"),
            port=int(os.getenv("FLASK_PORT", "5000")), debug=False)
