# Raspberry Pi 5 Automated Sun-Tracking Solar Panel

A closed-loop solar tracking and telemetry system built on Raspberry Pi 5 that dynamically aligns a solar panel for maximum energy harvesting while streaming live power metrics over Bluetooth.

## Impact & Highlights
* **Dynamic Threshold Tracking:** Processes a five-LDR sensing array via RC timing with adaptive threshold logic to minimize servo jitter and mechanical wear.
* **Native RPi 5 Control:** Uses the Raspberry Pi 5 native `lgpio` backend for reliable PWM actuation of an MG90S servo motor.
* **Real-Time Telemetry:** Monitors live voltage, current, and power generation through an INA219 sensor and streams readings to a mobile terminal via an HC-05 Bluetooth module.

## Technology Stack
* **Hardware:** Raspberry Pi 5, 5× LDR Array, MG90S Servo Motor, INA219 Current/Voltage Sensor, HC-05 Bluetooth Module
* **Software & Libraries:** Python, `lgpio`, I2C, UART/Serial
