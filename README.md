# resistor-temp-emulator

ESP32-S3 firmware that makes two digipots in series (AD5272 coarse, AD5252 fine) look like a chosen resistance, or like a thermistor at a chosen temperature. It hosts its own Wi-Fi network (`ResistorEmulator`) and a web page at http://192.168.4.1/.

## Web page

- **Calibrate:** enter a target resistance, read the meter, enter the reading, repeat until the meter matches. The correction is saved to flash and applies to the thermistor mode too.
- **Thermistor:** pick a part from the dropdown, enter a temperature, and the page shows the resistance to expect. Temperatures the digipots cannot reach are flagged.
- **Raw codes:** sends coarse and fine codes with no calibration, for bring-up.
- If a digipot does not answer over I2C, the page says so.

## Add or remove a thermistor

The list is `data/thermistors.json`. Edit it, then:

    python3 tools/gen_thermistors.py
    cd firmware/esp32/resistor_emulator_main && arduino-cli compile --fqbn esp32:esp32:adafruit_feather_esp32s3 . && arduino-cli upload ...

A part is one of two shapes:

    {"name": "10k B3977 (Vishay NTCLE100E3103)", "vishay": {"r25": 10000, "material": "A"}, "min_c": -40, "max_c": 125}
    {"name": "my part", "table": [[-20, 70876], [0, 27672], [25, 10000], [50, 4155], [100, 978]]}

The first uses the Vishay NTCLE100E3 equation (datasheet 29049) and gives exact values at 1 C steps. Materials A (B3977) and C (B4090) are in the file; for another Vishay material, copy its A, B, C, D, A1, B1, C1, D1 from the datasheet. The second takes temperature and resistance points from any datasheet. The generator rejects bad entries (resistance rising with temperature, unsorted temperatures, duplicate names) and says why. To remove a part, delete its block.

## Tests

    uv run --with pytest pytest

The tests run the real C++ through ctypes. One of them fails if `src/thermistor_data.inc` no longer matches the JSON.
