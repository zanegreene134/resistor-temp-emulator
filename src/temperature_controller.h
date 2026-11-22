#pragma once

#include "calibration.h"
#include "digipot_driver.h"

// What one setTarget call did.
struct Target {
    double ohms;         // resistance the caller asked for
    double nominalOhms;  // what the model says the codes sent are worth
    bool reachable;      // ohms is between the meter floor and ceiling
    bool i2cOk;          // both digipots acknowledged the write
    int coarseCode;
    int fineCode;
};

// Resistance -> calibrated request -> coarse+fine wiper codes -> two
// DigipotDriver calls. Coarse (AD5272, 100 kOhm/1024 positions) narrows in
// on the target; fine (AD5252, 1 kOhm/256 positions) covers the leftover
// gap -- same split already proven in
// firmware/esp32/resistance_direct_test_combined.ino, now shared with that
// sketch via digipot_map.h instead of duplicated.
//
// Every entry point (thermistor temperature, plain ohms) ends in setTargetOhms,
// so a correction learned there applies to all of them.
class TemperatureController {
public:
    TemperatureController(DigipotDriver* coarseDriver, int coarseChannel,
                           DigipotDriver* fineDriver, int fineChannel)
        : coarseDriver_(coarseDriver), coarseChannel_(coarseChannel),
          fineDriver_(fineDriver), fineChannel_(fineChannel) {}

    Target setTargetThermistorTempC(int profile, double tempC);
    Target setTargetOhms(double desiredOhms);

    // Meter reading for the last target. Teaches the calibration, then sends
    // the same target again with the correction. False if nothing has been
    // set yet or the calibration refused the reading.
    bool recordMeasurement(double measuredOhms);

    // Both wipers to code 0 (the lowest resistance) and forget the target.
    // The chips power up at mid-scale, so call this once at boot to start
    // from a known state. False if either chip did not answer.
    bool park();

    // Raw codes straight to the chips, no calibration. For bring-up. Returns
    // false (and sends nothing) for a code outside 0..1023 / 0..255. The
    // result's ohms and nominalOhms are both the model's value for the codes.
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
    // Last code each chip really took, or -1 if unknown (never written, or the write failed).
    int lastCoarseCode_ = -1;
    int lastFineCode_ = -1;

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
