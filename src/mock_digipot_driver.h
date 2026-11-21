#pragma once

#include "digipot_driver.h"

// Fake DigipotDriver: records the last code written, no real I2C. Set
// failing to imitate a chip that does not answer.
class MockDigipotDriver : public DigipotDriver {
public:
    bool setWiperCode(int channel, int code) override {
        if (failing) return false;
        lastChannel = channel;
        lastCode = code;
        callCount++;
        return true;
    }

    int lastChannel = -1;
    int lastCode = -1;
    int callCount = 0;
    bool failing = false;
};
