#pragma once

#include <cstdint>

#include "digipot_driver.h"

// AD5272 driver over the ESP32's I2C (Wire). After power-up the chip ignores
// wiper writes until the RDAC write-protect bit is cleared (command 7), so
// setWiperCode() sends that unlock before every write. The only other
// command used is 1 (write RDAC, volatile). Command 3 (store to 50-TP memory)
// is never sent, since that memory can only be written 50 times.
class Ad5272DigipotDriver : public DigipotDriver {
public:
    explicit Ad5272DigipotDriver(uint8_t i2cAddress) : i2cAddress_(i2cAddress) {}

    // The AD5272 has one channel, so only channel 0 is accepted.
    bool setWiperCode(int channel, int code) override;

private:
    uint8_t i2cAddress_;

    bool unlockRdacWrites();
};
