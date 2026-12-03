#include "digipot_driver_ad5272_esp32.h"

#include <Wire.h>

bool Ad5272DigipotDriver::unlockRdacWrites() {
    // Command 7 (control register). Data 0x02 sets C1 to allow RDAC writes and
    // leaves C0 (50-TP programming) off. Instruction byte is 0x1C.
    Wire.beginTransmission(i2cAddress_);
    Wire.write(0x1C);
    Wire.write(0x02);
    return Wire.endTransmission() == 0;
}

bool Ad5272DigipotDriver::setWiperCode(int channel, int code) {
    if (channel != 0 || code < 0 || code > 1023) {
        return false;
    }

    if (!unlockRdacWrites()) {
        return false;
    }

    // Command 1 (write RDAC). The 10-bit code is split across both bytes:
    // D9:D8 in the instruction, D7:D0 in the data.
    uint8_t instruction = 0x04 | ((code >> 8) & 0x03);
    uint8_t data = code & 0xFF;

    Wire.beginTransmission(i2cAddress_);
    Wire.write(instruction);
    Wire.write(data);
    return Wire.endTransmission() == 0;
}
