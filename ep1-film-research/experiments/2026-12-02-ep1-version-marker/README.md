# E-P1 version marker experiment

Historical EPM2Mod experiment: the commands require the
[separate EPM2Mod checkout and overlay](../../README.md#reproduce-the-research-environment).
They do not run standalone from this archive.

This is an unflashed experiment, not a firmware release. Do not flash it.

The E-P1 body version display constructs a four-byte string. This experiment
replaces the second displayed digit with `E`. Static analysis predicts `1.E`
instead of `1.4`. It is a display marker, not a firmware version. The model
and build fields do not change. This experiment does not include the
stabilizer edit.

The marker is not validated by an E-P1 emulator or on a camera. Update
acceptance and stock recovery are unknown. A failed update may leave the
camera inoperable.

Build the candidate from the supplied image:

```sh
python3 experiments/2026-12-02-ep1-version-marker/build.py experiments/2026-12-02-ep1-version-marker/build.json --stock /path/to/OLY_E_068_1402_0000_0000.BIN
```

The output is under `build/ep1-version-marker-experimental-not-for-flashing/`.
The command checks the exact base hash, container layout and checksums, the
display instructions, and the output. It does not write to a card or run an
updater.
