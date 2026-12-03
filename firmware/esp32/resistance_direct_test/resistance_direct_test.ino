// Bench test for the AD5252 alone. Type a resistance in ohms over Serial and
// the sketch sends the matching wiper code and prints what the meter should
// read across A1 and W1. No external resistor is in the path.
#include <Wire.h>

#include "digipot_driver_esp32.h"
#include "digipot_map.h"

const int SDA_PIN = 3;
const int SCL_PIN = 4;
const uint8_t I2C_ADDRESS = 0x2D;
const int CHANNEL = 0;  // RDAC1

const double kBaseOhms = 0.0;
// The datasheet says 75 ohm. This chip reads about 5 ohm lower, steadily.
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
