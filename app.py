"""Local Flask dashboard and serial bridge for Smart Plant Watering System."""
import json
import os
import threading
import time
from collections import deque
from datetime import datetime

from flask import Flask, jsonify, render_template, request
import serial
from serial.tools import list_ports

app = Flask(__name__)
SERIAL_PORT = os.getenv("ARDUINO_PORT", "COM3")
BAUD_RATE = int(os.getenv("ARDUINO_BAUD", "9600"))

serial_connection = None
serial_lock = threading.Lock()
state_lock = threading.Lock()
latest = {
    "moisture": None, "temperature": None, "pump": "OFF", "mode": "AUTO",
    "connected": False, "updated": "Waiting for Arduino", "error": None
}
history = deque(maxlen=60)


def connect_arduino():
    global serial_connection
    try:
        with serial_lock:
            if serial_connection and serial_connection.is_open:
                return
            serial_connection = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            time.sleep(2)
        with state_lock:
            latest["connected"] = True
            latest["error"] = None
    except (serial.SerialException, OSError) as exc:
        with state_lock:
            latest["connected"] = False
            latest["error"] = str(exc)


def send_command(command):
    try:
        with serial_lock:
            if not serial_connection or not serial_connection.is_open:
                return False
            serial_connection.write((command + "\\n").encode("utf-8"))
            serial_connection.flush()
        return True
    except (serial.SerialException, OSError):
        with state_lock:
            latest["connected"] = False
        return False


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
                "moisture": moisture,
                "temperature": temperature,
                "pump": "ON" if payload.get("pump") == "ON" else "OFF",
                "mode": "MANUAL" if payload.get("mode") == "MANUAL" else "AUTO"
            }
            with state_lock:
                latest.update(reading)
                latest["connected"] = True
                latest["updated"] = now
                latest["error"] = None
                history.append({"time": now, "moisture": moisture})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            continue
        except (serial.SerialException, OSError) as exc:
            with state_lock:
                latest["connected"] = False
                latest["error"] = str(exc)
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


@app.get("/api/data")
def api_data():
    with state_lock:
        data = dict(latest)
        data["history"] = list(history)
    return jsonify(data)


@app.post("/api/mode")
def api_mode():
    body = request.get_json(silent=True) or {}
    mode = str(body.get("mode", "")).upper()
    if mode not in {"AUTO", "MANUAL"}:
        return jsonify({"ok": False, "error": "Mode must be AUTO or MANUAL"}), 400
    if not send_command(mode):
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
    if not send_command("PUMP_ON" if action == "ON" else "PUMP_OFF"):
        return jsonify({"ok": False, "error": "Could not send command to Arduino"}), 503
    with state_lock:
        latest["pump"] = action
    return jsonify({"ok": True, "pump": action})


@app.get("/api/ports")
def api_ports():
    return jsonify({"ports": [port.device for port in list_ports.comports()]})


if __name__ == "__main__":
    threading.Thread(target=serial_reader, daemon=True).start()
    app.run(host=os.getenv("FLASK_HOST", "127.0.0.1"),
            port=int(os.getenv("FLASK_PORT", "5000")), debug=False)
