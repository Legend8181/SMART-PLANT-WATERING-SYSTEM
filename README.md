# Smart Plant Watering System

An Arduino-based smart irrigation prototype that measures soil moisture and controls a water pump automatically. A local Flask dashboard displays readings and offers manual/automatic controls.

## Features
- Automatic watering when moisture falls below the configured threshold (default 40%).
- Manual pump control from the dashboard.
- Soil moisture and DHT11 temperature monitoring.
- 16x2 I2C LCD status display.
- Flask API and responsive browser dashboard.
- Recent moisture history chart and Arduino connection status.

## Architecture
Arduino reads sensors, applies the watering rule and controls the relay. It sends JSON telemetry over USB serial to a Python Flask application. The browser dashboard polls the Flask API and sends control commands back to the Arduino.

This is a local computer + Arduino prototype, not a cloud-hosted IoT service. The dashboard listens on 127.0.0.1 by default.

## Hardware
- Arduino Uno or compatible board
- Analog soil moisture sensor
- DHT11 temperature sensor
- Relay module rated for the pump
- Low-voltage DC pump and suitable external supply
- 16x2 I2C LCD (commonly address 0x27)

### Example wiring (Arduino Uno)
| Component | Arduino |
|---|---|
| Soil sensor analog output | A0 |
| Relay input | D7 |
| DHT11 data | D2 |
| LCD SDA / SCL | A4 / A5 |
| Sensors power | Appropriate 5V and GND |

Never power a pump directly from an Arduino GPIO pin. Use a correctly rated relay/driver and separate pump supply. Keep water away from exposed electronics. Use low-voltage DC for demonstrations; mains wiring must be handled by a qualified person.

## Arduino setup
1. Install Arduino IDE.
2. Install the DHT sensor library and LiquidCrystal_I2C library.
3. Open arduino/SmartWatering.ino and confirm the pin mapping and LCD address.
4. Calibrate DRY_VALUE and WET_VALUE for your sensor and soil.
5. Upload the sketch. Close Serial Monitor before starting Flask.

The example dry/wet values are starting points only. Record raw analog values in dry and thoroughly moist soil, then update the constants.

## Python setup
Python 3.10+ is recommended.

    python -m venv .venv

Windows activation: .venv\Scripts\activate
macOS/Linux activation: source .venv/bin/activate

Install packages:

    pip install -r requirements.txt

Set ARDUINO_PORT to your Arduino serial port. The default is COM3.
Windows PowerShell: $env:ARDUINO_PORT="COM4"
macOS/Linux: export ARDUINO_PORT="/dev/ttyACM0"

Start the dashboard:

    python app.py

Open http://127.0.0.1:5000

## API
| Method | Endpoint | Purpose |
|---|---|---|
| GET | / | Dashboard |
| GET | /api/data | Latest readings and history |
| GET | /api/ports | Detected serial ports |
| POST | /api/mode | Select AUTO or MANUAL |
| POST | /api/pump | Turn pump ON or OFF in MANUAL mode |

Example JSON bodies: {"mode":"MANUAL"} and {"action":"ON"}.

## Configuration
Arduino settings: DRY_VALUE, WET_VALUE, MOISTURE_THRESHOLD, RELAY_ACTIVE_LOW and SAMPLE_INTERVAL_MS in the sketch.

Environment variables: ARDUINO_PORT (COM3), ARDUINO_BAUD (9600), FLASK_HOST (127.0.0.1) and FLASK_PORT (5000). Do not expose the control dashboard to an untrusted network. Add authentication and security controls before remote access.

## Troubleshooting
- Disconnected: check USB cable, port name and device driver.
- Port busy: close Arduino Serial Monitor and other serial apps.
- Temperature missing: check DHT11 wiring and library.
- Incorrect moisture: calibrate dry and wet raw sensor values.
- Pump not switching: verify relay polarity, ratings, pump supply and wiring.

## Future improvements
Persistent readings, configurable thresholds, pump runtime limits, dry-run protection, authentication, secure remote monitoring, notifications and automated tests.

## License
MIT. See LICENSE.
