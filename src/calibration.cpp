#include "calibration.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace {
const double kDefaultOffsetOhms = 37.0;  // 135 modeled, 98 measured
// Fine chip's reach above the meter floor: 255 steps of about 3.9 ohm, less margin.
const double kFineOnlySpanOhms = 992.0;
// Meter floor from about 5 ohm to 635 ohm: the PCB's protection parts add resistance
// the breadboard did not have.
const double kMinOffsetOhms = -500.0;
const double kMaxOffsetOhms = 130.0;
// Bench data, 2-wire meter, breadboard. Replace by recording readings on the PCB.
const double kDefaultMeasured[] = {916.0, 9936.0, 49944.0, 101077.0};
const double kDefaultNominal[] = {1000.0, 10000.0, 50000.0, 101135.0};
const int kDefaultPoints = 4;
}  // namespace

void Calibration::reset() {
    offsetOhms_ = kDefaultOffsetOhms;
    count_ = kDefaultPoints;
    for (int i = 0; i < kDefaultPoints; ++i) {
        points_[i] = {kDefaultMeasured[i], kDefaultNominal[i]};
    }
}

double Calibration::floorOhms() const { return kModelFloorOhms - offsetOhms_; }

double Calibration::fineOnlyRequest(double desiredOhms) const {
    return std::max(kModelFloorOhms, desiredOhms + offsetOhms_);
}

double Calibration::requestFor(double desiredOhms) const {
    if (desiredOhms <= floorOhms()) return kModelFloorOhms;
    double fineOnlyTop = floorOhms() + kFineOnlySpanOhms;
    if (desiredOhms <= fineOnlyTop) return fineOnlyRequest(desiredOhms);
    if (desiredOhms >= points_[count_ - 1].measured) return points_[count_ - 1].nominal;

    int i = 1;
    while (desiredOhms > points_[i].measured) ++i;
    double t = (desiredOhms - points_[i - 1].measured) /
               (points_[i].measured - points_[i - 1].measured);
    double request = points_[i - 1].nominal + t * (points_[i].nominal - points_[i - 1].nominal);
    // The coarse regime can never ask for less than where the fine-only one stopped.
    return std::max(request, fineOnlyRequest(fineOnlyTop));
}

bool Calibration::inOrder(const Point* points, int count) {
    for (int i = 1; i < count; ++i) {
        if (!(points[i].measured > points[i - 1].measured) ||
            !(points[i].nominal > points[i - 1].nominal)) {
            return false;
        }
    }
    return true;
}

bool Calibration::record(double nominalOhms, double measuredOhms) {
    if (!std::isfinite(nominalOhms) || !std::isfinite(measuredOhms)) return false;
    if (nominalOhms <= 0.0 || measuredOhms <= 0.0) return false;

    if (nominalOhms <= kFineOnlyTopNominalOhms + 0.5) {
        // Both codes at 0, or fine chip alone: the same straight line.
        double offset = nominalOhms - measuredOhms;
        if (nominalOhms <= kModelFloorOhms + 0.5) {
            offset = kModelFloorOhms - measuredOhms;
        }
        if (offset < kMinOffsetOhms || offset > kMaxOffsetOhms) return false;
        offsetOhms_ = offset;
        return true;
    }

    Point updated[kMaxPoints];
    int count = 0;
    double tolerance = std::max(2.0, 0.005 * measuredOhms);
    bool placed = false;
    for (int i = 0; i < count_; ++i) {
        if (std::fabs(points_[i].measured - measuredOhms) <= tolerance) {
            if (!placed) updated[count++] = {measuredOhms, nominalOhms};  // replaces it
            placed = true;
            continue;
        }
        if (!placed && points_[i].measured > measuredOhms) {
            if (count == kMaxPoints) return false;
            updated[count++] = {measuredOhms, nominalOhms};
            placed = true;
        }
        if (count == kMaxPoints) return false;
        updated[count++] = points_[i];
    }
    if (!placed) {
        if (count == kMaxPoints) return false;
        updated[count++] = {measuredOhms, nominalOhms};
    }
    if (!inOrder(updated, count)) return false;

    std::copy(updated, updated + count, points_);
    count_ = count;
    return true;
}

std::string Calibration::serialize() const {
    std::string text = "cal1 ";
    char piece[64];
    std::snprintf(piece, sizeof piece, "%.3f %d", offsetOhms_, count_);
    text += piece;
    for (int i = 0; i < count_; ++i) {
        std::snprintf(piece, sizeof piece, " %.3f %.3f", points_[i].measured, points_[i].nominal);
        text += piece;
    }
    return text;
}

bool Calibration::load(const std::string& text) {
    const char* p = text.c_str();
    if (std::string(p, std::min<size_t>(text.size(), 5)) != "cal1 ") return false;
    p += 5;

    char* end = nullptr;
    double offset = std::strtod(p, &end);
    if (end == p || !std::isfinite(offset) || offset < kMinOffsetOhms || offset > kMaxOffsetOhms) {
        return false;
    }
    p = end;
    long count = std::strtol(p, &end, 10);
    if (end == p || count < 1 || count > kMaxPoints) return false;
    p = end;

    Point loaded[kMaxPoints];
    for (long i = 0; i < count; ++i) {
        double measured = std::strtod(p, &end);
        if (end == p) return false;
        p = end;
        double nominal = std::strtod(p, &end);
        if (end == p) return false;
        p = end;
        if (!std::isfinite(measured) || !std::isfinite(nominal)) return false;
        loaded[i] = {measured, nominal};
    }
    while (*p == ' ') ++p;
    if (*p != '\0' || !inOrder(loaded, static_cast<int>(count))) return false;

    offsetOhms_ = offset;
    count_ = static_cast<int>(count);
    std::copy(loaded, loaded + count, points_);
    return true;
}
