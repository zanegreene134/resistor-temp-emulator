#include <cmath>
#include <cstdio>

#include "../src/digipot_map.h"
#include "../src/rtd_curve.h"

namespace {
// AD5252 dual-channel digipot: 1 kOhm full scale, 256 positions (one channel).
constexpr double kPotFullScaleOhms = 1000.0;
constexpr int kPotSteps = 256;

// Fixed series resistor assumed to set the 0 deg C baseline (100 ohms).
// This is a placeholder pending confirmation of the actual breadboard value.
constexpr double kBaseOhms = 100.0;
}  // namespace

int main() {
    bool ok = true;

    // Round-trip every 10 deg C from 0-100 and check the achieved
    // resistance is within one half-step of the true curve value.
    const double halfStepOhms = (kPotFullScaleOhms / (kPotSteps - 1)) / 2.0;

    for (int tempC = 0; tempC <= 100; tempC += 10) {
        double target = pt100Resistance(static_cast<double>(tempC));
        int code = seriesRheostatWiperCode(target, kBaseOhms, kPotFullScaleOhms, kPotSteps);
        double achieved = seriesRheostatResistance(code, kBaseOhms, kPotFullScaleOhms, kPotSteps);
        double error = std::fabs(achieved - target);

        if (error > halfStepOhms + 1e-9) {
            std::printf("FAIL: %d C target=%.4f achieved=%.4f (code=%d) error=%.4f > half-step %.4f\n",
                        tempC, target, achieved, code, error, halfStepOhms);
            ok = false;
        } else {
            std::printf("PASS: %d C target=%.4f achieved=%.4f (code=%d) error=%.4f\n",
                        tempC, target, achieved, code, error);
        }
    }

    // Boundary checks: code must never leave the valid [0, steps-1] range,
    // even for out-of-curve-range inputs.
    int belowRange = seriesRheostatWiperCode(0.0, kBaseOhms, kPotFullScaleOhms, kPotSteps);
    int aboveRange = seriesRheostatWiperCode(10000.0, kBaseOhms, kPotFullScaleOhms, kPotSteps);
    if (belowRange != 0 || aboveRange != kPotSteps - 1) {
        std::printf("FAIL: clamping broken (belowRange=%d, aboveRange=%d)\n", belowRange, aboveRange);
        ok = false;
    } else {
        std::printf("PASS: wiper code clamps to [0, %d]\n", kPotSteps - 1);
    }

    if (ok) {
        std::printf("All tests passed.\n");
        return 0;
    }
    return 1;
}
