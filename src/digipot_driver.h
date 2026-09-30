#pragma once

// "Set this digipot channel to this wiper code." Real I2C implementation
// pending hardware; everything calling this interface is tested today.
class DigipotDriver {
public:
    virtual ~DigipotDriver() = default;
    virtual bool setWiperCode(int channel, int code) = 0;
};
