#pragma once

#include "calibration.h"
#include "digipot_driver.h"

// Result of one setTarget call.
struct Target {
    double ohms;         // resistance asked for
    double nominalOhms;  // what the model says the codes are worth
    bool reachable;      // ohms is between the meter floor and ceiling
    bool i2cOk;          // both digipots acknowledged the write
    int coarseCode;
    int fineCode;
};

// Turns a resistance into a calibrated request, then coarse and fine wiper
// codes, then two driver calls. The coarse chip (AD5272, 100 kOhm, 1024
// positions) gets close and the fine chip (AD5252, 1 kOhm, 256 positions)
// covers the rest.
//
// Every entry point ends in setTargetOhms, so a correction learned there
// applies to all of them.
class TemperatureController {
public:
    TemperatureController(DigipotDriver* coarseDriver, int coarseChannel,
                           DigipotDriver* fineDriver, int fineChannel)
        : coarseDriver_(coarseDriver), coarseChannel_(coarseChannel),
          fineDriver_(fineDriver), fineChannel_(fineChannel) {}

    Target setTargetThermistorTempC(int profile, double tempC);
    Target setTargetOhms(double desiredOhms);

    // Meter reading for the last target. Teaches the calibration, then sends
    // the target again with the correction. False if no target is set or the
    // calibration refused the reading.
    bool recordMeasurement(double measuredOhms);

    // Both wipers to code 0 and forget the target. The chips power up at
    // mid-scale, so call this once at boot. False if either chip did not answer.
    bool park();

    // Raw codes straight to the chips, no calibration. False (and nothing is
    // sent) for a code outside 0..1023 or 0..255.
    bool setCodes(int coarseCode, int fineCode, Target* result);

    bool hasTarget() const { return hasTarget_; }
    const Target& lastTarget() const { return lastTarget_; }
    Calibration& calibration() { return calibration_; }
    const Calibration& calibration() const { return calibration_; }

private:
    DigipotDriver* coarseDriver_;
    int coarseChannel_;
    DigipotDriver* fineDriver_;
    int fineChannel_;
    Calibration calibration_;
    Target lastTarget_ = {0.0, 0.0, false, true, 0, 0};
    bool hasTarget_ = false;
    // Last code each chip accepted, or -1 if unknown.
    int lastCoarseCode_ = -1;
    int lastFineCode_ = -1;

    static constexpr double kCoarseFullScaleOhms = 100000.0;
    static constexpr int kCoarseSteps = 1024;
    static constexpr double kCoarseWiperOhms = 35.0;  // datasheet typical

    static constexpr double kFineFullScaleOhms = 1000.0;
    static constexpr int kFineSteps = 256;
    static constexpr double kFineWiperOhms = 70.0;  // about what we measured

    // Contact resistance between the two chips.
    static constexpr double kJunctionOhms = 30.0;
    static constexpr double kFloorOhms = kCoarseWiperOhms + kFineWiperOhms + kJunctionOhms;
};
