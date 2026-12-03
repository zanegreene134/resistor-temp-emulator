#pragma once

#include <string>

// Maps "what I want the meter to read" to "what to ask the digipot model
// for", so the meter and the target agree. Learned one meter reading at a time.
//
// There are two regimes because the AD5272 reads about 47 ohm low at any code
// of 1 or more: the fine chip alone (one offset), and fine plus coarse (a
// table of measured and requested points).
class Calibration {
public:
    Calibration() { reset(); }

    void reset();

    // Resistance to request from the digipot model so the meter reads desiredOhms.
    double requestFor(double desiredOhms) const;

    // One meter reading. nominalOhms is what the model says the codes sent
    // are worth, measuredOhms is what the meter showed. False (nothing
    // changes) for a bad value, a full table, or an out-of-order reading.
    bool record(double nominalOhms, double measuredOhms);

    // Meter reading with both codes at 0.
    double floorOhms() const;
    // Highest meter reading in the table.
    double ceilingOhms() const { return points_[count_ - 1].measured; }
    int pointCount() const { return count_; }

    // Text form for flash storage. load() is all or nothing.
    std::string serialize() const;
    bool load(const std::string& text);

    static constexpr int kMaxPoints = 48;
    // Resistance the model assumes with both codes at 0.
    static constexpr double kModelFloorOhms = 135.0;
    // Top of the fine-only regime, in model ohms.
    static constexpr double kFineOnlyTopNominalOhms = kModelFloorOhms + 1000.0;

private:
    struct Point {
        double measured;
        double nominal;
    };

    double fineOnlyRequest(double desiredOhms) const;
    static bool inOrder(const Point* points, int count);

    double offsetOhms_;  // model floor minus meter floor
    Point points_[kMaxPoints];
    int count_;
};
