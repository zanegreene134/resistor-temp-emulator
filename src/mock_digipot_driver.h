#pragma once

#include "digipot_driver.h"

// Fake DigipotDriver: records the last code written, no real I2C.
class MockDigipotDriver : public DigipotDriver {
public:
    bool setWiperCode(int channel, int code) override {
        lastChannel = channel;
        lastCode = code;
        callCount++;
        return true;
    }

    int lastChannel = -1;
    int lastCode = -1;
    int callCount = 0;
};
