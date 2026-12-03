// Lists every I2C address that answers, to check the SDA/SCL pins and the
// digipot addresses (the AD5252 is one of 0x2C to 0x2F, set by its AD0 and
// AD1 pins). Pins default to the Feather's STEMMA QT connector.
#include <Wire.h>

const int SDA_PIN = 3;
const int SCL_PIN = 4;

void setup() {
    Serial.begin(115200);
    while (!Serial) {}

#ifdef PIN_I2C_POWER
    // The STEMMA QT connector is powered through this pin.
    pinMode(PIN_I2C_POWER, OUTPUT);
    digitalWrite(PIN_I2C_POWER, HIGH);
    delay(10);
#endif

    Wire.begin(SDA_PIN, SCL_PIN);
    Serial.println("Scanning I2C bus...");

    int found = 0;
    for (uint8_t addr = 0x08; addr < 0x78; addr++) {
        Wire.beginTransmission(addr);
        uint8_t result = Wire.endTransmission();
        if (result == 0) {
            Serial.printf("Device found at 0x%02X\n", addr);
            found++;
        }
    }

    if (found == 0) {
        Serial.println("Nothing responded. Check the SDA and SCL pins.");
    } else {
        Serial.printf("%d device(s) found.\n", found);
    }
}

void loop() {}
