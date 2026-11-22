#include "temperature_controller.h"

#include "digipot_map.h"
#include "thermistor_profiles.h"

// Half a fine step: a target this close to either end still counts as reachable.
static const double kEdgeToleranceOhms = 2.0;

Target TemperatureController::setTargetThermistorTempC(int profile, double tempC) {
    return setTargetOhms(thermistorResistance(profile, tempC));
}

Target TemperatureController::setTargetOhms(double desiredOhms) {
    DualRheostatCodes codes = dualRheostatWiperCodes(
        calibration_.requestFor(desiredOhms), kFloorOhms, kCoarseFullScaleOhms, kCoarseSteps,
        kFineFullScaleOhms, kFineSteps);
    // A chip already holding its code is left alone, so a slow sweep does not repeat writes.
    bool coarseOk = true;
    if (codes.coarseCode != lastCoarseCode_) {
        coarseOk = coarseDriver_->setWiperCode(coarseChannel_, codes.coarseCode);
        lastCoarseCode_ = coarseOk ? codes.coarseCode : -1;
    }
    bool fineOk = true;
    if (codes.fineCode != lastFineCode_) {
        fineOk = fineDriver_->setWiperCode(fineChannel_, codes.fineCode);
        lastFineCode_ = fineOk ? codes.fineCode : -1;
    }

    lastTarget_.ohms = desiredOhms;
    lastTarget_.nominalOhms = dualRheostatResistance(
        codes, kFloorOhms, kCoarseFullScaleOhms, kCoarseSteps, kFineFullScaleOhms, kFineSteps);
    lastTarget_.reachable = desiredOhms >= calibration_.floorOhms() - kEdgeToleranceOhms &&
                            desiredOhms <= calibration_.ceilingOhms() + kEdgeToleranceOhms;
    lastTarget_.i2cOk = coarseOk && fineOk;
    lastTarget_.coarseCode = codes.coarseCode;
    lastTarget_.fineCode = codes.fineCode;
    hasTarget_ = true;
    return lastTarget_;
}

bool TemperatureController::recordMeasurement(double measuredOhms) {
    if (!hasTarget_ || !lastTarget_.i2cOk) return false;
    if (!calibration_.record(lastTarget_.nominalOhms, measuredOhms)) return false;
    setTargetOhms(lastTarget_.ohms);
    return true;
}

bool TemperatureController::park() {
    bool coarseOk = coarseDriver_->setWiperCode(coarseChannel_, 0);
    bool fineOk = fineDriver_->setWiperCode(fineChannel_, 0);
    lastCoarseCode_ = coarseOk ? 0 : -1;
    lastFineCode_ = fineOk ? 0 : -1;
    hasTarget_ = false;
    return coarseOk && fineOk;
}

bool TemperatureController::setCodes(int coarseCode, int fineCode, Target* result) {
    if (coarseCode < 0 || coarseCode >= kCoarseSteps) return false;
    if (fineCode < 0 || fineCode >= kFineSteps) return false;

    bool coarseOk = coarseDriver_->setWiperCode(coarseChannel_, coarseCode);
    bool fineOk = fineDriver_->setWiperCode(fineChannel_, fineCode);
    lastCoarseCode_ = coarseOk ? coarseCode : -1;
    lastFineCode_ = fineOk ? fineCode : -1;
    double nominal = dualRheostatResistance({coarseCode, fineCode}, kFloorOhms,
                                            kCoarseFullScaleOhms, kCoarseSteps,
                                            kFineFullScaleOhms, kFineSteps);
    // The hardware no longer matches the last calibrated target.
    hasTarget_ = false;
    *result = {nominal, nominal, true, coarseOk && fineOk, coarseCode, fineCode};
    return true;
}
