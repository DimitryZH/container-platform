# Additive Redis dependency reconciliation

Related to #19; Draft PR #20 remains in Milestone 4. This document records the
approved implementation scope following the immutable [original proposal](redis-reconciliation-proposal.md).
The original proposal, AML pending contracts and producer evidence are unchanged.

## Immutable inputs and authority

The additional AML dependency input is merge revision
`6187b9473b148a275d715d4e0966216a13ebff09` from
[AML PR #40](https://github.com/DimitryZH/application-modernization-lab/pull/40).
It does not replace application source `e6a3be1aedebbca3573e7811bda8ceeb7f986c29`,
handoff `b9f7f5ca943de284cc751441586aa8fb3a47fc99`, the authoritative publication
set, or any of the eleven first-party producing associations.

The imported [proposal JSON](evidence/issue-19/reconciliation/aml/redis.publication-confirmation-v1.json)
and [explanatory document](evidence/issue-19/reconciliation/aml/REDIS-PUBLICATION-CONFIRMATION.md)
retain their exact bytes, including `proposed`/`incomplete`. Their SHA-256 values
are respectively `80aba81c54908ddea2c4168f7f844da6fcc4385c91781af006d7f24addb03378`
and `de930da0378c69a1b3967e24e8576aebc9e03a3095316b3a6aa7903de7f0c2c8`.

Effective scoped authority comes separately from
[owner review #6519129574](https://github.com/DimitryZH/application-modernization-lab/pull/40#pullrequestreview-6519129574),
at reviewed HEAD `a24245820a7632f17fbab9787238629137ed34c1`.
`COMMENTED` contains explicit acceptance, rationale and limitations. The verifier
pins the exact decision body, stable owner/author ID 146372946, PR membership,
reviewed HEAD, merge parents and identical reviewed/merged document hashes.
Neither merging nor green checks supplies this authority. Any changed decision
text or another owner review requires a new scoped review; no language classifier
or mutable acceptance flag interprets it automatically.

The [owner-decision snapshot](evidence/issue-19/reconciliation/owner-decision.json)
contains sanitized decision-bearing API projections from two matching reads.
The closed [reconciliation record](evidence/issue-19/reconciliation/reconciliation.json)
binds all imported inputs by exact-byte hash, including the consumer record at
`6f7b4c6c665e70413cff4fbd882ab70671cc9745`. The archived capture attachment is
hashed as data and is never imported, compiled or executed. A snapshot is reviewed
consumer evidence, not a cryptographically signed GitHub attestation.

## Candidate and validator behavior

Release schema v2 has two disjoint Redis branches. The historical branch retains
`publicationStatus`/`equality`; the additive branch has `configDigest` plus an
immutable reconciliation reference. Both fields cannot coexist. Intake derives
the additive candidate from pinned Git inputs and validates the full producer
graph as before. Its identity hashes immutable inventory/intake/dependency inputs;
runtime attempt IDs and timestamps never enter that identity.

The reconciled branch resolves only `dependency_publication_pending` and
`dependency_equality_unverified`, after all immutable bindings and scoped authority
checks pass. Original pending is still displayed as pending; effective publication
and equality are historical confirmation as observed at snapshot time. Canonical
repository, manifest/config, linux/amd64, exact allowlists, source references,
membership and every first-party producing association remain mandatory.
Registry equality is not publisher identity or full provenance. Signing, verified
publisher attestations and downstream SDP ingestion remain separate later-platform
requirements; this change supplies no substitute attestation.

The installed intake derived
[`trail-supply-1.0.0-reconciled-1edc5da9dbbbbcb7d612034dcf4ed214`](../releases/trail-supply-redis-reconciled-v2.json)
from Container input commit `5f48e5ae8a599c55b64d066e0da243e77ec5cb6e`.
Exact candidate SHA-256 is
`9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05`.
The [installed derivation/validation record](evidence/issue-19/reconciliation/derivation.json)
records repeated identical CLI bytes, module/console equality and all three
positive/historical-negative outcomes. Offline result is `offline_rules_passed`,
exit 0. It is a candidate, not an approved platform release or runtime authority.

```text
python -m container_platform.intake --repository . --format candidate --inventory-revision 5f48e5ae8a599c55b64d066e0da243e77ec5cb6e --reconcile
```

The old diagnostic candidate still has exactly two Redis failures; the historical
Online Shop baseline still has twelve `legacy_ineligible` results. No historical
candidate or inventory was rewritten. The additive candidate is selected by the
ordinary new-release discovery mechanism and receives the existing mandatory
Release check, including fresh dependency authorization and registry verification.

## Event-bound freshness and admission

`issue-19-event-bound-v1` separates three observations:

| Observation | Offline meaning | Required fresh operation |
|---|---|---|
| Historical publication/equality | Exact identities, consumer hashes and the recorded observation interval; no assertion of current retention | Reconcile only the accepted historical predicates |
| Owner authorization | Authorization **as observed at snapshot time**, not a current decision | Recheck at adoption, each online Release check and each future runtime attempt |
| Registry availability | Historical record proves availability only during its own interval | Verify canonical/upstream manifest/config integrity, equality and linux/amd64 in the same runtime admission |

There is no age TTL: historical immutable equality does not become different
because a day passes, while a decision may be withdrawn immediately. Offline
validation uses captured timestamps only for chronology and bounded observation
consistency; it uses neither network nor current time. Online checks capture UTC
start/end and use monotonic operational deadlines. The 90-second GitHub budget is
an execution bound, not permission to reuse a receipt for 90 seconds.

The GitHub preflight uses default verified Python HTTPS, exact repository/API
endpoints, no redirects or proxy/credential helpers, at most 60 GETs, 2 MiB per
response and five numbered pages per collection. Full pages require another
request even if a next-link is absent. External/malformed next-links, API errors,
rate limits, incomplete collections, changed observations and unconfirmed authority
fail closed with diagnostic codes. Two complete decision-bearing observations must
match. Subsequent/edited owner comments, additional owner reviews and dismissal
events require renewed review. API checks cannot establish deleted/off-platform
decisions, atomic consistency or absence of revocation after the last GET.

`GITHUB_TOKEN` is optional and read only into request headers; CI supplies its
existing read-only job token. It is never written into reports, URLs or evidence.
Cross-repository public metadata must be accessible; an API permission/rate failure
blocks the check. No new gate exemption or CI dispatch is introduced.

An invocation-local, single-use admission binds exact candidate bytes, immutable
input references, context and random attempt ID. Saved JSON is a report, never an
admission credential. Failed consumption invalidates the receipt. Runtime admission
checks fresh GitHub authority and the unchanged registry verifier, then rechecks
Engine/Compose context immediately before pull. Changed inputs/context or an
interruption requires a new invocation and fresh checks. No receipt authorizes
another invocation or guarantees against later withdrawal.

Explicit adoption checking is available without Docker:

```text
python -m container_platform.dependency CANDIDATE --repository .
```

## TLS and acceptance boundaries

Initial adoption evidence was independently collected through the explicitly
trusted GitHub connector (`github-connector-verified-https`), with two matching
complete reads. The original [local Python result](evidence/issue-19/reconciliation/local-online-check.json)
and [candidate-bound attempt](evidence/issue-19/reconciliation/adoption-preflight.json)
failed closed with `dependency_api_tls`, verify code 10, certificate expired.
Those historical records and the immutable candidate inputs remain unchanged.

The owner subsequently authorized backup and removal of only expired intermediate
`151682F5218C0A511C28F4060A73B9CA78CE9A53` from `CurrentUser\CA`.
The [sanitized maintenance record](evidence/issue-19/reconciliation/follow-up/ca-maintenance.json)
records the exact DER SHA-256 and verified local backup. ROOT stores and transport
were unchanged. A new Python process then passed default verified TLS for GitHub,
Docker Hub auth and registry, fresh scoped owner checking, and canonical/upstream
Redis manifest/config integrity, linux/amd64 and equality verification.

See the [local follow-up and Docker preflight](local-preflight-follow-up.md) for
sanitized evidence, observation intervals and remaining boundaries. Local TLS was
working in that observation; no certificate bundle, fallback, package or CI trust
change was introduced. Ubuntu CI remains independent of workstation provisioning.
The new observations are diagnostic follow-up, not candidate inputs or reusable
runtime admission. Adoption CLI validates and binds one frozen candidate snapshot.

Offline eligibility, current online admission, actual runtime acceptance, owner
release approval and deployment authorization are separate decisions. The first
[local runtime attempt](trail-supply-runtime-attempt.md) retains its exit 2 and
cleanup recovery. A subsequent [profile-aware cleanup fix and fresh-admission
rerun](trail-supply-cleanup-rerun.md) passed baseline/load/identity checks and
automatic cleanup with independent 0/0/0 resource verification and no recovery.
This confirms one successful local invocation; it supplies no release/deployment
approval or reusable admission. Immutable dependency inputs and candidate remain
unchanged. Issue #19 remains open; PR #20 remains Draft. GitOps stays Milestone 5;
platform v1.0.0 MVP remains after Milestones 5–6, without an interim tag.
