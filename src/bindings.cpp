// extern "C" wrappers so pytest can call the real C++ via ctypes.
#include <cstdio>
#include "calibration.h"
#include "digipot_map.h"
#include "mock_digipot_driver.h"
#include "thermistor_profiles.h"
#include "sweep.h"
#include "temperature_controller.h"

extern "C" {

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

void c_targetOhmsControllerRun(double targetOhms, int* outCoarseCode, int* outFineCode) {
    MockDigipotDriver coarseDriver;
    MockDigipotDriver fineDriver;
    TemperatureController controller(&coarseDriver, /*coarseChannel=*/0,
                                      &fineDriver, /*fineChannel=*/0);
    controller.setTargetOhms(targetOhms);
    *outCoarseCode = coarseDriver.lastCode;
    *outFineCode = fineDriver.lastCode;
}

int c_thermistorProfileCount() { return thermistorProfileCount(); }

const char* c_thermistorProfileName(int profile) { return thermistorProfileName(profile); }

double c_thermistorResistance(int profile, double tempC) {
    return thermistorResistance(profile, tempC);
}

double c_thermistorTempAtResistance(int profile, double ohms) {
    return thermistorTempAtResistance(profile, ohms);
}

int c_thermistorTempRange(int profile, double minOhms, double maxOhms,
                          double* outMinTempC, double* outMaxTempC) {
    return thermistorTempRange(profile, minOhms, maxOhms, outMinTempC, outMaxTempC) ? 1 : 0;
}

void* c_calNew() { return new Calibration(); }
void c_calFree(void* cal) { delete static_cast<Calibration*>(cal); }
void c_calReset(void* cal) { static_cast<Calibration*>(cal)->reset(); }
double c_calRequestFor(void* cal, double desiredOhms) {
    return static_cast<Calibration*>(cal)->requestFor(desiredOhms);
}
int c_calRecord(void* cal, double nominalOhms, double measuredOhms) {
    return static_cast<Calibration*>(cal)->record(nominalOhms, measuredOhms) ? 1 : 0;
}
int c_calPointCount(void* cal) { return static_cast<Calibration*>(cal)->pointCount(); }
double c_calFloorOhms(void* cal) { return static_cast<Calibration*>(cal)->floorOhms(); }
double c_calCeilingOhms(void* cal) { return static_cast<Calibration*>(cal)->ceilingOhms(); }
int c_calSerialize(void* cal, char* out, int size) {
    std::string text = static_cast<Calibration*>(cal)->serialize();
    std::snprintf(out, size, "%s", text.c_str());
    return static_cast<int>(text.size());
}
int c_calLoad(void* cal, const char* text) {
    return static_cast<Calibration*>(cal)->load(text) ? 1 : 0;
}

struct Rig {
    MockDigipotDriver coarse;
    MockDigipotDriver fine;
    TemperatureController controller{&coarse, 0, &fine, 0};
};

struct RigResult {
    double ohms;
    double nominal;
    int reachable;
    int coarse;
    int fine;
    int i2cOk;
};

static void fillResult(const Target& t, RigResult* out) {
    *out = {t.ohms, t.nominalOhms, t.reachable ? 1 : 0, t.coarseCode, t.fineCode, t.i2cOk ? 1 : 0};
}

void* c_rigNew() { return new Rig(); }
void c_rigFree(void* rig) { delete static_cast<Rig*>(rig); }
void* c_rigCalibration(void* rig) { return &static_cast<Rig*>(rig)->controller.calibration(); }

void c_rigSetOhms(void* rig, double ohms, RigResult* out) {
    fillResult(static_cast<Rig*>(rig)->controller.setTargetOhms(ohms), out);
}

int c_rigSetThermistor(void* rig, int profile, double tempC, RigResult* out) {
    if (profile < 0 || profile >= thermistorProfileCount()) return 0;
    fillResult(static_cast<Rig*>(rig)->controller.setTargetThermistorTempC(profile, tempC), out);
    return 1;
}

int c_rigRecordMeasurement(void* rig, double measuredOhms) {
    return static_cast<Rig*>(rig)->controller.recordMeasurement(measuredOhms) ? 1 : 0;
}

int c_rigLastTarget(void* rig, RigResult* out) {
    auto& controller = static_cast<Rig*>(rig)->controller;
    fillResult(controller.lastTarget(), out);
    return controller.hasTarget() ? 1 : 0;
}

void c_rigPark(void* rig) { static_cast<Rig*>(rig)->controller.park(); }
int c_rigHasTarget(void* rig) { return static_cast<Rig*>(rig)->controller.hasTarget() ? 1 : 0; }
void c_rigMockCodes(void* rig, int* coarse, int* fine) {
    *coarse = static_cast<Rig*>(rig)->coarse.lastCode;
    *fine = static_cast<Rig*>(rig)->fine.lastCode;
}
void c_rigMockCallCounts(void* rig, int* coarse, int* fine) {
    *coarse = static_cast<Rig*>(rig)->coarse.callCount;
    *fine = static_cast<Rig*>(rig)->fine.callCount;
}
// Runs a whole sweep on a simulated clock through the controller. One row per tick, ending on
// the tick that reaches the end. Returns the row count, or 0 if the sweep is refused.
int c_rigRunSweep(void* rig, int profile, double fromC, double toC, double seconds, int mode,
                  int tickMs, int capacity, double* tMs, double* ohms, double* nominal,
                  int* coarse, int* fine) {
    if (mode != 0 && mode != 1) return 0;
    auto& controller = static_cast<Rig*>(rig)->controller;
    Sweep sweep;
    if (!sweep.start(profile, fromC, toC, seconds,
                     mode == 0 ? SweepMode::Temperature : SweepMode::Resistance,
                     controller.calibration().floorOhms(), controller.calibration().ceilingOhms(), 0)) {
        return 0;
    }
    int n = 0;
    for (uint32_t now = 0; n < capacity; now += tickMs) {
        SweepPoint p = sweep.at(now);
        Target t = controller.setTargetOhms(p.ohms);
        tMs[n] = now;
        ohms[n] = p.ohms;
        nominal[n] = t.nominalOhms;
        coarse[n] = t.coarseCode;
        fine[n] = t.fineCode;
        ++n;
        if (p.state == SweepState::Finished) break;
    }
    return n;
}

void c_rigFailI2c(void* rig, int failing) {
    static_cast<Rig*>(rig)->coarse.failing = failing != 0;
    static_cast<Rig*>(rig)->fine.failing = failing != 0;
}
int c_rigSetCodes(void* rig, int coarse, int fine, RigResult* out) {
    Target t;
    if (!static_cast<Rig*>(rig)->controller.setCodes(coarse, fine, &t)) return 0;
    fillResult(t, out);
    return 1;
}

struct SweepResult {
    double tempC;
    double ohms;
    double progress;
    int state;
};

void* c_sweepNew() { return new Sweep(); }
void c_sweepFree(void* sweep) { delete static_cast<Sweep*>(sweep); }
// mode: 0 temperature, 1 resistance; anything else is refused.
int c_sweepStart(void* sweep, int profile, double fromC, double toC, double seconds, int mode,
                 double minOhms, double maxOhms, uint32_t nowMs) {
    if (mode != 0 && mode != 1) return 0;
    return static_cast<Sweep*>(sweep)->start(profile, fromC, toC, seconds,
                                            mode == 0 ? SweepMode::Temperature : SweepMode::Resistance,
                                            minOhms, maxOhms, nowMs) ? 1 : 0;
}
void c_sweepStop(void* sweep) { static_cast<Sweep*>(sweep)->stop(); }
int c_sweepState(void* sweep) { return static_cast<int>(static_cast<Sweep*>(sweep)->state()); }
void c_sweepAt(void* sweep, uint32_t nowMs, SweepResult* out) {
    SweepPoint p = static_cast<Sweep*>(sweep)->at(nowMs);
    *out = {p.tempC, p.ohms, p.progress, static_cast<int>(p.state)};
}

}  // extern "C"
