# Literature Seeds — Verify Before Public Release

The following are starting points, not a substitute for final citation verification.

- Ricker et al. 2015, DOI:10.1117/1.JATIS.1.1.014003, arXiv:1406.0151
- Jenkins et al. 2016 SPOC, DOI:10.1117/12.2233418
- MAST TESS archive documentation
- TESS quality-flag documentation
- Lightkurve official documentation/software paper

## Verification requirement

Before finalising `references.bib`, verify each title, author list, year, journal, DOI/arXiv identifier and archive URL against a primary source. If a citation cannot be verified, mark it `VERIFICATION_PENDING` rather than inventing metadata.

## Quality-flag interpretation — 2026-12-17

[NASA TESS science documentation](https://heasarc.gsfc.nasa.gov/docs/tess/documentation.html) identifies Ricker et al. (2015) and Jenkins et al. (2016) as mission and SPOC references. The [MAST data product overview](https://outerspace.stsci.edu/spaces/TESS/pages/14563420/2.0%2B-%2BData%2BProduct%2BOverview) defines 4096 as scattered-light exclusion for SPOC 4.0.5 and later. The [Lightkurve flag implementation](https://github.com/lightkurve/lightkurve/blob/main/src/lightkurve/utils.py) documents its background-based interpretation. A zero count of this bit in three files cannot exclude unflagged contamination; use unmasked raw quality values, pipeline version and simultaneous background measurements, and distinguish other scattered-light-related flags. Compare transit recovery and duty cycle under identical injections and hold out sectors rather than individual cadences. No new measurements here.

Primary-source records screened 2026-12-17; AI-assisted literature annotation. Not an exhaustive review.
