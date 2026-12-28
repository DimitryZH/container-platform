# Independent consumption of the merged SRE candidate

Related to Container issue #21 / Draft PR #22 and SRE PR #35 / issue #34.
This observation uses the actual SRE merge, not its earlier implementation SHA.
No Container implementation, profile, release, reconciliation or approval policy
changed. Historical descriptors, reports and evidence manifests are preserved.

## Exact basis and result

- Pinned verifier/profile implementation: `44420428f554215205de926cbb9477e5b4ee1d94`.
- Container release: `03a19a5eb92dd1ea9fc4ba28007ed1c0154bbb24`, manifest
  `releases/trail-supply-redis-reconciled-v2.json`, exact SHA-256
  `9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05`.
- Actual SRE merge: `f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4`.
- Reviewed implementation: `e0794664ae53bdfa32bdc716fe06fea3b071bcec`;
  owner-reviewed SRE HEAD: `02b21f641daeb3818ec0a73ff4be1f4739e86e9c`.
- Profile: `trail-supply-sre-dev-v1`, exact hash
  `644c5b20b4e91c2b4839e11566d9cd33153193065ba4ca193b1d414abb9e481b`.
- Dev preparation scope only; releaseName/namespace `online-shop-dev`.

| Operation | Release | SRE configuration | Approval | Overall |
|---|---|---|---|---|
| Generate | PASS | Not evaluated | BLOCKED / approval_missing | exit 1 |
| Verify | PASS | PASS, zero diagnostics | BLOCKED / approval_missing | exit 1 |

This is a real independently reproduced compatible configuration, not a synthetic
chart. It is still **not an approved application release or usable approved
handoff**. No owner release decision or approval snapshot was fabricated.

## Immutable SRE inputs and non-activation audit

Read the merged [profile assessment](https://github.com/DimitryZH/sre-platform/blob/f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4/preparation/trail-supply/docs/profile-assessment.md)
and [SRE reproduction evidence](https://github.com/DimitryZH/sre-platform/blob/f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4/preparation/trail-supply/evidence/README.md).
[PR #35](https://github.com/DimitryZH/sre-platform/pull/35) and Git merge parents
associate the merge with the reviewed SRE HEAD. The formal [SRE implementation
review](https://github.com/DimitryZH/sre-platform/pull/35#pullrequestreview-6532775453)
explicitly excludes application release approval and runtime/deployment acceptance.

[input-audit.json](input-audit.json) independently verifies the **19 inputs listed
by SRE's committed candidate-inputs.json**, without inventing another input list.
Every recorded hash and byte matches implementation, reviewed HEAD and merge.
All actual dependency members equal their reusable source files. The audit also
checks all 54 recorded active GitOps files against the original baseline, scans
31 existing Applications and rejects preparation-consuming sources, repository-root
sources and ApplicationSets. Merge changes are confined to preparation/trail-supply;
active inputs and `.github` remain unchanged. The candidate Application has no
automated sync and is outside consumed directories.

Selected paths:

- Chart: `preparation/trail-supply/charts/platform`.
- Reusable source: `preparation/trail-supply/charts/online-shop-service`.
- Actual dependency: chart-local `charts/online-shop-service-0.1.0.tgz`.
- Application: `preparation/trail-supply/application.yaml`.
- Ordered values: `preparation/trail-supply/values/runtime.yaml`, then
  `preparation/trail-supply/values/selection.yaml`.

Generated image values are added last by the pinned verifier; they are not another
descriptor values input. The Application's branch references describe a dormant
preparation artifact. The verifier reads the full merge SHA, not those moving refs.

## Own outputs and published-hash comparison

| Container-owned artifact | Exact SHA-256 |
|---|---|
| [descriptor.json](descriptor.json) | `e6661b12de45d59aef0ada373f7e6779ca0827f7d14348f940147866966bd770` |
| [generation/binding-report.json](generation/binding-report.json) | `a975c1f7eb637c9e83455c3bb7a91e59626719283dddee49043750069f5a7082` |
| [verification/binding-report.json](verification/binding-report.json) | `1299b836702c8c7e9dbfa6876c12529c85c9a69f082aa897464232d0ae4bdc20` |
| [generation/image-values.json](generation/image-values.json) | `19d759232e4c0f63b188798d8a0fe81f11b08f3d3a9fd0a671f8964e88cc1d44` |

All three descriptor/report hashes equal the published [post-merge comment
values](https://github.com/DimitryZH/sre-platform/issues/34#issuecomment-8155927771).
Those SRE post-merge files exist only locally; they were **not accessed or presented
as Git artifacts**. These Container files were independently generated.

[comparison.json](comparison.json) distinguishes the older committed SRE
implementation observation from the local-only post-merge publication. The old
descriptor binds `e079466...`; the new one binds `f7cc97a...`, changing descriptor
and report hashes. Chart/vendored files, image values, effective values and actual
application stream remain equal. Paths, Helm/Kubernetes/API context and verifier
source provenance match. Local output-directory paths are excluded from reports,
so differing checkout/output locations do not change these deterministic hashes.

## Installed-wheel provenance and reproduction

A fresh wheel was built from regular source/schema/package Git blobs at the exact
verifier pin and installed into a fresh isolated venv. [installed-verifier.json](installed-verifier.json)
records the wheel hash, full source bindings and exact installed-resource equality.
Python `-I` prevented checkout/PYTHONPATH imports. No archived capture attachment
or SRE capture/reproduction script was executed. SRE scripts were read as instructions;
Container audit and descriptor construction independently read pinned Git objects.

Use Python 3.11+, Git, explicitly installed Helm v3.17.3 and the wheel from the
verifier pin. Obtain both repositories' required Git objects explicitly before
offline checks. With the installed environment selected, from Container root:

```text
python -I -B -m container_platform.handoff generate --descriptor docs/evidence/issue-21/merged-sre-f7cc97a/descriptor.json --container-repository . --output build/merged-generation
python -I -B -m container_platform.handoff verify --descriptor docs/evidence/issue-21/merged-sre-f7cc97a/descriptor.json --container-repository . --sre-repository PATH_TO_LOCAL_SRE_GIT --output build/merged-verification
```

Use new output paths. Both commands return exit 1 while approval is missing.
Rendering invokes only version/template with actual vendored bytes, isolated Helm
homes/plugins and empty kubeconfig. No dependency fetch/build, plugins, cluster
access, hooks, hidden overrides or active GitOps changes occur. The descriptor pins
Kubernetes 1.31.0 and explicit additive API capabilities; these are rendering context,
not observations of a cluster. Module/console interface equality and deterministic
repeat checks are recorded separately in checks.json.

Deterministic artifacts and observation metadata are separated in the new
[evidence manifest](evidence-hashes.json). [observation.json](observation.json)
records observation time/tool/package versions and source-review context; it is
not a reusable admission receipt. No full local suite was repeated because
implementation was unchanged. Prior regression/CI evidence retains its original scope.

## Next owner decision and remaining limits

After this evidence commit exists, prepare the exact owner formal-review text
against that full Container PR HEAD. It uses the existing acceptance line and one
JSON binding object; additional prose binds the merged SRE revision and new
committed Container evidence hashes. The draft is supplied privately to the owner,
not committed or posted as a decision. No future/self-referential commit binding
is inserted into this descriptor or its reports.

After a real review URL/ID is provided, separately verify authority, exact bindings
and withdrawal/supersession, collect the snapshot and repeat final handoff checks.
Until then issue #21 and Milestone 5 remain in progress and PR #22 remains Draft.

Redis fsGroup ownership/mode, tmpfs mount flags, combined Redis/tmpfs memory
sufficiency and shutdown within 15s need separate SRE-owner/runtime review. A 256Mi
emptyDir sizeLimit does not prove the 256Mi container limit sufficient. Namespace/
session isolation, probes/resources and Rollout behavior require later authorized
acceptance. Manual Rollout pauses do not establish SLO progressive delivery.
Fresh authority/availability, environment authorization, runtime/GKE, telemetry/SDP
acceptance and platform v1.0.0 release remain separate. Whole-application rollback
is not proven without a previous approved compatible release.
