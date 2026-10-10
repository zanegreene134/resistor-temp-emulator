// Wires the already-tested TemperatureController to the real digipots over
// I2C. Hosts its own Wi-Fi access point and a one-page web UI, so a laptop
// or phone can set a target temperature without ever being plugged into
// the board -- connect to the AP below like any other Wi-Fi network, then
// open http://192.168.4.1/ in a browser. Serial is kept only as a status
// log, not as the control path.
//
// Build note: Arduino IDE only compiles source files that live inside the
// sketch's own folder, so temperature_controller.cpp / rtd_curve.cpp /
// digipot_map.cpp / digipot_driver.h (all in ../../../src/) and
// digipot_driver_esp32.cpp/.h, digipot_driver_ad5272_esp32.cpp/.h (in ../)
// are symlinked into this folder rather than copied, so there's only ever
// one real copy of each. If those symlinks ever go missing (e.g. a
// zip/non-macOS copy that doesn't preserve them), recreate with `ln -s`.
//
// SDA/SCL below assume the Feather ESP32-S3's STEMMA QT connector; override
// if the scanner sketch shows the digipots are wired elsewhere.
#include <Wire.h>
#include <WiFi.h>
#include <WebServer.h>

#include "digipot_driver_esp32.h"
#include "digipot_driver_ad5272_esp32.h"
#include "temperature_controller.h"

const int SDA_PIN = 3;             // Feather ESP32-S3 STEMMA QT default
const int SCL_PIN = 4;             // Feather ESP32-S3 STEMMA QT default
const uint8_t I2C_ADDRESS_FINE = 0x2D;   // AD5252, confirmed via scanner 2026-10-03
const uint8_t I2C_ADDRESS_COARSE = 0x2F; // AD5272, confirmed via scanner 2026-10-03
const int FINE_CHANNEL = 0;        // RDAC1 -- the AD5252 channel wired to the Pt100 network
const int COARSE_CHANNEL = 0;      // AD5272 is single-channel; ignored by the driver

// Device's own network -- no dependency on campus Wi-Fi or a phone
// hotspot. WPA2 requires at least 8 characters.
const char* AP_SSID = "ResistorEmulator";
const char* AP_PASSWORD = "capstone2026";

Ad5272DigipotDriver coarseDriver(I2C_ADDRESS_COARSE);
Ad5252DigipotDriver fineDriver(I2C_ADDRESS_FINE);
TemperatureController controller(&coarseDriver, COARSE_CHANNEL, &fineDriver, FINE_CHANNEL);

WebServer server(80);

const char kPage[] = R"HTML(
<!DOCTYPE html>
<html>
<head><title>Resistor Temp Emulator</title></head>
<body>
<h1>Resistor Temp Emulator</h1>
<form action="/temperature" method="POST">
  <label for="tempC">Target temperature (&deg;C):</label>
  <input type="number" step="0.1" id="tempC" name="tempC" required>
  <button type="submit">Set</button>
</form>
</body>
</html>
)HTML";

void handleRoot() {
    server.send(200, "text/html", kPage);
}

void handleSetTemperature() {
    if (!server.hasArg("tempC")) {
        server.send(400, "text/plain", "Missing tempC");
        return;
    }
    double tempC = server.arg("tempC").toDouble();
    controller.setTargetTempC(tempC);
    Serial.printf("Set target temperature to %.2f C over the web UI.\n", tempC);

    server.sendHeader("Location", "/");
    server.send(303);
}

void setup() {
    Serial.begin(115200);
    while (!Serial) {}

#ifdef PIN_I2C_POWER
    pinMode(PIN_I2C_POWER, OUTPUT);
    digitalWrite(PIN_I2C_POWER, HIGH);
    delay(10);
#endif

    Wire.begin(SDA_PIN, SCL_PIN);

    WiFi.softAP(AP_SSID, AP_PASSWORD);
    Serial.printf("Access point \"%s\" up. Connect, then visit http://%s/\n",
                  AP_SSID, WiFi.softAPIP().toString().c_str());

    server.on("/", HTTP_GET, handleRoot);
    server.on("/temperature", HTTP_POST, handleSetTemperature);
    server.begin();
}

void loop() {
    server.handleClient();
}
