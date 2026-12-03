#pragma once

#include <cstdint>

#include "digipot_driver.h"

// AD5252 driver over the ESP32's I2C (Wire). Each write is the address byte,
// an instruction byte selecting the RDAC register, then the wiper code
// (datasheet "Single Write Mode"). Only the volatile RDAC register is
// written, so the wiper resets on power-up.
class Ad5252DigipotDriver : public DigipotDriver {
public:
    explicit Ad5252DigipotDriver(uint8_t i2cAddress) : i2cAddress_(i2cAddress) {}

    bool setWiperCode(int channel, int code) override;

private:
    uint8_t i2cAddress_;

    // The AD5252 has RDAC1 and RDAC3. Channel 0 is RDAC1 and channel 1 is RDAC3.
    static constexpr uint8_t kRdac1Instruction = 0x01;
    static constexpr uint8_t kRdac3Instruction = 0x03;
};
