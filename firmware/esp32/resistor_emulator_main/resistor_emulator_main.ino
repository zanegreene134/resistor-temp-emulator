// Wires the already-tested TemperatureController to the real AD5252 over
// I2C, so a temperature typed into Serial produces a resistance you can
// check on a bench meter against what test_report.md predicts for the
// same temperature.
//
// Build note: Arduino IDE only compiles source files that live inside the
// sketch's own folder, so temperature_controller.cpp / rtd_curve.cpp /
// digipot_map.cpp / digipot_driver.h (all in ../../../src/) and
// digipot_driver_esp32.cpp/.h (in ../) are symlinked into this folder
// rather than copied, so there's only ever one real copy of each. If
// those symlinks ever go missing (e.g. a zip/non-macOS copy that doesn't
// preserve them), recreate with `ln -s`. If this project moves to
// PlatformIO later, `lib_extra_dirs` in platformio.ini can point at src/
// directly instead and this symlink step goes away.
//
// SDA/SCL below assume the Feather ESP32-S3's STEMMA QT connector; override
// if the scanner sketch shows the digipots are wired elsewhere.
#include <Wire.h>

#include "digipot_driver_esp32.h"
#include "temperature_controller.h"

const int SDA_PIN = 3;         // Feather ESP32-S3 STEMMA QT default
const int SCL_PIN = 4;         // Feather ESP32-S3 STEMMA QT default
const uint8_t I2C_ADDRESS = 0; // TODO: from i2c_scanner (one of 0x2C-0x2F)
const int RTD_CHANNEL = 0;     // RDAC1 -- the channel wired to the Pt100 network

Ad5252DigipotDriver driver(I2C_ADDRESS);
TemperatureController controller(&driver, RTD_CHANNEL);

void setup() {
    Serial.begin(115200);
    while (!Serial) {}

#ifdef PIN_I2C_POWER
    pinMode(PIN_I2C_POWER, OUTPUT);
    digitalWrite(PIN_I2C_POWER, HIGH);
    delay(10);
#endif

    if (I2C_ADDRESS == 0) {
        Serial.println("Fill in I2C_ADDRESS from the scanner sketch before "
                        "running this.");
        while (true) {}
    }

    Wire.begin(SDA_PIN, SCL_PIN);
    Serial.println("Ready. Type a target temperature in C and press enter.");
}

void loop() {
    if (!Serial.available()) {
        return;
    }
    double tempC = Serial.parseFloat();
    while (Serial.available()) {
        Serial.read();  // drain the trailing newline
    }
    controller.setTargetTempC(tempC);
    Serial.printf("Sent wiper code for %.2f C -- check the meter now.\n", tempC);
}
