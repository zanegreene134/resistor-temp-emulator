# Running this firmware

Every time, in this order. The port number is **not fixed** — macOS re-assigns it on every
plug/unplug, so step 1 has to be re-run after any disconnect, even if you just ran it five minutes
ago. Reusing an old port is the single most common cause of errors here.

Paste each command as **one single line**. If a command gets split across multiple lines when
pasted, the terminal will try to run each piece as a separate command and fail with confusing
errors like `flag needs an argument` or `command not found`.

## 1. Find the port (every time you plug in)

```
arduino-cli board list
```

Look for the line naming "Adafruit Feather ESP32-S3" — the `Port` column (e.g.
`/dev/cu.usbmodem2101`) is what you use below. If nothing shows up, try a different USB-C cable
first (charge-only cables won't work) before assuming something's broken.

## 2. Compile

```
cd "/Users/zanegreene/brain/Senior Capstone/resistor-temp-emulator"
arduino-cli compile firmware/esp32/i2c_scanner
```

Swap `i2c_scanner` for `resistor_emulator_main` to build the other sketch. Expect two lines ending
in "Sketch uses X bytes..." and no errors. (No `--fqbn` needed -- it's saved per-sketch in each
folder's `sketch.yaml`. If that file ever goes missing, recreate it with `arduino-cli board attach
-b esp32:esp32:adafruit_feather_esp32s3 <sketch folder>`.)

## 3. Upload (use the port from step 1)

```
arduino-cli upload -p PORT_FROM_STEP_1 firmware/esp32/i2c_scanner
```

Takes 10-20 seconds, ends with "Hard resetting via RTS pin...". That line means it worked.

## 4. Watch it run

```
arduino-cli monitor -p PORT_FROM_STEP_1 -c baudrate=115200
```

Ctrl+C to exit when done.

## Unplugging safely

The board shows up as a mounted USB drive in Finder (named something like `FTHRS3BOOT`) because of
a bootloader partition in the firmware. Eject it in Finder (sidebar → eject arrow, or drag to
Trash) before unplugging the cable — same as a flash drive. Skipping this risks corrupting that
partition.

## If something's wrong and you're not sure what

Paste the exact command you ran and the exact output back to whoever's helping debug it — don't
paraphrase the error, the exact wording usually says exactly what went wrong.
