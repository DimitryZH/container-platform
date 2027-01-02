# Bounded SLO preparation contract

This unreleased extension supports SRE PR #45's merged candidate
`6b3e15dede750dd77a07e15678a91f05d0c33bf8`. It authorizes neither activation nor
deployment. Container Platform v1.0.0/tag, its assets, canonical application
release, image identities and historical evidence remain unchanged.

The existing two chart paths retain their behavior. The additional path
`preparation/trail-supply-slo/charts/platform` uses the unchanged application
runtime profile plus mandatory `slo` bindings in handoffVersion 1. Old descriptors
are unchanged; old verifiers intentionally reject this additive variant.

## Contract and verification scope

The packaged `trail-supply-slo-dev-v1.json` policy is an exact, bounded review
contract derived from the merged SRE inputs. It is not a generic Kubernetes,
PromQL equivalence or arbitrary-chart verifier. Its ID and exact-byte hash are
required in the descriptor; caller-supplied hashes cannot redefine its semantics.
Changing a query, lifecycle, route, delivery artifact or dependency requires an
explicit policy/owner review. No second list of images/digests is introduced.

Verification retains the existing strict schema, regular Git tree/blob checks,
size limits, traversal/symlink/submodule rejection, vendored archive inspection,
lexical/function guard, pinned Helm version, hermetic rendering, image mapping,
effective-values/runtime checks and approval authority/withdrawal checks.

The new variant additionally checks:

- Exact selected chart/Application path and unchanged ordered runtime then
  selection values. Container tooling appends generated images exactly once.
- The preparation-only Application's two sources, destination, reviewed source
  refs, annotations and absence of hidden overrides/automated activation. These
  frozen review refs are observations, not immutable native deployment sources.
- Selected-subtree hashing with no active-chart fallback, including the actual
  vendored dependency bytes. The reviewed dependency archive hash is also fixed
  by policy, so changing a benign archive and rehashing the descriptor fails.
- Real Helm-rendered Rollout routing/steps, stable/canary Services, TraefikService
  and AnalysisTemplate objects. The exact 35-resource inventory rejects extra
  routes, analysis, hooks and workloads. Existing Pod checks remain in force.
- Real Traefik 10/50 WRR wiring, one stable/one canary, matching selectors, owner
  checkpoint, distinct revision arguments and independent canary/global gates.
- Exact Prometheus endpoint, queries, unknown fallback, freshness/sample guards,
  six-minute initial delay, count=10, inconclusiveLimit=9, three consecutive
  successes and zero failure/error tolerance. Unknown cannot promote; the actual
  pinned controller lifecycle regression belongs to SRE PR #45 and is not rerun
  or claimed as live controller acceptance here.
- Seven separately hash-bound SRE delivery artifacts: AppProject, cache overlay,
  ServiceMonitor, KSM label overlay, RBAC, recording rules and IngressRoute. These
  exact reviewed bytes protect leaf attribution, parent exclusion and wiring
  outside the Helm chart. Known rules YAML aliases are admitted only by exact
  reviewed-byte identity; strict chart/application YAML parsing is not relaxed.

Generate checks descriptor/policy compatibility and derives images using the
existing canonical release tooling; SRE stays not-evaluated until verify reads
the pinned local repository and renders it. Reports include policy/module hashes,
SLO binding fingerprint, artifact refs and unchanged rendering provenance.

The policy's source SHA records its derivation. A later candidate with identical
policy semantics can still have a different chart/revision hash; that changes the
SLO approval binding. Mutating a chart and recomputing its descriptor hash cannot
bypass the rendered routing/analysis checks. No byte-hash observation is a proof
of arbitrary-template determinism.

## Approval and remaining boundaries

The descriptor has approval=null. Existing release approval is not transferred.
For this variant, the existing formal review/snapshot contract is necessary but
not sufficient: the review must additionally contain these exact standalone lines:

```text
I accept this exact SLO configuration binding for GitOps review only.
SLO configuration binding SHA-256: <fingerprint>
```

The fingerprint is SHA-256 of canonical JSON containing exactly descriptor
release, profile, target, sre, renderer and slo fields. It excludes approval to
avoid self-reference, and binds chart/values/Application hashes, candidate SHA,
policy and all delivery artifact refs. An old release-only review, a different
candidate, merge, CI or a runtime PASS cannot supply this acceptance.

After implementation review, the owner must explicitly accept the new SRE/SLO
configuration binding and reaffirm the unchanged exact application release for
GitOps review, using the existing one-JSON-block formal review format on the
reviewed Container PR HEAD. The new SLO lines supplement that format rather than
changing historical snapshots. Authority, exact body/commit, complete relevant
collections and dismissal/withdrawal/supersession still need API-backed evidence.
No review or approval snapshot is created by this PR.

After a separate owner decision, snapshot -> committed snapshot revision/hash ->
approved descriptor must use sequential commits to avoid self-reference. The
current blocked descriptor/report and historical evidence must remain preserved.

After Container review/merge, SRE separately updates delivery tooling/pins and
materializes native Application sources at the same full SHA, preserving exact
weight-only ignore rules and image values. The current SRE review tool still
reports the old contract blocker; this task does not edit SRE implementation.

Live selector/EndpointSlice/hash attribution, actual 10/50 distribution, scraper
freshness, capacity, controller transitions, abort/recovery and environment
authorization remain separate gates. Recording rules do not establish installed
burn alerts or notification delivery. Static offline PASS grants no deployment,
sync, traffic, image or cloud/runtime authorization.

See [descriptor and configuration evidence](evidence/slo-contract/sre-6b3e15d/README.md).
