# Scope and verification

The [offline tools](ANALYSIS.md) support STT subsets, native-time OR scoring,
common Same comparisons and ordered target route checks. See the
[protocol](../evaluation/PROTOCOL.md) for metric definitions.

## Installation checks

`VALIDATION_REPORT.json` documents installation and GPU checks performed on
2026-11-25. Those checks cover the recorded environment and execution paths.
The [licensing guide](LICENSING.md) describes rights and attribution.

## Included and executable

- 60 fixed author-constructed layouts, 1,800 STT episodes, 630 OR and IC events.
- Fixed identity descriptions and one Same plus three distinct Similar trials.
- RGB Tracker PID, Oracle PID, their configurations and the custom environment.
- Synchronized OR and IC collection and scoring.
- Complete-path/pose IC, actual-loss/visibility OR and layout-cluster bootstrap.
- A scene-only resource archive and verified acquisition/installation instructions
  for externally provided humanoids, robot and detector.
- Original input examples and twelve selected OmTrackVLA first-person task videos.

See [installation](INSTALLATION.md), [audit](REPOSITORY_AUDIT.md),
`configs/environment_validated.json` and `VALIDATION_REPORT.json`.
Fresh-environment checks include actual GPU rollouts, not only CLI help.
Run `python scripts/check_documentation.py` to check local documentation links.
Archived aggregate measurements and demonstrations retain their original
evidence. Use synchronized records to calculate new measurements.

## Publication scope

No learned-model implementation/weights or raw baseline result population is
published. Humanoid, robot and detector binaries are not rehosted. Only the
author-constructed scene resource archive is hosted separately from Git.
The humanoid ZIP's 500 required actor files and the official detector weights
were downloaded and verified; the official robot is converted explicitly to
the fixed experiment form with all 25 output hashes verified.

Project-attributed source omits private paths and credentials. Existing
third-party notices remain applicable. Platform copies/caches outside this
repository are outside the scope of a repository update.

## Licensing and research scope

The source and fixed scene download have explicit license and attribution
notices. The scene archive is unchanged and its original checksums remain
valid. Upstream notices and external acquisition requirements remain in place.

Current thresholds are initial declared settings, not universally optimized
constants. Full current-protocol baseline population results, independent human
IC validation and broad parameter robustness are not claimed. The benchmark is
intended for capability diagnosis under a specified protocol, not universal
model ranking. These limits are separate from the completed installation,
interface and selected real-run verification.
