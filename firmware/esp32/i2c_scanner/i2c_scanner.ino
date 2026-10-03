// Confirms two things before anything else gets wired up: which ESP32-S3
// GPIO pins are actually SDA/SCL on this board, and what 7-bit address the
// AD5252 answers to (set by how its AD0/AD1 pins got tied to GND/VDD).
// Per the AD5252 datasheet, that address is 0b0101100-0b0101111 (0x2C-0x2F)
// depending on AD0/AD1 state -- expect one of those four to show up.
//
// Defaults below assume the digipots are wired through the Feather
// ESP32-S3's STEMMA QT connector (SDA=GPIO3, SCL=GPIO4) rather than loose
// GPIO. If Cole actually soldered to different pins, override these.
#include <Wire.h>

const int SDA_PIN = 3;   // Feather ESP32-S3 STEMMA QT default; override if wired elsewhere
const int SCL_PIN = 4;   // Feather ESP32-S3 STEMMA QT default; override if wired elsewhere

void setup() {
    Serial.begin(115200);
    while (!Serial) {}

#ifdef PIN_I2C_POWER
    // The STEMMA QT connector's power rail is gated by this pin. Skipping
    // it is the most likely reason nothing shows up in the scan below.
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
        Serial.println("Nothing responded. Wrong SDA/SCL pins is the most "
                        "likely cause -- try other candidates before "
                        "suspecting the chip.");
    } else {
        Serial.printf("%d device(s) found.\n", found);
    }
}

void loop() {}
