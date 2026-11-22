// Wires the already-tested TemperatureController to the real digipots over
// I2C. Hosts its own Wi-Fi access point and a one-page web UI, so a laptop
// or phone can set a resistance or a thermistor temperature without ever being plugged into
// the board -- connect to the AP below like any other Wi-Fi network, then
// open http://192.168.4.1/ in a browser. Serial is kept only as a status
// log, not as the control path.
//
// Build note: Arduino IDE only compiles source files that live inside the
// sketch's own folder, so temperature_controller.cpp / calibration.cpp /
// thermistor_profiles.cpp / thermistor_data.inc / calibration_defaults.inc / digipot_map.cpp /
// digipot_driver.h (all in
// ../../../src/) and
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
#include <Preferences.h>
#include <math.h>
#include <stdlib.h>

#include "digipot_driver_esp32.h"
#include "digipot_driver_ad5272_esp32.h"
#include "temperature_controller.h"
#include "thermistor_profiles.h"

const int SDA_PIN = 3;             // Feather ESP32-S3 STEMMA QT default
const int SCL_PIN = 4;             // Feather ESP32-S3 STEMMA QT default
const uint8_t I2C_ADDRESS_FINE = 0x2D;   // AD5252, confirmed via scanner 2026-10-03
const uint8_t I2C_ADDRESS_COARSE = 0x2F; // AD5272, confirmed via scanner 2026-10-03
const int FINE_CHANNEL = 0;        // RDAC1 -- the AD5252 channel wired to the resistor network
const int COARSE_CHANNEL = 0;      // AD5272 is single-channel; ignored by the driver

// Device's own network -- no dependency on campus Wi-Fi or a phone
// hotspot. WPA2 requires at least 8 characters.
const char* AP_SSID = "ResistorEmulator";
const char* AP_PASSWORD = "capstone2026";

Ad5272DigipotDriver coarseDriver(I2C_ADDRESS_COARSE);
Ad5252DigipotDriver fineDriver(I2C_ADDRESS_FINE);
TemperatureController controller(&coarseDriver, COARSE_CHANNEL, &fineDriver, FINE_CHANNEL);

WebServer server(80);
Preferences prefs;

// What the last request did, shown at the top of the page.
String lastSummary = "Nothing set yet.";
int lastProfile = 2;  // 10k, the main test part

// Floor/ceiling shown for each thermistor and used to warn about targets the
// digipots cannot reach come from the calibration, so they follow it.
double floorOhms() { return controller.calibration().floorOhms(); }
double ceilingOhms() { return controller.calibration().ceilingOhms(); }

void saveCalibration() {
    prefs.putString("table", controller.calibration().serialize().c_str());
}

// A form value as a finite number. False for missing, empty, or non-numeric.
bool parseNumber(const char* name, double* out) {
    if (!server.hasArg(name)) return false;
    String text = server.arg(name);
    text.trim();
    if (text.length() == 0) return false;
    char* end = nullptr;
    double value = strtod(text.c_str(), &end);
    if (*end != '\0' || !isfinite(value)) return false;
    *out = value;
    return true;
}

void redirectHome() {
    server.sendHeader("Location", "/");
    server.send(303);
}

String describe(const Target& t) {
    String text = "Target " + String(t.ohms, 1) + " ohm: coarse code " + String(t.coarseCode) +
                  ", fine code " + String(t.fineCode) + " (model " + String(t.nominalOhms, 1) +
                  " ohm).";
    if (!t.i2cOk) {
        text += " WARNING: a digipot did not answer over I2C, so the circuit may not match.";
    }
    if (!t.reachable) {
        text += " Outside what the digipots can reach (" + String(floorOhms(), 0) + " to " +
                String(ceilingOhms(), 0) + " ohm), so they are held at the nearest limit.";
    }
    return text;
}

String thermistorOptions() {
    String options;
    for (int i = 0; i < thermistorProfileCount(); ++i) {
        options += "<option value=\"" + String(i) + "\"";
        if (i == lastProfile) options += " selected";
        options += ">" + String(thermistorProfileName(i));
        double lowC, highC;
        if (thermistorTempRange(i, floorOhms(), ceilingOhms(), &lowC, &highC)) {
            options += ", reaches " + String(lowC, 1) + " to " + String(highC, 1) + " &deg;C";
        }
        options += "</option>";
    }
    return options;
}

void handleRoot() {
    String page = R"HTML(<!DOCTYPE html>
<html><head><title>Resistor Temp Emulator</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head><body>
<h1>Resistor Temp Emulator</h1>
)HTML";
    page += "<p><b>" + lastSummary + "</b></p>";
    if (controller.hasTarget()) page += "<p>" + describe(controller.lastTarget()) + "</p>";

    page += R"HTML(<h2>Calibrate</h2>
<p>Set a resistance, read it on the meter, enter the reading, and repeat until the meter shows the
target. The correction applies to every mode below.</p>
<form action="/resistance" method="POST">
  <label for="ohms">Target resistance (ohms):</label>
  <input type="number" step="any" id="ohms" name="ohms" required>
  <button type="submit">Set</button>
</form>
<form action="/measurement" method="POST">
  <label for="measured">Meter reading (ohms):</label>
  <input type="number" step="any" id="measured" name="measured" required>
  <button type="submit">Record and set again</button>
</form>
)HTML";
    page += "<p>Meter floor " + String(floorOhms(), 1) + " ohm, ceiling " + String(ceilingOhms(), 0) +
            " ohm, " + String(controller.calibration().pointCount()) + " table points.</p>";
    page += R"HTML(<form action="/calibration/reset" method="POST">
  <button type="submit">Reset calibration to the bench defaults</button>
</form>
<h2>Thermistor</h2>
<form action="/thermistor" method="POST">
  <label for="profile">Part:</label>
  <select name="profile" id="profile">)HTML";
    page += thermistorOptions();
    page += R"HTML(</select>
  <label for="ntcC">Temperature (&deg;C):</label>
  <input type="number" step="any" id="ntcC" name="ntcC" required>
  <button type="submit">Set</button>
</form>
<h2>Raw codes (bring-up)</h2>
<p>Sends the codes as typed, with no calibration. Coarse 0 to 1023, fine 0 to 255.</p>
<form action="/codes" method="POST">
  <label for="coarse">Coarse code:</label>
  <input type="number" step="1" min="0" max="1023" id="coarse" name="coarse" required>
  <label for="fine">Fine code:</label>
  <input type="number" step="1" min="0" max="255" id="fine" name="fine" required>
  <button type="submit">Send</button>
</form>
</body></html>
)HTML";
    server.send(200, "text/html", page);
}

void handleGetCalibration() {
    server.send(200, "text/plain", controller.calibration().serialize().c_str());
}

void handleSetResistance() {
    double ohms;
    if (!parseNumber("ohms", &ohms) || ohms <= 0.0) {
        server.send(400, "text/plain", "ohms must be a positive number");
        return;
    }
    controller.setTargetOhms(ohms);
    lastSummary = "Resistance target " + String(ohms, 1) + " ohm. Read the meter and record it.";
    Serial.printf("Set target resistance to %.2f ohm.\n", ohms);
    redirectHome();
}

void handleRecordMeasurement() {
    double measured;
    if (!parseNumber("measured", &measured)) {
        server.send(400, "text/plain", "measured must be a number");
        return;
    }
    if (!controller.recordMeasurement(measured)) {
        server.send(400, "text/plain",
                    "Reading not used: set a target first, or the reading is out of range or "
                    "out of order with the saved points.");
        return;
    }
    saveCalibration();
    lastSummary = "Recorded " + String(measured, 1) + " ohm and set the target again.";
    Serial.printf("Recorded meter reading %.2f ohm.\n", measured);
    redirectHome();
}

void handleResetCalibration() {
    controller.calibration().reset();
    saveCalibration();
    if (controller.hasTarget()) controller.setTargetOhms(controller.lastTarget().ohms);
    lastSummary = "Calibration reset to the bench defaults.";
    redirectHome();
}

void handleSetCodes() {
    double coarse, fine;
    Target t;
    if (!parseNumber("coarse", &coarse) || !parseNumber("fine", &fine) ||
        coarse != floor(coarse) || fine != floor(fine) ||
        !controller.setCodes(static_cast<int>(coarse), static_cast<int>(fine), &t)) {
        server.send(400, "text/plain", "coarse must be a whole number 0 to 1023 and fine 0 to 255");
        return;
    }
    lastSummary = "Raw codes sent: coarse " + String(static_cast<int>(coarse)) + ", fine " +
                  String(static_cast<int>(fine)) + ", about " + String(t.nominalOhms, 1) +
                  " ohm by the model (the meter will differ by the calibration).";
    if (!t.i2cOk) lastSummary += " WARNING: a digipot did not answer over I2C.";
    Serial.printf("Raw codes coarse=%d fine=%d.\n", static_cast<int>(coarse), static_cast<int>(fine));
    redirectHome();
}

void handleSetThermistor() {
    double profile, tempC;
    if (!parseNumber("profile", &profile) || !parseNumber("ntcC", &tempC) ||
        profile < 0 || profile >= thermistorProfileCount() || profile != floor(profile)) {
        server.send(400, "text/plain", "Pick a listed part and enter a temperature");
        return;
    }
    lastProfile = static_cast<int>(profile);
    Target t = controller.setTargetThermistorTempC(lastProfile, tempC);
    lastSummary = String(thermistorProfileName(lastProfile)) + " at " + String(tempC, 1) +
                  " C should read " + String(t.ohms, 1) + " ohm.";
    Serial.printf("Thermistor %d at %.2f C: %.2f ohm.\n", lastProfile, tempC, t.ohms);
    redirectHome();
}

void setup() {
    Serial.begin(115200);
    // Bounded: with USB CDC on boot, an unbounded wait never ends on battery.
    while (!Serial && millis() < 3000) {}

#ifdef PIN_I2C_POWER
    pinMode(PIN_I2C_POWER, OUTPUT);
    digitalWrite(PIN_I2C_POWER, HIGH);
    delay(10);
#endif

    Wire.begin(SDA_PIN, SCL_PIN);

    // The chips power up at mid-scale; start from a known state instead.
    if (!controller.park()) {
        Serial.println("A digipot did not answer over I2C at boot. Check wiring and addresses.");
    }

    prefs.begin("emulator", false);
    String saved = prefs.getString("table", "");
    if (saved.length() > 0 && !controller.calibration().load(saved.c_str())) {
        Serial.println("Saved calibration was unreadable; using the bench defaults.");
    }

    WiFi.softAP(AP_SSID, AP_PASSWORD);
    Serial.printf("Access point \"%s\" up. Connect, then visit http://%s/\n",
                  AP_SSID, WiFi.softAPIP().toString().c_str());

    server.on("/", HTTP_GET, handleRoot);
    server.on("/calibration", HTTP_GET, handleGetCalibration);
    server.on("/resistance", HTTP_POST, handleSetResistance);
    server.on("/measurement", HTTP_POST, handleRecordMeasurement);
    server.on("/calibration/reset", HTTP_POST, handleResetCalibration);
    server.on("/codes", HTTP_POST, handleSetCodes);
    server.on("/thermistor", HTTP_POST, handleSetThermistor);
    server.begin();
}

void loop() {
    server.handleClient();
}
