# resistor-temp-emulator

ESP32-S3 firmware that makes two digipots in series (AD5272 coarse, AD5252 fine) look like a chosen resistance, or like a thermistor at a chosen temperature. It hosts its own Wi-Fi network (`ResistorEmulator`, password `capstone2026`) and a web page at http://192.168.4.1/ (also http://tempemulator.local/ on devices that resolve `.local` names).

## Web page

- **Calibrate:** enter a target resistance, read the meter, enter the reading, repeat until the meter matches. The correction is saved to flash and applies to the thermistor mode too.
- **Units:** the switch under the title sets whether you type temperatures in °C or °F. The board and the routes stay in Celsius (the page converts before sending), and everything the page prints shows both, like `25.0 C (77.0 F)`. The choice is remembered by the browser.
- **Thermistor:** pick a part from the dropdown, enter a temperature, and the page shows the resistance to expect. Temperatures the digipots cannot reach are flagged.
- **Sweep:** pick a part, a start and end temperature, a time in seconds and a mode (steady temperature rate or steady resistance rate), then Start. A live line shows progress. Stop holds the last value, and any manual change cancels a sweep.
- **Raw codes:** sends coarse and fine codes with no calibration, for bring-up.
- If a digipot does not answer over I2C, the page says so.

## Upload new code to the board

Run these from the repo folder. Each command is one line. A plain-English tour of what the code does is in the vault note "Resistor Temp Emulator - How It Works".

1. Edit the real files in `src/` (or the `.ino`). The files inside `firmware/esp32/resistor_emulator_main/` are symlinks to `src/`, so you never edit two copies.
2. Check the tests pass:

        uv run --with pytest pytest -q

3. Plug the Feather into the laptop with a USB-C data cable (a charge-only cable will not show a port), then list ports:

        arduino-cli board list

4. Copy the Feather's port from that list and set it. The port changes on every replug, so do this each time:

        PORT=/dev/cu.usbmodemXXXX

5. Compile and upload in one step. The board type comes from the sketch's `sketch.yaml`:

        arduino-cli compile --upload -p "$PORT" firmware/esp32/resistor_emulator_main

   It ends with `Hard resetting via RTS pin...`. That means it worked. Compile alone (no upload) is the same command without `--upload -p "$PORT"`.
6. Watch the log, then press Ctrl+C before the next upload or the port stays busy:

        arduino-cli monitor -p "$PORT" -c baudrate=115200

   Expect `Access point "ResistorEmulator" up`. The boot line is easy to miss, so press RESET on the board after the monitor opens.
7. Eject the `FTHRS3BOOT` drive in Finder before unplugging.

Your saved calibration survives an upload (it lives in flash, separate from the program). If the port never appears, hold BOOT, tap RESET, release BOOT, and run `arduino-cli board list` again. To change the baked-in defaults, see the thermistor and calibration notes below and in `firmware/esp32/README.md`.

## Add or remove a thermistor

The list is `data/thermistors.json`. Edit it, then:

    python3 tools/gen_thermistors.py

then upload with the steps above.

A part is one of two shapes:

    {"name": "10k B3977 (Vishay NTCLE100E3103)", "vishay": {"r25": 10000, "material": "A"}, "min_c": -40, "max_c": 125}
    {"name": "my part", "table": [[-20, 70876], [0, 27672], [25, 10000], [50, 4155], [100, 978]]}

The first uses the Vishay NTCLE100E3 equation (datasheet 29049) and gives exact values at 1 C steps. Materials A (B3977) and C (B4090) are in the file; for another Vishay material, copy its A, B, C, D, A1, B1, C1, D1 from the datasheet. The second takes temperature and resistance points from any datasheet. The generator rejects bad entries (resistance rising with temperature, unsorted temperatures, duplicate names) and says why. To remove a part, delete its block.

## Tests

    uv run --with pytest pytest

The tests run the real C++ through ctypes. One of them fails if `src/thermistor_data.inc` no longer matches the JSON.
