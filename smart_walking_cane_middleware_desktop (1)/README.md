# Smart Walking Cane Monitor

A local Flask middleware/API + desktop-friendly dashboard using SQLite. No cloud database needed.

## Start
1. Install Python 3.10 or newer.
2. Open a terminal in this folder and run `python -m pip install -r requirements.txt`
3. Run `python app.py`
4. On the computer open http://127.0.0.1:8765
5. Connect the ESP32 and computer to the same Wi-Fi. Find your computer's LAN IPv4 address and use it in the Arduino sketch, e.g. `http://192.168.1.20:8765/api/readings`. Allow Python through your private-network firewall if required.

The database `cane_readings.db` is created automatically. Use Export CSV to export saved readings.

## API
- `GET /api/health`
- `POST /api/readings`
- `GET /api/readings?limit=100`
- `GET /api/stats`
- `GET /api/readings.csv`
- `POST /api/demo`

POST JSON example:
```json
{"distance_cm":42,"sensor":"HC-SR04-1","alert_level":"Medium Alert","buzzer_on":true,"vibration_on":true,"led_on":false}
```
`distance_cm` (or `distance`) is required. Alert/output fields are optional. If alert_level is omitted, the middleware estimates a label from distance. Output statuses are what the ESP32 reports in JSON, not direct electrical measurements.

## ESP32 send example
Add these includes and function to your existing ESP32 sketch; adapt the call to your own variable names and alert states.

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
  String json = "{\\"distance_cm\\":" + String(distanceCm,1) +
    ",\\"sensor\\":\\"" + String(sensorName) +
    "\\",\\"alert_level\\":\\"" + String(alertLevel) +
    "\\",\\"buzzer_on\\":" + String(buzzerOn ? "true" : "false") +
    ",\\"vibration_on\\":" + String(vibrationOn ? "true" : "false") +
    ",\\"led_on\\":" + String(ledOn ? "true" : "false") + "}";
  int code = http.POST(json);
  Serial.printf("POST status: %d\\n", code);
  http.end();
}
```
In `setup()`, connect Wi-Fi with `WiFi.begin(WIFI_SSID, WIFI_PASSWORD)` and wait until `WL_CONNECTED`. Call `sendReading(...)` after you calculate a reading. Use the computer's actual LAN IP, not `127.0.0.1`.

This starter sends one distance per request. For two HC-SR04 sensors, choose the nearest valid distance or send separate requests for each sensor. The example is not yet merged into your exact current sketch because its variable names and alert-state timing are not specified. The dashboard receives and displays readings; it does not control the cane's buzzer/vibration outputs. Keep this service on a trusted local network.
