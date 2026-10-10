// Bench test for the digipot + driver alone, skipping the Pt100 curve.
// Type a target resistance in ohms over Serial; this sends the matching
// wiper code straight to the AD5252 and prints the resistance that code
// should produce across A1-W1, so what you type should match what the
// meter shows directly -- no mental math.
//
// Assumes no external resistor in the A1-W1 path (matches the current
// bench setup: probes go straight on the chip, nothing else in between).
// If a fixed series resistor gets added to the real circuit later, that
// value needs to be passed as baseOhms below instead of 0.
#include <Wire.h>

#include "digipot_driver_esp32.h"
#include "digipot_map.h"

const int SDA_PIN = 3;         // Feather ESP32-S3 STEMMA QT default
const int SCL_PIN = 4;         // Feather ESP32-S3 STEMMA QT default
const uint8_t I2C_ADDRESS = 0x2D; // confirmed via scanner on the real board, 2026-10-03
const int CHANNEL = 0;         // RDAC1 -- the channel wired to the output terminals

const double kBaseOhms = 0.0;  // no external resistor in this bench setup
// Datasheet typical is 75 ohm; this chip consistently reads 5 ohm under
// that prediction (confirmed steady, not random, 2026-10-03), so the
// real wiper resistance for this specific unit is ~70 ohm.
const double kWiperResistanceOhms = 70.0;
const double kPotFullScaleOhms = 1000.0;
const int kPotSteps = 256;

Ad5252DigipotDriver driver(I2C_ADDRESS);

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
    Serial.println("Ready. Type a target resistance in ohms (across A1-W1) and press enter.");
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
    driver.setWiperCode(CHANNEL, code);
    double expectedOhms = seriesRheostatResistance(code, kBaseOhms, kWiperResistanceOhms,
                                                     kPotFullScaleOhms, kPotSteps);

    Serial.printf(
        "You typed:          %.2f ohm\n"
        "Wiper code sent:    %d (of 0-%d)\n"
        "Expect on meter:    %.2f ohm across A1-W1\n",
        targetOhms, code, kPotSteps - 1, expectedOhms);
}
