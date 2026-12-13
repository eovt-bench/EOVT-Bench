# EOVT-Bench

A Benchmark for Evaluating Occlusion Robustness in Embodied Visual Tracking.

[中文说明](README.zh-CN.md) · [Data fields](docs/DATA_FORMAT.md) ·
[Protocol](evaluation/PROTOCOL.md) · [Baselines](docs/BASELINES.md)
· [External resources](docs/THIRD_PARTY_RESOURCES.md)
· [Offline analysis](docs/ANALYSIS.md)

EOVT-Bench provides fixed episodes and event annotations, a simulation
environment, two diagnostic baselines and a shared evaluator. Install the
[scene archive](docs/DOWNLOADS.md) and the required humanoid, robot and
detector resources to run the benchmark. The supplied episodes use the
published scenes directly.

| Task | Data | Headline metrics |
| --- | --- | --- |
| STT: Single-Target Tracking | 1,800 episodes | SR / TR / CR |
| OR: Post-Occlusion Target Reacquisition | 630 events from 558 source episodes | RSR / VOR / CRR / MRT |
| IC: Post-Occlusion Identity Consistency | 630 events, each 1 Same + 3 distinct Similar | Same eligibility / effective following ratio |

The 60 layouts comprise 20 each of Road (`road`), Indoor and Industrial.
All scenes were constructed by the benchmark author.
Reference geometry labels are distinct from a policy's runtime visibility.

## Package

```text
episodes/             Fixed episodes, trajectories, events and IC assignments
configs/              Simulator YAML, baseline JSON and observed environment
assets/               Fixed appearance metadata and asset checksums
baselines/            RGB Tracker PID and Oracle PID
evaluation/           Shared scorer and modified environment driver
examples/             Matched real Industrial input episode records
scripts/              Verified resource download
docs/                 Fields, permissions, protocol and release status
```

Code and compact metadata live in Git. Simulation assets must be obtained
separately. Only author-constructed scenes are hosted as a resource Release.
Raw baseline results are excluded from the repository.
Learned model implementations and their weights are not included.

## Download

```bash
python scripts/check_resources.py --group metadata
```

Install the standalone scene archive:

```bash
python scripts/download_resources.py --kind scenes
```

Before simulation, follow [external resource acquisition](docs/THIRD_PARTY_RESOURCES.md):
resource links, destinations and checksums are provided. The benchmark author
supplies the constructed scenes; the humanoid download is
[humanoids.zip](https://drive.google.com/file/d/1aE_wyvPqvOuVmF8px2vTO3trr70DKf1l/view?pli=1).
The downloaded archive was checked on 2026-11-25: all 500 required actor
files match the pinned inventory. Install with
`python scripts/install_humanoids.py --archive /path/to/humanoids.zip`. Generic assets cannot replace the fixed experiment files.
Run `python scripts/check_resources.py` and
`python evaluation/validate_package.py` after installing matching files.
See [downloads](docs/DOWNLOADS.md) for offline installation.

## Environment and running

Simulation uses Linux/WSL2 with NVIDIA/EGL. The tested setup uses Python
3.9.19, Habitat-Sim 0.3.3 and PyTorch 2.4.0+cu118. The launcher imports the
bundled modified Habitat-Lab/custom task; stock Habitat-Lab is insufficient.

```bash
conda env create -f environment.yml
conda activate eovt-bench
python -m pip install -r requirements.txt
bash baselines/scripts/test.sh

python run_baseline.py --variant oracle_pid --task stt --gpu 0 --max-episodes 1
python run_baseline.py --variant rgb_tracker_pid --task stt --gpu 0 --resume
```

OR and IC collect synchronized evidence and score it with the shared evaluator.

```bash
python run_baseline.py --variant rgb_tracker_pid --task or --gpu 0 --resume
python run_baseline.py --variant rgb_tracker_pid --task ic --gpu 0 --resume
bash baselines/scripts/run_all_tasks.sh oracle_pid 0
```

Use `--split-num 30 --split-id 0` for sharding. IC selects the frozen
appearance dataset and `_ic.json` configuration. Results stay inside
`baselines/outputs/`. Only valid final JSONs count for resume; auxiliary
`*_info.json` and broken JSON do not.

A newly created Linux/WSL2 conda environment was verified on 2026-11-25:
Habitat-Sim 0.3.3, the declared Python dependencies, `pip check`, 49 tests,
both STT baselines and current Oracle OR/IC simulator execution. Official
cached wheels were reused, not an existing environment's site-packages.
This is installation/interface validation, not a population rerun or a
universal driver guarantee. See [installation](docs/INSTALLATION.md) and
`configs/environment_validated.json`. Current OR/IC scoring requires NumPy;
aggregation uses the Python standard library.

## Evaluate

For **STT subsets**, **native-time OR**, **common Same comparisons** and
**target route checks**, see the [offline analysis guide](docs/ANALYSIS.md).

```bash
python evaluation/score_or_ic.py or frames.jsonl --output scored_or/event.json
python evaluation/score_or_ic.py ic ic_event.json --output scored_ic/event.json
python evaluation/aggregate_results.py scored_or --task or --bootstrap 2000
python evaluation/aggregate_results.py scored_ic --task ic --bootstrap 2000
python evaluation/aggregate_results.py baselines/outputs/rgb_tracker_pid/stt --task stt --bootstrap 2000
```

OR and IC results include an evidence path, SHA-256, execution fingerprint
and scorer identifier. Resume checks all four. Each attempt has a separate
evidence directory. Use `--episode-id EVENT_ID` to select a fixed case.
Repeat the option to select several cases.

Intervals use layout-cluster bootstrap. OR uses confirmed runtime losses
as the denominator for RSR and VOR. MRT measures elapsed simulation seconds
from loss onset to confirmed recovery. IC qualifies Same and checks complete
Similar trajectories and poses. See the [evaluation protocol](evaluation/PROTOCOL.md).
Supply `layout` or `layout_id` for custom event IDs; bootstrap rejects missing
layout evidence rather than treating arbitrary events as independent layouts.

## Baseline input permissions

| Method | Perception | Control | Privileged policy input |
| --- | --- | --- | --- |
| RGB Tracker PID | YOLO person detection and appearance/motion association | Bounding-box PID | None; initializes from largest detection |
| Oracle PID | Target-specific simulator box/facing | Same PID implementation, frozen configuration | Original-target truth sensor |

Oracle PID is diagnostic, not a guaranteed upper bound.

## Citation and licensing

Read [release status](docs/RELEASE_STATUS.md), `VALIDATION_REPORT.json`,
`LICENSE`, and `THIRD_PARTY_NOTICES.md` for what is actually verified.
`CITATION.cff` provides a software citation without inventing paper authors,
acceptance, or a DOI.
Benchmark-owned code and executable configuration are licensed under
[MIT](LICENSE). Benchmark-owned scenes, episodes, event metadata and
documentation are licensed under [CC BY 4.0](LICENSE-DATA).
Both permit commercial use. See [license scope and attribution](docs/LICENSING.md).
Third-party code, humanoids, robot assets and detector weights retain their
original terms; these licenses do not replace resource-specific permissions.

## Qualitative examples

See the [case index](qualitative/omtrack_first_person/README.md) for
selected OmTrackVLA first-person demonstrations. The labels describe the
archived recordings. Use the supplied evidence to rescore them.

Publication scope and attribution: [PUBLICATION](docs/PUBLICATION.md).
The [repository audit](docs/REPOSITORY_AUDIT.md) records verification scope and limitations.
