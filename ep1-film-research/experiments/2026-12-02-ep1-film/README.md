# E-P1 synthetic RAW probe reader

These scripts require a pinned EPM2Mod checkout with the archive overlaid;
they are not standalone. See the [archive setup](../../README.md#reproduce-the-research-environment)
before running the commands below from that checkout's root. The recorded
RAWs, JPEGs and measurement files are private and are not included.

`read_probe.py` reads the specific 24-block RAW and the two camera-developed
JPEGs in the [camera log](../../docs/camera-log/2026-12-02-ep1-synthetic-raw.md).
It checks their hashes and refuses other inputs. It uses the shared median
window sampling method from `read_mock.py`, reads the raw Bayer samples with
LibRaw, and reads selected EXIF fields with ExifTool. It writes JSON to stdout.
Use Python with numpy, Pillow and rawpy, and install ExifTool separately.

```sh
python experiments/2026-12-02-ep1-film/read_probe.py /path/to/probe.ORF /path/to/natural.JPG /path/to/pop-art.JPG > /path/to/readings.json
```

Coordinates are approximate, scaled from the raw grid to the JPEG. A
40 × 40 window and its spread describe each sample. Nine windows per block
must agree, but this does not prove image registration. The code does not
apply E-PM2 white-balance normalization or matrix scaling to the E-P1
metadata.

These 24 blocks establish a working measurement route, not a film fit.
Many output channels are at or near the JPEG endpoints. Equal raw channel
values do not yield neutral output in this test. An E-P1 calibration needs a denser test image,
validated patch registration, camera readings and held-out validation.

## Dense calibration probe

`make_dense.py` adapts the grid, marker and raw-strip method from
`make_mock2.py`. It reuses `orfcodec.py` and checks the full synthetic raw
against LibRaw before writing it. It accepts only the recorded E-P1 donor.
The output header includes the donor's metadata and preview, so keep the RAW
private. Write the RAW and layout to local working storage, not to the
repository.

```sh
python experiments/2026-12-02-ep1-film/make_dense.py /path/to/donor.ORF /path/to/dense.ORF /path/to/layout.npz
```

The 60 × 40 grid has 40 bright registration markers, 256 gray-ramp samples,
1,715 repeated color-cube samples, 289 additional colors and 100 distinct
held-out colors. Values are raw-channel increments, not white-balanced
colors. The level range and black offsets are specific to this probe. They are
not an E-P1 color model. The owner reports seeing the dense grid after RAW
Data Edit ([camera log](../../docs/camera-log/2026-12-02-ep1-dense-raw.md)).
The JPEG settings and sampled positions were checked
([reading](../../docs/camera-log/2026-12-02-ep1-dense-raw-reading.md)).

`read_dense.py` accepts that JPEG and layout by hash. It samples nine nearby
windows at approximate centered-crop positions and flags nonuniform patches.
It checks the registration markers and repeated colors, but does not fit a
distortion field. It writes the readings to a new local NPZ file.
`check_dense.py` interpolates the measured color cube and reports held-out
RGB-code errors without extrapolating. This baseline does not model the
camera's adjustable stages.

```sh
python -I experiments/2026-12-02-ep1-film/read_dense.py /path/to/dense.JPG /path/to/layout.npz /path/to/readings.npz
python -I experiments/2026-12-02-ep1-film/check_dense.py /path/to/readings.npz
```

## Curve selector trace

`trace_curve.py` checks the recorded decoded E-P1 block hash, then runs the
selector in the existing E101 MN103 CPU emulator. It compares the selected
pointer and every generated table value with the stock data. Set
`OM_EMU_NODE` to the Node executable if needed.

```sh
OM_EMU_NODE=/path/to/node python experiments/2026-12-02-ep1-film/trace_curve.py /path/to/decoded-block0.bin
OM_EMU_NODE=/path/to/node python experiments/2026-12-02-ep1-film/trace_upload.py /path/to/decoded-block0.bin
```

The upload check redirects two hardware addresses to scratch RAM by changing
their operands in emulated memory only. It tests table copies and pointer
caching, not the hardware. Neither check is an E-P1 boot or image-processor
test. The findings and remaining unknowns are in the
[port inventory](../../docs/dev/ep1-port-status.md#film-trace).

## One-table prototype

`probe_table.py` changes the table at `0x6f2fe574` only in emulator memory,
reducing its 256 values to three quarters of stock. It checks selector codes
70 and 79, direct and composed values, and the redirected upload. Code 71
is a control. The normal Natural-mode table and the effect on a photograph
are unknown. This makes no firmware image.

```sh
OM_EMU_NODE=/path/to/node python experiments/2026-12-02-ep1-film/probe_table.py /path/to/decoded-block0.bin
```

E-P1 boot and update validation remain unestablished. Do not stage or flash a
candidate on the basis of this isolated check.

`trace_natural.py` checks five hypothetical selector contexts, including
the mapping for a picture-mode parameter value of 2. It also checks six
values of context byte 30 using stock pointer data copied into emulated RAM
under the inferred reset address aliases. These show that other fields can
change the selected table. They do not establish the aliases or the values
used by the measured RAW Data Edit.

```sh
OM_EMU_NODE=/path/to/node python experiments/2026-12-02-ep1-film/trace_natural.py /path/to/decoded-block0.bin
```
