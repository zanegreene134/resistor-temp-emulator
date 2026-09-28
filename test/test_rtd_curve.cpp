#include <cassert>
#include <cmath>
#include <cstdio>

#include "../src/rtd_curve.h"

static bool near(double a, double b, double tol) {
    return std::fabs(a - b) <= tol;
}

int main() {
    // Reference values from IEC 60751 Pt100 tables.
    struct Case { double tempC; double expectedOhms; };
    Case cases[] = {
        {-100.0, 60.26},
        {0.0, 100.00},
        {100.0, 138.51},
        {200.0, 175.86},
        {850.0, 390.48},
    };

    for (const auto& c : cases) {
        double got = pt100Resistance(c.tempC);
        if (!near(got, c.expectedOhms, 0.01)) {
            std::printf("FAIL: pt100Resistance(%.1f) = %.4f, expected %.2f\n",
                        c.tempC, got, c.expectedOhms);
            return 1;
        }
        std::printf("PASS: pt100Resistance(%.1f) = %.4f (expected %.2f)\n",
                    c.tempC, got, c.expectedOhms);
    }

    std::printf("All tests passed.\n");
    return 0;
}
