# Hardware — ESP32 Emergency Alert Device

One Arduino sketch that sends alerts to the Flask dashboard. No extra libraries: only the **ESP32 board** in Arduino IDE.

## Quick start

1. **Arduino IDE**: Install ESP32 support  
   - File → Preferences → Additional Board Manager URLs:  
     `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`  
   - Tools → Board → Boards Manager → search **esp32** → Install **esp32** by Espressif.

2. **Open the sketch**  
   - Open `emergency_alert_esp32/emergency_alert_esp32.ino`.

3. **Edit config** (top of the file)  
   - `WIFI_SSID` / `WIFI_PASSWORD` — your WiFi.  
   - `SERVER_URL` — your Flask server, e.g. `http://192.168.1.100:5000` (use the PC’s IP where the dashboard runs).  
   - `DEVICE_ID` — e.g. `device_01` (unique per device).  
   - With no GPS: leave `USE_GPS` as `0` and set `DEFAULT_LAT` / `DEFAULT_LON` (e.g. Philippines).

4. **Wire buttons** (one leg to GPIO, other to GND)  
   - Green  → GPIO 32 (Landslide)  
   - Yellow → GPIO 33 (Medical)  
   - Red    → GPIO 25 (Fire)  
   - Blue   → GPIO 26 (Flood)  
   - White  → GPIO 27 (Assistance)  

5. **Upload** to your ESP32 and open Serial Monitor (115200 baud). Press a button; the dashboard should show the alert and map marker.

## Optional: GPS (NEO-6M)

- Set `USE_GPS` to `1`.  
- Connect: GPS **TX** → ESP32 **GPIO 16** (RX2), GPS **RX** → ESP32 **GPIO 17** (TX2).  
- Use 3.3 V and GND for the module.  
- Alerts will use live latitude/longitude from the GPS.

## Server URL

- Run the Flask app on your PC and note its IP (e.g. `192.168.1.100`).  
- Use `http://192.168.1.100:5000` in `SERVER_URL` (no trailing slash).  
- Ensure the ESP32 and the PC are on the same network.
