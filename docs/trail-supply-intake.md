# Trail Supply pinned intake and local integration

Related to #19. Current work belongs to Milestone 4. One authorized local runtime
rerun passed as [separately recorded evidence](trail-supply-cleanup-rerun.md). This
does not grant release/deployment approval, GKE/SRE acceptance or issue completion.

The additive [Redis reconciliation](redis-reconciliation.md) now introduces a
separate immutable dependency input and verified scoped owner-decision snapshot.
Historical statements below about pending Redis describe the preserved original
branch/candidate. The new branch computes historical effective predicates; fresh
online admission and runtime/release/deployment decisions remain separate.

## Immutable inputs

Application `trail-supply/v1.0.0` resolves to
`e6a3be1aedebbca3573e7811bda8ceeb7f986c29`. Handoff/source-release metadata is
at `b9f7f5ca943de284cc751441586aa8fb3a47fc99`. Producer evidence is from
CI Build Platform revision `b6ea0d2f85d5bdf6b57144f3185e53038ce53456`.

The authoritative [publication index](https://github.com/DimitryZH/ci-build-platform/blob/b6ea0d2f85d5bdf6b57144f3185e53038ce53456/docs/evidence/issue-3/partial-frontend-adservice/publication-index.json)
has exact-byte SHA-256
`6287fe20a426d25ac04c7b4fe87131a667e748ee45c29887f8b5e2b12336f45d`.
Its publication-set ID is
`trail-supply-1.0.0-set-sha256-af58981a7cc3a0fe3f74a0e2c48eac130f4cf452574221ff9e57a00369a2d0f2`.
The historical directory name `partial-frontend-adservice` does not describe
current membership. Redis is external to the eleven first-party publications.

[Original evidence](evidence/issue-19/producer/publication-index.json) is preserved
as bytes with Git text conversion disabled. Do not reformat it. All 35 linked
original indexes/results/selection plans/full-plan/source-release hashes are
checked. The aggregate index is v2; the pinned original frontend index is v1,
and the other original dispatch indexes are v2. Build results and plans are v1.
Per-component request/build associations, attempts, workflow/tooling revisions,
image identities and source/handoff identities remain separate. No release-wide
producing run is inferred. The original frontend producer profile is retained.

```text
python -m container_platform.intake --repository .
python -m container_platform.intake --repository . --format inventory --inventory-revision INVENTORY_COMMIT_SHA
python -m container_platform.intake --repository . --format candidate --inventory-revision INVENTORY_COMMIT_SHA
```

The adapter reads the required build-contract component set and authoritative
index, then derives inventory/candidate fields. There is no separately maintained
publication list. Runtime topology is a reviewed packaged profile. The adapter
does no network access, registry request, Git fetch or Docker operation.
Replace `INVENTORY_COMMIT_SHA` with the full Container commit that contains the
reviewed inventory and imported evidence. Derivation emits JSON to stdout and
does not write files. Exit 0 for derivation means the derivation succeeded,
not that its pending-dependency candidate is eligible.

V2 validation reads the evidence as regular Git blobs at the candidate's immutable
inventory revision. Working-tree changes cannot replace those blobs. The exact
candidate component/source/build mapping, inventory and intake linkage must match
the derivation; forged status/allowlist changes fail. A new source/publication set
requires a reviewed intake change rather than silently following upstream main.

## Schema and eligibility

[Release schema v2](../schemas/release-v2.schema.json) explicitly supports the new
Trail Supply model and requires intake/dependency metadata. V1 is retained for
Online Shop without changing its historical meaning. Package version `0.1.0`,
application version `1.0.0`, schema version `2`, runtime profile version and the
future Container Platform release version are independent.

Derived diagnostic material lives under `docs/evidence/issue-19/derived`, outside
ordinary `releases/*.json` discovery. It is not an approved or eligible release.
The inventory is reviewable, not implicitly owner-approved. No ineligible
candidate is added to release discovery to manufacture a passing PR gate.

Pinned AML `publicationStatus=pending` remains unchanged. V2 reports
`dependency_publication_pending` and `dependency_equality_unverified` independently
of structural/registry success. Even an independent successful equality observation
cannot rewrite the pinned source status or automatically authorize a release.
A reviewed reconciliation of publication status/evidence is needed before an
eligible candidate can be created; this implementation supplies no override.
Trail Supply rejects `--inspection-only`. No diagnostic execution exception is added.

## Redis contract and predicates

The pinned [source contract](evidence/issue-19/aml/redis.source-v2.json) and
[runtime contract](evidence/issue-19/aml/redis.runtime.json) retain:

- canonical repository `docker.io/dmitryzhuravlev/online-shop-redis-cart`;
- linux/amd64 manifest `sha256:1cf73a2f04808e55a8bd2f5706c2aa0ebb0f71938f93deb7af79f48311cd5cb9`;
- config `sha256:98c6ca8f397f86e469be752c3e7ed5eb8b17f2479840cb69a2e413037038e9f4`;
- upstream Official Image `docker.io/library/redis:7.4.12-alpine3.21`;
- upstream index `sha256:8da19c7399dca900c6822a1cf30f9d2285585e2c4b457ff4095b0f4500054d3f`.

`python -m container_platform.redis_check` reuses the bounded Hub verifier for
canonical/upstream manifest and config integrity, platform and equality. It
downloads no layers, uses no Docker Engine or credentials, and never substitutes
the upstream repository in the candidate. Exit 0 means metadata observation
succeeded; its separate `eligibility` remains false. TLS/network/registry failures
remain explicit. Registry equality does not establish signed publisher provenance,
SDP attestation, layer retention or runtime compatibility.

On 2026-12-26, the read-only request failed with `registry_tls_error`. Availability,
live integrity/platform and equality remain unverified, not disproved. No insecure
TLS fallback, image pull, mirror publication or status update was performed.
Source/Dockerfile/Official Images references and unsigned provenance are recorded
by AML; their presence is not an independent signature verification.

A fresh [consumer verification record](evidence/issue-19/consumer/redis-verification.json)
now confirms point-in-time canonical/upstream manifest/config equality through
explicit verified Schannel capture. The failed Python observation above remains
historical. See the [Redis reconciliation and TLS provisioning proposal](redis-reconciliation-proposal.md)
for owner decisions, exact scope and the unchanged ordinary eligibility blockers.
This record changes neither pinned `publicationStatus=pending` nor the candidate.

## Ephemeral Redis storage equivalence

The reviewed model keeps one serving Redis instance, UID/GID 1000:1000,
read-only root, all capabilities dropped and `no-new-privileges`. It mounts only
`/data` as writable tmpfs with `uid=1000,gid=1000,mode=0700`, `noexec,nosuid,nodev`
and a 256 MiB mount bound. Redis is limited to 0.125 CPU and 256 MiB RAM,
uses `redis-server --save '' --appendonly no`, has a 15-second stop grace and a
bounded Redis PING healthcheck. No host Redis port, shared storage or init/helper
image is introduced. Kubernetes requests have no equivalent local scheduling
reservation and are retained in the source contract, not misrepresented as
Compose guarantees.

AML's CHOWN-only helper establishes ownership on an ephemeral volume. Explicit
tmpfs mount ownership establishes the same writable-directory ownership without
a privileged setup phase. Disabled RDB/AOF means carts are memory-only and lost on
Redis process restart in both models; no diagnostic file persistence is required.
Tmpfs is stricter about storage lifetime, also losing diagnostic files on container
stop/recreation. This meets the portable writable-ephemeral-data requirement;
it does not promise identical volume retention. Tests compare the complete
security/resource/command model. Actual mount ownership/security/resource behavior
still requires inspection during the separately authorized runtime stage.

## Runtime profile and bounded smoke

`aml-trail-supply-compose-v1` uses the existing renderer and runner. Root Compose
and AML source-build Compose are not execution inputs. Every image comes from
the digest-pinned candidate; no application builds or helper images are allowed.
Only frontend publishes `127.0.0.1:8080`. Container DNS/ports follow pinned AML
runtime contracts, including email on 8080 and cart's HTTP/2 listener on 7070.

Assistant/packaging, cloud storage integrations and profilers are disabled.
Application SDK export is explicitly disabled; ordinary JSON stdout continues.
Service identities and `online-shop` telemetry namespace remain unchanged. Source
SHA version and isolated environment are explicit. No telemetry delivery/Collector
acceptance follows from this profile. Application shutdown receives 20 seconds.

Baseline starts ten application services plus Redis, with loadgenerator inactive.
Assertions cover Trail Supply catalog/product/cart add/remove, USD/EUR displayed
totals, synthetic checkout, confirmation/tracking and post-checkout empty cart.
The pinned two-lantern basket is USD 78 plus USD 8.99 shipping: USD 86.99.
AML's rational EUR oracle converts each Money once, giving EUR 76.948252985,
displayed as 76.95; shipping displays 7.95. HTML checks validate displayed totals
only. They do not verify the exact checkout-to-payment RPC amount or replace AML's
RPC/fault-proxy precision evidence. No probe/fault-proxy image is added.

Only after baseline succeeds, loadgenerator starts with USERS=2/RATE=1 for a
30-second target interval inside a 75-second stage budget. The runner observes
identities/states, sends stop with a 20-second grace, and requires successful exit,
zero restarts and no OOM. Failure/interruption enters project-scoped cleanup.
Runtime reports use exact candidate bytes, actual container config/image IDs,
repository digests, source labels and platform. Unsupported Engine identity
representations fail closed; no manifest/config equivalence is guessed.
Bounded log diagnostics retain only severity counts and allowed categories,
never raw messages, customer data, cookies, bodies or credentials.

The initial mechanisms were implemented and tested offline. The
[first local attempt](trail-supply-runtime-attempt.md) passed baseline/load but
returned exit 2 because ordinary cleanup left its stopped profiled loadgenerator;
exact-project recovery removed it. That report remains unchanged. The
[profile-aware cleanup fix and fresh-admission rerun](trail-supply-cleanup-rerun.md)
then passed with exit 0, automatic cleanup and independently verified 0/0/0,
without manual recovery. Legacy cleanup behavior is preserved. Future runtime
still needs authorization and a new bound admission/context/capacity/port check.
The earlier [read-only preflight](local-preflight-follow-up.md) remains historical.
Cleanup must be verified for the unique project's containers/networks/volumes;
image caches remain. Never flush shared Redis or prune unrelated resources.

## Review and release direction

One issue and one Draft PR carry implementation, tests, diagnostic evidence and
documentation. Owner review and standard merge are followed by a completion
comment and manual issue closure. Use `Related to #19`; no automatic closure.
CI Build gate remains closed: no dispatches, publications, rebuilds, cloud/SRE
changes or platform tags/releases. Existing mandatory PR checks remain intact.
Online Shop fixtures and evidence retain their historical limitations, including
12 legacy-ineligibility diagnostics and the uncompleted historical CI live scenario.
