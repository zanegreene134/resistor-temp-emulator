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
                               double wiperResistanceOhms,
                               double potFullScaleOhms, int steps) {
    return seriesRheostatWiperCode(targetOhms, baseOhms, wiperResistanceOhms,
                                    potFullScaleOhms, steps);
}

double c_seriesRheostatResistance(int wiperCode, double baseOhms,
                                   double wiperResistanceOhms,
                                   double potFullScaleOhms, int steps) {
    return seriesRheostatResistance(wiperCode, baseOhms, wiperResistanceOhms,
                                     potFullScaleOhms, steps);
}

void c_dualRheostatWiperCodes(double targetOhms, double floorOhms,
                               double coarseFullScaleOhms, int coarseSteps,
                               double fineFullScaleOhms, int fineSteps,
                               int* outCoarseCode, int* outFineCode) {
    DualRheostatCodes codes = dualRheostatWiperCodes(
        targetOhms, floorOhms, coarseFullScaleOhms, coarseSteps,
        fineFullScaleOhms, fineSteps);
    *outCoarseCode = codes.coarseCode;
    *outFineCode = codes.fineCode;
}

double c_dualRheostatResistance(int coarseCode, int fineCode, double floorOhms,
                                 double coarseFullScaleOhms, int coarseSteps,
                                 double fineFullScaleOhms, int fineSteps) {
    return dualRheostatResistance({coarseCode, fineCode}, floorOhms,
                                   coarseFullScaleOhms, coarseSteps,
                                   fineFullScaleOhms, fineSteps);
}

void c_temperatureControllerRun(double tempC, int* outCoarseCode, int* outFineCode) {
    MockDigipotDriver coarseDriver;
    MockDigipotDriver fineDriver;
    TemperatureController controller(&coarseDriver, /*coarseChannel=*/0,
                                      &fineDriver, /*fineChannel=*/0);
    controller.setTargetTempC(tempC);
    *outCoarseCode = coarseDriver.lastCode;
    *outFineCode = fineDriver.lastCode;
}

}  // extern "C"
