#pragma once

#include "digipot_driver.h"

// Temperature -> Pt100 resistance -> wiper code -> DigipotDriver call.
// Assumes one AD5252 channel (1 kOhm, 256 positions) in series with a
// fixed 100 ohm base resistor; see digipot_map.h for the mapping math.
class TemperatureController {
public:
    TemperatureController(DigipotDriver* driver, int channel)
        : driver_(driver), channel_(channel) {}

    void setTargetTempC(double tempC);

private:
    DigipotDriver* driver_;
    int channel_;

    static constexpr double kPotFullScaleOhms = 1000.0;
    static constexpr int kPotSteps = 256;
    static constexpr double kBaseOhms = 100.0;
};
