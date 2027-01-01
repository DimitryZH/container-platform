# MVP installation, validation and release operations

## Install

Use Python 3.11+ and Git. Create a virtual environment with
`python -m venv .venv`, then activate it (PowerShell:
`.venv/Scripts/Activate.ps1`; POSIX: `. .venv/bin/activate`). Install the reviewed
wheel using that environment's interpreter:

```text
python -m pip install dist/container_platform-1.0.0-py3-none-any.whl
python -m pip check
container-release --help
container-compose --help
container-handoff --help
container-smoke --help
```

Installation can retrieve dependencies. Installed schemas
and profiles need no source-tree imports. Manifest validation still needs the
Container Git checkout and referenced immutable Git objects; the wheel does not
bundle repository history or evidence. Use a full checkout, not a source archive,
for history-dependent evaluation. A source distribution supports package builds.

## Validate without runtime operations

```text
python -m container_platform releases/trail-supply-redis-reconciled-v2.json --repository . --format json
python -m container_platform releases/baseline-2026-10-18.json --repository . --format json
python -m unittest discover -s tests -v
python -m build
python -m twine check dist/*
python scripts/check_distribution.py --directory dist
python scripts/check_package.py --repository . --wheel-directory dist
```

Use a fresh output directory containing one wheel and one source distribution.
The reconciled candidate passes offline rules; the historical baseline must still
exit 1 with 12 `legacy_ineligible` diagnostics. Offline pass is not registry
availability, current approval or deployment admission. `--registry` is an explicit
network operation; `container-smoke` requires `--execute` for runtime operations.
Do not use that flag to prepare this release. Full Helm tests require installed
Helm v3.17.3; skips are not acceptance. See [validation semantics](offline-validation.md),
[Compose](compose-rendering.md), [smoke](runtime-smoke.md) and [handoff](gitops-handoff.md).

## Handoff and failures

The preserved approved descriptor and distinct deployed SRE revision are documented
in the [integration summary](sre-dev-integration.md). Generate binds immutable
inputs; it alone cannot establish SRE equivalence. Verify needs the exact pinned
SRE Git inputs and Helm. Historical owner approval is checked as observed; fresh
admission, delivery review, environment authorization and Argo synchronization are
SRE-owned. Never substitute a later revision into an approved descriptor.

On validation failure, retain diagnostics and correct a new candidate through
review; do not overwrite historical evidence or approved manifests. Do not bypass
negative eligibility, missing approval or incompatible rendering. Recovery and
rollback require a separately approved complete compatible release, image
availability and state/environment assessment. Frontend replacement is not
whole-application rollback. Running dev resources and cleanup remain separate work.

## Manual release procedure — only after separate owner instruction

1. Complete owner review and standard merge of the focused Draft PR. Use merge
   title `Merge PR #25: prepare v1.0.0 mvp release`.
2. Following a separate explicit owner instruction, fetch main and tags, confirm
   the reviewed merge SHA and green required CI, and recheck no `v1.0.0` tag/release
   exists. Never move or replace an existing release tag.
3. Build from a clean checkout of that exact merge, run the checks above, and
   compare archive contents, version and packaged resources. Regenerate SHA-256
   hashes for these final bytes; candidate hashes apply only to candidate bytes.
4. Create annotated tag `v1.0.0` on that exact SHA and push that tag. Prepare the
   GitHub Release titled `v1.0.0 — MVP` using `docs/release-notes/v1.0.0.md`; resolve
   relative documentation links to immutable GitHub blob links at the tag. Attach
   the verified wheel, source archive and `SHA256SUMS`. Review before publication.
   Do not publish to PyPI as an incidental step.
5. After publication, add a completion comment to issue #24 with release URL,
   merge/tag SHA, CI and artifact verification. The owner manually closes the issue.

Use `Related to #24` in the PR. Candidate preparation creates neither tag nor
GitHub Release. Candidate artifact hashes and validation observations are recorded
in [v1.0.0 validation](release-notes/v1.0.0-validation.md).
