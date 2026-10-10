#include "temperature_controller.h"

#include "digipot_map.h"
#include "rtd_curve.h"

void TemperatureController::setTargetTempC(double tempC) {
    double targetOhms = pt100Resistance(tempC);
    DualRheostatCodes codes = dualRheostatWiperCodes(
        targetOhms, kFloorOhms, kCoarseFullScaleOhms, kCoarseSteps,
        kFineFullScaleOhms, kFineSteps);
    coarseDriver_->setWiperCode(coarseChannel_, codes.coarseCode);
    fineDriver_->setWiperCode(fineChannel_, codes.fineCode);
}
