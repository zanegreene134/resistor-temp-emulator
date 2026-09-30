#pragma once

// Nearest wiper code for a target resistance; clamped to [0, steps - 1].
int seriesRheostatWiperCode(double targetOhms, double baseOhms,
                             double potFullScaleOhms, int steps);

// Inverse of seriesRheostatWiperCode: resistance a given code produces.
double seriesRheostatResistance(int wiperCode, double baseOhms,
                                 double potFullScaleOhms, int steps);
