#include "digipot_driver_esp32.h"

#include <Wire.h>

bool Ad5252DigipotDriver::setWiperCode(int channel, int code) {
    if (code < 0 || code > 255) {
        return false;
    }

    uint8_t instruction;
    switch (channel) {
        case 0:
            instruction = kRdac1Instruction;
            break;
        case 1:
            instruction = kRdac3Instruction;
            break;
        default:
            return false;
    }

    Wire.beginTransmission(i2cAddress_);
    Wire.write(instruction);
    Wire.write(static_cast<uint8_t>(code));
    return Wire.endTransmission() == 0;
}
