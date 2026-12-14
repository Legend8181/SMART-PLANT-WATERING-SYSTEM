# Smart Plant Watering System

A working prototype of an automatic plant-watering system built with Arduino C++, Python, Flask, HTML, CSS and JavaScript. It supports a **simulation mode for demonstrations without hardware** and a **hardware mode** for an Arduino connected over USB.

## Project status

- Dashboard and Flask API: implemented.
- Simulation mode: enabled by default; synthetic sensor readings and simulated pump behaviour.
- Arduino integration: implemented in the sketch; requires the listed physical components.
- Hardware testing: not yet verified on a physical device.
- Safety: simulation never sends commands to a physical relay. Hardware mode should only be used after wiring and relay checks.

## Features

- Soil moisture monitoring and DHT11 temperature readings.
- Automatic watering when soil moisture drops below a configurable threshold (default 40%).
- Manual pump control from the dashboard.
- Simulation mode that generates changing moisture and temperature readings without an Arduino.
- Responsive browser dashboard with recent moisture history.
- Flask JSON API and serial-port discovery.
- I2C LCD status display on the Arduino build.

## Architecture

In hardware mode, the Arduino reads the sensors, applies the automatic watering rule and controls a relay. It sends JSON telemetry to the local Flask application over USB serial. The browser polls the Flask API and sends mode/pump commands.

In simulation mode, Flask generates sample sensor readings and simulates automatic/manual pump behaviour. **No Arduino connection or real pump is used.** A visible dashboard banner identifies simulated readings.

This is a local computer + Arduino prototype, not a cloud-hosted IoT service. The dashboard binds to 127.0.0.1 by default.

## Quick start — no hardware required

Python 3.10 or newer is recommended.

1. Clone or download this repository.
2. Open a terminal in the project folder.
3. Create and activate a virtual environment:

   Windows PowerShell:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the app:

   ```bash
   python app.py
   ```

6. Open **http://127.0.0.1:5000** in your browser.

Simulation mode is on by default. Try AUTO and MANUAL mode; in MANUAL mode, use Turn on / Turn off to change the simulated pump state. The moisture reading rises while simulated watering is on and gradually falls while it is off.

## Connect real Arduino hardware

Only switch to hardware mode after the Arduino is wired, programmed and connected.

1. Install Arduino IDE.
2. Install the **DHT sensor library** and **LiquidCrystal_I2C** library.
3. Open `arduino/SmartWatering.ino`.
4. Confirm the pin mapping, LCD address and relay polarity for your exact modules.
5. Calibrate `DRY_VALUE` and `WET_VALUE` using your own soil moisture sensor.
6. Upload the sketch to the Arduino.
7. Close Arduino Serial Monitor and any other program using the serial port.
8. Copy `.env.example` to `.env` (or set the variables in your terminal), then set:

   ```env
   SIMULATION_MODE=false
   ARDUINO_PORT=COM3
   ARDUINO_BAUD=9600
   ```

   Use the actual port shown by your operating system. Common Linux values include `/dev/ttyACM0` and `/dev/ttyUSB0`.

9. Restart `python app.py`. The dashboard should show **Arduino connected** when valid telemetry is received.

The app does not automatically load a `.env` file. Set environment variables in your shell, or install python-dotenv and load it yourself. Example PowerShell commands:

```powershell
$env:SIMULATION_MODE="false"
$env:ARDUINO_PORT="COM4"
python app.py
```

Example macOS/Linux commands:

```bash
export SIMULATION_MODE=false
export ARDUINO_PORT=/dev/ttyACM0
python app.py
```

To return to demo mode, set `SIMULATION_MODE=true` or remove the variable and restart the app.

## Hardware and wiring

Required components:
- Arduino Uno or compatible board
- Analog soil moisture sensor
- DHT11 temperature sensor
- Relay module rated for the pump
- Low-voltage DC water pump and suitable external supply
- 16x2 I2C LCD (commonly address 0x27)

| Component | Arduino Uno |
|---|---|
| Soil sensor analog output | A0 |
| Relay input | D7 |
| DHT11 data | D2 |
| LCD SDA / SCL | A4 / A5 |
| Sensor power | Appropriate 5V and GND |

See [docs/wiring-guide.md](docs/wiring-guide.md).

**Electrical safety:** Never power a pump directly from an Arduino GPIO pin. Use a correctly rated relay/driver and separate pump supply. Keep water away from exposed electronics. Disconnect power before changing wiring. Use low-voltage DC for demonstrations. Mains wiring must be handled by a qualified person.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `SIMULATION_MODE` | `true` | `true` for demo; `false` for Arduino |
| `ARDUINO_PORT` | `COM3` | Arduino serial port |
| `ARDUINO_BAUD` | `9600` | Serial baud rate |
| `MOISTURE_THRESHOLD` | `40` | Automatic watering threshold (%) |
| `SAMPLE_INTERVAL_SECONDS` | `2` | Sampling interval |
| `FLASK_HOST` | `127.0.0.1` | Local bind address |
| `FLASK_PORT` | `5000` | Dashboard port |

Arduino constants are configured in the sketch: `DRY_VALUE`, `WET_VALUE`, `MOISTURE_THRESHOLD`, `RELAY_ACTIVE_LOW` and `SAMPLE_INTERVAL_MS`.

Do not expose the control dashboard to an untrusted network. It currently has no login, user roles, CSRF protection or remote-access security layer.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/api/health` | Basic application health |
| GET | `/api/data` | Latest readings, mode, state and history |
| GET | `/api/ports` | Detected serial ports |
| POST | `/api/mode` | Select AUTO or MANUAL |
| POST | `/api/pump` | Turn pump ON or OFF in MANUAL mode |

Example request bodies:

```json
{"mode":"MANUAL"}
```

```json
{"action":"ON"}
```

## Run automated checks

Install dependencies, then run:

```bash
python -m unittest discover -s tests -v
```

## Troubleshooting

- **Simulation banner appears:** expected when `SIMULATION_MODE=true`; it is not a hardware error.
- **Arduino disconnected:** set `SIMULATION_MODE=false`, confirm the serial port and USB data cable, and check the device driver.
- **Port busy:** close Arduino Serial Monitor and other serial applications.
- **No temperature reading:** inspect DHT11 wiring and library installation.
- **Incorrect moisture:** calibrate the dry/wet raw sensor values for your own soil.
- **Relay behaves backwards:** verify the module's active-high/active-low logic before connecting the pump.
- **Dashboard unavailable:** check that Flask started successfully and open the local URL/port printed in the terminal.

## Known limitations and next steps

This is a prototype. Sensor calibration, relay compatibility and pump operation still need physical testing. Before real unattended use, add a maximum pump runtime, minimum rest interval, sensor-failure fail-safe, water-level/dry-run protection, authentication and persistent logs. A production deployment should also include automated integration tests and secure configuration.

## License

MIT. See [LICENSE](LICENSE).
