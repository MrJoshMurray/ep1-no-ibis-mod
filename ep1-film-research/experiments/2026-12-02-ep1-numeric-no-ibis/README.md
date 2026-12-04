# E-P1 numeric marker and stabilizer experiment

Historical EPM2Mod experiment: the commands require the
[separate EPM2Mod checkout and overlay](../../README.md#reproduce-the-research-environment).
They do not run standalone from this archive.

This experimental build combines a body version display marker with a
stabilizer type edit. The owner reports `1.5` on the Firmware screen.
This is a display marker, not an Olympus firmware release.

On the owner's E-P1, IS OFF appeared briefly at startup and cleared; the red
icon did not continue flashing. Other modes have not been tested. Command 7
and fault cleanup may still cause faults or send commands. E-P1 recovery is
unknown; a failed update may leave the camera inoperable. See the
[camera log](../../docs/camera-log/2026-12-02-ep1-numeric-no-ibis.md).

Build from the supplied image:

```sh
python3 experiments/2026-12-02-ep1-numeric-no-ibis/build.py experiments/2026-12-02-ep1-numeric-no-ibis/build.json --stock /path/to/OLY_E_068_1402_0000_0000.BIN
```

The output is under `build/ep1-numeric-no-ibis-experimental/`. The command
checks the stock hash, container layout and checksums, both instruction
contexts, and the output. It does not write to a card or run an updater.
