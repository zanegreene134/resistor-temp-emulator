#include <cstdio>

#include "../src/mock_digipot_driver.h"
#include "../src/temperature_controller.h"

int main() {
    bool ok = true;
    MockDigipotDriver driver;
    TemperatureController controller(&driver, /*channel=*/0);

    controller.setTargetTempC(0.0);
    if (driver.lastChannel != 0 || driver.lastCode != 0) {
        std::printf("FAIL: 0 C should map to channel 0, code 0 (got channel=%d, code=%d)\n",
                    driver.lastChannel, driver.lastCode);
        ok = false;
    } else {
        std::printf("PASS: 0 C -> channel %d, code %d\n", driver.lastChannel, driver.lastCode);
    }

    controller.setTargetTempC(100.0);
    if (driver.lastCode != 10) {
        std::printf("FAIL: 100 C should map to code 10 (got %d)\n", driver.lastCode);
        ok = false;
    } else {
        std::printf("PASS: 100 C -> code %d\n", driver.lastCode);
    }

    if (driver.callCount != 2) {
        std::printf("FAIL: expected 2 driver calls, got %d\n", driver.callCount);
        ok = false;
    } else {
        std::printf("PASS: driver called once per setTargetTempC (%d calls)\n", driver.callCount);
    }

    if (ok) {
        std::printf("All tests passed.\n");
        return 0;
    }
    return 1;
}
