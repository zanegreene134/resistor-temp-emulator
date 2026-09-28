#pragma once

#include "digipot_driver.h"

// Fake DigipotDriver for tests: records the last code written to each
// channel instead of doing any real I2C. Lets the controller logic below
// be fully tested before real hardware exists.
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
