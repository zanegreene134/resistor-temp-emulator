#pragma once

// Pt100 resistance (ohms) at a given temperature (deg C), per the
// Callendar-Van Dusen equation and IEC 60751 coefficients.
double pt100Resistance(double tempC);
