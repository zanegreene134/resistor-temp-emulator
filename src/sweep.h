#pragma once

#include <cstdint>

enum class SweepMode { Temperature, Resistance };
enum class SweepState { Idle = 0, Running = 1, Finished = 2 };

struct SweepPoint {
    double tempC;
    double ohms;
    double progress;  // 0 to 1
    SweepState state;
};

// Moves a thermistor profile between two temperatures over a set time. It
// takes the clock and returns the target, with no hardware involved.
//  - Temperature mode: temperature is linear in time.
//  - Resistance mode: resistance is linear in time between the end values.
// Progress comes from elapsed time, so a late tick does not shift the sweep.
// The clock is unsigned milliseconds and may roll over.
class Sweep {
public:
    // False (nothing changes) for a bad profile, a non-finite value, seconds
    // outside 1..3600, or an end temperature outside thermistorTempRange for
    // minOhms..maxOhms. A valid start replaces a running sweep.
    bool start(int profile, double fromC, double toC, double seconds, SweepMode mode,
               double minOhms, double maxOhms, uint32_t nowMs);
    void stop();  // at() keeps returning the last point

    SweepState state() const { return state_; }
    SweepPoint at(uint32_t nowMs);

    static constexpr double kMinSeconds = 1.0;
    static constexpr double kMaxSeconds = 3600.0;

private:
    SweepPoint pointAt(double progress) const;

    SweepState state_ = SweepState::Idle;
    SweepMode mode_ = SweepMode::Temperature;
    int profile_ = 0;
    double fromC_ = 0.0, toC_ = 0.0, seconds_ = 0.0;
    double fromOhms_ = 0.0, toOhms_ = 0.0;
    uint32_t startMs_ = 0;
    SweepPoint last_ = {0.0, 0.0, 0.0, SweepState::Idle};
};
