# Smart Walking Cane Monitor

A lightweight Flask middleware and dashboard for a smart walking cane. An ESP32 with ultrasonic (HC-SR04) sensors sends obstacle-distance readings over Wi-Fi to a local API, which stores them in SQLite and shows them on a live web dashboard. No cloud services or external database required.

## Features

- REST API that receives JSON readings from the ESP32
- SQLite storage, created automatically on first run
- Live dashboard (auto-refreshes every 2 seconds) showing:
  - current distance and obstacle status
  - a distance bar with a marker (0-150 cm)
  - alert level and buzzer / vibration / LED states
  - table of recent readings, with a "View all" toggle
- CSV export of all saved readings
- Demo button to add test readings without hardware
- Automatic alert-level estimation from distance if the device doesn't send one

## Tech stack

- Python 3.10+
- Flask 3
- SQLite (Python standard library)
- Vanilla HTML / CSS / JavaScript frontend
- ESP32 (Arduino framework) + HC-SR04 ultrasonic sensor(s)

## Project structure

```
.
├── app.py              # Flask app: API routes + SQLite storage
├── requirements.txt
├── templates/
│   └── index.html      # Dashboard page
└── static/
    └── style.css       # Dashboard styles
```

## Getting started

1. Install Python 3.10 or newer.
2. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
3. Start the server:
   ```bash
   python app.py
   ```
4. Open the dashboard at <http://127.0.0.1:8765>.
5. Connect the ESP32 and the computer to the same Wi-Fi network, find the computer's LAN IPv4 address, and use it in the Arduino sketch (e.g. `http://192.168.1.20:8765/api/readings`). Allow Python through your private-network firewall if prompted.

The database file `cane_readings.db` is created automatically in the project folder. To try the dashboard without hardware, click **Add demo reading**.

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Service health check |
| POST | `/api/readings` | Save a new reading |
| GET | `/api/readings?limit=100` | Latest readings (newest first, max 1000) |
| GET | `/api/stats` | Latest reading and total count |
| GET | `/api/readings.csv` | Download all readings as CSV |
| POST | `/api/demo` | Insert a random demo reading |

### POST `/api/readings`

```json
{
  "distance_cm": 42,
  "sensor": "HC-SR04-1",
  "alert_level": "Medium Alert",
  "buzzer_on": true,
  "vibration_on": true,
  "led_on": false
}
```

- `distance_cm` (or `distance`) is **required** (0-10000).
- `sensor`, `alert_level`, `buzzer_on`, `vibration_on`, `led_on` are optional.
- Output statuses are what the ESP32 reports in its JSON, not direct electrical measurements.

### Default alert levels

If `alert_level` is omitted, it is estimated from distance:

| Distance | Alert level |
|----------|-------------|
| > 100 cm | No Alert |
| 51-100 cm | Slow Beep |
| 31-50 cm | Medium Alert |
| 16-30 cm | Fast Beep |
| <= 15 cm | Danger |

## ESP32 example

Add this to your existing sketch and adapt it to your own variable names and alert states.

```cpp
#include <WiFi.h>
#include <HTTPClient.h>

const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* SERVER_URL = "http://192.168.1.20:8765/api/readings"; // computer LAN IP

void sendReading(float distanceCm, const char* sensorName, const char* alertLevel,
                 bool buzzerOn, bool vibrationOn, bool ledOn) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "application/json");
  String json = "{\"distance_cm\":" + String(distanceCm, 1) +
    ",\"sensor\":\"" + String(sensorName) +
    "\",\"alert_level\":\"" + String(alertLevel) +
    "\",\"buzzer_on\":" + String(buzzerOn ? "true" : "false") +
    ",\"vibration_on\":" + String(vibrationOn ? "true" : "false") +
    ",\"led_on\":" + String(ledOn ? "true" : "false") + "}";
  int code = http.POST(json);
  Serial.printf("POST status: %d\n", code);
  http.end();
}
```

In `setup()`, connect with `WiFi.begin(WIFI_SSID, WIFI_PASSWORD)` and wait for `WL_CONNECTED`, then call `sendReading(...)` after each measurement. Use the computer's real LAN IP, not `127.0.0.1`.

With two HC-SR04 sensors, either send the nearest valid distance or send a separate request per sensor.

## Notes and limitations

- The dashboard only receives and displays data; it does **not** control the cane's buzzer or vibration outputs.
- The server listens on `0.0.0.0` with no authentication. Run it only on a trusted local network.
- This is a prototype/school project, not a certified assistive or safety device.
