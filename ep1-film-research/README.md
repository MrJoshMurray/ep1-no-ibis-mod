# E-P1 film and ART-filter research

Start with the [AI handover](docs/dev/ep1-film-handover.md) and its
[evidence inventory](docs/dev/ep1-port-status.md). This is research, not a
working E-P1 film simulation: no film firmware has been built or flashed.
The predicted Natural curve is not an observed camera pointer. E-P1 boot,
update and recovery validation remain unestablished.

The dated [camera records](docs/camera-log/) are historical observations.
The film experiment, four historical E-P1 builder experiments, shared
sampling helper, and tracked changes from EPM2Mod are included. The
[current no-IBIS builder](../README.md) is a separate project, not a film
port. See [NOTICE](NOTICE.md) for provenance and licence details.

## Reproduce the research environment

The scripts are **not standalone**. They expect the EPM2Mod directory
layout and code at commit `1a491e2a341a667bee605d041252389e422f36c3`,
including its ORF codec and emulator. In a separate fresh checkout, from
the root of this repository:

```sh
git clone https://github.com/cfu288/EPM2Mod.git /path/to/epm2mod
git -C /path/to/epm2mod checkout 1a491e2a341a667bee605d041252389e422f36c3
git -C /path/to/epm2mod apply --unidiff-zero --check "$PWD/ep1-film-research/epm2mod-tracked.patch"
git -C /path/to/epm2mod apply --unidiff-zero "$PWD/ep1-film-research/epm2mod-tracked.patch"
cp -R ep1-film-research/docs/dev/ep1-*.md /path/to/epm2mod/docs/dev/
cp -R ep1-film-research/docs/camera-log/2026-12-02-ep1-*.md /path/to/epm2mod/docs/camera-log/
cp ep1-film-research/experiments/2026-11-09-film-portra/patch_sampling.py /path/to/epm2mod/experiments/2026-11-09-film-portra/
cp -R ep1-film-research/experiments/2026-12-02-ep1-* /path/to/epm2mod/experiments/
```

These commands modify the separate checkout, not a camera or card. Check
for existing local files before copying; `cp` can overwrite them. After
checking out the exact pinned commit, the zero-context patch must be applied
with `--unidiff-zero` as shown; do not apply it to a different revision. After
the overlay, follow the handover's setup and test instructions **from the
EPM2Mod checkout**, not from this folder. The pinned checkout and
submodules are public dependencies; the required stock firmware, decoded
block, donor RAW, developed JPEGs and measurement files are not included.
Some commands need those exact hash-pinned private inputs. The synthetic
unit tests do not need them, but still need the EPM2Mod dependencies.
Browse the documents in this archive: their links are relative to the
archive, not the overlaid EPM2Mod checkout.

No firmware image, decoded firmware, disassembly dump, private photograph,
RAW/JPEG, measurement file, card-staging script or build output is included.
Do not upload them. A generated synthetic RAW can retain the donor's
preview and metadata and must remain private.

The owner must explicitly approve any camera test, card write or flash.
Nothing in this archive establishes safe E-P1 recovery or authorizes one.
