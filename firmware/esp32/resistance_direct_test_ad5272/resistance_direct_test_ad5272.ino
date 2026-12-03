// Bench test for the AD5272 alone. Type a resistance in ohms over Serial and
// the sketch sends the matching wiper code and prints what the meter should
// read across A and W. No external resistor is in the path.
#include <Wire.h>

#include "digipot_driver_ad5272_esp32.h"
#include "digipot_map.h"

const int SDA_PIN = 3;
const int SCL_PIN = 4;
const uint8_t I2C_ADDRESS = 0x2F;
const int CHANNEL = 0;

const double kBaseOhms = 0.0;
// Datasheet typical.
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
