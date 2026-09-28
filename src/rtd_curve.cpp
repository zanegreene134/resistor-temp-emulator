#include "rtd_curve.h"

namespace {
constexpr double kR0 = 100.0;       // ohms at 0 deg C (Pt100)
constexpr double kA = 3.9083e-3;    // IEC 60751 Callendar-Van Dusen coefficients
constexpr double kB = -5.775e-7;
constexpr double kC = -4.183e-12;   // only used below 0 deg C
}  // namespace

double pt100Resistance(double tempC) {
    double r = kR0 * (1.0 + kA * tempC + kB * tempC * tempC);
    if (tempC < 0.0) {
        r += kR0 * kC * (tempC - 100.0) * tempC * tempC * tempC;
    }
    return r;
}
