#pragma once

// Abstraction over "set this digipot channel to this wiper code."
// The real implementation (I2C writes to the AD5252/AD5272) doesn't exist
// yet since it needs actual hardware to test against. Everything above this
// interface (temperature -> resistance -> wiper code -> setWiperCode call)
// is real, tested logic today; only the class that implements this
// interface on real I2C hardware is still a placeholder.
class DigipotDriver {
public:
    virtual ~DigipotDriver() = default;
    virtual bool setWiperCode(int channel, int code) = 0;
};
