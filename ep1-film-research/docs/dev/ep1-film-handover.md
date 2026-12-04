# E-P1 film simulation research: handover

This handover is for a person and their AI agent who continue the E-P1 film simulation and ART filter work. It says
what was done, what is proved, what is not, and what to do next. Read it before you start, so that you do not repeat
work. The full evidence, with every address, is in the [E-P1 port inventory](ep1-port-status.md). This document
summarizes it and adds the setup, the files and the next steps.

Labels used below:

- **Verified:** shown by a measurement, the firmware instructions, or a run of stock code.
- **Inferred:** follows from the evidence but is not proved.
- **Unknown:** not established. Do not state it as fact.

Written 2026-12-04. The camera tests are from 2026-12-02. The base is EPM2Mod commit `1a491e2`.

## 1. Objective and status

**Objective.** Port EPM2Mod's film simulations to the Olympus PEN E-P1 with body firmware 1.4 (internal build
`0x1402`). Start with one film simulation, then look packs. The E-P1 TODO is in
[the tracked patch](../../epm2mod-tracked.patch). A film simulation here means a change to the camera's own
processing tables, fitted to a film target and corrected against measured camera output. The method is the E-PM2
one in [film-emulation.md](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/docs/dev/film-emulation.md).

**Status: parked by the owner.** No film firmware has been built or flashed. No E-P1 color model has been fitted.

| Step | State |
|---|---|
| Read an E-P1 ORF and write a synthetic ORF the camera accepts | **Verified** for one donor file |
| Camera develops a synthetic RAW with Natural and with POP ART (RAW Data Edit) | **Verified**, owner test |
| Dense 60 × 40 patch measurement of one Natural development | **Verified**, limited (registration not fully proved) |
| Playback route from the RAW DATA EDIT entry to the curve selector and table upload | **Verified** offline (static trace and isolated CPU runs) |
| Base tone curve used for the dense Natural development | **Predicted** `0x6f2fb974` by an isolated replay. Not observed on the camera |
| Route from the normal ART menu to the still or RAW Data Edit tables | **Unknown** |
| Which pixel component each table indexes; scale, stage order, effect on a photo | **Unknown** |
| E-P1 color model, film simulation fit, look pack | Not started |
| E-P1 boot, update and hook validation (needed before any film build) | Not established |

## 2. Safety and authorization

- **No E-P1 recovery method is established.** The owner has run two card updates on this E-P1. The first was the
  stock 1.4 image; how it ended was not recorded (the owner may have switched the camera off and on), and it is not
  in a camera log. The second was the 1.5 build: the owner reports Body 1.5, a brief IS OFF message at start-up that
  cleared, and no further flashing red icon ([camera log](../camera-log/2026-12-02-ep1-numeric-no-ibis.md)). No
  failed flash and no recovery have been tested on this model. The recovery history in
  [feasibility.md](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/docs/dev/feasibility.md) is E-PM2 evidence. Plan as if a failed E-P1 flash may not be recoverable.
- **The owner flashes the camera and handles the card.** Each card write, flash or camera test needs the owner's
  agreement first. An agent makes no camera or card change on its own.
- **Do not distribute** the Olympus firmware, decoded blocks, disassembly dumps, the instruction manual, or the
  owner's private RAW and JPEG files (section 4).
- **The repository's emulator gates do not apply to the E-P1.** `emulator/hookcheck.py`, `emulator/boot-test`,
  `emulator/update-path-test` and the screenshot comparison model the E-PM2: its base `0x7e421020`, its load order
  and `DCOLYMP/E1019999.BIN`. The repository rule is to pass them before a build that adds or moves a hook is
  offered. An E-P1 film build therefore needs E-P1 equivalents first
  ([inventory, Validation](ep1-port-status.md#validation)).
- The camera ran the owner's 1.5 build during the RAW tests (the synthetic-RAW log says so; no later flash is
  logged). That build changes 4 bytes of block 0, at runtime addresses `0x6f36da72` (3 bytes, version marker) and
  `0x6f1bcd1e` (1 byte, stabilizer type). Neither is an address in the film trace. The replays below use stock block
  0. **Inferred:** the difference does not affect the film routines; it was not tested.
- The EPM2Mod rules in [AGENTS.md](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/AGENTS.md) apply to work there: one change per flash, a camera-log entry before and
  after, a build description and its sha256, and a stock file at hand.

## 3. Identifiers

| Item | Size (bytes) | SHA-256 |
|---|---:|---|
| Stock image `OLY_E_068_1402_0000_0000.BIN`: model `0680`, build `0x1402`, four OE blocks, 65,600-byte `OM` tail | 24,182,848 | `5d132d8482714294a8157f3dc857a93550fdd9a3c3e2cb42714daf4c2dcbe654` |
| Block 0, kind `0x100`, load `0x40060000`, main code | 5,373,888 | `e9530ead9854f41c959952d2ea9a849adbad5d21ad5014b898f86378bbc0d63d` |
| Block 1, kind `0x101`, load `0x40700000`, holds the UI text | 14,680,000 | `0724b98be4e7a0c7462ea46c4d2c47fae9ff989521601cf8fb7ae13a0999c3f1` |
| Block 2, kind `0x106`, load `0x41500000` | 2,490,304 | `dd451c4449cb8f87b5b503cb1094079887fe6c9a8e1c84e4ce8294a94d145ca2` |
| Block 3, kind `0x102`, load `0x40580000` | 1,572,800 | `047a1e0f3c692c5500f777ac90323ab319c95e5c009acf977967bd5372582e55` |
| Owner's 1.5 build on the camera (IS-off indicator and version marker) | | `285a498496943da9da52ca28312931e65fb08af7d6474d667c680a61c5a44626` |

- Block 0 runtime base: `0x6f191420` (**inferred**, [inventory](ep1-port-status.md#validation)). All `0x6f...`
  addresses below are in that view.
- The owner supplied the stock image. OM System lists
  [E-P1 firmware 1.4](https://support.jp.omsystem.com/en/support/imsg/digicamera/download/software/firm/e1/ep1.html).
  Whether a new download gives the same bytes is **unknown**. Check the hash; every script here refuses other input.
- The owner's English instruction manual describes firmware 1.0. It is not in the repository. Page numbers below are
  its printed pages.

RAW and JPEG files from the owner's tests:

| File | SHA-256 | Notes |
|---|---|---|
| Donor ORF `PC020122.ORF`, 12,376,701 bytes | `ad407dc1b426baa59db5935d9ce9a0ea34b460059444dd67907381347bcd68de` | A real photo. On the owner's card only; no copy here |
| 24-block synthetic ORF `PC020123.ORF`, 10,937,833 bytes | `78b3dcc05fd82a7de312a73b79b0cf9be845d84ce7201bd64251ed7092265268` | Card only |
| Its Natural JPEG `PC020124.JPG` | `388012e156da87be21127446e3336abb13c8181ea1e6ecdbe24171e7f19ed07c` | Card only |
| Its POP ART JPEG `PC020125.JPG` | `1cf7e95b06a075d8ea9079e6d0b5c1fd06bf5633f9cc8aaca9b4c9cc5f5adc77` | Card only |
| Dense synthetic ORF `PC020126.ORF` | `e7ad51f71d07d5118dad5c6b4205582131d438e2d682a17b9bc1f389b044ed2c` | Owner holds a private copy, `ep1-dense.ORF` |
| Dense Natural JPEG `PC020127.JPG` | `12b91858e6b829d89b749cf937dd4aea5f592d8d3917b6745ace91b830aae05b` | Owner holds a private copy, `ep1-dense-natural.JPG` |
| Dense layout `layout.npz` | `6809b280e756b77dc1bc5a19d413e48a05c0e23577f506c373254335bcdb1c77` | Measurement data only |

## 4. Where everything is

**Public.**

- [cfu288/EPM2Mod](https://github.com/cfu288/EPM2Mod) at commit `1a491e2`: the E-PM2 method, the ORF codec, the
  emulator, the toolchain set-up. Its `main` has moved on since. Start from `1a491e2`, or check that the files used
  here still match.
- [MrJoshMurray/ep1-no-ibis-mod](https://github.com/MrJoshMurray/ep1-no-ibis-mod): the published E-P1 1.5 build
  script. It shows a checked E-P1 container edit. It is not film work.

**Published in this folder.** The paths retain their EPM2Mod layout so they can be overlaid onto a separate checkout.

| Path | What it is |
|---|---|
| [docs/dev/ep1-port-status.md](ep1-port-status.md) | The evidence inventory. Main reference |
| `docs/dev/ep1-film-handover.md` | This document |
| [docs/camera-log/](../camera-log/) (4 files) | Dated test records. Do not edit them |
| [experiments/2026-12-02-ep1-film/](../../experiments/2026-12-02-ep1-film/README.md) | Probe generator and readers, emulator traces, tests |
| [experiments/2026-11-09-film-portra/patch_sampling.py](../../experiments/2026-11-09-film-portra/patch_sampling.py) | Shared patch sampling, split out of `read_mock.py` |
| [no-ibis](../../experiments/2026-12-02-ep1-no-ibis/README.md), [numeric-marker](../../experiments/2026-12-02-ep1-numeric-marker/README.md), [numeric-no-ibis](../../experiments/2026-12-02-ep1-numeric-no-ibis/README.md), [version-marker](../../experiments/2026-12-02-ep1-version-marker/README.md) | Historical E-P1 stabilizer and version-marker builders and tests |
| [epm2mod-tracked.patch](../../epm2mod-tracked.patch) | Edits to `TODO.md`, `docs/dev/feasibility.md` and `experiments/2026-11-09-film-portra/read_mock.py` |

These are not standalone. Follow the [archive setup](../../README.md#reproduce-the-research-environment)
to overlay them onto a separate checkout of the pinned public EPM2Mod source. The upstream files
linked from this document refer to that pinned revision; the E-P1 additions to tracked files are in the patch.

**Private measurement data, not included.** These hold patch values and camera settings. Keep them
out of the repository and check each hash when supplied privately.

| File | SHA-256 | Contents |
|---|---|---|
| Dense layout (`make_dense.py` output) | `6809b280e756b77dc1bc5a19d413e48a05c0e23577f506c373254335bcdb1c77` | Patch positions, raw values, kinds, markers |
| Dense readings (`read_dense.py` output) | `25bb709596defb1485180647696b9814e2ea724823829c50da6a01c7dc5e69ed` | Adds JPEG medians, spread and quality flags |
| 24-block readings (`read_probe.py` output, JSON) | `c6a0ccc91db2af0b938102d61c110f37d05f7e5d67dce7e686a52083f7db53dd` | Raw values, JPEG medians and EXIF fields of both JPEGs |

**Private. Do not publish.** The dense ORF holds the donor photo's header, preview and personal metadata. The dense
JPEG is from the owner's camera. Ask the owner for a private copy if you need them. Without them you cannot rerun
`read_dense.py` (it checks the JPEG hash) or the replay in section 7.

The owner also has a card-staging script from this work. Do not reuse it: it writes to a card.

**Local, made again from the firmware (`build/`, ignored by git).** The toolchain, the decoded blocks and the
disassembly dumps. Never publish a firmware image or decoded block.

## 5. Set-up

Run these steps in the separate EPM2Mod checkout after applying the
[archive overlay](../../README.md#reproduce-the-research-environment). They ran on macOS.
The checkout path had spaces in it, which matters below.

1. **Submodules.** `git submodule update --init third_party/binutils-gdb emulator/om-emu`. The pins are
   binutils `beb2cdbc` (GNU Binutils 2.43.1) and om-emu `291b4ab` (branch `e101`).
2. **MN103 binutils.** The documented route is `uv run epm2mod init`
   ([CLI reference](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/docs/reference/cli.md)). It also fetches E-PM2 firmware and needs the network. Here the binutils
   build failed in a path with spaces, then on a bundled-zlib conflict. This worked:

   ```sh
   ln -s "$PWD" /tmp/epm2-short
   mkdir -p build/toolchain-system && cd /tmp/epm2-short/build/toolchain-system
   ../../third_party/binutils-gdb/configure --prefix=/tmp/epm2-short/build/toolchain --target=mn10300-elf \
     --with-system-zlib --disable-nls --disable-werror --disable-gdb --disable-gdbserver --disable-sim \
     --disable-gprofng --disable-gold
   make -j4 MAKEINFO=true all-binutils && make MAKEINFO=true install-binutils
   cd - && rm /tmp/epm2-short
   ```

   The result is `build/toolchain/bin/mn10300-elf-objdump`. `tools/toolchain.py` finds it there, or through
   `EPM2_BINUTILS`.
3. **Node for om-emu.** The repository pins Node 26.7.0 (`.nvmrc`). This work used Node 26.12.1 through
   `OM_EMU_NODE=/path/to/node`. om-emu's `debug.mjs` exits silently when the path has spaces. `trace_curve.SelectorEmu`
   starts it through a file URL to avoid that. Other entry points may still fail there.
4. **Python.** Python 3.14 with numpy, numba, rawpy, Pillow and OpenCV (`cv2`, used by the shared E-PM2 reader
   in the tests). Set `PYTHONDONTWRITEBYTECODE=1` and
   `NUMBA_CACHE_DIR=/path/to/cache` (the codec uses numba).
5. **ExifTool** on `PATH` (13.64 here). `read_probe.py` and `read_dense.py` call `exiftool`; without it they stop with
   `FileNotFoundError`.
6. **Decode block 0 and check it.** This writes `build/blocks/OLY_E_068_1402_0000_0000.BIN.block0.bin` and
   disassembles the start of the curve selector:

   ```sh
   python3 tools/disasm.py 0x6f1fa4c6 --len 0x18 --fw /path/to/OLY_E_068_1402_0000_0000.BIN --base 0x6f191420
   shasum -a 256 build/blocks/OLY_E_068_1402_0000_0000.BIN.block0.bin
   # expect e9530ead9854f41c959952d2ea9a849adbad5d21ad5014b898f86378bbc0d63d
   ```

   Always pass `--base 0x6f191420`; the default is the E-PM2 base. For a longer range, use
   `mn10300-elf-objdump -D -b binary -m am33-2 -EL --adjust-vma=0x6f191420 --start-address=A --stop-address=B block0.bin`.
   objdump prints many address operands in decimal: `mov 1865398644,a0` at `0x6f1fa4e8` is `0x6f2fb974`. A linear
   dump of the whole block loses sync at data; start each range at a known instruction.

## 6. Reproduce the checks

All of these passed on 2026-12-02 and again on 2026-12-04. Run them from `experiments/2026-12-02-ep1-film/` with the
environment of section 5.

```sh
python -m unittest test_check_dense test_make_dense test_read_dense test_read_probe test_trace_curve
```

Result: `Ran 18 tests` and `OK`. The tests use synthetic data and need no private file.

The emulator checks need only block 0. Each exits 0 and prints:

```sh
python trace_curve.py /path/to/block0.bin
#   Passed 112 selector cases; transformation tables identical: True
python trace_upload.py /path/to/block0.bin
#   Passed null, stock upload, cache skip and generated-buffer reload checks.
python trace_natural.py /path/to/block0.bin
#   Passed 11 hypothetical selector cases.
python probe_table.py /path/to/block0.bin
#   Passed selector and redirected-upload checks; 255 of 256 entries changed.
```

The dense reading needs the private dense JPEG and the layout:

```sh
python -I read_dense.py /path/to/PC020127.JPG /path/to/layout.npz /path/to/readings.npz
python -I check_dense.py /path/to/readings.npz
```

Expected from `read_dense.py`: `"patches": 2360`, `"usable_patches": 2354`, `"rejected_patches": 6`,
`"endpoint_patches": 1241`, `"repeat_max_deviation": 1.0`. The readings file it writes has the SHA-256 in section 4.

Expected from `check_dense.py`: `"held_out_inside_cube": 40`, `"held_out_outside_cube": 60`,
`"absolute_rgb_code_error_mean": 6.798651976684671`, p95 `14.327770727160503`, max `23.98286`.

`make_dense.py` accepts only the donor ORF by hash, and `read_probe.py` only the three card-only files. Without those
files, use the readings in section 4.

## 7. Results

### Camera tests

Menu paths, from the manual:

- Natural: mode dial **P**, then **MENU** → Shooting Menu → **PICTURE MODE** → **NATURAL**.
- POP ART: mode dial **ART**, select **POP ART** with ▲▼ in the art filter menu, then confirm (printed p. 5).
- Develop: **MENU** → Playback Menu → **EDIT** → **SEL. IMAGE** → choose the RAW → **OK** → **RAW DATA EDIT** →
  **YES** → **OK**. RAW Data Edit uses the current camera settings (p. 89).
- Firmware 1.0 lists six ART filters: POP ART, SOFT FOCUS, PALE&LIGHT COLOR, LIGHT TONE, GRAINY FILM, PIN HOLE (p. 5).
  ART filters are not applied to RAW files; RAW with an ART filter records YN+RAW (p. 5).

**Codec.** LibRaw reads the donor as 4100 × 3084 samples, RGGB, black levels 64, 64, 65, 65, white level 4093. One
raw strip starts at offset 1,449,472 and is 10,927,229 bytes. The TIFF compression tag says 1, but the strip is
Olympus-compressed. The repository's `orfcodec.py` decoded all 12,644,400 samples exactly as LibRaw did. **Verified**
for this one file.

**24-block test** ([log](../camera-log/2026-12-02-ep1-synthetic-raw.md)). The owner developed one synthetic ORF twice:
Natural and POP ART, both with Sunny WB.

- Both JPEGs: 4032 × 2688, 5300K, WB RB levels `468 358 258 256`.
- Color matrix, Natural: `346 -76 -14 -28 332 -48 -2 -60 318`. POP ART: `374 -100 -18 -40 352 -56 -12 -84 352`.
- ArtFilter tag: Natural `0 0 0 0`, POP ART `2 1280 0 0`.
- 21 of 24 blocks differ by 5 or more codes in a channel. A channel is at or near a JPEG endpoint in 8 Natural
  blocks and 22 POP ART blocks. Equal raw channel values did not give neutral output.

**Dense test** ([test](../camera-log/2026-12-02-ep1-dense-raw.md), [reading](../camera-log/2026-12-02-ep1-dense-raw-reading.md)).
One Natural, Sunny WB development of a 60 × 40 grid: 2,360 data patches (256 gray ramp, 1,715 color-cube repeats
of 343 colors, 289 other colors, 100 held-out colors) and 40 markers.

- 6 patches fail the uniformity checks. Cube repeats agree within 1 code, markers within 3.
- 1,241 of 2,354 usable patches have a channel at or near an endpoint. The probe levels are too high for a full fit.
- Trilinear interpolation of the cube predicts the 40 held-out colors inside the cube with a mean error of 6.80
  codes per channel. The other 60 lie outside the cube and were not scored. This is a baseline, not a camera model.

### Firmware trace

Status of each finding. Details and further addresses are in the
[inventory's film trace](ep1-port-status.md#film-trace).

| Finding | Status |
|---|---|
| Movie debug handler `0x6f5345f9`: filter 2 is POPART and writes parameter `0xc011` = 70 | **Verified.** A debug path, not the normal menu |
| `0x6f531cca` maps `0xc011` values 69–74 to 78–83 and dispatches through `0x6f595a98` | **Verified** |
| Selector `0x6f1fa30f` → setup offset 228 → upload to `0x9b612800`. Codes 71/80 → `0x6f2fa374`/`0x6f2fad74`, 72/81 → `0x6f2fa574`/`0x6f2faf74`, by context byte 41 | **Verified** (static and emulator) |
| Selector `0x6f1fa4c6` → setup offset 224 → upload to `0x9b610000`. Codes 70 and 79 → `0x6f2fe574`, 71 → `0x6f2fe774`, 72 → `0x6f2fe974` | **Verified**, 112 emulator cases |
| `0x6f1fa4c6` composes into `0x601f6898` when context halfword 24 ≥ 2816 (also 3072, 3328), through three identical 1024-entry transforms | **Verified** |
| Upload routine `0x6f1f47fa` runs when setup mask bit `0x20` is set. It skips an unchanged pointer but always reloads `0x601f6898` and `0x601f6698` | **Verified** in the emulator |
| The upload addresses are an image-processor lookup table | **Inferred** |
| E-P1 settings 11, 161 and 174 are registry tags `0x82a9` (contrast path), `0x8eb9` (gradation path) and `0x9481` (picture mode) | **Verified** |
| Context byte 30 from −3 to 2 selects `0x6f2fcb74`, `0x6f2fcd74`, `0x6f2fcf74`, `0x6f2fb774`, `0x6f2fd174`, `0x6f2fd374`, under the inferred reset-data aliases | **Verified** in the emulator. The aliases are **inferred** |
| Which pixel component, input and output scale, interpolation and stage order each table has | **Unknown.** The firmware shows only register writes |
| A normal POP ART still or RAW edit uses codes 70 or 79 | **Unknown** |

### RAW DATA EDIT route

**Verified offline**, by static trace and isolated CPU runs. No button press or camera job was observed.

1. Block 1 holds `RAW DATA EDIT` in UTF-16LE at offsets `0x21d7c2` and `0x24bec2` (English text row 321).
   `JPEG EDIT` is row 458.
2. Playback screen 79, descriptor `0x6f4bb2f8`, layout 53, draw program 1334: row 0 uses text key 377 and row 1 key
   514. The language lookup `0x6f52bfc6` subtracts 56 and gives rows 321 and 458. So row 0 is RAW DATA EDIT.
3. `0x6f3d7875` sets up screen 79 from the file type. In isolated runs it printed:
   ```
   type=3 flags=0: row flags=[0, 1, 0], selected=0, switch=6
   type=1 flags=0: row flags=[1, 0, 0], selected=1, switch=0
   type=1 flags=2: row flags=[0, 0, 0], selected=0, switch=6
   ```
   An ORF (type 3) selects row 0, switch case 6. A plain JPEG (type 1, flags 0) selects row 1, case 0. Flags is the
   halfword at file record `+78`; what its value 2 means is **unknown**.
4. Case 6 → `0x6f38dee0` → UI key 28 → handler `0x6f3ced0a` → `0x6f34e55e`, which stores class-2 request 130 at
   `0x6f34e59f`.
5. Request 130 (handler `0x6f5521ff`) takes the settings snapshot `0x6f55305e` and the metadata loader `0x6f55344a`
   into the same object, then sends its index through `0x6f557727` (message type 16, operation `0x1003`).
6. Receiver `0x6f56ddc8` → worker `0x6f571a70` → record builder `0x6f5737cb` (record at `0x60268840`) → job
   `0x602687a4` → `0x6f1ecd84` → preparation `0x6f1f7b0f` → selectors → upload.

Do not mix up the two record builders. `0x6f5737cb` is on the RAW edit path and sets context byte 41 from a whole
halfword at object `+0x1496`. `0x6f530caa` is the capture-associated builder in its own task, and tests slot byte 42
for equal to 1. A result for one does not apply to the other.

### Natural curve prediction

**Result.** For the dense Natural development, an isolated replay of stock code predicts base curve `0x6f2fb974`
from selector `0x6f1fa4c6`. **This is a prediction, not an observed camera pointer.**

Inputs, from the dense files and the firmware:

| Input | Value and source |
|---|---|
| Picture mode | 2, from the JPEG's PictureMode `(2, 2)`. The ORF says `(4, 2)`, which is the capture setting. Do not use it |
| Context bytes 30, 31, 42 | 0. JPEG Contrast `(0, -2, 2)` and Gradation `(0, -1, 1, 0)`; the JPEG writer copies these words from the same object fields |
| Context byte 41 | 1. Olympus ImageProcessing tag `0x0804` is `(1, 256)` in both files. Descriptor `0x6f5a3e4c` loads it to object `+0x1496`; the builder sets the flag when the first short is nonzero. Its photographic meaning is **unknown** |
| Context halfword 24 | 1707. ORF tag `0x0635` (3,584 bytes), word at offset 8, with gain tag `0x0610` = 256, through worker `0x6f570e38`. Below 2816, so no composition |
| Scene code | Any of 1, 3, 4, 5, 6, 7, 76, 77. All match the JPEG's SceneMode 0 and ArtFilter Off, and all give the same result. ArtFilter Off is not scene code 0 |

One run printed (the file names are those of the owner's private copies):

```
ep1-dense.ORF recorded directory: words=1,256 record.bit0=1 byte41=1 curve=0x6f2fb974
ep1-dense-natural.JPG recorded directory: words=1,256 record.bit0=1 byte41=1 curve=0x6f2fb974
ep1-dense.ORF RAM control: words=0,256 record.bit0=0 byte41=0 curve=0x6f2fb774
```

Controls: with byte 41 cleared, the result is `0x6f2fb774`; with halfword 24 set to 2816, it is the composed buffer
`0x601f6898`. A full-setup check (scene 4, aspect row 2, scale 100, 4032 × 2688) gave setup mask `0x3a006f` in
`0x6f1fcb12`, with upload bit `0x20` set without forcing it. `0x6f1f751b` put `0x6f2fb974` in the upload pointer at
`0x601f4ee0`. With an empty pointer cache, `0x6f1f47fa` reached `0x6f1f482f`, the first store to `0x9b610000`, with
the right first table value. With the same pointer already cached, it skipped to `0x6f1f4839`. Execution stopped
before any hardware store.

**Replay recipe.** The facts a script needs (step 1 of section 9). All runs use `trace_curve.SelectorEmu` and its
inferred RAM set-up.

| Part | Detail |
|---|---|
| Stock TIFF reader | Parser state starts at reader argument `+12`. Parser `+0`/`+4`: file base and length. `+48`: group-10 directory offset (`0x10b8` in the dense ORF). `+56`: MakerNote offset (`0xbc0`). `+62`: endianness flag, which must be 1 |
| File data | The first 64 KiB of the dense ORF holds all the entries and the whole `0x0635` blob |
| Tag `0x0804` | In Olympus ImageProcessing IFD `0x2040`. Entry at file offset `0x1666` (ORF) and `0x1252` (JPEG). Two inline shorts `(1, 256)` |
| Tag `0x0804` read | Descriptor `0x6f5a3e4c`: offset `0x1496`, group 10, tag `0x0804`, count 2, type 3. Read by `0x6f5535c5` through lookup `0x6f566af6` and `0x6f566c7a` |
| Byte 41 | Builder `0x6f5739a9`–`0x6f5739b7` sets record `+8` bit 0 when the whole first short is nonzero (first words 0, 1, 2, 256 gave 0, 1, 1, 1). Preparation `0x6f1f7b0f` (mask `0x20` or `0x40`) copies the bit from the record at job `+60` to context byte 41 at `0x6f1f7bfa`–`0x6f1f7c03` |
| Tag `0x0635` | Entry at ORF offset `0x156a`, payload at `0x3bac`, 3,584 bytes. The JPEG lacks it. Descriptor `0x6f5a45d8` loads it to object `+0x2798`; `0x6f553373` copies the word at payload `+8` (1707) to `+28308`; the snapshot sets `+28252` to 1 |
| Halfword 24 | With tag `0x0610` = 256, worker `0x6f570e38` puts 1707 at worker `+114`. Builder `0x6f5739dd`–`0x6f5739e2` copies it to record `+46`, which becomes context halfword 24 |
| Stubs | Phase 1, mode byte 2, neutral scratch inputs. The builder helper and the preparation settings getter return 0 |

What the two tables are (**verified** from the stock data; their role is **inferred**):

- `0x6f2fb774` is exactly linear: entry *i* = round(*i* × 1023 / 255).
- `0x6f2fb974` is the same, except in entries 202 to 254. Entries 202–207 are 1 code higher; from 211 the curve
  falls below linear, by up to 21 codes at entries 232–236 (at 232: 910 against 931), and returns to linear at 255.
  It is a small highlight roll-off.

So the predicted Natural curve is almost linear. A change to it shows mainly in highlights.

**Limits.**

- The replay used scratch job state, inferred reset data and zero returns for unmeasured settings. It was not a full
  playback run, and it did not model a sensor or pixel.
- The camera's actual pointer during the development was not recorded and cannot be recovered from the files.
- **The replay was run as ad hoc commands and was not saved as a script.** Section 9 step 1 makes it repeatable,
  from the recipe above. `trace_natural.py` is an earlier check with hypothetical contexts, not this replay.

### Stock table fingerprints

Use these to check a decode, and to find tables without copying Olympus data. Each is 256 little-endian 16-bit values
(512 bytes), and all are monotonic. The last three have 1024 values.

| Address | Role | Values at 0, 64, 128, 192, 255 | SHA-256 of the bytes |
|---|---|---|---|
| `0x6f2fb974` | Predicted Natural base curve | 0 257 514 770 1023 | `4353217a1fcf4b193e62394c7fd403a066c4457db1f2c7319adf88008e585f91` |
| `0x6f2fb774` | Linear; byte 41 cleared, or byte 30 = 0 | 0 257 514 770 1023 | `8ef45d7de8746b48e7b04fe690d045885cde1c1e62d03fefd3304f50281a538a` |
| `0x6f2fcb74` | Byte 30 = −3 | 0 305 503 712 1023 | `d0d3ab1aa50feab2043529152cbbfcc080edb5d1b30781722f618ea2d1b9e3ae` |
| `0x6f2fcd74` | Byte 30 = −2 | 0 289 506 730 1023 | `a254cf9ac205d7818e978e4598b64dd3961b2eaeac28f0239da7a04d978ad45c` |
| `0x6f2fcf74` | Byte 30 = −1 | 0 273 510 750 1023 | `cbfb61b69ed5f06b5805d812457afdda46d81891814694cd0fefa10c1f6bb61d` |
| `0x6f2fd174` | Byte 30 = 1 | 0 234 517 794 1023 | `32b8ad58df0cb1e63b06c63adda5b210007c58501b7f8748be9157b0a05c4e30` |
| `0x6f2fd374` | Byte 30 = 2 | 0 213 519 817 1023 | `f545dc6899d30327ceea066c29e351450900d32fb7f7bcbf886ddd69dcf6d9c8` |
| `0x6f2fe574` | Codes 70 and 79 (POPART debug value) | 0 223 514 804 1023 | `90fe9fd9c5299f54d1223c80d69a8c5ef10cece1703ec23122a2f78174262086` |
| `0x6f2fe774` | Code 71 | 184 530 806 970 1023 | `748b47a0046576885d7ba885e5cf0483dbcf00e3f2946b0a4617cfe600a9ce44` |
| `0x6f2fe974` | Code 72 | 0 315 541 719 858 | `4e4efc6cac27561a92932e7e0ecc4cb66573eaae6c4897a9b01748964634e041` |
| `0x6f2fa374` / `0x6f2fad74` | Codes 71/80, other selector | 0 536 773 958 1023 / 0 769 977 1016 1023 | `41ce28b7...64ab` / `20155143...dda25` |
| `0x6f2fa574` / `0x6f2faf74` | Codes 72/81, other selector | 0 631 847 982 1023 / 0 841 975 1018 1023 | `be89b864...29ce7` / `a6425323...40856` |
| `0x6f2ff586`, `0x6f2ffd86`, `0x6f300586` | Composition transforms, identical | 1024 values, 0 to 1023 | `5b71923666553c52d09784cc0f078ec9b630de7024936aa4dcd26e82808a325c` |

**Inferred:** the byte-30 tables get steeper from −3 to 2, like a contrast series. Byte 30 comes from setting
`0x82a9`, which PTP Contrast writes. Their effect on a photo is **unknown**.

## 8. Do not repeat

- **Finding the RAW DATA EDIT action.** Done (section 7). It is not `appbackg::make_image`, which is a shared
  diagnostic in six wrappers, and not `appbackg::make_image_multi_raw`.
- **Looking for a better decompiler.** objdump and the E101 CPU harness were enough. The GhidraMn10300 plugin is
  unfinished; Ghidra and Reko were not available. A better tool would speed up reading, but it would not answer the
  open questions. Those need camera measurements.
- **Searching public sources for E-P1 boot, update or recovery details.** Done; none found. The E-PL3 and E-PM2
  sources are leads only ([inventory, Validation](ep1-port-status.md#validation)).
- **Checking the ORF codec on the E-P1.** Done for one donor.
- **Treating the movie debug handler as the ART menu path.** It is a debug command.

Traps found on the way:

- The stock TIFF reader needs endianness flag 1 for these little-endian files. Flag 0 returns `0x732b` and leaves
  the destinations unchanged.
- A read descriptor is one u32 offset and then four halfwords. Read four bytes off, it gives the wrong tag.
- `0x1496` is an object offset in memory, not an ORF file offset. Tag `0x0804` is not ShadingCompensation2
  (`0x1012`).
- PTP values, menu values and JPEG maker-note words differ. `0x6f3a5e6c` maps PTP Gradation −1000, 0, 1, 1000 to 0,
  1, 3, 2.
- An early scratch run gave mask `0x3a07ef`; it had wrong inputs. The correct full-setup mask is `0x3a006f`.
- Command 71 of `appbackg` is **inferred** to be Image Overlay. Request index 5 is Multiple Exposure.
- E-PM2 constants in `make_mock2.py`, `read_mock.py`, the fits and the look pack format are not E-P1 evidence. The
  E-P1 JPEG size is 4032 × 3024 (Large) or 4032 × 2688 (3:2), not 4608 × 3456.
- When macOS writes to the FAT card, it can create `._` AppleDouble files, even for a plain copy. List the card
  folder before and after a write, and remove any you created. Eject the card before the owner takes it.

## 9. Next steps, in order

1. **Save the replay as a script** (offline). Add `trace_replay.py` to the experiment. Have it accept the dense ORF,
   the dense JPEG and block 0 by hash, run the stock reader, worker, builder, preparation and selector, and print the
   three result lines in section 7, with both controls and the full-setup check. Test only the parts that run
   without the private files.
2. **Point the one-table test at the right table** (offline design). `probe_table.py` changes `0x6f2fe574` (codes 70
   and 79). The Natural replay does not select that table. For a Natural development, the candidate is
   `0x6f2fb974`. It is almost linear, so a change limited to highlights is weak evidence. Prefer a change across the
   whole range. Measure a matched stock development of the same RAW as the baseline.
3. **Trace the normal ART menu** (offline). Find the writers of parameter `0xc011` other than the debug handler, and
   follow the ART menu (mode dial ART, p. 5) to them. Check the result against the POP ART JPEG's ArtFilter
   `2 1280 0 0`. Then repeat the replay for POP ART.
4. **Make an E-P1 validation path.** This means an E-P1 load-order model for the hook check, plus E-P1 boot and update
   checkpoints, or another check the owner accepts. The [inventory](ep1-port-status.md#validation) lists what is
   missing. Without it, the repository rules do not let a film build be offered.
5. **Camera test of one table change** (needs the owner's agreement, step 4, and a camera-log entry). Develop the same
   dense RAW with stock firmware and with the changed table. Compare the registered patches, including the gray ramp.
   A change proves that the table affects this development. It does not identify the stage. No change proves nothing
   unless selection and upload are shown.
6. **Fit the E-P1 model.** Make a new dense probe with lower raw levels, because 1,241 patches reached an endpoint. A
   new probe needs a donor ORF; `make_dense.py` pins the old donor's hash, so it needs a change for a new one. Fit
   from E-P1 measurements only, and score held-out colors.
7. **One film simulation, then look packs.** The E-PM2 look pack fills 12 ART entries
   ([format](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/docs/reference/look-file-format.md)). The E-P1 firmware 1.0 manual lists six ART filters. Look pack
   compatibility is **unknown**; settle the single film simulation first.

## 10. Licences and sources

- The source repository's own code is MIT ([licence](../../UPSTREAM-LICENSE)). The E-P1 scripts adapt it; keep the notice.
- [NOTICE.md](../../NOTICE.md) lists third-party terms. Film fit data derived from spektrafilm is CC BY-SA 4.0. Data
  derived from Spectral Film LUT is MIT. om-emu is MIT, with a few files under other terms. A derived E-P1 fit must
  keep its target's provenance and terms.
- The firmware, its decoded blocks, its tables and the manual are Olympus / OM Digital Solutions material. Refer to
  them by hash and address; do not copy them into the repository. The table hashes above let you check without
  copying.
- The donor ORF header and preview are the owner's. The synthetic raw data is from this work.
