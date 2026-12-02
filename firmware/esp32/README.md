# Running the firmware

This uploads the main sketch, `resistor_emulator_main`, and tests it. Do the steps in order. The port number is **not fixed**: macOS assigns a new one every time you unplug and replug, so step 3 has to be redone after any disconnect, even if you just did it five minutes ago. Reusing an old port is the most common cause of errors here.

Paste each command as **one single line**. If a command gets split across lines when pasted, the terminal runs each piece separately and fails with confusing errors like `flag needs an argument` or `command not found`.

The other folders here (`i2c_scanner` and the `resistance_direct_test*` sketches) are bench tools, listed at the bottom.

## 1. Go to the repo and check the tests

```
cd "/Users/zanegreene/brain/Senior Capstone/resistor-temp-emulator"
```

```
uv run --with pytest pytest -q
```

Expect every test to pass (379 passed, 5 skipped at the time of writing).

## 2. Find the board's port

Plug the Feather into the laptop with a USB-C **data** cable. A charge-only cable will not show a port.

```
arduino-cli board list
```

Find the line naming the Feather ESP32-S3. Its `Port` column (for example `/dev/cu.usbmodem2101`) is what you use next.

## 3. Set the port

```
PORT=/dev/cu.usbmodemXXXX
echo "$PORT"
```

Replace `XXXX` with your number. The `echo` shows it took.

## 4. Compile and upload

```
arduino-cli compile --upload -p "$PORT" firmware/esp32/resistor_emulator_main
```

The board type comes from the sketch's `sketch.yaml`, so no `--fqbn` is needed. If that file goes missing, recreate it with `arduino-cli board attach -b esp32:esp32:adafruit_feather_esp32s3 firmware/esp32/resistor_emulator_main`.

It takes 10 to 20 seconds and ends with `Hard resetting via RTS pin...`. That line means it worked. To compile without uploading, leave off `--upload -p "$PORT"`.

Your saved calibration survives an upload, because it lives in flash apart from the program.

## 5. Watch the boot log

```
arduino-cli monitor -p "$PORT" -c baudrate=115200
```

The sketch only waits about 3 seconds for the monitor, so press RESET on the board after the monitor opens. You want:

- `Access point "ResistorEmulator" up`
- `Also at http://tempemulator.local/`
- no line saying a digipot did not answer over I2C

Press Ctrl+C to leave the monitor before the next upload, or the upload fails with a busy port.

If a digipot did not answer, run the scanner (see the bottom of this file). You expect `0x2D` and `0x2F`.

## 6. Join the board's Wi-Fi

The board makes its own network, so no router or internet is needed. The laptop loses its internet while joined. USB uploads still work.

```
networksetup -setairportnetwork en0 ResistorEmulator capstone2026
```

A phone works too: join `ResistorEmulator` with the same password. If the page will not load on a phone, turn off its auto-switch to cellular.

## 7. Check the page loads

By IP, which always works:

```
curl -s -o /dev/null -w "%{http_code}\n" --max-time 5 http://192.168.4.1/
```

By name, which works on Macs and iPhones and often not on Android or some Windows setups:

```
curl -s -o /dev/null -w "%{http_code}\n" --max-time 5 http://tempemulator.local/
```

Both should print `200`. Type the `http://` in a browser, because there is no HTTPS.

## 8. Check the temperature display

Set the 10k part to 25 °C:

```
curl -s -o /dev/null -w "%{http_code}\n" -d "profile=2&ntcC=25" http://192.168.4.1/thermistor
```

```
curl -s http://192.168.4.1/ | sed 's/<[^>]*>//g' | grep -E "should read"
```

Expect `... at 25.0 C (77.0 F) should read 10000.0 ohm`. A meter across the output terminals should read about 10 kΩ. The routes always take Celsius.

## 9. Check every route

This never changes the calibration.

```
python3 tools/bench.py web-check
```

## 10. Check the units switch in a browser

curl cannot test this, because the conversion runs in the page's JavaScript.

1. Open `http://192.168.4.1/`.
2. Set the units dropdown under the title to °F.
3. Choose the 10k part, enter 77 in the Thermistor box, and press Set.
4. The meter should read about 10 kΩ and the summary should say `25.0 C (77.0 F)`.
5. The dropdown should still say °F after the page reloads.

## 11. Run a sweep

From the page's Sweep section, or from the terminal. The meter should fall steadily from about 12.5 kΩ to about 680 Ω:

```
curl -s -d "profile=2&fromC=20&toC=100&seconds=20&mode=temperature" http://192.168.4.1/sweep
```

Stop one early, which holds the last value:

```
curl -s -X POST http://192.168.4.1/sweep/stop
```

## 12. Check the calibration survives a reboot

Press RESET on the board, rejoin the Wi-Fi if needed, then set 25 °C again (step 8). The meter should still read about 10 kΩ with no recalibration.

## 13. Unplug safely

The board shows up as a mounted USB drive in Finder (`FTHRS3BOOT`) because of a bootloader partition. Eject it in Finder, or run `diskutil eject /Volumes/FTHRS3BOOT`, before unplugging. Skipping this risks corrupting that partition.

## If something is wrong

- **No port in the list:** try a different USB-C cable first. If it is still missing, hold BOOT, tap RESET, release BOOT, then run `arduino-cli board list` again.
- **Busy port on upload:** a monitor is still open. Press Ctrl+C in that terminal.
- **Page will not load:** check you are on the `ResistorEmulator` network, and use `http://192.168.4.1/` rather than the `.local` name.
- **Anything else:** paste the exact command and the exact output to whoever is helping. The exact wording usually says what went wrong.

## Bench tools in this folder

Each uploads the same way as step 4, with the folder name swapped in.

- `i2c_scanner`: lists the I2C addresses it finds. Expect `0x2D` (AD5252), `0x2F` (AD5272) and `0x36` (the Feather's battery monitor).
- `resistance_direct_test`, `resistance_direct_test_ad5272`, `resistance_direct_test_combined`: type a resistance in the serial monitor and the sketch sets one chip or both. These are the October bench sketches.

The full first-run checklist on the PCB, with the expected readings, is in the vault note "PCB Bring-up Sheet".
