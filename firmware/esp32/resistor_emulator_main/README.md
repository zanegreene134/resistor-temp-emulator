Everything in this folder except `resistor_emulator_main.ino` and this README is a **symlink**,
not a real file — VS Code's file explorer doesn't mark them visually, so they look identical to
regular files there. Confirm in the integrated terminal with `ls -la`: symlinked entries start with
`l` and end with `-> target`.

| File | Real location |
|---|---|
| `temperature_controller.cpp/.h` | `../../../src/` |
| `calibration.cpp/.h`, `sweep.cpp/.h` | `../../../src/` |
| `thermistor_profiles.cpp/.h`, `thermistor_data.inc`, `calibration_defaults.inc` | `../../../src/` |
| `digipot_map.cpp/.h` | `../../../src/` |
| `digipot_driver.h` | `../../../src/` |
| `digipot_driver_esp32.cpp/.h` | `../` |
| `digipot_driver_ad5272_esp32.cpp/.h` | `../` |

They're symlinked rather than copied because Arduino IDE only compiles source files that live
inside the sketch's own folder. Edit the real file in its real location — editing the symlink edits
the same file either way, but editing from the real location avoids confusion about which copy is
the one that matters (there's only one).
