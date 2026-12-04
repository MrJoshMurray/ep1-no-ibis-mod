# E-P1 numeric display marker

Historical EPM2Mod experiment: the commands require the
[separate EPM2Mod checkout and overlay](../../README.md#reproduce-the-research-environment).
They do not run standalone from this archive.

This experimental build changes the second digit on the E-P1 body firmware
screen. Static analysis predicts `1.5` instead of `1.4`. This is a display
marker, not an Olympus firmware release. The model and build metadata do not
change. The stabilizer edit is not included.

The marker is not validated by an E-P1 emulator or on a camera. Update
acceptance and stock recovery are unknown. A failed update may leave the
camera inoperable.

Build from the supplied image:

```sh
python3 experiments/2026-12-02-ep1-numeric-marker/build.py experiments/2026-12-02-ep1-numeric-marker/build.json --stock /path/to/OLY_E_068_1402_0000_0000.BIN
```

The output is under `build/ep1-numeric-marker-experimental/`. The command
checks the base hash, container layout and checksums, display instructions,
and output. It does not write to a card or run an updater.
