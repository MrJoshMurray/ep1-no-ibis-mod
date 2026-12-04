# Provenance and licences

The handover, inventory, camera logs, scripts and patch come from the E-P1
research in the EPM2Mod worktree based on
[`1a491e2a341a667bee605d041252389e422f36c3`](https://github.com/cfu288/EPM2Mod/tree/1a491e2a341a667bee605d041252389e422f36c3).
Paths and reproduction instructions were adapted for this archive.
The source project's MIT licence and copyright notice are preserved in
[UPSTREAM-LICENSE](UPSTREAM-LICENSE); see also its
[original notice](https://github.com/cfu288/EPM2Mod/blob/1a491e2a341a667bee605d041252389e422f36c3/NOTICE.md).

The historical builders contain short firmware instruction bytes used for
input verification, also present in this repository's existing `build.py`.
Two emulator scripts check a short instruction prefix. These bytes are
Olympus / OM Digital Solutions material, not covered by the MIT licence.
No firmware image, decoded block, table, disassembly dump or manual is
included. The project is not affiliated with Olympus or OM Digital Solutions.

EPM2Mod's ORF codec credits dcraw; its om-emu submodule has its own MIT
notice and some files with other terms. They are external dependencies, not
copied here. Film targets derived from spektrafilm are CC BY-SA 4.0; targets
derived from Spectral Film LUT are MIT. No film target data or fitted E-P1
look is included. Retain the applicable source notices for any future fit.
