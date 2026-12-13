# Publication scope

The public source snapshot uses project attribution. It does not publish
personal email addresses, private workstation paths or server credentials.
Upstream copyright and license notices are retained.
The owner authorized MIT for benchmark-owned code and CC BY 4.0 for
benchmark-owned scenes, task data and documentation on 2026-11-25.
[Licensing](LICENSING.md) defines the component split and attribution;
third-party resources retain their original terms.

The repository is intended for public access. The published package contains
the benchmark interface, diagnostic baselines, shared evaluator,
configuration, metadata and selected qualitative demonstrations.

Historical baseline aggregate values are archived separately from current
evaluation instructions in `docs/HISTORICAL_REFERENCE_RESULTS.md`.
No raw baseline result JSONs, result-file manifest, or baseline result archive
is distributed. Input episode JSONs and user-facing output schema documentation
remain part of the benchmark interface.

Selected OmTrackVLA cases remain separate from baseline results. They are
demonstrations of task behavior, not a release of OmTrackVLA weights or
internal implementation. Their metric caveats and evidence are described in
the qualitative case index.

The [protocol](../evaluation/PROTOCOL.md) defines the OR and IC decision rules.
