# Owner-approved offline release handoff

Related to issue #21 / Draft PR #22. This is an offline handoff snapshot ready for
final owner review, not current deployment authorization or runtime acceptance.

## Real decision and immutable bindings

- [Formal owner review](https://github.com/DimitryZH/container-platform/pull/22#pullrequestreview-6535975513):
  ID `6535975513`, COMMENTED, author/repository owner stable ID `146372946`.
- Reviewed implementation/evidence HEAD: `6ae94d581dcd804f39c1f2c7f44cb3287721a4dd`.
- Verifier/profile implementation: `44420428f554215205de926cbb9477e5b4ee1d94`.
- Actual [snapshot/API evidence](../approval-6535975513/README.md) commit:
  `65a6ea773c58958c3c5a3a15d1784eee5086326e`.
- Snapshot SHA-256: `192087f6961985855d1452ac34b27112f3629fbcd15d3d34f4442c37feab1455`.
- Canonical release revision: `03a19a5eb92dd1ea9fc4ba28007ed1c0154bbb24`, manifest
  `releases/trail-supply-redis-reconciled-v2.json`, exact SHA-256
  `9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05`.
- SRE merge: `f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4`, preparation chart/Application,
  ordered runtime.yaml then selection.yaml, generated images last.

The owner explicitly authorized two commits because the pinned verifier resolves
approval through an already committed SHA. The snapshot is committed first; this
descriptor/reports/docs observation then references it. No future/self-referential
SHA or mutable worktree bypass is used. No policy, implementation, profile,
canonical identity, producing association or reconciliation input changed.

## Actual results and command semantics

| Operation | Release | Approval | SRE | Exit |
|---|---|---|---|---:|
| Generate | PASS | verified-as-observed | Not evaluated / sre_not_evaluated | 1 |
| Full verify | PASS | verified-as-observed | PASS, zero diagnostics | 0 |

The successful full result is `snapshot_handoff_verified`. Generate does not run
SRE checks and therefore intentionally cannot establish the complete handoff by
itself. Its exit 1 is unchanged pinned behavior, not a remaining approval/config
defect. No verifier/policy relaxation was used to force generator exit 0.

The snapshot records the actual API review body, URL/ID/state/commit and stable
authority. Complete available reviews/comments/timeline pages were checked with
empty terminal pages and consistent repeated observations. Exact JSON release
bindings and substantive prose's SRE/profile/runtime/new evidence hashes were
verified from actual Git commits. No dismissal or subsequent owner withdrawal/
supersession statement was observed within that API window. This does not prove
future authority or availability. Snapshot review is distinct from SRE implementation
review, merge, CI or earlier local runtime PASS.

## Artifacts and provenance

- [descriptor.json](descriptor.json): only the approval reference differs from
  the prior missing-approval merged descriptor.
- [generation report](generation/binding-report.json) and
  [verification report](verification/binding-report.json): separate actual outcomes.
- Generated [image values](verification/image-values.json): canonical-derived,
  identical to both prior merged outputs and this generation output.
- [provenance.json](provenance.json): pinned installed-wheel source/schema/profile
  equality, wheel hash, renderer and exact prior SRE input-audit reference.
- [observation.json](observation.json): actual outcomes, targeted regressions,
  as-observed/current-admission separation and remaining boundaries.
- [evidence-hashes.json](evidence-hashes.json): exact hashes and deterministic/
  observation/documentation classification, excluding its own self-hash.

Descriptor SHA-256: `2a28525df358f340502263fcf1457cd1a7f5456fce82ffc5502dcd55ee7ce4f1`.
Generation report SHA-256: `8cb267fbc7fd832d7b5843cb8f02d25eb0573b99f9e4a1dd7b5edca8c677827b`.
Verification report SHA-256: `b366ab4d8ebf1aeadcb1349d82342f5685c4cf3516f5bc393fa25e88ff33f22e`.

The earlier [missing-approval merged observation](../merged-sre-f7cc97a/README.md),
original incompatible baseline, synthetic/path correction and all their manifests
remain unchanged. Release/SRE/profile/renderer inputs and complete rendering
provenance are equal to the merged observation; only approval and consequent
descriptor/report bindings change.

## Reproduction and checks

Explicit prerequisites: local Git objects for the canonical release, reviewed
evidence and snapshot commit; SRE merge objects; installed wheel from verifier
`44420428f554215205de926cbb9477e5b4ee1d94`; local Helm v3.17.3. Kubernetes 1.31.0
and API capabilities are unchanged explicit rendering inputs, not a cluster claim.

```text
python -I -B -m container_platform.handoff generate --descriptor docs/evidence/issue-21/approved-sre-f7cc97a/descriptor.json --container-repository . --output build/approved-generation
python -I -B -m container_platform.handoff verify --descriptor docs/evidence/issue-21/approved-sre-f7cc97a/descriptor.json --container-repository . --sre-repository PATH_TO_LOCAL_SRE_GIT --output build/approved-verification
```

Use new output paths. Verification executes actual Helm template against selected
vendored dependencies, with separate effective-values inspection, isolated homes/
plugins and empty kubeconfig. No dependency fetch/build, cluster lookup, hook
execution or hidden overrides are introduced. Console verification and isolated
module verification produced identical bytes and exit 0. Installed resources were
rechecked against pinned Git bytes. Three focused approval regression tests passed
with zero failures/skips; actual snapshot, Git reference, sanitization, hashes and
links were checked. No local full-suite repeat was necessary for unchanged code;
new HEAD CI is checked separately before final handoff.

## Final review and separate later requirements

Issue #21's owner decision, actual snapshot binding and positive real-candidate
offline verification are now evidenced. Final owner PR review/merge and manual
issue closure remain. PR #22 is kept Draft; no automatic closure or completion of
the entire MVP is claimed.

Before later adoption: fresh authority/revocation/availability checks and explicit
SRE environment authorization. Redis ownership/mount flags, aggregate process/tmpfs
memory adequacy, shutdown, namespace/session isolation, probes/resources and Rollout
behavior remain SRE-owner/runtime requirements. Manual pauses are not verified SLO
progressive delivery. No runtime/GKE, telemetry/SDP acceptance, GitOps activation,
cloud/image operation, platform release/tag or proven whole-application rollback
target follows from offline PASS.
