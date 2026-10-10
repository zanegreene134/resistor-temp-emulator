#include "digipot_driver_ad5272_esp32.h"

#include <Wire.h>

bool Ad5272DigipotDriver::unlockRdacWrites() {
    // Command 7 (write control register), data = 0x002: sets C1 (RDAC
    // write protect) = 1 to allow RDAC updates, C0 (50-TP program enable)
    // = 0 to leave the permanent-memory path disabled. Instruction byte
    // is 00 (unused) | 0111 (command 7) | 00 (D9:D8, unused by this
    // command) = 0x1C; data byte is 0x02. Verified against the
    // datasheet's own worked example for command 1 using the same
    // bit-packing (0x0500 -> write 0x100 to RDAC).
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

    // Command 1 (write RDAC), 10-bit data split as D9:D8 in the
    // instruction byte and D7:D0 in the data byte.
    uint8_t instruction = 0x04 | ((code >> 8) & 0x03);
    uint8_t data = code & 0xFF;

    Wire.beginTransmission(i2cAddress_);
    Wire.write(instruction);
    Wire.write(data);
    return Wire.endTransmission() == 0;
}
