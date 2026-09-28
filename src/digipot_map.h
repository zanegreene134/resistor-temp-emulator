#pragma once

// Maps a target resistance (ohms) to the nearest wiper code for a digipot
// used in 2-terminal rheostat mode, in series with a fixed base resistor.
// Clamps to [0, steps - 1] if targetOhms falls outside the achievable range.
int seriesRheostatWiperCode(double targetOhms, double baseOhms,
                             double potFullScaleOhms, int steps);

// Resistance actually produced by a given wiper code in the series
// configuration above (inverse of seriesRheostatWiperCode; used to compute
// the achievable error at each code).
double seriesRheostatResistance(int wiperCode, double baseOhms,
                                 double potFullScaleOhms, int steps);
