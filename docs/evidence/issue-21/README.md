# Issue #21 â€” first offline baseline observation

Milestone 5 remains **in progress**. This is a real pinned SRE configuration
observation, not a usable approved handoff or deployment authorization.

- Container release revision: `03a19a5eb92dd1ea9fc4ba28007ed1c0154bbb24`.
- Canonical manifest: `releases/trail-supply-redis-reconciled-v2.json`.
- Exact-byte SHA-256: `9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05`.
- SRE revision: `d21d2c2bc9ae01504f6973a01168bb747cb0e5f9`.
- Chart: `charts/platform`, including the actual vendored service archive.
- Ordered values: pinned `environments/dev/values/platform.yaml`, then generated
  image values. No runtime adaptation overlay or Argo overrides were invented.
- Helm release: `v3.17.3`; installed build observed: `v3.17.3+ge4da497`.
- Rendering context: Kubernetes `1.31.0` and descriptor API capabilities, not a
  claim about a running cluster.

The earlier read-only investigation inspected source templates/defaults and
vendored archive contents. **This new observation actually ran Helm coalescing and
template from an installed wheel with isolated Python (`-I`)** against a separate
local SRE object mirror. The SRE repository and active configuration were unchanged.
Application resources were rendered from unchanged chart bytes; effective values
came from the separately instrumented scratch chart. No hooks were executed.

## Results

Existing canonical release validation passed, preserving the exact inventory,
scoped Redis reconciliation and eleven producing associations. The overall exit
code is **1 / blocked**. No real release approval snapshot exists.

| Diagnostic | Count | Required next action |
|---|---:|---|
| `approval_missing` | 1 | Separate explicit owner release decision |
| `digest_not_consumed` | 12 | Adapt vendored Deployment and separate frontend Rollout image selectors |
| `platform_constraint_missing` | 12 | Express reviewed linux/amd64 node selectors; load/fault workloads must also disappear |
| `runtime_environment_mismatch` | 71 | Add reviewed required application env bindings, profiler/assistant/telemetry baseline settings |
| `runtime_endpoint_mismatch` | 1 | Set disabled assistant endpoint according to the proposed runtime profile |
| `fault_fixture_active` | 2 | Disable fault values and remove rendered fault resources |
| `loadgenerator_active` | 1 | Disable baseline loadgenerator workload, retaining its immutable identity |
| `baseline_activation_mismatch` | 2 | Align explicit disabled settings and actual workload absence |
| `redis_runtime_mismatch` | 7 | Configure singleton strategy, security/identity, persistence-off command, shutdown, resources and memory data |
| `unexpected_workload` | 1 | Remove the baseline fault workload |
| `unexpected_image` | 1 | Remove its non-release httpbin image |

Counts are diagnostics, not independent workload totals. Redis/static settings do
not prove mount flags, filesystem ownership or runtime equivalence. The report
does not claim current owner authorization or registry availability.

## Artifacts and reproduction

- [Descriptor](baseline-descriptor.json): exact release/evidence/profile/SRE inputs;
  `approval` is deliberately null.
- [Derived image values](baseline-image-values.json): deterministic output, not a
  second manually maintained publication membership list.
- [Binding report](baseline-binding-report.json): checks, paths/remediation,
  resource identities, source/input/vendored/stream hashes and inspection transform.
- [Observation](baseline-observation.json): outcome/counts and tested wheel hash.
- [Validation](validation.json): 155 installed-wheel tests, one Windows symlink skip,
  package/interface checks; Helm tests executed.
- [Evidence hashes](evidence-hashes.json): exact bytes of these observations.

Install package dependencies and the descriptor-pinned Helm explicitly. Ensure
the two pinned repositories' Git objects are available locally, then run the
`verify` command in [the runbook](../../gitops-handoff.md) with a new output path.
No generation/verification command fetches missing objects or dependencies.

Synthetic compatible charts and fabricated owner reviews remain under tests only.
They establish verifier behavior, not compatibility of this SRE revision. A future
real positive observation must reference reviewed compatible SRE inputs and an
actual owner release decision, preserving this negative observation separately.

No runtime, image pull/build/push/republish, CI dispatch, Kubernetes/Argo/cloud
operation, SRE change, release/tag or issue completion is part of this observation.
