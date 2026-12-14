# Wiring Guide

Example mapping for Arduino Uno. Confirm the labels and voltage requirements of your exact modules before connecting them.

| Module | Signal | Arduino Uno |
|---|---|---|
| Soil moisture sensor | Analog output | A0 |
| Relay module | IN | D7 |
| DHT11 | DATA | D2 |
| I2C LCD | SDA | A4 / SDA |
| I2C LCD | SCL | A5 / SCL |

## Safety
- Never connect a pump motor directly to an Arduino output pin.
- Use a relay/driver rated for the pump voltage and current.
- Use a separate pump power supply.
- Follow the relay manufacturer's isolation and wiring instructions.
- Keep water away from exposed electrical connections.
- Disconnect power before changing wiring.
- Have qualified personnel handle mains-voltage wiring. A low-voltage DC pump is recommended for demonstrations.
