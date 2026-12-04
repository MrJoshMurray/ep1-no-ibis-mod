# E-P1 stabilizer experiment

Historical EPM2Mod experiment: the commands require the
[separate EPM2Mod checkout and overlay](../../README.md#reproduce-the-research-environment).
They do not run standalone from this archive.

This is an unflashed experiment, not a firmware release. Do not flash it.

The E-P1 firmware's stabilizer type setter writes 1. This experiment writes 0
instead. Static analysis indicates that startup then skips the usual
stabilizer start and sets operation-inhibit flags. The result on a camera is
unknown. Command 7 and fault cleanup may still set a fault or send commands.
The link between the traced fault state and the red `IS0` graphic is not proven.

The build is not validated by an E-P1 emulator or on a camera. Whether the E-P1
accepts this card filename or permits restoring stock is unknown. A failed
update may leave the camera inoperable.

Build the candidate from the supplied image:

```sh
python3 experiments/2026-12-02-ep1-no-ibis/build.py experiments/2026-12-02-ep1-no-ibis/build.json --stock /path/to/OLY_E_068_1402_0000_0000.BIN
```

The output is under `build/ep1-experimental-not-for-flashing/`. The command
checks the exact base hash, container layout and checksums, the setter bytes,
and the output. It does not write to a card or run an updater.
