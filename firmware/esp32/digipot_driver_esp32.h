#pragma once

#include <cstdint>

// Expects digipot_driver.h copied alongside this file (Arduino sketch
// compilation only searches the sketch's own folder, not relative paths
// out to src/) -- see the build note in resistor_emulator_main.ino.
#include "digipot_driver.h"

// Real AD5252 driver over the ESP32's I2C (Wire) peripheral. Protocol is
// from the AD5251/AD5252 datasheet's "Single Write Mode" (Figure 7):
// slave address byte, then one instruction byte (RDAC register select),
// then one data byte (the wiper code). This writes the volatile RDAC
// register only, not EEMEM -- the wiper resets on power-up until/unless
// something later also does an EEMEM write.
//
// TODO(Cole/Zane): confirm kI2cAddress with the scanner sketch once you
// know how AD0/AD1 are tied on the board (one of 0x2C-0x2F).
class Ad5252DigipotDriver : public DigipotDriver {
public:
    explicit Ad5252DigipotDriver(uint8_t i2cAddress) : i2cAddress_(i2cAddress) {}

    bool setWiperCode(int channel, int code) override;

private:
    uint8_t i2cAddress_;

    // RDAC instruction byte per Table 6 (CMD/REG=0, EE/RDAC=0, A4-A0 = RDAC
    // address). The AD5252 only exposes RDAC1 and RDAC3 -- channel 0 maps
    // to RDAC1, channel 1 maps to RDAC3, matching how TemperatureController
    // numbers its channels today.
    static constexpr uint8_t kRdac1Instruction = 0x01;
    static constexpr uint8_t kRdac3Instruction = 0x03;
};
