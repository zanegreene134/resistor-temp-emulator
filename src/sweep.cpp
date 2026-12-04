#include "sweep.h"

#include <cmath>
#include <initializer_list>

#include "thermistor_profiles.h"

bool Sweep::start(int profile, double fromC, double toC, double seconds, SweepMode mode,
                  double minOhms, double maxOhms, uint32_t nowMs) {
    if (profile < 0 || profile >= thermistorProfileCount()) return false;
    if (!std::isfinite(fromC) || !std::isfinite(toC) || !std::isfinite(seconds)) return false;
    if (!std::isfinite(minOhms) || !std::isfinite(maxOhms)) return false;
    if (seconds < kMinSeconds || seconds > kMaxSeconds) return false;

    double lowC, highC;
    if (!thermistorTempRange(profile, minOhms, maxOhms, &lowC, &highC)) return false;
    const double slack = 1e-9;
    for (double t : {fromC, toC}) {
        if (t < lowC - slack || t > highC + slack) return false;
    }

    profile_ = profile;
    fromC_ = fromC;
    toC_ = toC;
    seconds_ = seconds;
    mode_ = mode;
    fromOhms_ = thermistorResistance(profile, fromC);
    toOhms_ = thermistorResistance(profile, toC);
    startMs_ = nowMs;
    state_ = SweepState::Running;
    last_ = pointAt(0.0);
    last_.state = SweepState::Running;
    return true;
}

void Sweep::stop() {
    state_ = SweepState::Idle;
    last_.state = SweepState::Idle;
}

SweepPoint Sweep::pointAt(double progress) const {
    SweepPoint p;
    p.progress = progress;
    p.state = state_;
    if (progress >= 1.0) {
        p.tempC = toC_;
        p.ohms = toOhms_;
    } else if (mode_ == SweepMode::Temperature) {
        p.tempC = fromC_ + (toC_ - fromC_) * progress;
        p.ohms = progress <= 0.0 ? fromOhms_
                                 : thermistorResistance(profile_, p.tempC);
    } else {
        p.ohms = fromOhms_ + (toOhms_ - fromOhms_) * progress;
        p.tempC = progress <= 0.0 ? fromC_
                                  : thermistorTempAtResistance(profile_, p.ohms);
    }
    return p;
}

SweepPoint Sweep::at(uint32_t nowMs) {
    if (state_ == SweepState::Idle) return last_;

    // Unsigned subtraction keeps a clock rollover harmless. A clock behind the
    // start counts as 0.
    uint32_t elapsed = nowMs - startMs_;
    double progress = elapsed > 0x7FFFFFFFu ? 0.0 : elapsed / (seconds_ * 1000.0);
    if (progress >= 1.0) {
        progress = 1.0;
        state_ = SweepState::Finished;
    }
    last_ = pointAt(progress);
    return last_;
}
