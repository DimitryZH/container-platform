# SLO candidate configuration evidence

This is blocked preparation evidence, not approval or activation. The candidate
is merged SRE PR #45 at full revision
`6b3e15dede750dd77a07e15678a91f05d0c33bf8`. Container implementation starts from
main `ca7f10b8cb3158d22bf968d0fe106a2177b06c22`; its published v1.0.0 tag/assets
are not changed or republished. Verifier source bytes are identified by each
report's verifierFiles hashes, avoiding a commit embedding its own SHA.

## Binding and results

- Chart: `preparation/trail-supply-slo/charts/platform`.
- Application: `preparation/trail-supply-slo/application.yaml`, preparation-only.
- Ordered values: `preparation/trail-supply/values/runtime.yaml`, then
  `preparation/trail-supply/values/selection.yaml`; Container appends generated
  canonical image values once. No image membership list is maintained here.
- Policy: `trail-supply-slo-dev-v1`, exact-byte SHA-256
  `4b5d979b91d0f170428f21304aa45b2efa4252b1db970389d13989045aaa6316`.
- Selected chart file-set SHA-256:
  `723eb88b10401ea8d14cb48205a860e0e0ebe088d51d80beee3c38b5829351dd`.
- SLO configuration binding fingerprint:
  `fe614d83dd925c963d809578ec23b60773ebc8612fab0270be7c467588dc51e4`.

The [descriptor](descriptor.json) sets approval=null. The [installed-wheel verify
report](verification/binding-report.json) records release PASS and SRE
configuration PASS with no diagnostics, 35 resources, and overall BLOCKED / exit 1
solely approval_missing. The separate [generation report](generation/binding-report.json)
has expected exit 1: approval missing and SRE not evaluated during generation.

Both outputs contain the same generated image bytes, SHA-256
`19d759232e4c0f63b188798d8a0fe81f11b08f3d3a9fd0a671f8964e88cc1d44`, identical to
the image values at the merged SRE revision. Canonical release, runtime profile,
Redis identity/reconciliation, image digests and historical evidence are unchanged.

## Checks and limits

[Validation summary](validation.json) separates the full regression run, focused
SLO regressions, installed-package checks and the initial restricted Windows run.
It does not turn a failed or skipped check into PASS. New-path cases use real
pinned Helm and byte-addressed fixtures copied from the merged SRE candidate;
their SOURCE.json records every input's origin/hash. Synthetic test commits and
approval bodies are unit fixtures only, never approval evidence.

Negative cases include rehashed weak analysis, no real traffic routing, wrong
weights/backends, disabled gates, unbounded/incorrect lifecycle, wrong result
queries, YAML scalar type confusion, dry-run analysis, extra resources, changed
external artifacts, divergent/automated Application, unsupported/special Git
nodes, missing selected subtree and malicious/changed vendored archives. Existing
lexical/path/runtime/image/approval checks remain in force. The historical
incompatible baseline retains all 110 original SRE diagnostics exactly.

Private local wheel/source builds and archive comparisons check all 19 modules
and 10 packaged resources. The installed wheel executes the real CLI on the full
merged SRE revision. These development artifacts are not the published v1.0.0
assets and are not released. Tool/dependency prerequisites came from local cache;
verification does not fetch missing objects or packages.

No SRE implementation change, apply, sync, cloud operation, real Docker/image
operation, runtime/load test, new release, review or approval publication occurred.
No live routing/endpoint attribution, Prometheus query execution, in-cluster
analysis transitions or rollback acceptance is claimed. Recording rules do not
establish installed alerts. See the [contract scope and owner action](../../../slo-handoff-contract.md).

## Reproduction

Use the reviewed code/installed wheel, local full-history Container/SRE Git
objects and exactly Helm v3.17.3. Output directories must be new.

```text
container-handoff generate --descriptor docs/evidence/slo-contract/sre-6b3e15d/descriptor.json --container-repository . --output <new-private-generate-dir>
container-handoff verify --descriptor docs/evidence/slo-contract/sre-6b3e15d/descriptor.json --container-repository . --sre-repository <local-SRE-repository> --helm <Helm-v3.17.3> --output <new-private-verify-dir>
```

Owner review must separately accept this exact SRE/SLO fingerprint and reaffirm
the unchanged release for GitOps review through the existing substantive formal
review contract. A new API-backed snapshot and later approved descriptor require
sequential commits. This PR supplies neither. After Container merge/approval,
SRE delivery tooling/pins and immutable native materialization remain separate
work; environment activation is still unauthorized.

[Hash manifest](hashes.json) covers these new evidence files only. Historical
issue-21 records are preserved byte-for-byte.
