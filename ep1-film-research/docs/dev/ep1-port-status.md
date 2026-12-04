# E-P1 port inventory

The EPM2Mod features below are for the E-PM2. Their addresses, checks and
camera results do not establish an E-P1 port. The E-P1 original used for this
work is model `0680`, build `1402`, SHA-256
`5d132d8482714294a8157f3dc857a93550fdd9a3c3e2cb42714daf4c2dcbe654`.
The first priority is one film simulation, then look packs.

**Verified** means observed on the E-P1 or read from its firmware. **Inferred**
means supported by evidence but not yet checked. **Unknown** needs a probe.

| Feature | E-P1 evidence and smallest next probe |
|---|---|
| Disable IBIS | **Verified, limited:** the owner reports that IS OFF cleared at startup and the red icon did not continue flashing on the combined build. **Unknown:** other modes and fault cleanup. Probe: check the indicator and shooting in each mode on the same build. [Camera log](../camera-log/2026-12-02-ep1-numeric-no-ibis.md). |
| Film simulations | **Verified:** block 1 contains ART FILTER, POP ART, SOFT FOCUS, PIN HOLE, PALE&LIGHT COLOR, LIGHT TONE and GRAINY FILM labels. The movie debug text at block 0 offset `0x40442d` lists seven filter values including NORMAL. **Unknown:** routing from these labels to still and live-view image tables, table formats and slot count. Trace an ART selection to the tables before proposing one simulation. Labels do not prove compatible processing. |
| Look packs | **Verified:** the E-PM2 format specifies model `0x0101`, firmware `0x0160` and up to 12 entries ([format](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/docs/reference/look-file-format.md)). **Unknown:** E-P1 table compatibility, file loading and persistent storage. Trace one working E-P1 simulation and its file and settings interfaces first. |
| Interval shooting | **Unknown:** E-P1 capture sequence, timer and menu support. Search the E-P1 firmware and manual for interval controls and trace any capture timer. |
| Level gauge | **Unknown:** E-P1 orientation sensor, display and calibration support. Trace sensor interfaces and the firmware's level display paths. |
| Focus peaking | **Unknown:** access to the E-P1 live-view buffer and overlay. Trace buffer producers and overlay drawing before choosing a port. |
| Lowest shutter speed for ISO Auto | **Unknown:** E-P1 exposure control and a suitable setting. Trace ISO Auto exposure decisions and setting storage. |
| Spot metering at the AF point | **Unknown:** E-P1 metering grid and AF target interfaces. Trace spot-metering coordinates and the selected AF target. |
| Light Box | **Unknown:** E-P1 playback comparison and zoom paths. Search the manual and trace playback panel controls. |
| ART BKT in RAW Data Edit | **Verified, limited:** the camera developed one synthetic E-P1 ORF with Natural and POP ART settings ([camera log](../camera-log/2026-12-02-ep1-synthetic-raw.md)). **Unknown:** ART bracketing and other filters. Trace the RAW edit menu and development dispatch. |
| Snap focus | **Unknown:** E-P1 lens distance commands and mode handling. Trace the MF and lens focus interfaces. |
| Debug Log | **Unknown:** E-P1 suitable memory, file routines and persistence. Trace the file task and identify available memory before adding logging. |

## Validation

`emulator/boot/README.md` describes an E-PM2 boot lab and
`DCOLYMP/E1019999.BIN` update test. E-P1 boot, update and screenshot comparisons have not been
established. Determine E-P1-specific mappings and behavior before relying on
these checks; do not treat an E-PM2 result as an E-P1 result.

`emulator/hookcheck.py` and `emulator/bootmem.py` use the E-PM2 block-0 base
`0x7e421020` and the load model from `tools/freespace.py`. The update test
expects `DCOLYMP/E1019999.BIN` and E-PM2 program-counter marks. An E-P1 hook
check needs an E-P1 load-order model; an E-P1 boot and update test needs a
boot implementation and checks for this camera. Changing the filename or base
alone does not provide those.

The existing E-P1 experimental builders check the supplied stock hash, model,
block layout and checksums, expected instruction bytes, and exact output
differences. They do not establish recovery or image-processing behavior.

The E-P1 reset path at `0x6f1915aa` calls its flash-read helper with source
`0x4006ec00`, destination `0xaf1a0000` and length `0x1aa000`. **Inferred:**
if the `0xaf` and `0x6f` views alias as the runtime mapping suggests, this
copy includes the curve tables and the scanner code. This is one copy, not
a complete load-order model or proof of update recovery. An E-P1 boot lab
would need the earlier loader state, both core and memory mappings, device
seams, and E-P1-specific startup and updater checkpoints. The E-PM2 lab's
reset vector, device stand-ins and updater checkpoints are specific to its
own firmware. Those missing pieces cannot be established by the E101
function harness.

**Verified from the reset instructions:** the next two calls to the same
flash-read helper request `0x40551a00` to `0xaf682e00` for `0x5a0` bytes,
and `0x43da0000` to `0x6ffba000` for `0x20000` bytes. The helper masks the
source to 28 bits and shifts it right by nine before passing sector
addresses to its lower-level routines. These calls use sector starts
`0x2a8d` and `0x1ed00`; the earlier call starts at `0x376`. Reset does not
branch on these three helper return values before continuing. This records
the requested transfers, not their successful completion or the mapping of
the physical flash.

Later, reset calls the word-copy routine `0x6f191668` with source
`0xaf342000`, destination `0xa01896e0` and length `0x4660`. The source
range lies inside the first requested flash-read destination. **Inferred:**
this copy depends on the earlier transfer. The meaning and availability of
the destination, and the reads' contents, remain **unknown**. These
additional steps narrow the model but do not establish initial loading or
update recovery.

Reset also computes a clear length from `0x60235a14 - 0x601916e0`, then
clears that many bytes starting at `0xa01916e0` (`0x6f19149d` and
`0x6f19150a`). This pairing is **verified** from the instructions and
supports, but does not independently prove, an `0xa0`/`0x60` RAM alias.
It likewise computes `0x6f19fb20 - 0x6f19f020` and copies that length
from `0xaf19f020` (`0x6f1914ed` and `0x6f19154b`). That pairing supports,
but does not prove, the `0xaf`/`0x6f` source alias.

The first read's source is `0xec00` bytes after block 0's declared load
address. The inferred `0x6f1a0000` destination is `0xebe0` bytes after the
decoded payload's inferred runtime base, a difference of `0x20` bytes.
The update block parser at `0x6f1bcc5e` records each header pointer, its
address field and its payload length plus 64 bytes. An `OE` block whose
header byte 20 is zero takes the `0x01` block branch. At `0x6f1ec951`,
that branch passes its header pointer and total length to the write path
with `0x40000000` added to the address field. The flash writer uses the
low 28 address bits and writes from that source in 512-byte increments.
**Verified:** this branch requests a write including the header and
trailer, and the supplied stock main block has those header bytes.
**Inferred:** if it writes that block successfully and the reset read
returns its decoded bytes, its header is at physical offset `0x60000` and
its payload starts 32 bytes later.

The later copy would then source decoded address `0x6f342000` if the
`0xaf` and `0x6f` views alias. The pointer data at that decoded address
also aligns with the selector's RAM array under an additional `0xa0`/`0x60`
alias assumption, as described below. These matching offsets do not prove
the mappings or successful reads and writes.

On one update path, `0x6f1ba219` calls `0x6f1eb7c8` and returns a nonzero
result without calling `0x6f1ad8bf`; only a zero result proceeds to that
write path. The validator also has another caller at `0x6f1ec9b3`.
**Verified:** these branches exist in the stock instructions. **Unknown:**
the complete validation criteria, whether every update uses these paths,
and behavior after a failed or interrupted update.

The E-PM2 boot lab supplies a useful model to investigate, not an E-P1
result. Its early flash-read stand-in takes the same argument positions
seen at the E-P1's `0x6f1915bc` call: source in `a0`, destination in `a1`,
length in `d1`, and volume in `d0`. Its first-stage load and erased contents
outside the update blocks are assumptions
([E-PM2 boot spec](https://github.com/cfu288/om-emu/blob/291b4ab96180655dbcd89f1fb5f1491a1bc18c8e/docs/e101-boot-spec.md#2-the-boot-lab-emusrcbootbootlabmjs-flashmjs)).
The E-PM2 update test stops at its body-controller stand-in after finding
the update file; it does not simulate a complete flash or prove recovery.
The E-P1's initial ranges, device responses, checkpoints and update gates
still need E-P1 evidence.

The E-P1 entry code at `0x6f191468` sets its stack to `0x47000d7c`
before branching to `0x6f19148a`. **Verified from the instructions:**
before the three flash-read calls, it calls the word-copy routine with
source `0xaf19f020`, destination `0xa0000000` and length `0xb00`.
This source precedes the first flash-read destination `0xaf1a0000`; that
later read cannot supply this earlier copy. **Unknown:** how the source
and first executable bytes were populated, and whether the `0xaf` view
aliases the corresponding `0x6f` addresses. The minimum evidence for an
E-P1 boot and update model is the initial executable-memory and flash map,
alias behavior, the E-P1 core and device responses needed to run it, and
observable E-P1 startup and update-path checkpoints to validate the model.
The existing successful update is one camera observation, not a recovery
test or a complete boot trace. An emulator pass would not prove recovery.

Public sources do not fill those gaps. OM Digital Solutions lists
[E-P1 firmware 1.4](https://support.jp.omsystem.com/en/support/imsg/digicamera/download/software/firm/e1/ep1.html)
and its changes, but does not document boot or recovery there. An
[independent update article](https://marcrphoto.wordpress.com/2026/03/16/om-system-cameras-update-secrets-2026/)
associates the same `068` image name with the `E0689999.BIN` card name;
it does not establish this supplied file's hash, the memory map, or recovery.
An [E-PL3 research record](https://github.com/sympho-ru/olympus-e-pl3-research/blob/main/docs/observations/DEPLOYMENT.md#recovery)
reports one recovery on that different body after a modified image failed
to boot. That is not an E-P1 recovery result.

A public [hidden-screen guide](https://www.biofos.com/cornucop/hidden.html)
reports an E-P1 information display with version and error-code pages. This
is a third-party report, not a verified E-P1 memory diagnostic; it does not
document arbitrary memory reads, reset state or update checkpoints. The
owner-supplied E-P1 instruction manual describes firmware 1.0; it is not a
boot or memory specification. No
E-P1 service or hardware manual establishing those details was found in the
public sources searched. A first-party memory/boot specification or an
independently validated read-only E-P1 trace would be needed to establish
initial bytes and loading, address aliases, relevant device responses and
startup/update checkpoints. Recovery after a specified failure needs its own
E-P1 evidence.

## Film fitting method

Use the measurement and fitting method in [film-emulation.md](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/docs/dev/film-emulation.md):
develop a synthetic RAW on the camera, measure its JPEG, fit a camera model,
then fit and correct one simulation against a target. Reuse the repository's
codec, test-image builder, measurement tools and fitting code where they work
for E-P1. Their E-PM2 constants and results are not E-P1 calibration.

The owner-supplied E-P1 instruction manual describes firmware 1.0. Pages 65
and 89 describe ORF recording and RAW editing to a new JPEG using current
camera settings. Page 5 says ART filters are not
applied to the RAW data; when RAW is selected with an ART filter, the camera
records YN+RAW. The owner developed one synthetic ORF with Natural and POP
ART settings. Both JPEGs show the test pattern and differ. Their metadata
identifies Natural and Pop Art and reports Sunny WB for both
([camera log](../camera-log/2026-12-02-ep1-synthetic-raw.md)).
**Unknown:** other ART settings and the causes of each color difference.

An owner-supplied E-P1 ORF was read from the card without writing to it.
LibRaw reports 4100 × 3084 raw samples, an RGGB Bayer pattern, per-channel
black levels of 64, 64, 65 and 65, and white level 4093. The file has one
raw strip at offset 1,449,472, with 10,927,229 bytes ending at EOF. Its TIFF
compression tag says 1, so that tag alone does not establish the strip
encoding.

The existing `orfcodec.py` decoded all 12,644,400 samples identically to
LibRaw. LibRaw also decoded every sample of an in-memory synthetic ORF that
used the E-P1 header and the existing encoder. These checks cover one source
file and one synthetic pattern. The camera developed that pattern, but this
does not prove color calibration or correctness for other E-P1 files. Do not
publish personal metadata.

`make_mock2.py` assumes E-PM2 dimensions, crop, black level, Bayer order, white
balance, matrix and a particular strip layout. `read_mock.py` assumes an
E-PM2 JPEG size, crop and EXIF fields. The E-P1 manual gives its Large JPEG
size as 4032 × 3024, not the reader's 4608 × 3456. The test JPEGs were
4032 × 2688. Their EXIF white balance values match, but their color matrices
differ. These assumptions need E-P1 evidence and adaptation.

The [E-P1 probe reader](../../experiments/2026-12-02-ep1-film/README.md)
reads the recorded raw Bayer values, JPEG patch medians and selected EXIF
fields. Its sample centers are approximate. Nine nearby windows agreed for
each block in both JPEGs, but that is not a full registration check. For
these 24 blocks, 21 have at least one JPEG channel differing by 5 or more
codes between the two edits. Eight Natural blocks and 22 POP ART blocks have
at least one channel at or near a JPEG endpoint. These are measurements of
this probe, not a film fit or a model of the camera pipeline.

A denser probe has been prepared for one Natural and Sunny RAW Data Edit.
Its 60 × 40 grid contains 2,360 data patches, including 100 held-out colors,
and 40 registration markers. The output RAW has SHA-256
`e7ad51f71d07d5118dad5c6b4205582131d438e2d682a17b9bc1f389b044ed2c`.
LibRaw reproduced every generated raw sample. **Verified, limited:** the owner
reports seeing a dense grid after RAW Data Edit
([camera log](../camera-log/2026-12-02-ep1-dense-raw.md)).
The returned JPEG's metadata matches the earlier Natural and Sunny test.
Repeated colors and nearby windows support the sampled positions, but six
patches fail the window checks and full registration remains unverified
([reading](../camera-log/2026-12-02-ep1-dense-raw-reading.md)). A simple
cube interpolation on the held-out samples is only a baseline, not a
camera pipeline model. **Unknown:** how the processing stages respond to
different table values. Trace and measure those stages before fitting a
film simulation. The
[generator](../../experiments/2026-12-02-ep1-film/README.md) records the
layout separately from the private RAW.

Fit the E-P1 model from its own measured RAW developments and check
held-out measurements before fitting and camera-correcting a film target.
The E-PM2's model constants, fitted values, scores and look-pack format are not
evidence of E-P1 compatibility. The repository's own code is MIT; preserve
the copyright and licence notice and the third-party terms in
[NOTICE.md](../../NOTICE.md). Spektrafilm-derived fit data is CC BY-SA 4.0;
Spectral Film LUT-derived fit data is MIT. Keep target provenance and
applicable terms with any derived E-P1 fit.

## Film trace

The E-P1 movie debug handler at `0x6f5345f9` accepts filter values from 0 to 6.
Its help text calls value 2 POPART. That branch sets parameter `0xc011` to 70
through `0x6f1c044e` at `0x6f5346d7`. This is a debug-command path, not proof
that a normal menu selection follows the same path.

The function at `0x6f531cca` also reads `0xc011`. If bit 0 of its input is
set, it maps 69 through 74 to 78 through 83 respectively, then dispatches
through a table at `0x6f595a98`. One caller at `0x6f53214f` passes 1; another
at `0x6f531f6d` passes 0. For the debug POPART value, the two inputs therefore
select codes 79 and 70 respectively. The callers' capture modes and the
downstream color tables are unknown; this mapping does not prove a still or
live-view film path.

Another setup path copies a source byte at offset 87 to context offset 32 at
`0x6f1f7b86`. The selector at `0x6f1fa30f` reads that context field: codes
71 and 80 select `0x6f2fa374` or `0x6f2fad74`, and codes 72 and 81 select
`0x6f2fa574` or `0x6f2faf74`, depending on context offset 41. Its caller at
`0x6f1f7e8e` stores the returned pointer in a setup record. Each of these four
candidate tables contains 256 little-endian 16-bit values, monotonically
increasing from 0 to 1023. **Inferred:** these are tone curves. **Unknown:**
the source byte's connection to a normal ART menu selection, the input scale,
which paths consume each curve, and their effect on a photograph.

An isolated run of these selector instructions in the E101 CPU emulator
returned the four expected table pointers for codes 71, 72, 80 and 81 with
both values of the offset-41 flag. The test loaded the E-P1 instructions into
emulated RAM and used Node 26.12.1 through `OM_EMU_NODE`. It is not an E-P1
boot, hardware or photographic test.

There is a conditional path from the record written at `0x6f53255c` to the
table consumer. `0x6f5324b9` sets the job's offset-60 pointer to
`0x6025d36c`; `0x6f53255c` writes the selected code at offset 87 of that
record. `0x6f532e60` passes the job through `0x6f532a76`, which can call
`0x6f1ecd84`. That path reaches `0x6f1f751b`, whose callback table at
`0x6f302ff0` includes `0x6f1f75dc`. This callback passes the same job to
`0x6f1f7b0f`, which reads offset 60 and then byte 87. The callback also copies
the setup record, including its offset-228 pointer, to `0x601f4e00`.

When bit 32 of the setup flags is set, `0x6f1f2c57` calls `0x6f1f47fa`.
That routine reads the pointer at `0x601f4ee4`, the copied offset-228 field,
and, when nonzero and the reload condition holds, copies 256 halfwords to
four-byte-spaced addresses starting at `0x9b612800`. **Verified:** the firmware
can send the selected table to these memory-mapped addresses. **Inferred:**
they are an image-processing lookup table. **Unknown:** the job modes and
conditions in which the camera reaches this path, its input scale, and its
effect on a photograph.

The adjacent setup field at offset 224 comes from selector `0x6f1fa4c6`,
called at `0x6f1f9852`. For context codes 70 and 79 it selects the
256-halfword table at `0x6f2fe574`; codes 71 and 72 select `0x6f2fe774`
and `0x6f2fe974`. The selected stock tables are monotonic, but their
photographic role is **unknown**. This selection does not establish that
normal POP ART stills use code 70 or 79.

The selector also reads context halfword 24. Below 2816 it returns the base
table. At 2816, 3072 and 3328 it selects one of three 1024-halfword
transforms and composes a 256-entry table at `0x601f6898`, using each base
value as an index. The three stock transforms are identical; the mapping
is not an identity. An isolated CPU check verified all 256 outputs for codes
70, 79, 71 and 72, context modes 0, 1, 2 and 4, and seven values around the
thresholds: 112 cases. This uses the E101 emulator, not an E-P1 boot or
image processor. The setup is copied to `0x601f4e00`; when enabled,
`0x6f1f47fa` uploads the offset-224 table to four-byte-spaced addresses
starting at `0x9b610000`. It reloads the generated buffer even when its
address has not changed.

**Verified from the firmware:** when job offset 52 has bit 1 clear and the
preceding checks pass, `0x6f1ecd84` can call `0x6f1ed19f`. That function
calls `0x6f1f2be3` to prepare the job and, on success, `0x6f1f2c57` to
program it.
One preparation callback, `0x6f1f75dc`, calls `0x6f1f7e00`, which invokes
both selectors and copies their setup into the shared processor setup. The
upload is conditional on mask `0x20` of the setup flags. The same flagged
job also writes stage
configuration to registers beginning at `0x9b600a00`; the flag and
registers' hardware meanings are **unknown**. A set bit 1 at job offset 52
instead takes a different branch, so this trace does not cover every job.

For each nonzero curve pointer, the upload routine writes 256 32-bit words,
each loaded from one unsigned 16-bit table entry. It skips an unchanged
pointer except for the writable buffers `0x601f6898` and `0x601f6698`,
which it reloads. An isolated CPU check confirmed null-pointer skips,
stock-table uploads, pointer-cache skips, and reloads after changing both
writable buffers. For that check only, the two MMIO destinations were
redirected to scratch RAM by changing instruction operands in emulated
memory; no hardware was simulated and no firmware file was changed.

**Unknown:** which pixel component indexes either table, the input scale,
interpolation, output scale and stage order. Firmware shows register writes,
not the processor's pixel calculation. The file-backed replay below tests
one playback job, not a normal still capture or every RAW Data Edit.
`appbackg::make_image_multi_raw` at `0x6f359d29` is not a menu caption.
Block 1 contains the actual `RAW DATA EDIT` text; the playback route is
described below.

A narrow discriminator would develop the existing dense RAW with the same
settings on a matched baseline and with a known, non-identity perturbation
of only one table actually selected for the development. Compare its
registered patch RGB values, including neutral and single-channel patches.
A change would show that this intervention affects that development, not by
itself identify the hardware channel or stage. No change would be
inconclusive unless selection, upload and an input range affected by the
perturbation were independently established. Repeat separately for the
other table if needed. An emulator-only prototype changes the table at
`0x6f2fe574` to three quarters of its stock values. For selector codes 70
and 79 it verifies direct and composed values and a redirected upload; code
71 is a control. This does not establish that Natural RAW Data Edit selects
the table or that it affects a photograph. No candidate firmware has been
built.

The test needs separate authorization and an E-P1-applicable validation path.
Any new or moved hook also requires `emulator/hookcheck.py`,
`emulator/boot-test`, and `emulator/update-path-test`; their present E-PM2
model does not establish E-P1 load order, boot or update behavior.

**Verified from the firmware:** context halfword 24 comes from source-record
halfword 46 at `0x6f1f7b95`. In the record builder `0x6f530caa`, that
halfword comes from offset 36 of the 108-byte record copied by
`0x6f535393`. This record is selected from an array at `0x6025d520` using
the index at `0x6025d67c`. Writer `0x6f5353ce` copies offset 36 from its
input, and its caller `0x6f212737` supplies a structure at caller offset 8.
Another routine, `0x6f212747`, can populate that structure's offset 36
from offset 36 of a pointer supplied in its input, when that pointer is
nonzero. **Unknown:** the origin and photographic meaning of that value,
and which conditions connect this producer to the job in a real capture.
Trace the input pointer and compare controlled E-P1 developments before
assigning a photographic meaning or fitting this stage.

The firmware stores a `0xc011` read at offset 87 of a record at `0x6f530e1d`.
On a conditional path, `0x6f52f9fc` calls that builder with record address
`0x6025d36c`, the same address `0x6f5324de` places in the job's offset-60
pointer. At `0x6f53255c`, a conditional branch can overwrite byte 87 of that
record with the dispatcher's selected code. **Verified:** these paths use
the same record address. **Unknown:** their order and values during normal
RAW Data Edit. Trace the normal menu and capture paths before choosing a
single-simulation data edit.

**Verified from the firmware:** in the builder `0x6f530caa`, when parameter
`0x9481` is not 6, its value is also read into record byte 91 at `0x6f530ffb`.
The preparation path at `0x6f1f7b9a` indexes the byte table at
`0x6f302fe8` with byte 91 and writes the result to selector context byte 37.
Input 2 maps to 1. This is a separate field from byte 87 and does not prove
that the JPEG's EXIF PictureMode 2 was parameter `0x9481` at development.

On the same builder path, context bytes 30 and 31 come from record bytes
85 and 86. When the builder's `0x9481` read is not 6, it fills those record
bytes from parameters `0x82a9` and `0x8eb9` respectively
(`0x6f530fab`–`0x6f530fd2`). When that read is 6, it instead uses `0x9cb9`
and `0x9ce9` (`0x6f530f06`–`0x6f530f2d`). The preparation routine copies
them at `0x6f1f7b6e`–`0x6f1f7b83`. **Verified:** these are conditional
firmware data flows. **Unknown:** the parameter values and whether the same
record remains unchanged through the measured RAW Data Edit. Knowing the
picture-mode value alone would not select a unique table.

**Verified on E-P1 stock code:** PTP Contrast (`0x5014`, setter
`0x6f3a4e26`) submits to settings 188 and 11 on its mode-2 success path.
PTP Gradation (`0xd13a`, setter `0x6f3a4f4a`) selects setting 161 for
each of the six non-custom entries. E-P1 settings 11, 161 and 174 map to
registry tags `0x82a9`, `0x8eb9` and `0x9481`, respectively. The indexed
setter `0x6f34ca65` resolves the tag and element before calling
`0x6f1c044e`. For 11 and 161, writing -2 stored one byte (`fe`) at element
zero and preserved both adjacent bytes. A settings submission can also
invoke callbacks. PTP inputs are not JPEG maker-note words: `0x6f3a5e6c`
mapped Gradation inputs -1000, 0, 1 and 1000 to 0, 1, 3 and 2.

Another record builder, `0x6f5737cb`, has a path that copies halfwords at
source offsets `0x6e32` and `0x6e34` into record bytes 85 and 86, and the
byte at source offset `0x6e4b` into record byte 91. Separately,
`0x6f5531a6`–`0x6f55327b` reads parameters `0x82a9`, `0x8eb9` and `0x9481`
into those same source offsets. `0x6f552895` passes the holder to the
settings snapshot `0x6f55305e`, then the holder's first word (the same
destination object) to the file metadata loader `0x6f55344a`. The two
builders obtain the flag for context byte 41 differently. `0x6f5737cb`
tests a whole unsigned short at source offset `0x1496` for nonzero;
`0x6f530caa` tests whether slot byte 42 equals 1 at `0x6f530e34`. Slot
byte 42 is not selector byte 42. Do not apply a metadata result from
the first builder to the capture-associated one.

**Requests that reach the snapshot (verified statically).** Router
`0x6f54ca9c` forwards class 0 to the task at `0x6f55536c` and classes 1 and
2 to the task at `0x6f5543c1`. In the first task, only request types 6 and
7 (handler `0x6f55604c`) reach `0x6f55305e`, through `0x6f556348` and
`0x6f552895`. In the second, class-2 request 130 (handler `0x6f5521ff`)
reaches it through `0x6f552574` and `0x6f552895`. The class-1 handlers
(table `0x6f5a355c`) do not reach it by direct calls.
`appbackg::make_image` occurs in six wrappers. Commands 53 and 77, for
example, have different handlers but both can call wrapper `0x6f35a6f7`.
That diagnostic alone cannot identify RAW Data Edit or class-2 request 130.

Request builder `0x6f34ef08` maps its index argument to a type through
table `0x6f3e55f8`: index 5 gives type 6 and index 9 gives type 7. Index 5
is passed at `0x6f39d0c7`, in the function that logs
`app_multi_exp_scale_create` (Multiple Exposure). Index 9 is passed through
`appbackg::play_image` at `0x6f359722`, in appbackg command 71
(`0x6f359586`, table `0x6f3e6fb8`), which accepts a frame count of 2 to 4
(`0x6f3595ca`–`0x6f3595d6`). **Inferred:** command 71 is Image Overlay,
which overlays RAW frames; the manual says up to 3 (printed p. 90), so the
limit of 4 is unexplained.

**Playback route.** Block 1 has UTF-16LE `RAW DATA EDIT` at offsets
`0x21d7c2` and `0x24bec2` (language row 321). `JPEG EDIT` is row 458.
These are text indices, not action numbers. On playback screen 79,
`0x6f3d7875` initializes the selection. With the availability checks
held equal, the stock screen produced these results:

| File record | Selected row | Switch case |
|---|---:|---:|
| ORF (type 3, flags 0) | 0 | 6 |
| JPEG (type 1, flags 0) | 1 | 0 |
| JPEG (type 1, flags 2) | 0 | 6 |

Screen 79's event `0x0c39` calls `0x6f3d6f1a`; screen 100 has a second
route through event `0x0c3f` and `0x6f3d77ac`. Case 6 calls `0x6f38dee0`
and can request UI key 28. Its handler `0x6f3ced0a` calls `0x6f34e55e`,
which writes request 130 at `0x6f34e59f`.

**Verified offline:** screen 79 row 0 is `RAW DATA EDIT`; row 1 is
`JPEG EDIT`. The screen descriptor at `0x6f4bb2f8` selects layout 53.
Its draw program 1334 pairs row 0 with text key 377 (`0x6f4258c4`) and
row 1 with key 514 (`0x6f4258dc`). The stock draw routine calls the
language lookup at `0x6f52c098`. In isolated execution, that lookup
(`0x6f52bfc6`) subtracted 56 and selected 16-byte English rows 321
and 458. Their captions start at block-1 offsets `0x21d7c2` and
`0x21e996`. This ties the caption to the request-130 path without relying
on the file-type control alone. It does not record a button press or
observe the image job on the owner's camera.

**Image handoff.** Request 130 allocates an index at `0x6f5523aa`. It
looks up the object using that index at `0x6f5523b7` and gives it to the
snapshot at `0x6f5525b7`. After successful reads it passes the same index
to `0x6f557727` at `0x6f552367`. That sender uses queue `0x23228c3c`,
message type 16, operation `0x1003` and packet offset 4 for the index.
Receiver `0x6f56ddc8` places that index at worker offset 28 and its lookup
result at offset 76 (`0x6f56df8d`). A scratch replay with two different
indices (2 and 7) resolved the corresponding object each time; only
allocation, queue transport and release were substituted.

Message type 16 goes via queues `0x23228c5d` and `0x23228c7c` to the
worker at `0x6f571a70`. In `0x6f571f0d`, a zero source byte at `0x6e36`
skips the optional call at `0x6f571f67`, not the rest of processing. On
success the call at `0x6f571fb8` still reaches record builder `0x6f5737cb`
at `0x6f571c8b`. It uses the object from worker offset 76, puts its
record at `0x60268840`, and puts that address at offset 60 of job
`0x602687a4`. In a RAM control, changing only `0x6e36` to 1 added the
optional call and retained the later one. For worker phase 1 and the
normal scene branch, `0x6f57217b` reaches `0x6f572495`; `0x6f572544`
then submits this job through `0x6f1ecddb` to `0x6f1ecd84`.

**Builder `0x6f530caa` runs in its own task (verified statically).** Its
only call, `0x6f52f9fc`, is in a loop at `0x6f52f9a3` that start-up code
passes to `0x6f1bbab0` at `0x6f1bb27d` with a stack size and priority. The
loop waits on object `0x0ad7d861` with mask 3 (`0x6f52fb4e`) and calls the
builder when bit value 1 is set. The writer `0x6f5353ce` is called by
`0x6f52fb1c`, which then signals object `0x12d7d861`; start-up code links
that object to `0x0ad7d861` at `0x6f535119`. The caller `0x6f212737` and
the routine `0x6f212747` above are the second and third entries of a
callback structure that `0x6f212304` fills and registers through
`0x6f212e20`. That module's strings include `--takepic--`,
`take_req_queue` and `take_recview_queue`. **Inferred:** `0x6f1bbab0`
creates a task, the signal wakes it, and this builder serves the capture
path. Whether RAW Data Edit also enters it is **unknown**.

The manual says RAW Data Edit processing "is performed based on the current
camera settings" (printed p. 89). This agrees with both builders reading the
live parameters `0x82a9`, `0x8eb9` and `0x9481`, but does not give their
values or identify a task. The following replay uses the E-P1 files and
firmware to narrow the selection.

**Inferred reset-data mapping:** if the copy to `0xa01896e0` also supplies
the `0x601896e0` view, the selector's array at `0x6018a5a0` comes from
decoded address `0x6f342ec0`. Its indexed pointer at offset 20 comes from
`0x6f342ed4`. In the stock payload, six successive signed indices -3 to 2
at that pointer contain `0x6f2fcb74`, `0x6f2fcd74`, `0x6f2fcf74`,
`0x6f2fb774`, `0x6f2fd174`, and `0x6f2fd374`. The neighboring array at
`0x6018a5cc` maps to decoded `0x6f342eec` under the same assumptions.

An isolated CPU run copied those stock bytes to the assumed `0x60` RAM view.
For hypothetical context byte 37 equal to 1, bytes 24, 31, 32, 41 and 42
equal to 0, and byte 30 from -3 to 2, the selector returned those six
pointers in order. The zero case uses the selector's fallback, rather than
the array lookup. The reproducible check is `trace_natural.py` in the
[E-P1 experiment](../../experiments/2026-12-02-ep1-film/README.md).
This is not a boot or camera trace; RAM aliasing, later writes and actual
camera context values remain **unknown**.

### Dense Natural RAW Data Edit: file-backed replay

**Result:** `0x6f2fb974` is the predicted base curve for the recorded
Natural edit on the request-130 path. It is not a measured camera pointer.
The [source ORF and developed JPEG](../camera-log/2026-12-02-ep1-dense-raw-reading.md)
constrain the reconstruction in different ways:

| Evidence | What the E-P1 code does with it |
|---|---|
| The JPEG has PictureMode `(2, 2)`, Contrast `(0, -2, 2)` and Gradation `(0, -1, 1, 0)`. The ORF has PictureMode `(4, 2)`. | Use the developed mode 2, not the capture mode 4. The JPEG writer copies the first Contrast word from object `+28210` and Gradation words one and four from `+28212` and `+28214` (`0x6f5693d3`, `0x6f569504`). On this worker path those fields supply context bytes 30, 31 and 42: all zero. The JPEG does not distinguish mode 2 from Custom with base mode 2. |
| Both files contain Olympus ImageProcessing tag `0x0804`, two unsigned shorts `(1, 256)`. | Read descriptor `0x6f5a3e4c` loads them at object `+0x1496`. Builder `0x6f5739a9` sets record bit 0 at offset 8 if the entire first short is nonzero. Preparation copies it to context byte 41 at `0x6f1f7c03`. First words 0, 1, 2 and 256 produced 0, 1, 1 and 1. This is not ShadingCompensation2 (`0x1012`). |
| The source ORF's ImageProcessing tag `0x0635` is 3,584 bytes; its little-endian word at offset 8 is 1707. Tag `0x0610` is 256. The developed JPEG lacks `0x0635`. | Descriptor `0x6f5a45d8` loads the blob at object `+0x2798`; `0x6f553373` copies its word to `+28308`. The snapshot sets `+28252` to 1. With the gain from `0x0610`, stock worker `0x6f570e38` produced 1707 at worker `+114`. The builder copies it to record `+46`, then preparation to context `+24`. It is below the first composition threshold, 2816. |
| The JPEG has SceneMode 0 and ArtFilter `(0, 0, 0, 0)`. | In writer `0x6f569f7b`–`0x6f56a0b1`, eight scene codes match both: 1, 3, 4, 5, 6, 7, 76 and 77. All take the same selector branch. ExposureProgram 3 is not an independent discriminator: descriptor `0x6f5a38e8` can copy it from the source file. |

**Verified in isolated CPU execution:** the stock reader consumed the
original ORF directory and blob. With the settings above, the phase-1
worker, record builder, preparation and selector returned `0x6f2fb974` for
all eight scene codes. Clearing only the metadata flag in scratch RAM
selected `0x6f2fb774`. Changing only the composition input to 2816 returned
the generated buffer `0x601f6898`. The controls did not change either file.

For scene 4, aspect row 2 and the three stock size indices that give
4032 x 2688 (0, 4 and 17), the input and output job dimensions both
matched the JPEG. With either callback index (0 or 1), `0x6f1fcb12`
computed setup mask `0x3a006f` without forcing the upload bit.
`0x6f1f751b` placed `0x6f2fb974` in the upload pointer at `0x601f4ee0`.
With the emulated pointer cache empty, `0x6f1f47fa` reached the first
store to `0x9b610000`; with the same pointer cached it skipped the store.
Execution stopped before any hardware store. These checks used scratch
job state, inferred reset data, zero returns for unmeasured settings and
isolated calls, not a complete playback run. Neither a sensor response nor
the effect on an output pixel was simulated.

The stored JPEG and layout contain no recorded selector pointer or job
fields. Static tracing may narrow possible paths, but cannot recover
unrecorded runtime state from those files alone. A direct discriminator is
an E-P1 trace for the same RAW and settings: record whether the job reaches
the selector and upload, context halfword 24 and bytes 30, 31, 32, 34, 37,
41 and 42, the returned pointer and any composed values. A later trace
describes that repeat, not automatically the earlier development. Any
camera instrumentation needs its own authorized, validated test; no such
test is authorized here.

At `0x6f1fe6c7`, the firmware reads `0xc011` through `0x6f1c0401` and stores
the result at `0x601f6bc8`. At `0x6f206c4e`, another read is stored at offset
24 of a record. The record builder at `0x6f206bf8` is called from
`0x6f206a34`. The caller passes that record to `0x6f201ccc`, which checks its
offset 24 against the range 11 to 64; the debug POPART value 70 takes the
out-of-range branch there. The caller also passes the record through
`0x6f201c9d` to `0x6f202976`. Its image-processing meaning is unknown. Next,
trace that function and the other consumers to the still and live-view
processing stages to identify a suitable single-simulation patch.
