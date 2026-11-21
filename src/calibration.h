#pragma once

#include <string>

// Corrects for what the real digipot network does versus what the code
// models. The controller asks for a resistance and the meter reads something
// else; this maps "what I want the meter to read" to "what to ask for" so the
// two agree. Learned from meter readings, one at a time, and it starts from
// the 2026-10-31 breadboard bench data.
//
// Two regimes, because the AD5272 reads about 47 ohm low whenever its code is
// 1 or more and code 0 is fine: the fine chip alone (a straight line, one
// offset), and fine plus coarse (a table of measured -> requested points).
class Calibration {
public:
    Calibration() { reset(); }

    void reset();

    // Resistance to request from the digipot model so the meter reads desiredOhms.
    double requestFor(double desiredOhms) const;

    // One meter reading. nominalOhms is what the digipot model says the codes
    // that were sent are worth; measuredOhms is what the meter showed. False
    // (and nothing changes) for a nonsense value, a table that is full, or a
    // reading that would put the table out of order.
    bool record(double nominalOhms, double measuredOhms);

    // Meter reading with both codes at 0.
    double floorOhms() const;
    // Highest meter reading in the table.
    double ceilingOhms() const { return points_[count_ - 1].measured; }
    int pointCount() const { return count_; }

    // Text form for flash storage. load() is all or nothing.
    std::string serialize() const;
    bool load(const std::string& text);

    static constexpr int kMaxPoints = 16;
    // What the digipot model assumes with both codes at 0.
    static constexpr double kModelFloorOhms = 135.0;
    // Top of the fine-only regime in model ohms (floor + the fine chip's 1 kOhm).
    static constexpr double kFineOnlyTopNominalOhms = kModelFloorOhms + 1000.0;

private:
    struct Point {
        double measured;
        double nominal;
    };

    double fineOnlyRequest(double desiredOhms) const;
    static bool inOrder(const Point* points, int count);

    double offsetOhms_;  // model floor minus meter floor; fine-only line
    Point points_[kMaxPoints];
    int count_;
};
