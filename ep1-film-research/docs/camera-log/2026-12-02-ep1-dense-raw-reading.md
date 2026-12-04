# E-P1 dense RAW JPEG reading

The owner reported seeing the dense grid after RAW Data Edit
([test record](2026-12-02-ep1-dense-raw.md)). The new JPEG,
`PC020127.JPG`, has SHA-256
`12b91858e6b829d89b749cf937dd4aea5f592d8d3917b6745ace91b830aae05b`.
The card was read without changing its files, then ejected.

ExifTool identifies E-P1, 4032 × 2688, orientation 1, ART Off and the same
white-balance levels and color matrix as the previous Natural and Sunny test.
The owner's observation and metadata support the requested test settings.

The reader samples approximate grid centers and checks nine nearby windows.
Six of 2,360 data patches fail its uniformity checks. The five repeats of
each of the 343 cube colors agree within one JPEG code in every channel
among the retained patches. All 40 markers agree within three codes.
These checks support the sampled positions but do not prove full registration.
Of 2,354 retained patches, 1,241 have a channel at or near a JPEG endpoint.
An endpoint alone does not establish clipping.

A trilinear interpolation of the measured cube has a mean absolute error of
6.80 RGB codes per channel on the 40 retained held-out colors inside the cube;
60 held-out colors lie outside it and were not scored. This is a baseline,
not a film fit, perceptual score or image-pipeline model. The probe describes
one Natural development and does not establish how camera processing changes
when its film controls change.
