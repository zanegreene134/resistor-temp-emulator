#include "digipot_map.h"

#include <algorithm>
#include <cmath>

int seriesRheostatWiperCode(double targetOhms, double baseOhms,
                             double wiperResistanceOhms,
                             double potFullScaleOhms, int steps) {
    double stepOhms = potFullScaleOhms / (steps - 1);
    double raw = (targetOhms - baseOhms - wiperResistanceOhms) / stepOhms;
    int code = static_cast<int>(std::lround(raw));
    return std::clamp(code, 0, steps - 1);
}

double seriesRheostatResistance(int wiperCode, double baseOhms,
                                 double wiperResistanceOhms,
                                 double potFullScaleOhms, int steps) {
    double stepOhms = potFullScaleOhms / (steps - 1);
    return baseOhms + wiperResistanceOhms + wiperCode * stepOhms;
}

DualRheostatCodes dualRheostatWiperCodes(double targetOhms, double floorOhms,
                                          double coarseFullScaleOhms, int coarseSteps,
                                          double fineFullScaleOhms, int fineSteps) {
    double maxRemaining = coarseFullScaleOhms + fineFullScaleOhms;
    double remaining = std::clamp(targetOhms - floorOhms, 0.0, maxRemaining);

    double coarseStepOhms = coarseFullScaleOhms / (coarseSteps - 1);
    // Bench 2026-10-31: AD5272 codes of 1 or more read ~47 ohm short of nominal
    // and code 0 does not, so only use the coarse chip when the fine one can't
    // cover the remainder alone.
    int coarseCode = 0;
    if (remaining > fineFullScaleOhms) {
        coarseCode = std::clamp(static_cast<int>(remaining / coarseStepOhms), 0, coarseSteps - 1);
    }
    double coarseOhms = coarseCode * coarseStepOhms;

    double fineRemaining = remaining - coarseOhms;
    int fineCode = seriesRheostatWiperCode(fineRemaining, 0.0, 0.0, fineFullScaleOhms, fineSteps);

    return {coarseCode, fineCode};
}

double dualRheostatResistance(DualRheostatCodes codes, double floorOhms,
                               double coarseFullScaleOhms, int coarseSteps,
                               double fineFullScaleOhms, int fineSteps) {
    double coarseStepOhms = coarseFullScaleOhms / (coarseSteps - 1);
    double coarseOhms = codes.coarseCode * coarseStepOhms;
    double fineOhms = seriesRheostatResistance(codes.fineCode, 0.0, 0.0, fineFullScaleOhms, fineSteps);
    return floorOhms + coarseOhms + fineOhms;
}
