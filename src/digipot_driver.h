#pragma once

// Sets one digipot channel to a wiper code.
class DigipotDriver {
public:
    virtual ~DigipotDriver() = default;
    virtual bool setWiperCode(int channel, int code) = 0;
};
