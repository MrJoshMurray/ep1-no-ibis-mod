# E-P1 synthetic RAW and ART editing

The owner developed a synthetic E-P1 ORF twice with RAW Data Edit. The ORF
used the header of an E-P1 photograph and a 24-block synthetic raw strip.
The owner's combined IBIS and version-marker build was on the camera
([camera log](2026-12-02-ep1-numeric-no-ibis.md)). No firmware was changed
for this test.

| File | SHA-256 | Camera setting |
|---|---|---|
| Synthetic ORF | `78b3dcc05fd82a7de312a73b79b0cf9be845d84ce7201bd64251ed7092265268` | Input |
| First JPEG | `388012e156da87be21127446e3336abb13c8181ea1e6ecdbe24171e7f19ed07c` | P, Natural, Sunny WB |
| Second JPEG | `1cf7e95b06a075d8ea9079e6d0b5c1fd06bf5633f9cc8aaca9b4c9cc5f5adc77` | ART, POP ART, Sunny WB |

The owner reports that both JPEGs show the colored and gray blocks, both edits
used Sunny WB, and the JPEGs differ. ExifTool reads Art Filter Off from the
first JPEG and Pop Art from the second. Both report 5300K Fine Weather and
the same WB RB levels. Both measure 4032 × 2688 pixels. The recorded color
matrices differ.

This proves that this camera accepted and developed this synthetic file under
these two settings. It does not establish a calibrated color model, explain
every difference between the JPEGs, or prove other ART settings work in RAW
Data Edit. The card was inspected read-only after the test.
