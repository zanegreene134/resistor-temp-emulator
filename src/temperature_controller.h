#pragma once

#include "digipot_driver.h"

// Temperature -> Pt100 resistance -> coarse+fine wiper codes -> two
// DigipotDriver calls. Coarse (AD5272, 100 kOhm/1024 positions) narrows in
// on the target; fine (AD5252, 1 kOhm/256 positions) covers the leftover
// gap -- same split already proven in
// firmware/esp32/resistance_direct_test_combined.ino, now shared with that
// sketch via digipot_map.h instead of duplicated.
class TemperatureController {
public:
    TemperatureController(DigipotDriver* coarseDriver, int coarseChannel,
                           DigipotDriver* fineDriver, int fineChannel)
        : coarseDriver_(coarseDriver), coarseChannel_(coarseChannel),
          fineDriver_(fineDriver), fineChannel_(fineChannel) {}

    void setTargetTempC(double tempC);

private:
    DigipotDriver* coarseDriver_;
    int coarseChannel_;
    DigipotDriver* fineDriver_;
    int fineChannel_;

    static constexpr double kCoarseFullScaleOhms = 100000.0;
    static constexpr int kCoarseSteps = 1024;
    // Datasheet typical for the AD5272; not yet individually calibrated
    // against real hardware (see Ordered Parts note).
    static constexpr double kCoarseWiperOhms = 35.0;

    static constexpr double kFineFullScaleOhms = 1000.0;
    static constexpr int kFineSteps = 256;
    // Datasheet typical for the AD5252 1kOhm version; confirmed close to
    // measured (~70 ohm observed) on real hardware 2026-10-03.
    static constexpr double kFineWiperOhms = 70.0;

    // Fixed series resistance between the two chips (jumper + breadboard
    // contacts); see resistance_direct_test_combined.ino.
    static constexpr double kJunctionOhms = 30.0;
    static constexpr double kFloorOhms = kCoarseWiperOhms + kFineWiperOhms + kJunctionOhms;
};
