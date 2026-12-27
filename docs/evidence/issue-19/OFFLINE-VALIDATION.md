# Offline implementation validation

Related to #19. This is a local operator record, not runtime acceptance or release
approval. Implementation/evidence revision is `5131007963e51482742499af449b60fb079b97ae` on
`feat/issue-19-trail-supply-integration`, based on verified remote main
`cbbce0b9077ecac4b8c7de8b3bedb8e1bff8d231`.

## Completed checks

- Python 3.13.3: clean installed-wheel/package checks passed. The suite discovers
  114 tests; historical platform regressions and new Trail Supply tests run with
  mocked Docker/HTTP adapters and temporary Git fixtures.
- Wheel built successfully without changing package version `0.1.0`.
- Installed v1/v2 schemas and both profiles match canonical resources. Intake and
  existing module/console interfaces were checked outside the source checkout.
- Historical Online Shop validation retains exit 1 and 12 `legacy_ineligible`
  diagnostics. V1 schema, historical inventory/releases and workflows are unchanged.
- Exact-byte publication-index verification and all 35 linked file hashes pass.
  Deterministic CLI inventory output matches `inventories/trail-supply-v1.json`.
- V2 immutable-Git tests retain negative pending-publication/equality predicates,
  reject forged statuses, and reject Trail Supply inspection-only execution.
- Mocked runtime tests cover baseline without loadgenerator, profile-specific
  semantics, incorrect currency totals, actual identity mismatches, restarts/OOM,
  30-second load timing/termination, interruption cleanup and sanitized diagnostics.
- Docker Compose v2.40.3 static `config --format json` accepted a clearly marked
  model preview. Redis tmpfs ownership/security/limits/command and the load profile
  survived normalization. This was not renderer eligibility success or execution.
- `git diff --check` passed.

The filesystem sandbox blocked temporary hardlinks/Git operations in the first
regression attempt. Those checks passed when rerun with authorized execution
permissions; validation checks were not weakened or skipped to obtain success.

## Remaining blockers

The read-only Redis manifest/config request returned `registry_tls_error`.
Availability, live integrity/platform and mirror equality remain unverified.
Pinned AML `publicationStatus=pending` is unchanged. Equality would not itself
prove full provenance or resolve publication-status policy.

The diagnostic [candidate](derived/candidate.json) is pinned to inventory/evidence
commit `5131007963e51482742499af449b60fb079b97ae`. Its [offline validation](derived/validation.json)
passes structural/intake prerequisites and retains the two negative Redis
eligibility predicates. It is outside ordinary release discovery, and the ordinary
renderer/runner must reject it. No diagnostic execution exception is granted.

No application runtime, load execution, Docker image pull, container mutation,
CI Build dispatch/publication, rebuild, cloud/SRE change or platform release/tag
was performed. Next runtime requires resolved eligibility, accessible local
Linux/amd64 Engine, CPU/RAM/storage/port/resource preflight and separate explicit
authorization. Actual mount behavior and Engine config-ID representation must be
verified, with mismatches failing closed.

## P1 mechanism fixes following revision 7980d1d

The follow-up fixes three runtime mechanism defects without executing the workload:

- Accept Docker Hub `RepoDigests` with or without the explicit `docker.io/` domain.
  Repository, manifest digest, config identity, platform and first-party source
  checks remain exact. Other registries, repositories, digests and mutable tags
  are rejected by regression tests.
- Omit application revision-label extraction for third-party Redis, whose image
  labels can be null. First-party source identity remains mandatory.
- Recheck the stage budget after identity inspections and sleep only for a
  positive remaining interval. Crossing the 30-second target proceeds to bounded
  termination; exceeding the stage deadline returns the timeout report and
  enters project-scoped cleanup.

Validation: all 17 focused Trail Supply tests passed. A fresh wheel was built
and the clean installed-wheel/package checks passed with the full 117-test suite,
including the historical negative baseline and packaged resource/interface checks.
Additional fake-adapter cases cover missing labels, normalized references,
incorrect identities, inspections crossing the interval, stage timeout,
serializable failure reports and interruption/timeout cleanup.
`git diff --check` passed.

Redis eligibility, TLS transport/policy, pinned producer/AML evidence and the
diagnostic candidate were not changed. No Docker, application or load execution
was performed for these fixes. PR #20 remains Draft; issue #19 is not complete.

## Additive Redis reconciliation follow-up

The separately approved [reconciliation implementation](../../redis-reconciliation.md)
adds an immutable AML dependency input and owner-decision snapshot. Earlier
observations above retain their historical meaning. Original pending contracts,
consumer capture/proposal and producer evidence remain unchanged; the preserved
diagnostic candidate still returns the same two Redis failures.

The additive v2 candidate computes historical publication/equality predicates
only after immutable intake verification. Offline eligibility does not claim
current authorization, availability, runtime acceptance or release approval.
Fresh authorization checks are mandatory in the existing online Release check
and future runtime admission. Local default Python GitHub HTTPS fails closed with
`dependency_api_tls` (certificate expired, verify code 10); the separately named
trusted connector observation does not introduce a packaged transport fallback.

Regression tests use fake GitHub/registry/Engine adapters and cover identity,
hash/reference/platform and authority/PR/review/HEAD/merge mismatches, missing or
changed decisions, COMMENTED explicit acceptance, dismissal/withdrawal/ambiguity,
pagination/changed observations, sanitized API failures, invocation replay and
context changes. Installed-wheel checks include the new closed reconciliation
schema and verifier outside the checkout. No live runtime or load was executed.

Final reviewed-wheel validation passed on local Python 3.13: 135 offline tests
(one Windows symlink-privilege skip), packaged v1/v2/reconciliation schemas,
installed verifier, module/console interfaces and profile/no-runtime regressions.
`git diff --cached --check` passed. New-head CI is observed separately after push.

Installed final-wheel follow-up also passed all 15 focused dependency tests,
including an additional frozen-adoption-input regression. Installed intake
generated the new candidate twice with identical bytes from input commit
`5f48e5ae8a599c55b64d066e0da243e77ec5cb6e`; module and console offline reports
match. The [derivation record](reconciliation/derivation.json) confirms exit 0
for the additive candidate, exactly two Redis failures for the preserved old
candidate and twelve legacy failures for Online Shop. A separate
[candidate-bound online attempt](reconciliation/adoption-preflight.json) returned
`dependency_api_tls`, exit 2. No admission or runtime acceptance follows.

## Saved local CA repair and read-only preflight

The owner-authorized single-certificate CA repair and its successful new-process
default-Python TLS/GitHub/Redis observation are now preserved as additive
[sanitized follow-up evidence](reconciliation/follow-up/evidence-hashes.json).
The earlier failures above remain historical. See the
[follow-up report](../../local-preflight-follow-up.md) for intervals and boundaries.
Original AML/producer/consumer inputs, immutable reconciliation and candidate bytes
are unchanged; no policy, transport, package or workflow code changed here.

The repeated Docker preflight reached the local Linux/amd64 Engine and observed
CPU/RAM allocation, existing resources, a free exclusive frontend bind and separate
Engine filesystem/host-storage capacity. `docker system df` timed out after
15 seconds; its usage/reclaimable totals remain unavailable. No resources were
started, stopped, removed or reconfigured.

Checks passed: all four follow-up exact-byte SHA-256 values; strict JSON and
sanitization; owner snapshot/decision/identity bindings; candidate and invocation
context hash linkage; documentation links; preserved offline exit 0 for the
reconciled candidate, exactly two Redis failures for the diagnostic candidate and
twelve legacy failures for Online Shop. All 15 existing focused dependency
regressions passed. New-head CI is observed separately after push. No runtime
acceptance or reusable admission is claimed.

## First authorized local runtime attempt

The later [runtime report](../../trail-supply-runtime-attempt.md) is separate from
the offline/read-only observations above. Tested revision:
`52deb0915ea5e2728ca610063cda589e6438038f`; exact candidate and fresh admission are
recorded in the [runtime evidence manifest](runtime/20261227T155857Z/evidence-hashes.json).
Image pull, baseline without loadgenerator, semantic/currency assertions, actual
identity and state observations, and the bounded 30-second-target load all passed.
Direct scoped Redis metadata confirmed contract settings and actual /data tmpfs
type/size/flags and ownership. No application build/publication was performed.

The automatic finally cleanup left the stopped profiled loadgenerator. The runner
therefore preserved **exit 2**, `cleanup_resources_remaining`; this is not a fully
successful invocation. Recovery with the load profile active removed the exact
remaining project container. Independent final project counts were 0/0/0, and
the original nine stopped Engine containers remained. Original runtime failure,
initial observer limitations and separate recovery are all retained.

Evidence checks passed: strict JSON, exact-byte hashes/sanitization, candidate and
admission binding, baseline/load event ordering and duration interpretation,
zero-restart/no-OOM identity records, Redis filesystem proof, preserved exit 2,
final scoped cleanup and documentation links. Implementation, policy, candidates
and immutable intake inputs are unchanged. A Trail Supply profile-aware cleanup
fix with regressions and a freshly admitted rerun remains proposed follow-up.

## Cleanup fix and successful fresh-admission rerun

The proposed fix was subsequently implemented and pushed as
`11ddbafd3a18eeaef22460aa68e37251a6534a30` before the new runtime run. Trail Supply
finally cleanup now activates the load profile; legacy ordinary down/10-second
grace, project scope, deadlines, remaining-resource checks and primary failure
codes are unchanged. A profile-aware fake reproduced the old failure and now
covers eleven orchestration scenarios. All 27 focused tests and the full 136-test
clean installed-wheel/package checks passed locally (one Windows symlink skip).
Mandatory Python 3.11/3.13 and Release check CI passed at the fix commit.

The [new installed-wheel runtime invocation](../../trail-supply-cleanup-rerun.md)
used a fresh owner/registry/context/attempt admission for the unchanged candidate.
Baseline excluded loadgenerator; bounded load followed successful semantic smoke.
Actual identity, zero-restart/no-OOM observations and load termination passed.
The runner returned **exit 0**, automatic cleanup succeeded, independent project
counts were **0/0/0** and manual recovery was **not performed**.

The [new evidence manifest](runtime/20261227T162335Z/evidence-hashes.json) is
separate from the unchanged first exit-2 report/recovery. Checks passed for strict
JSON, hashes/sanitization, committed implementation/candidate binding, distinct
attempt/project, event ordering/timing, profiled down, identity/state, independent
cleanup, preservation of the prior failure and docs links. This is local runtime
evidence, not issue completion or release/deployment approval. PR remains Draft.

## Final owner-review documentation and configuration archive

The current README, roadmap, architecture and intake introduction now distinguish
the successful local observation from pending release/deployment authorization,
milestone/issue closure and SRE handoff. Historical failures remain as recorded.

The later [exact Compose archive](runtime/20261227T162335Z/configuration/compose.json)
has SHA-256 `cf7ee686a452c342ea9d25a7a291f903bf2fbd1f530c3a80b8f22e8114647857`.
It matched the recovery copy saved before pull of the successful invocation and
the deterministic renderer byte for byte. Sanitization review required no
redaction. Its additive [binding](runtime/20261227T162335Z/configuration/binding.json)
and [separate hashes](runtime/20261227T162335Z/configuration/evidence-hashes.json)
do not rewrite the original runtime binding/report/hash manifest or create a new
admission/runtime observation.

Checks passed: strict JSON; exact artifact/source/renderer and hash bindings;
sanitization; 20 hash-covered evidence records; byte-identical preservation of
existing byte-addressed evidence; unchanged Git content of ordinary historical
text; local documentation links and status/MVP boundaries. Offline results remain
exit 0 for the reconciled candidate, exactly two Redis failures for the diagnostic
candidate, and twelve legacy failures for Online Shop. No implementation, schema,
profile, candidate, inventory, policy or workflow changed; no Docker or runtime
command was run. Current-head mandatory CI is observed separately after push.
