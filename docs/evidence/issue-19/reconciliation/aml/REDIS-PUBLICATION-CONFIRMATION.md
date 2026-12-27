# Redis publication confirmation proposal v1

Related to [#39](https://github.com/DimitryZH/application-modernization-lab/issues/39).
The [machine-readable addendum](../redis.publication-confirmation-v1.json) proposes
accepting the identified consumer record as sufficient evidence for scoped
canonical publication and canonical/upstream equality confirmation. **Owner review
is required; authorization is incomplete.** No authorizing owner decision or completed
owner approval exists in this proposal. A passing offline check means that the
proposal is complete and bound to its inputs, not that publication is authorized.

The proposed decision accepts only the selected Redis 7.4.12 `linux/amd64`
manifest/config metadata observation. Both repositories returned matching
exact-byte hashes; descriptor sizes, media types and platform were checked over
certificate- and hostname-verified Schannel TLS. The manifest was 2,288 bytes and
config 5,533 bytes. Observation interval:
`2026-12-27T02:23:15.069+00:00` through `2026-12-27T02:23:16.830+00:00`.
If the owner rejects that scope, their review must identify the concrete unresolved
requirement and retain publication as unresolved.

## Immutable inputs and preserved identities

The JSON binds original AML handoff `b9f7f5ca943de284cc751441586aa8fb3a47fc99`,
source `e6a3be1aedebbca3573e7811bda8ceeb7f986c29`, tag `trail-supply/v1.0.0`,
source/runtime contract paths and exact-byte hashes. Original contracts and
`publicationStatus=pending` remain unchanged. Redis is external to the original
eleven-component publication set; its index and per-component producing
associations are unchanged. Original upstream index, source and provenance
references remain in the original source contract; the capture did not reverify
those references, the tag or multi-platform index.

Consumer repository: `https://github.com/DimitryZH/container-platform`.
All three archived inputs come strictly from storage revision
`6f7b4c6c665e70413cff4fbd882ab70671cc9745`; paths and exact hashes are in the JSON.
Verification implementation revision `5e16029e4c55eb0e04926dbd7f236a4f55bec7c9`
identifies the implementation and its contract snapshots, not evidence storage.
The [offline fixtures](../validation/publication/fixtures/) preserve exact bytes
for audit and tests. The capture procedure is a text attachment: never import or
execute it. Fixtures are not newly collected evidence or registry responses.

## Decision boundaries

| Area | Scope and remaining requirement |
| --- | --- |
| Publication/equality | Point-in-time manifest/config observation only. No original publishing actor/time, full layer availability, current registry state or future retention established. Consumer must apply an explicit reviewed freshness rule; no deadline or perpetual availability is asserted. |
| Provenance | Original declared Docker Official Images trust basis retained. Unsigned BuildKit provenance is not a verified publisher signature. No provenance payload, signature or publisher identity verification follows. |
| Runtime/telemetry | No Redis/cart, full application or telemetry acceptance follows. |
| SDP | Approved-registry intake/equality after transfer, producer authentication, required-attestor signing, occurrence/signature readback and admission remain separate requirements. |
| Container | Separate reviewed intake/reconciliation required. No candidate mutation, eligibility override, release approval or automatic unblocking/completion of Container issue #19. |
| Python TLS | Schannel capture does not repair default Python transport. Managed CA remediation and unchanged default-transport verification remain separate work. |

## Owner review and downstream handoff

1. Owner reviews the exact proposed addendum, pinned inputs, rationale and limits.
   Record an explicit acceptance of the scoped decision, or a concrete unresolved
   requirement, in a retrievable ordinary PR comment or formal PR review.
   An ordinary PR comment supports the solo-maintainer workflow; self-Approve is
   not required. The decision must contain explicit acceptance of scoped
   publication/equality confirmation, the full reviewed HEAD commit SHA, paths
   and exact-byte SHA-256 hashes of both the addendum and explanatory document,
   rationale and limitations. Verify the actual decision author and repository
   owner authority. Retain normal required PR checks.
2. After actual review and normal merge, downstream verifies the PR is merged,
   decision comment/review URL and ID resolve to this PR, and no subsequent
   discussion or review withdraws or replaces the decision. Reject withdrawn,
   superseded or dismissed decisions. Verify both declared hashes against raw
   committed bytes at the full reviewed HEAD and immutable merged revision, and
   verify the merge belongs to this PR. Changed addendum or document bytes require
   a renewed decision. Merge and green checks do not mean scoped acceptance.
3. Record the decision channel, comment/review URL/ID, actual author and authority
   evidence, reviewed full HEAD, full merged AML commit, addendum
   path and exact-byte SHA-256 in a **separate downstream intake record after
   merge**. Also pin the explanatory document path/hash and original consumer
   evidence references. Retrieve committed blobs without newline conversion and
   hash raw bytes, not reserialized JSON. This external record avoids self-commit
   SHA references and circular dependencies. The addendum intentionally remains
   a proposal artifact; actual authority is checked externally.
4. Container consumes that tuple as an additional dependency input alongside
   original application source/handoff and consumer evidence. Reject missing,
   rejected, unresolved, stale or mismatched review/identity/hash/reference data.
   Never substitute the addendum revision for source/handoff or producing
   associations, resolve it from moving `main`, or add a mutable `published` or
   `verified` bypass. Container reconciliation requires its own reviewed change.

## Offline validation

From repository root, Python 3.10+ and local Git history/tag are required:

```text
python -B workloads/trail-supply/validation/publication/confirmation.py
python -B workloads/trail-supply/validation/publication/test_confirmation.py
python -B workloads/trail-supply/validation/verify_baseline.py
git diff --check
```

The closed v1 validator rejects unknown/missing fields, wrong types, malformed or
duplicate-key JSON, altered identities/hashes/immutable references, altered fixture
bytes and fabricated status promotion. It checks original committed contracts,
tag, consumer interval and equality bindings. It never evaluates live GitHub owner
authority or freshness, executes capture code, contacts a network or grants
eligibility. No rebuild, image push/republish/pull, runtime, workflow dispatch,
cloud/SRE, trust-store or Container repository change is part of this work.
