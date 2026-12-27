# Redis reconciliation and TLS provisioning proposal

Related to #19 and Draft [PR #20](https://github.com/DimitryZH/container-platform/pull/20).
This is a proposal for owner review. It changes no eligibility rule, candidate
status, runtime exception or supported production transport.

## Fresh consumer observation

The only earlier saved record was the [failed Python TLS observation](evidence/issue-19/redis-registry-observation.json).
It is preserved. The successful observation below was captured from new requests,
not reconstructed from discussion or a previous successful result.

- [Consumer Redis verification record](evidence/issue-19/consumer/redis-verification.json)
- [Exact capture procedure, retained as an audit text attachment](evidence/issue-19/consumer/capture-source.py.txt)
- Record SHA-256: `ccc05caa55242ec2f940e88d61b50c95c2ee6ff93a3514c34b54c000fa279de4`
- Recorder SHA-256: `b9d992be1631621ac89c217432835b415852a74eee69ac9312a51baffb0c2df0`
- Observation interval: `2026-12-27T02:23:15.069+00:00` through
  `2026-12-27T02:23:16.830+00:00`.
- Verification implementation: `5e16029e4c55eb0e04926dbd7f236a4f55bec7c9`.

The exact platform-manifest references checked were:

```text
docker.io/dmitryzhuravlev/online-shop-redis-cart@sha256:1cf73a2f04808e55a8bd2f5706c2aa0ebb0f71938f93deb7af79f48311cd5cb9
docker.io/library/redis@sha256:1cf73a2f04808e55a8bd2f5706c2aa0ebb0f71938f93deb7af79f48311cd5cb9
```

Both repositories returned the pinned OCI manifest (2,288 bytes) and its config
(5,533 bytes), whose exact-byte SHA-256 is
`98c6ca8f397f86e469be752c3e7ed5eb8b17f2479840cb69a2e413037038e9f4`.
The existing verifier checked hashes, descriptor sizes, media types and config
platform `linux/amd64`. Matching manifest bytes bind the same config/layer
descriptors; matching config bytes independently confirm the config identity.
No JSON reserialization was used for hash checks. Image layers were not fetched.

| Predicate | Observation | Decision boundary |
|---|---|---|
| Canonical mirror availability | Manifest and config available | Point-in-time metadata, not layer/future availability |
| Upstream availability | Manifest and config available | No tag or multi-platform index resolution |
| Integrity and platform | Pinned raw-byte hashes, sizes, media types and linux/amd64 passed | No runtime compatibility or publisher authorization |
| Mirror/upstream equality | Same verified manifest/config SHA-256 in both repositories | Not a signature or complete provenance verification |
| Source/provenance | Original AML references retained | This capture did not verify source files, attestation payloads or signatures |
| Ordinary Container eligibility | Remains negative | No source-status reconciliation or candidate/policy change |

Transport was explicitly Windows curl 8.23.0 / Schannel with certificate and
hostname verification against unchanged native Windows trust. Curl config files,
proxies and CA override variables were excluded. The existing Hub client retains
its endpoint/challenge checks, config-only redirect allowlist, credential stripping
on origin changes, byte/hash/platform checks and request/time budgets. Ten HTTPS
exchanges were observed, including anonymous bearer challenges and two permitted
config CDN redirects. Tokens stayed in memory/stdin and were never saved.

The capture has 10-second I/O limits, 45-second component and 180-second registry
run budgets, 24/256 component/run exchanges, 2 MiB manifest and 1 MiB config
limits, and at most two config redirect hops. Child-process timeout includes a
two-second termination allowance. Scheduling/DNS behavior is subject to the host.
The record contains no raw config/environment, headers, tokens or signed URLs.
The text attachment is not packaged, imported by the release CLI, selected as a
fallback, or invoked by CI. It preserves exactly how this observation was made.

## Recommended Redis decision

Accept this record as consumer evidence of **point-in-time manifest/config
availability, integrity, linux/amd64 and mirror equality**. Do not treat it as a
release-eligibility override.

Pinned AML `redis.source-v2.json` at handoff
`b9f7f5ca943de284cc751441586aa8fb3a47fc99` still says
`publicationStatus=pending`. That is the authoritative declared status at the
selected revision. It is not a claim that a later registry GET must fail, and a
successful GET does not retroactively turn the declaration into `published`.
Publication approval, equality and publisher provenance must remain separate.

Recommended owner sequence:

1. **Container maintainer:** review this exact record, recorder hash, pinned inputs,
   observation scope and retention/freshness limits. Record acceptance of the
   consumer observation without changing the diagnostic candidate.
2. **AML owner:** add an authoritative Redis publication confirmation/addendum at
   a new immutable AML revision. Reference the original source/runtime contracts,
   exact canonical repository/manifest/config/platform and this consumer record
   at its immutable Container commit/path/hash. Explicitly distinguish completed
   publication/equality from outstanding provenance/SDP/runtime requirements.
   An additive owner-authored confirmation is recommended before clearing the
   publication-status gate; Container should not infer the owner's status solely
   from availability. If the owner keeps `pending`, document the specific reason
   and retain the blocker. No republishing is needed merely to obtain new evidence.
3. **Container maintainer, after review:** propose a separate explicit dependency
   intake/reconciliation change that consumes the immutable AML addendum and
   consumer record. It must verify exact references, hashes, successful equality,
   provenance scope, authorizing review and the supported freshness rule. Tests
   must reject mismatches, missing/failed records and unresolved declarations.
   Derive a new reviewable candidate only after those checks are implemented and
   satisfied. Do not provide a mutable `published`/`verified` flag bypass.

This does require authoritative AML owner clarification/addition, but not editing
the original pinned contract or producer evidence in place. It is not necessary
to change application source SHA `e6a3be1aedebbca3573e7811bda8ceeb7f986c29`,
the original producer handoff association, eleven-component publication set, or
its per-component producing runs. A future Redis-only addendum must be referenced
as a separate dependency input, not substituted for those original identities or
resolved from moving AML main.

No steps in that decision sequence are implemented or approved by this proposal.

## Container predicates that remain mandatory

The current candidate still fails with `dependency_publication_pending` and
`dependency_equality_unverified`. The second code describes the candidate's
unchanged dependency metadata; it does not invalidate this new external consumer
observation. Current derivation deliberately requires the pinned dependency
fields. Manually flipping a candidate field would fail `intake_mismatch`.

Ordinary validation must continue to require strict parsing/schema/purpose;
immutable inventory resolution; exact membership, repository/class/platform
allowlists; authoritative intake byte hashes and per-component source/build
associations; valid third-party upstream references; and explicitly reconciled
Redis publication/equality predicates. Opt-in registry checks still verify
availability/integrity/kind/platform with bounded verified TLS. Release discovery
immutability/identity rules and mandatory PR checks remain unchanged.

Passing those predicates is distinct from inventory approval, integration
acceptance, container-release owner approval and environment deployment approval.
The diagnostic candidate remains outside `releases/*.json`. Trail Supply has no
inspection-only exception. No runtime/image pull/load is authorized here.

The existing Container contract does not require a verified publisher signature
or SDP attestation as a new hidden offline predicate. AML's recorded unsigned
BuildKit provenance is not a verified signature. SDP separately owns approved
registry intake/equality after any transfer, producer authentication,
digest-bound signing/required attestor and occurrence/signature readback, and
admission/deployment authorization. SRE owns its reviewed GitOps/environment and
runtime acceptance. Neither this observation nor Container merge supplies those
later-platform decisions.

## Recommended supported TLS path: repair CA provisioning

Retain the existing Python/OpenSSL default verified transport. The workstation
owner should repair the approved Windows/Python CA provisioning/chain inputs
through the normal managed process, then demonstrate that unmodified
`ssl.create_default_context()` validates `auth.docker.io` and
`registry-1.docker.io`. This is an owner action, not a repository workaround or an
instruction to delete certificates indiscriminately. No system trust store was
changed for this proposal.

The [saved historical TLS diagnostics](registry-tls-diagnostics-2026-10-19.md)
identify an expired ISRG Root X2 cross-certificate issued by ISRG Root X1.
Schannel success demonstrates a working native verified path for this capture;
it does not demonstrate that the production Python transport is repaired.
Browser/Docker login and clock rollback are not the remedy for this trust-chain
failure. No certificate-verification flags, ad hoc CA filtering, insecure options,
new transport fallback or CA environment override are proposed for the package.

Python's [documented default certificate loading](https://docs.python.org/3.13/library/ssl.html#ssl.SSLContext.load_default_certs)
uses Windows CA/ROOT stores and default paths. Curl's [native Schannel trust](https://curl.se/docs/sslcerts.html)
uses Windows trust and certificate/hostname verification. These are different
chain-building implementations; one succeeding does not prove the other does.

| Area | Consequence of the recommendation |
|---|---|
| Local validation/run preparation | After owner CA remediation, run default Python TLS preflight and the unchanged bounded Redis verifier; save a new result. Runtime still needs resolved eligibility, local preflight and separate authorization. |
| Package | No new dependency, backend, CA bundle, transport option or package version change. Offline/mocked package tests remain network-free. |
| CI | Keep current Ubuntu Python/default trust behavior and mandatory jobs. No Windows/curl dependency, workflow edit or dispatch is required. Green tests do not prove workstation TLS or current Redis eligibility; live new-candidate registry checks retain their existing fail-closed semantics. |

This capture is an explicit one-off trusted observation permitted for diagnosis.
It is not the recommended production transport selection and is never used as an
automatic fallback after Python failure. Any future backend change would require
separate agreement and security/interoperability tests.

## Recorded CI and follow-up boundary

At implementation HEAD `5e16029e4c55eb0e04926dbd7f236a4f55bec7c9`,
[run 52043405631](https://github.com/DimitryZH/container-platform/actions/runs/52043405631)
completed successfully for `Tests and package (Python 3.11)`,
`Tests and package (Python 3.13)` and `Release check`.
Checks for a later evidence/documentation commit must be observed separately.
PR #20 remains Draft. No merge, issue closure, image pull, runtime/load,
publication, cloud or SRE operation is part of this change.

Checks for this evidence/documentation change passed: strict JSON parsing;
record/recorder/input hashes; exact repository/manifest/config references;
UTC interval and request-budget consistency; verification/sanitization fields;
capture-source syntax; relative document links; and the existing eleven-component
producer intake. The unchanged diagnostic candidate still passes all prerequisite
stages and returns exactly `dependency_publication_pending` and
`dependency_equality_unverified`, exit 1. `git diff --check` passed. Packaged code,
schemas, profiles and workflows are unchanged; the prior P1/full package suite
and the recorded CI jobs are not claimed as new runtime or TLS-policy acceptance.
