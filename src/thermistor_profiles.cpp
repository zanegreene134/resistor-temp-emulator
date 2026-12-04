#include "thermistor_profiles.h"

#include <algorithm>
#include <cmath>

namespace {
struct ThermistorProfile {
    const char* name;
    const double* tempsC;   // increasing
    const double* ohms;     // decreasing
    int count;
};

// kProfiles and kProfileCount, generated from data/thermistors.json.
#include "thermistor_data.inc"

bool validProfile(int profile) { return profile >= 0 && profile < kProfileCount; }
}  // namespace

int thermistorProfileCount() { return kProfileCount; }

const char* thermistorProfileName(int profile) {
    return validProfile(profile) ? kProfiles[profile].name : "";
}

double thermistorResistance(int profile, double tempC) {
    if (!validProfile(profile)) return 0.0;
    const ThermistorProfile& p = kProfiles[profile];

    const double* above = std::upper_bound(p.tempsC, p.tempsC + p.count, tempC);
    int i = static_cast<int>(above - p.tempsC) - 1;
    i = std::clamp(i, 0, p.count - 2);

    // Beta between the two bracketing points, so the curve passes through both.
    double t0 = p.tempsC[i] + 273.15;
    double t1 = p.tempsC[i + 1] + 273.15;
    double beta = std::log(p.ohms[i] / p.ohms[i + 1]) / (1.0 / t0 - 1.0 / t1);
    return p.ohms[i] * std::exp(beta * (1.0 / (tempC + 273.15) - 1.0 / t0));
}

bool thermistorTempRange(int profile, double minOhms, double maxOhms,
                         double* minTempC, double* maxTempC) {
    if (!validProfile(profile)) return false;
    const ThermistorProfile& p = kProfiles[profile];
    double first = p.tempsC[0];
    double last = p.tempsC[p.count - 1];
    // Resistance falls as temperature rises, so the hot end is where it
    // drops to minOhms and the cold end is where it climbs to maxOhms.
    if (thermistorResistance(profile, last) > maxOhms) return false;
    if (thermistorResistance(profile, first) < minOhms) return false;

    auto crossing = [&](double ohms) {
        double cold = first, hot = last;
        for (int i = 0; i < 60; ++i) {
            double mid = 0.5 * (cold + hot);
            if (thermistorResistance(profile, mid) > ohms) cold = mid; else hot = mid;
        }
        return 0.5 * (cold + hot);
    };

    *minTempC = thermistorResistance(profile, first) <= maxOhms ? first : crossing(maxOhms);
    *maxTempC = thermistorResistance(profile, last) >= minOhms ? last : crossing(minOhms);
    return *minTempC <= *maxTempC;
}

double thermistorTempAtResistance(int profile, double ohms) {
    if (!validProfile(profile)) return 0.0;
    const ThermistorProfile& p = kProfiles[profile];
    double cold = p.tempsC[0];
    double hot = p.tempsC[p.count - 1];
    if (ohms >= thermistorResistance(profile, cold)) return cold;
    if (ohms <= thermistorResistance(profile, hot)) return hot;
    // Resistance falls as temperature rises, so bisect.
    for (int i = 0; i < 60; ++i) {
        double mid = 0.5 * (cold + hot);
        if (thermistorResistance(profile, mid) > ohms) cold = mid; else hot = mid;
    }
    return 0.5 * (cold + hot);
}
