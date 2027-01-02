> Current release status: issue #21 is closed following owner review. The approved
> handoff at Container `0621983401fcc0e29561f1745962a3d4b13e15ce` targets SRE
> `81240e8262f25d66bd2d69c18e5bf8b37987bd5d`. See the
> [sanitized integration summary](sre-dev-integration.md) and [operations](operations.md).
> Earlier observations below describe their original revisions and decision times.

# GitOps release handoff (issue #21)

Milestone 5 was accepted under issue #21; the following describes the historical preparation sequence. The original SRE
baseline and earlier approval_missing reports remain historical observations.
The [approved offline handoff](evidence/issue-21/approved-sre-f7cc97a/README.md)
binds the real owner review to merged SRE preparation
`f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4`. Installed verifier
`44420428f554215205de926cbb9477e5b4ee1d94` returns full verify exit 0:
release/SRE PASS and approval verified-as-observed. This is not current deployment
authorization, runtime acceptance or permission for a platform release/tag.

## Interfaces and immutable inputs

Install the package with Python 3.11+, Git and its declared Python dependencies.
The console and module interfaces are equivalent:

```text
container-handoff generate --descriptor docs/evidence/issue-21/baseline-descriptor.json --container-repository . --output build/handoff-generation
python -m container_platform.handoff verify --descriptor docs/evidence/issue-21/baseline-descriptor.json --container-repository . --sre-repository PATH_TO_LOCAL_SRE_GIT --output build/handoff-verification
```

Those commands reproduce the historical blocked baseline. For the merged candidate,
use `docs/evidence/issue-21/merged-sre-f7cc97a/descriptor.json` and new output paths.
It binds only runtime.yaml then selection.yaml; generated image values are added
last by the tool, never duplicated in descriptor values. See the evidence runbook
for pinned-wheel provenance, source/archive/input audit and exact reproduction.

For the owner-approved snapshot, use
`docs/evidence/issue-21/approved-sre-f7cc97a/descriptor.json`. Its approval reference
resolves to the prior snapshot commit, avoiding self-reference. Full verify returns
exit 0. Generate still returns exit 1 / sre_not_evaluated, even with approval PASS,
because that command deliberately does not verify SRE configuration. No command
semantics or approval policy were relaxed to obtain a different generator exit.

Output directories must be new. Outputs are `image-values.json` (JSON-compatible
Helm values) and sanitized deterministic `binding-report.json`. Exit 1 means
blocked; exit 0 means all offline snapshot/configuration checks passed, never
current admission, deployment authorization or runtime acceptance. Generate alone
cannot establish configuration compatibility and remains blocked. Parse/IO errors
produce a blocked JSON diagnostic on stdout without claiming artifact creation.

Strict versioned schemas reject unknown fields. The descriptor binds Container
repository/full release revision, manifest path/exact-byte hash, release ID,
publication-set ID and immutable evidence references; external approval snapshot
reference or explicit null; profile ID/hash; proposed dev configuration target;
SRE repository/full SHA, chart file-set hash, Argo Application path/hash, release
name/namespace and ordered values path/hashes; exact Helm release version, Kubernetes version and additional API capabilities. Helm built-in API
defaults are fixed by that Helm version; additional capabilities are explicit
rendering inputs, not observed cluster capabilities.

This first profile intentionally supports only the issue-21 canonical release.

For `trail-supply-sre-dev-v1`, `sre.chart` supports exactly these repository-relative
legacy paths: `charts/platform` and `preparation/trail-supply/charts/platform`.
The additive `preparation/trail-supply-slo/charts/platform` variant additionally
requires the packaged [SLO contract](slo-handoff-contract.md), its exact delivery
artifact bindings and a separate SLO owner acceptance. Both schema
and runtime validation enforce this list in addition to safe-path, regular Git
tree/blob and archive checks. Generate accepts either binding; verify requires
the pinned Application's sole chart `source.path` to match it exactly. Chart file
hashes, vendored dependencies and scratch rendering use only the selected subtree.
An absent preparation subtree never falls back to the active chart. Absolute,
traversal, alternate or normalized-lookalike paths remain unsupported. Ordered
values and the prohibition on hidden Helm overrides are unchanged.

Preparation-path support is a representation fix for SRE issue #34, not agreement
with the proposed runtime profile or SRE acceptance. SRE must finish profile
assessment before adaptation, then provide reviewed immutable candidate inputs.
The [corrective verification evidence](evidence/issue-21/path-correction/README.md)
records real preparation rendering tests and exact preservation of baseline diagnostics.

Existing validation resolves its original inventory, producer graph and scoped
Redis reconciliation at recorded commits, preserving all eleven producing
associations. The profile contains aliases/runtime expectations, not image
identities or a second publication membership list. Generation requires exact
mapping coverage and unique aliases. Redis stays third-party. Loadgenerator keeps
its release identity while its baseline workload must be absent. Original source,
handoff, pending evidence and historical candidates are unchanged.

## Helm boundary and provenance

Helm is a local prerequisite, **not bundled or downloaded**. The real baseline
requires `v3.17.3` (the value of Helm `version --template {{.Version}}`). `--helm` selects an explicit executable but cannot
bypass exact version checking. Missing Helm, local Git objects, inputs or vendored
dependencies block; no implicit fetch or dependency update/build occurs.

Only `helm version` and `helm template` run, with isolated Helm homes, an empty
plugin directory and empty kubeconfig. No install/upgrade, cluster validation or
hook execution occurs. Unsupported dynamic/network/time/random template functions
block. Duplicate YAML keys and anchors/aliases block. Vendored archives are bounded,
inspected in memory and cannot contain links/special files or nested archives.

Real Helm coalescing applies chart/subchart defaults, ordered descriptor values,
then generated immutable image values. The pinned two-source Argo Application must
express exactly the same ordered valueFiles/release name. Inline values, parameters,
fileParameters and other hidden overrides are unsupported. Observed moving Argo
`main` references are reported; rendering always reads the full descriptor SHA.
A future proposal adding a runtime overlay needs matching reviewed Application
inputs in its pinned preparation revision, outside active GitOps paths.

Application manifests come from an **unchanged scratch chart**, including actual
vendored bytes. A separate scratch chart adds `templates/container-handoff-values.yaml`;
`--show-only` selects its effective-values ConfigMap. That stream never enters the
application resource stream and is not represented as the original artifact.
Reports record original file hashes, vendored member hashes, transformation/template
hash, both stream hashes, effective-values hash, ordered input hashes and verifier
source hashes. Raw Secret/env values, local paths and raw Helm stderr are withheld.

## Runtime checks and limits

Checks cover exact repository/manifest digest consumption in values and PodSpecs,
Services/selectors/ports, required env/ConfigMap/Secret bindings, frontend
Deployment/Rollout selection, complete activation, unexpected application/init/
ephemeral images, linux/amd64 node selectors and disabled load/fault fixtures.
Missing or dynamic environment sources block, including unresolved optional sources
that could later override required settings.

The proposed profile disables telemetry/profilers and assistant, preserves service
and component identities and requires dedicated dev Redis: singleton/Recreate,
UID/GID/fsGroup 1000, non-root/read-only root, no privilege escalation, drop ALL
capabilities, no host namespaces, exact persistence-off command, shutdown 15s,
requests 70m/200Mi, limits 125m/256Mi, dedicated writable memory emptyDir `/data`
limited to 256Mi. Extra mounts/devices and lifecycle overrides are not accepted.

Static checks do **not** prove tmpfs mount flags, filesystem ownership or Kubernetes
runtime equivalence. Those require separate SRE owner review and later authorized
runtime acceptance. The merged SRE assessment agrees with static settings subject
to its explicit runtime/storage qualifications. SRE owns
probes/resources/scheduling adaptation, ingress/session isolation, telemetry
pipelines, Redis equivalence, rollout authorization and acceptance.

## Separate release approval

[Formal owner review 6535975513](https://github.com/DimitryZH/container-platform/pull/22#pullrequestreview-6535975513)
at `6ae94d581dcd804f39c1f2c7f44cb3287721a4dd` supplies the separate application
release decision. Its [actual API-backed snapshot](evidence/issue-21/approval-6535975513/README.md)
was checked against complete available PR history. The implementation prompt,
implementation review, PR #20 merge, CI, Redis decision and local runtime PASS
remain insufficient substitutes. The sole supported authority is the repository
user owner, stable GitHub ID `146372946`, verified against repository metadata.
Delegation and organization authority are unsupported and rejected.

The decision channel is a substantive **formal PR review** in the Container
implementation PR, state COMMENTED or APPROVED. State alone is insufficient. Its
body must contain this exact standalone line:

```text
I approve this exact application release for GitOps review only.
```

It must contain exactly one fenced JSON object: `scope` is `gitops-review-only`,
`release` equals the descriptor's complete release object including evidence, and
`reviewedImplementationRevision` equals the formal review's full commit SHA.
That implementation revision is distinct from the immutable application release
revision. Only the owner may submit this decision; the tool never submits reviews.

A separately reviewed normalized snapshot records repository/user owner IDs,
PR/review IDs/URL, review state/author/commit, body/body hash, observation time,
complete collection status, dismissed review IDs and subsequent owner withdrawal/
supersession references. Its collector must completely paginate reviews, issue and
review comments and timeline, verify API object relationships and retain relevant
owner decisions. Follow the bounded verified GitHub transport/pagination discipline
of the existing Redis collector; do not reuse or generalize its decision policy.
Resolve ambiguous statements before normalizing. Edited/mismatched bodies or
bindings, dismissal, withdrawal, supersession, unsupported authority and incomplete
collection block. Snapshots are reviewed evidence, not signed GitHub attestations.

Offline verification checks exact bytes/internal bindings without network or wall
clock and reports **verified as observed** only. It cannot discover later revocation,
edits, authority changes or registry deletion. Separate fresh online checks must
re-read authority, review/body/state, all relevant collections and availability
before adoption. This iteration neither implements nor claims current online
admission. A saved snapshot is not a reusable deployment permit.

Release approval permits GitOps review preparation. Implementation approval concerns
the tool. SRE deployment authorization concerns environment activation. These are
three separate decisions. No platform release/tag is required.

The actual review binds the prior evidence HEAD, exact release JSON and substantive
prose covering unchanged verifier/profile provenance, merged SRE inputs, dev
preparation scope and runtime/new offline evidence hashes. The exact API body,
not the earlier local draft, is stored and hashed. No policy or JSON format changed.
The owner authorized two linked commits: snapshot/API evidence first, then the
approved descriptor/reports/docs referencing that existing snapshot commit SHA.
This satisfies the pinned verifier's immutable Git resolver without self-reference
or published history rewriting. The owner submitted the decision; the assistant
only observed and verified it. Old missing-approval artifacts are unchanged.

## Tests, evidence and next handoff

[Real baseline evidence](evidence/issue-21/README.md) separates prior inspection
from new rendering. Invented compatible charts under `tests/fixtures/gitops/` prove
verifier behavior only, not real SRE compatibility, runtime acceptance or approval.
Fabricated review observations exist only in unit tests.

Run `python -m unittest discover -s tests -v`, then the existing wheel build and
`scripts/check_package.py` workflow. Installed-wheel checks cover packaged schemas/
profile and module/console behavior outside checkout. Real Helm tests require a
local Helm; without it they explicitly skip, while a missing-prerequisite test
checks blocked behavior. A skipped Helm suite is not sufficient Helm evidence.
Tests and the package never download Helm implicitly.

The corrective verifier also rejects implicit clock/random Helm functions such as
`ago`, `randInt`, certificate/key generation, password hashing and random encryption,
including vendored templates. The cart image must retain its reviewed entrypoint
and `ASPNETCORE_HTTP_PORTS`; alternative URL/port/Kestrel environment settings and
custom command/args are unsupported even when the expected port variable remains.
These are verifier restrictions, not changes to the runtime profile or SRE inputs.
See the separate [P2 correction observation](evidence/issue-21/p2-correction/README.md)
for real-candidate rerendering and the limited applicability of the historical
owner release decision to this stricter verifier.

Template actions are now scanned lexically before the function-token checks,
including double-quoted strings/Go escapes, raw backtick strings, standalone
Go-template comments and trim markers. Quoted delimiters cannot end an action.
Unfinished or unsupported lexical structures produce
`sre_template_lexical_invalid`; forbidden function tokens still produce
`sre_template_unsupported`, before any Helm process starts. String/comment
contents are not executable tokens. Rune literals, inline comments and Unicode
identifiers are unsupported; identifier checks remain conservative for field and
variable names. Helm checks the full template grammar after this guard.

This is a bounded lexical/function guard for the pinned Helm/profile, not a Go
interpreter, sandbox or proof of determinism for arbitrary Helm charts. Repeated
matching renders are observations only. Changes to Helm/functions or supported
inputs need separate assessment. See the [lexical correction evidence](evidence/issue-21/lexical-correction/README.md).

Container's existing tests/package CI job explicitly installs Helm v3.17.3 into
runner scratch space before tests, checking the pinned official Linux-amd64 archive
SHA-256. This visible prerequisite setup is separate from network-free verification.
SRE workflows are unchanged. Local package checks use the operator-installed Helm.

The isolated SRE adaptation is merged and independently verified at its immutable
SHA. Container PR #22 was subsequently owner-reviewed and merged; its observations below retain their original scope. Later
SRE runtime/equivalence review, fresh admission and environment authorization are
separate from offline handoff. Keep preparation outside active paths:
dev automated prune/self-heal can deploy an active configuration merge. No new SRE
GitHub Actions are part of this work.

Promotion preserves the complete approved image set without rebuild/retag.
Rollback requires a previous approved compatible complete release and availability,
state and environment checks. Online Shop Git revert or frontend Rollout abort is
not proof of whole-application rollback. No previous approved compatible Trail
Supply rollback target has been established.
