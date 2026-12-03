#pragma once

// Nearest wiper code for a target resistance, clamped to [0, steps - 1].
// wiperResistanceOhms is the chip's own wiper resistance, which no code removes.
int seriesRheostatWiperCode(double targetOhms, double baseOhms,
                             double wiperResistanceOhms,
                             double potFullScaleOhms, int steps);

// Resistance a given code produces.
double seriesRheostatResistance(int wiperCode, double baseOhms,
                                 double wiperResistanceOhms,
                                 double potFullScaleOhms, int steps);

struct DualRheostatCodes {
    int coarseCode;
    int fineCode;
};

// Splits a target across two digipots in series. The coarse chip takes the
// largest step that does not overshoot and the fine chip covers the rest.
// floorOhms is the resistance present at any code (both wipers plus the
// contacts between them). The coarse code stays at 0 whenever the fine chip
// can cover the remainder alone.
DualRheostatCodes dualRheostatWiperCodes(double targetOhms, double floorOhms,
                                          double coarseFullScaleOhms, int coarseSteps,
                                          double fineFullScaleOhms, int fineSteps);

// Resistance a pair of codes produces.
double dualRheostatResistance(DualRheostatCodes codes, double floorOhms,
                               double coarseFullScaleOhms, int coarseSteps,
                               double fineFullScaleOhms, int fineSteps);
