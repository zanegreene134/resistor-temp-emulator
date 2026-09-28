#include "digipot_map.h"

#include <algorithm>
#include <cmath>

int seriesRheostatWiperCode(double targetOhms, double baseOhms,
                             double potFullScaleOhms, int steps) {
    double stepOhms = potFullScaleOhms / (steps - 1);
    double raw = (targetOhms - baseOhms) / stepOhms;
    int code = static_cast<int>(std::lround(raw));
    return std::clamp(code, 0, steps - 1);
}

double seriesRheostatResistance(int wiperCode, double baseOhms,
                                 double potFullScaleOhms, int steps) {
    double stepOhms = potFullScaleOhms / (steps - 1);
    return baseOhms + wiperCode * stepOhms;
}
