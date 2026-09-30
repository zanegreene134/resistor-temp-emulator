// extern "C" wrappers so pytest can call the real C++ via ctypes.
#include "digipot_map.h"
#include "mock_digipot_driver.h"
#include "rtd_curve.h"
#include "temperature_controller.h"

extern "C" {

double c_pt100Resistance(double tempC) {
    return pt100Resistance(tempC);
}

int c_seriesRheostatWiperCode(double targetOhms, double baseOhms,
                               double potFullScaleOhms, int steps) {
    return seriesRheostatWiperCode(targetOhms, baseOhms, potFullScaleOhms, steps);
}

double c_seriesRheostatResistance(int wiperCode, double baseOhms,
                                   double potFullScaleOhms, int steps) {
    return seriesRheostatResistance(wiperCode, baseOhms, potFullScaleOhms, steps);
}

void c_temperatureControllerRun(double tempC, int* outChannel, int* outCode) {
    MockDigipotDriver driver;
    TemperatureController controller(&driver, /*channel=*/0);
    controller.setTargetTempC(tempC);
    *outChannel = driver.lastChannel;
    *outCode = driver.lastCode;
}

}  // extern "C"
