// Bench test for the AD5272 (100kOhm digipot) + its driver, alone.
// Type a target resistance in ohms over Serial; sends the matching
// wiper code to the AD5272 and prints what resistance that code should
// produce across A-W, so what you type should match what the meter
// shows directly.
//
// Assumes no external resistor in the A-W path (matches the current
// bench setup: probes go straight on the chip).
#include <Wire.h>

#include "digipot_driver_ad5272_esp32.h"
#include "digipot_map.h"

const int SDA_PIN = 3;            // Feather ESP32-S3 STEMMA QT default
const int SCL_PIN = 4;            // Feather ESP32-S3 STEMMA QT default
const uint8_t I2C_ADDRESS = 0x2F; // confirmed via scanner on the real board, 2026-10-03
const int CHANNEL = 0;            // AD5272 is single-channel

const double kBaseOhms = 0.0;     // no external resistor in this bench setup
// Datasheet typical for the AD5272; not yet cross-checked against this
// specific chip's real measured behavior like the AD5252's was.
const double kWiperResistanceOhms = 35.0;
const double kPotFullScaleOhms = 100000.0;
const int kPotSteps = 1024;

Ad5272DigipotDriver driver(I2C_ADDRESS);

void setup() {
    Serial.begin(115200);
    while (!Serial) {}

#ifdef PIN_I2C_POWER
    pinMode(PIN_I2C_POWER, OUTPUT);
    digitalWrite(PIN_I2C_POWER, HIGH);
    delay(10);
#endif

    Wire.begin(SDA_PIN, SCL_PIN);
    Serial.println("Ready. Type a target resistance in ohms (across A-W) and press enter.");
}

void loop() {
    if (!Serial.available()) {
        return;
    }
    double targetOhms = Serial.parseFloat();
    while (Serial.available()) {
        Serial.read();  // drain the trailing newline
    }

    int code = seriesRheostatWiperCode(targetOhms, kBaseOhms, kWiperResistanceOhms,
                                        kPotFullScaleOhms, kPotSteps);
    bool ok = driver.setWiperCode(CHANNEL, code);
    double expectedOhms = seriesRheostatResistance(code, kBaseOhms, kWiperResistanceOhms,
                                                     kPotFullScaleOhms, kPotSteps);

    Serial.printf(
        "You typed:          %.2f ohm\n"
        "Wiper code sent:    %d (of 0-%d)%s\n"
        "Expect on meter:    %.2f ohm across A-W\n",
        targetOhms, code, kPotSteps - 1, ok ? "" : " -- WRITE FAILED, check I2C wiring",
        expectedOhms);
}
