#pragma once

#include <cstdint>

// Expects digipot_driver.h copied/symlinked alongside this file.
#include "digipot_driver.h"

// Real AD5272 driver over the ESP32's I2C (Wire) peripheral. Protocol is
// from the AD5272/AD5274 datasheet's Theory of Operation section (Command
// Operation Truth Table, Table 12; Write Protection section).
//
// IMPORTANT: on power-up this chip ignores wiper writes until its RDAC
// write-protect bit is cleared via a one-time control-register write
// (Command 7). setWiperCode() sends that unlock before every write --
// cheap and harmless to repeat, and avoids relying on the caller to
// remember a separate init step. This driver only ever uses Command 1
// (write RDAC, volatile) and Command 7 (control register) -- it never
// sends Command 3 (store to 50-TP memory), which is permanent and
// limited to 50 uses for the life of the chip. Don't add that command
// here without a very deliberate reason.
class Ad5272DigipotDriver : public DigipotDriver {
public:
    explicit Ad5272DigipotDriver(uint8_t i2cAddress) : i2cAddress_(i2cAddress) {}

    // channel is ignored -- the AD5272 is single-channel, unlike the
    // AD5252. Only channel 0 is accepted, to catch a caller mistakenly
    // assuming multi-channel behavior.
    bool setWiperCode(int channel, int code) override;

private:
    uint8_t i2cAddress_;

    bool unlockRdacWrites();
};
