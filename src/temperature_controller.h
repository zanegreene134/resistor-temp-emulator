#pragma once

#include "digipot_driver.h"

// Ties the RTD curve and wiper-code mapping together: given a target
// temperature, computes the Pt100 resistance and writes the corresponding
// wiper code to one digipot channel via the DigipotDriver interface.
//
// Assumes a single AD5252 channel (1 kOhm, 256 positions) in series with a
// fixed 100 ohm base resistor -- see src/digipot_map.h/.cpp for the mapping
// math and its resolution limits (~10 usable steps over 0-100 C).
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
