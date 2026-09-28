#include "temperature_controller.h"

#include "digipot_map.h"
#include "rtd_curve.h"

void TemperatureController::setTargetTempC(double tempC) {
    double targetOhms = pt100Resistance(tempC);
    int code = seriesRheostatWiperCode(targetOhms, kBaseOhms, kPotFullScaleOhms, kPotSteps);
    driver_->setWiperCode(channel_, code);
}
