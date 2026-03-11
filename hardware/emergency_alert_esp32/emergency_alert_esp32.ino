#include <WiFi.h>
#include <HTTPClient.h>

// ============== CONFIG — EDIT THESE ==============
#define WIFI_SSID       "YourWiFiName"
#define WIFI_PASSWORD   "YourWiFiPassword"
#define SERVER_URL      "http://192.168.1.100:5000"   // Flask server IP and port
#define DEVICE_ID       "device_01"                    // Unique ID for this unit

// Use GPS? 1 = yes (NEO-6M on RX2/TX2), 0 = use fixed coordinates
#define USE_GPS         0
#define DEFAULT_LAT     10.3157   // Philippines (e.g. Cebu) when USE_GPS is 0
#define DEFAULT_LON     123.8854

// Button pins (connect button between pin and GND)
#define PIN_GREEN       32   // Landslide
#define PIN_YELLOW      33   // Medical
#define PIN_RED         25   // Fire
#define PIN_BLUE        26   // Flood
#define PIN_WHITE       27   // Assistance

#define DEBOUNCE_MS     300
// ================================================

#if USE_GPS
#include <HardwareSerial.h>
#define GPS_BAUD        9600
#define GPS_RX          16   // ESP32 RX2 <- GPS TX
#define GPS_TX          17   // ESP32 TX2 -> GPS RX
#endif

struct EmergencyType {
  const char* type;
  const char* color;
  uint8_t     pin;
};

const EmergencyType emergencies[] = {
  { "landslide",  "green",   PIN_GREEN  },
  { "medical",    "yellow",  PIN_YELLOW },
  { "fire",       "red",     PIN_RED    },
  { "flood",      "blue",    PIN_BLUE   },
  { "assistance", "white",   PIN_WHITE  },
};
const int numTypes = 5;

unsigned long lastPress = 0;
float lastLat = DEFAULT_LAT;
float lastLon = DEFAULT_LON;

#if USE_GPS
char nmeaBuf[90];
uint8_t nmeaIdx = 0;
#endif

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println(F("\nEmergency Alert ESP32 — starting"));

  for (int i = 0; i < numTypes; i++) {
    pinMode(emergencies[i].pin, INPUT_PULLUP);
  }

#if USE_GPS
  Serial2.begin(GPS_BAUD, SERIAL_8N1, GPS_RX, GPS_TX);
  Serial.println(F("GPS serial started"));
#endif

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print(F("Connecting to WiFi"));
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(F("."));
  }
  Serial.println(F("\nWiFi connected. IP: "));
  Serial.println(WiFi.localIP());
}

void loop() {
#if USE_GPS
  readGps();
#endif

  for (int i = 0; i < numTypes; i++) {
    if (digitalRead(emergencies[i].pin) == LOW) {
      if (millis() - lastPress < DEBOUNCE_MS) continue;
      lastPress = millis();
      sendAlert(emergencies[i].type, emergencies[i].color, lastLat, lastLon);
      while (digitalRead(emergencies[i].pin) == LOW) delay(20);
      break;
    }
  }

  delay(50);
}

#if USE_GPS
// Minimal NMEA GGA parser — updates lastLat, lastLon when fix available
void readGps() {
  while (Serial2.available() > 0) {
    char c = Serial2.read();
    if (c == '\n' || c == '\r') {
      nmeaBuf[nmeaIdx] = '\0';
      if (nmeaIdx > 6 && nmeaBuf[0] == '$' && nmeaBuf[3] == 'G' && nmeaBuf[4] == 'G' && nmeaBuf[5] == 'A') {
        parseGGA(nmeaBuf);
      }
      nmeaIdx = 0;
    } else if (nmeaIdx < (int)(sizeof(nmeaBuf) - 1)) {
      nmeaBuf[nmeaIdx++] = c;
    }
  }
}

void parseGGA(const char* gga) {
  // GGA: ... ,lat,N/S,lon,E/W, ...
  int field = 0;
  const char* p = gga;
  char latStr[12], lonStr[12];
  char latDir = 'N', lonDir = 'E';
  int latLen = 0, lonLen = 0;
  bool hasLat = false, hasLon = false;

  while (*p && field <= 6) {
    if (*p == ',') {
      field++;
      p++;
      continue;
    }
    if (field == 2) {
      while (*p && *p != ',' && latLen < 11) latStr[latLen++] = *p++;
      latStr[latLen] = '\0';
      hasLat = (latLen > 0);
    } else if (field == 3 && *p) latDir = *p++;
    else if (field == 4) {
      while (*p && *p != ',' && lonLen < 11) lonStr[lonLen++] = *p++;
      lonStr[lonLen] = '\0';
      hasLon = (lonLen > 0);
    } else if (field == 5 && *p) lonDir = *p++;
    else p++;
  }

  if (hasLat && hasLon) {
    float lat = atof(latStr);
    float lon = atof(lonStr);
    int latDeg = (int)(lat / 100);
    float latMin = lat - latDeg * 100;
    int lonDeg = (int)(lon / 100);
    float lonMin = lon - lonDeg * 100;
    lastLat = latDeg + latMin / 60.0f;
    lastLon = lonDeg + lonMin / 60.0f;
    if (latDir == 'S') lastLat = -lastLat;
    if (lonDir == 'W') lastLon = -lastLon;
  }
}
#endif

void sendAlert(const char* emergencyType, const char* color, float lat, float lon) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println(F("No WiFi — alert not sent"));
    return;
  }

  // Build JSON by hand (no ArduinoJson needed)
  String body = "{\"emergency_type\":\"";
  body += emergencyType;
  body += "\",\"color\":\"";
  body += color;
  body += "\",\"latitude\":";
  body += String(lat, 4);
  body += ",\"longitude\":";
  body += String(lon, 4);
  body += ",\"device_id\":\"";
  body += DEVICE_ID;
  body += "\",\"timestamp\":\"auto\"}";

  HTTPClient http;
  String url = String(SERVER_URL) + "/api/alert";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  Serial.println(F("POST ") + url);
  Serial.println(body);

  int code = http.POST(body);
  if (code == 201 || code == 200) {
    Serial.println(F("Alert sent OK (") + String(code) + F(")"));
  } else {
    Serial.print(F("HTTP error: "));
    Serial.println(code);
    Serial.println(http.getString());
  }
  http.end();
}
