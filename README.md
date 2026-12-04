# E-P1 no-IBIS mod

> [!CAUTION]
> **Experimental, unofficial firmware. It can brick your camera.** It has been tested on one
> camera, at start-up only. Olympus and OM Digital Solutions did not make or check it and are not
> connected with it. There is no support. You use it at your own risk.

Many Olympus PEN E-P1 bodies have a broken in-body image stabilizer (IBIS). The stock firmware
then blinks a red stabilizer icon on the screen all the time. This mod starts the camera with the
stabilizer off, so the blinking icon goes away.

It does not repair the stabilizer. Stabilization stays off.

## What it changes

Two edits to stock body firmware 1.4 (build 1.4.02), the file `OLY_E_068_1402_0000_0000.BIN`:

- The stabilizer type setter writes 0 instead of 1. The camera starts with the stabilizer off.
- The FIRMWARE screen shows BODY 1.5, so you can see that the mod is installed. 1.5 is a marker,
  not an Olympus release. All other code is build 1.4.02.

The offsets and bytes are in [build.json](build.json).

## Tested

On one E-P1 with a broken stabilizer, after the update:

- MENU > Setup Menu (wrench tab) > FIRMWARE showed BODY 1.5.
- At start-up, IS OFF showed for a short time, then cleared.
- The red icon did not blink again.

Not tested: the shooting modes and functions in use, the IMAGE STABILIZER menu setting, an update
that stops part way, and going back to stock firmware.

## What you need

- An E-P1 with body firmware 1.4. To check: MENU > Setup Menu (wrench tab) > FIRMWARE.
- The stock file `OLY_E_068_1402_0000_0000.BIN`, SHA-256
  `5d132d8482714294a8157f3dc857a93550fdd9a3c3e2cb42714daf4c2dcbe654`. This repository has no
  firmware. You supply the file.
- Python 3.9 or later. No packages.
- An SD card and a fully charged battery.

## Build

```sh
python3 build.py --stock /path/to/OLY_E_068_1402_0000_0000.BIN
```

The command writes `build/DCOLYMP/E0689999.BIN`. It checks the stock file's SHA-256, its blocks
and checksums, and the instructions at both edit places. It writes the file only if the result is
the tested file, SHA-256 `285a498496943da9da52ca28312931e65fb08af7d6474d667c680a61c5a44626`. It
does not overwrite a file. It does not write to a card or start an update.

To run the tests: `python3 test_build.py`. With
`EP1_STOCK=/path/to/OLY_E_068_1402_0000_0000.BIN` set, the tests also build from the stock file.

## Install

These are the steps used on the tested camera.

1. Charge the battery fully.
2. Format the card in the camera.
3. On a computer, make a folder `DCOLYMP` at the top level of the card. Copy
   `build/DCOLYMP/E0689999.BIN` into it.
4. Put the card in the camera, with the camera off.
5. Hold **OK**, switch the camera on, then release **OK**. If you do not hold OK, the camera
   starts normally and does not update.
6. The screen stays black and the red lamp on the back comes on. Do not switch off, and do not
   open the battery or card cover. On the tested camera, the lamp stayed on for a few minutes,
   then blinked about twice a second.
7. When the lamp blinks, switch the camera off and on.
8. MENU > Setup Menu (wrench tab) > FIRMWARE must show BODY 1.5.

## Going back

There is no tested way back to stock firmware 1.4. The same steps with the stock file copied to
the card as `DCOLYMP/E0689999.BIN` may work. This has not been tried.

## Licence

MIT, see [LICENSE](LICENSE). The container code comes from
[EPM2Mod](https://github.com/cfu288/EPM2Mod). See [NOTICE.md](NOTICE.md) for what the licence
does not cover.

Separate E-P1 film and ART-filter research is in [ep1-film-research](ep1-film-research/README.md).
