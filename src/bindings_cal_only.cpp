// Tiny extern "C" surface over Calibration alone, so a test can build it with a
// different calibration_defaults.inc. Not part of the firmware.
#include "calibration.h"

extern "C" {
void* c_calNew() { return new Calibration(); }
double c_calRequestFor(void* cal, double desiredOhms) {
    return static_cast<Calibration*>(cal)->requestFor(desiredOhms);
}
}
