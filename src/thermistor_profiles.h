#pragma once

// The NTC thermistors the emulator can imitate. The list is
// data/thermistors.json, turned into thermistor_data.inc by
// tools/gen_thermistors.py. Between points the curve is a Beta fit through the
// two neighbours. Outside a part's listed span the end segments are extended.
int thermistorProfileCount();

// Display name, e.g. "10k B3977 (Vishay NTCLE100E3103)". "" for a bad index.
const char* thermistorProfileName(int profile);

// Resistance in ohms at tempC. Returns 0 for a bad profile index.
double thermistorResistance(int profile, double tempC);

// Temperature span whose resistance fits between minOhms and maxOhms (what
// the digipots can reach), limited to -40..125 C. False if the profile does
// not exist or no temperature in that span fits.
bool thermistorTempRange(int profile, double minOhms, double maxOhms,
                         double* minTempC, double* maxTempC);

// Temperature on the part's own span whose resistance is ohms, clamped to the
// span ends. 0 for a bad profile index.
double thermistorTempAtResistance(int profile, double ohms);
