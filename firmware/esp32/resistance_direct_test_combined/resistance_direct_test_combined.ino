// Bench test for BOTH digipots together, measured end-to-end across both
// boards (per the real project design: the AD5252 fine-tunes the AD5272's
// coarse steps to hit a precise combined resistance).
//
// Type a target resistance in ohms over Serial. The AD5272 (coarse,
// ~98 ohm/step) gets set to the largest step that doesn't overshoot the
// target; the AD5252 (fine, ~3.9 ohm/step) then covers the leftover gap,
// which is always smaller than one AD5272 step -- so it always fits
// within the AD5252's own 1000 ohm range.
//
// Assumes no external resistor in the path: measuring straight across
// the AD5252's A1 terminal to the AD5272's W terminal (the two outer
// ends of the series chain), nothing else in between.
#include <Wire.h>

#include "digipot_driver_esp32.h"
#include "digipot_driver_ad5272_esp32.h"
#include "digipot_map.h"

const int SDA_PIN = 3;             // Feather ESP32-S3 STEMMA QT default
const int SCL_PIN = 4;             // Feather ESP32-S3 STEMMA QT default
const uint8_t I2C_ADDRESS_5252 = 0x2D; // confirmed via scanner, 2026-10-03
const uint8_t I2C_ADDRESS_5272 = 0x2F; // confirmed via scanner, 2026-10-03
const int CHANNEL_5252 = 0;        // RDAC1

// AD5252 (fine): datasheet typical wiper resistance is 75 ohm, but this
// specific chip measured consistently ~5 ohm under that -- see
// resistance_direct_test.ino for how that was found.
const double kWiperOhms5252 = 70.0;
const double kFullScaleOhms5252 = 1000.0;
const int kSteps5252 = 256;
const double kStepOhms5252 = kFullScaleOhms5252 / (kSteps5252 - 1);

// AD5272 (coarse): datasheet typical, not yet individually calibrated
// against this specific chip.
const double kWiperOhms5272 = 35.0;
const double kFullScaleOhms5272 = 100000.0;
const int kSteps5272 = 1024;
const double kStepOhms5272 = kFullScaleOhms5272 / (kSteps5272 - 1);

// Extra series resistance specific to this combined circuit -- the
// AD5252-W1-to-AD5272-A jumper wire plus its two breadboard contact
// points, neither of which exists in the single-chip test sketches.
// Rough estimate from consistently reading 20-40 ohm under target on
// real hardware, 2026-10-03; refine with more data if it drifts.
const double kJunctionResistanceOhms = 30.0;

Ad5252DigipotDriver driver5252(I2C_ADDRESS_5252);
Ad5272DigipotDriver driver5272(I2C_ADDRESS_5272);

void setup() {
    Serial.begin(115200);
    while (!Serial) {}

#ifdef PIN_I2C_POWER
    pinMode(PIN_I2C_POWER, OUTPUT);
    digitalWrite(PIN_I2C_POWER, HIGH);
    delay(10);
#endif

    Wire.begin(SDA_PIN, SCL_PIN);
    Serial.println("Ready. Type a combined target resistance in ohms and press enter.");
}

void loop() {
    if (!Serial.available()) {
        return;
    }
    double targetOhms = Serial.parseFloat();
    while (Serial.available()) {
        Serial.read();  // drain the trailing newline
    }

    double floorOhms = kWiperOhms5252 + kWiperOhms5272 + kJunctionResistanceOhms;
    double maxOhms = floorOhms + kFullScaleOhms5252 + kFullScaleOhms5272;
    double remaining = targetOhms - floorOhms;
    if (remaining < 0.0) remaining = 0.0;
    if (remaining > kFullScaleOhms5252 + kFullScaleOhms5272) {
        remaining = kFullScaleOhms5252 + kFullScaleOhms5272;
    }

    int code5272 = static_cast<int>(remaining / kStepOhms5272);
    if (code5272 > kSteps5272 - 1) code5272 = kSteps5272 - 1;
    double coarseOhms = code5272 * kStepOhms5272;

    double fineRemaining = remaining - coarseOhms;
    // fineRemaining already excludes both wiper resistances (handled via
    // floorOhms above), so base=0 and wiperResistance=0 here -- passing
    // kWiperOhms5252 again would double-subtract it.
    int code5252 = seriesRheostatWiperCode(fineRemaining, 0.0, 0.0,
                                            kFullScaleOhms5252, kSteps5252);
    double fineOhms = seriesRheostatResistance(code5252, 0.0, 0.0,
                                                kFullScaleOhms5252, kSteps5252);

    bool ok5272 = driver5272.setWiperCode(0, code5272);
    bool ok5252 = driver5252.setWiperCode(CHANNEL_5252, code5252);

    double expectedTotal = floorOhms + coarseOhms + fineOhms;

    Serial.printf(
        "You typed:            %.2f ohm (range %.0f-%.0f achievable)\n"
        "AD5272 (coarse) code: %d of %d%s\n"
        "AD5252 (fine) code:   %d of %d%s\n"
        "Expect on meter:      %.2f ohm across AD5252 A1 -- AD5272 W\n",
        targetOhms, floorOhms, maxOhms,
        code5272, kSteps5272 - 1, ok5272 ? "" : " -- WRITE FAILED",
        code5252, kSteps5252 - 1, ok5252 ? "" : " -- WRITE FAILED",
        expectedTotal);
}
