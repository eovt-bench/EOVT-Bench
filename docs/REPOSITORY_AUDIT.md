# Repository release audit — 2026-11-25

Technical checks have passed: the preceding audit scanned 578 tracked public
files. The owner authorized MIT for benchmark-owned code and CC BY 4.0 for
benchmark-owned scenes, task data and documentation on 2026-11-25.
The license-selection requirement is resolved; the current source inventory
also includes the added license and attribution files.

## Canonical interface

- **EOVT-Bench**; **STT**, Single-Target Tracking; **OR**, Post-Occlusion Target
  Reacquisition; **IC**, Post-Occlusion Identity Consistency.
- Road, Indoor and Industrial: 20 layouts each, 1,800 STT episodes.
- OR/IC: 630 events from 558 source episodes, spanning 60 layouts.
- IC: exactly one Same and three distinct Similar trials per event; every
  candidate matches the original person's fixed published top-three list.
- Effective action mode: `closed_loop_model_actions_executed`.
- OR scores actual runtime loss, verified visibility opportunities and stable
  following. IC qualifies Same before complete-path/pose comparison. OTPR
  does not determine binary outcomes.

## Verification evidence

- 49 tests: 13 baseline/data-contract and 36 evaluator/resource/interface cases.
- Independent CLI rescoring and aggregation of nine baseline smoke
  events, including Same exclusion/eligibility, positive/negative Similar and
  actual-loss/no-loss OR branches. These are interface tests, not performance
  estimates; no raw baseline results are published.
- Empty-directory installation and SHA-256 verification of 2,385 resource files:
  1,860 scene, 500 humanoid and 25 prepared robot files.
- The [scene archive](DOWNLOADS.md) SHA-256
  matches locally, and anonymous download was verified. Its 1,260 text files
  and 240 GLB JSON chunks contain no scanned private paths/obsolete names or
  broken external glTF resource references.
- Fresh Python 3.9.19 / Habitat-Sim 0.3.3 / PyTorch 2.4.0+cu118 environment:
  pip check, full test entrypoint, both STT methods, Oracle OR and a
  complete 1+3 IC event. OR/IC were independently rescored again there.
- A clean source archive plus the independently installed resources also
  passes source checksums, all 2,389 asset hashes and a real current OR rollout.
- GitHub CI passes on Python 3.9 and 3.12 for the implementation commit.
- Official wheel caches were reused; an existing environment's site-packages
  were not. Fixed installed assets were used for these GPU checks; resource
  installation was verified separately. Hardware coverage is the recorded
  Linux/WSL2 configuration, not every possible driver/system.
- Compressed metadata, source syntax/JSON, naming, credentials/private-path
  patterns, reachable Git history, source inventory and release attachment
  scope are checked. Pattern checks do not prove that every upstream function
  has been exercised.

The twelve main 0.5x demonstration videos and their archived evidence remain
unchanged. The archive includes its own checksums.

## Release boundary and licensing

`LICENSE` contains MIT for benchmark-owned code; `LICENSE-DATA` contains the
complete CC BY 4.0 terms for benchmark-owned scenes, task metadata and
documentation. [Licensing](LICENSING.md) defines scope and attribution.
The fixed scene archive keeps its exact bytes; applicable licenses and
attribution are supplied alongside it.
Third-party assets retain their own conditions and are acquired separately.
The standalone scene archive does not include humanoids, robot or detector
weights. No learned-model implementation/weights or baseline result population
is included in Git or resource attachments.

The current numerical settings are declared initial operational rules.
Twenty frozen IC development pairs establish code regression only; independent
human validation and universal threshold robustness are not claimed. The [baseline tables](HISTORICAL_REFERENCE_RESULTS.md)
describe the runs that produced them. These scientific limits
remain explicit without substituting for executable installation verification.

## Repeatable checks

```bash
python scripts/package_inventory.py
python scripts/check_resources.py --group metadata
python scripts/check_documentation.py
bash baselines/scripts/test.sh
```

See [installation](INSTALLATION.md), [protocol](../evaluation/PROTOCOL.md) and
`VALIDATION_REPORT.json`. Refresh the tracked source inventory only after staging
intended files, with `python scripts/package_inventory.py --write`.
