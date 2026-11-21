#pragma once

// Nearest wiper code for a target resistance; clamped to [0, steps - 1].
// wiperResistanceOhms is the digipot's own contact resistance (always
// present, not something the wiper code can remove) -- see the chip's
// datasheet "Wiper Resistance" spec.
int seriesRheostatWiperCode(double targetOhms, double baseOhms,
                             double wiperResistanceOhms,
                             double potFullScaleOhms, int steps);

// Inverse of seriesRheostatWiperCode: resistance a given code produces.
double seriesRheostatResistance(int wiperCode, double baseOhms,
                                 double wiperResistanceOhms,
                                 double potFullScaleOhms, int steps);

struct DualRheostatCodes {
    int coarseCode;
    int fineCode;
};

// Splits a target resistance across two digipots in series: the coarse one
// is set first, to the largest step that doesn't overshoot the target; the
// fine one then covers the remaining gap. floorOhms is everything always
// present regardless of either wiper code -- both chips' own wiper
// resistance plus any fixed resistance between them. Leaves the coarse
// code at 0 whenever the fine chip alone can cover the remainder; otherwise
// matches firmware/esp32/resistance_direct_test_combined.ino.
DualRheostatCodes dualRheostatWiperCodes(double targetOhms, double floorOhms,
                                          double coarseFullScaleOhms, int coarseSteps,
                                          double fineFullScaleOhms, int fineSteps);

// Inverse of dualRheostatWiperCodes: resistance a given pair of codes produces.
double dualRheostatResistance(DualRheostatCodes codes, double floorOhms,
                               double coarseFullScaleOhms, int coarseSteps,
                               double fineFullScaleOhms, int fineSteps);
