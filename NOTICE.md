# What the licence covers

The [MIT licence](LICENSE) covers the code and the documents in this repository.

## From EPM2Mod

`container.py` is copied from [EPM2Mod](https://github.com/cfu288/EPM2Mod), file
`cli/src/epm2mod/container.py` at commit `1a491e2a341a667bee605d041252389e422f36c3`, MIT licence,
Copyright (c) 2026 Christopher Fu. Changes: the error class is defined in the file, and the
function `describe()` is removed. `build.py` and `test_build.py` use the same checks as the EPM2Mod
build tools.

## Not covered by the MIT licence

**Olympus firmware.** No firmware file is in this repository. `build.json` and `build.py` hold
short runs of original bytes, which the build checks before it changes your file. These bytes are
Copyright Olympus / OM Digital Solutions. They are included only as far as needed to identify and
modify a firmware file that you supply yourself. This project is not affiliated with Olympus or
OM Digital Solutions.
