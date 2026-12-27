# Local CA repair and read-only pre-runtime follow-up

Related to #19 / Draft PR #20. This records the earlier read-only phase; the later
[first authorized runtime attempt](trail-supply-runtime-attempt.md) is separate. Implementation and candidate were observed at
Container revision `1249bc27970aacd44b8358b423926b13927f7881`. No application,
image pull, load, cleanup, publication or Docker reconfiguration was executed.

## Owner-authorized CA maintenance

The owner explicitly authorized backup and removal of exactly one expired
cross-certificate from `Cert:\CurrentUser\CA`:

- Subject: ISRG Root X2; issuer: ISRG Root X1.
- SHA-1 store selector: `151682F5218C0A511C28F4060A73B9CA78CE9A53`.
- Exact DER SHA-256: `8b05b68cc659e5ed0fcb38f2c942fbfd200e6f2ff9f85d63c6994ef5e0b02701`.
- Expired: `2025-09-15T16:00:00Z`.

Before removal, the certificate identity and expiry were checked and its exact DER
was backed up locally; the backup hash matched. Only that user CA entry was
removed. User/machine ROOT X1 entries were still present afterwards. No ROOT,
certificate bundle, verification flag, transport or validation policy changed.

The [maintenance record](evidence/issue-19/reconciliation/follow-up/ca-maintenance.json)
omits the workstation backup path. The DER backup is retained locally under the
ignored `dist/ca-backup` directory; it is not published or a package input. Preserve
that local backup before cleaning build artifacts. Reimporting it would restore
the old state, including its expired-chain risk; no rollback was performed.

## Default-Python TLS and dependency observations

The [TLS/GitHub/Redis record](evidence/issue-19/reconciliation/follow-up/tls-github-redis-preflight.json)
covers `2026-12-27T15:28:30.979587Z` through
`2026-12-27T15:28:47.838208Z`, using unchanged default verified Python TLS and the
existing direct GitHub/registry adapters. A new Python process observed:

| Check | Observation |
|---|---|
| TLS certificate and hostname verification | Passed for `api.github.com`, `auth.docker.io`, `registry-1.docker.io`; TLS 1.3 |
| Offline candidate validation | `offline_rules_passed`, exit 0 |
| Scoped owner authorization | Fresh matching bounded GitHub observations; no observed withdrawal/replacement/dismissal; exact bindings passed |
| Redis metadata | Canonical and upstream manifest/config available; exact-byte integrity, linux/amd64 and equality passed |
| Overall read-only preflight | Exit 0; no runtime admission or release approval |

The separately saved [GitHub observation](evidence/issue-19/reconciliation/follow-up/github-owner-observation.json)
is sanitized consumer evidence, not a signed GitHub attestation or proof against
later withdrawal. Candidate bytes were bound to SHA-256
`9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05`.

The registry helper's preserved standalone output still displays original
`publicationStatus=pending`, `eligibility=false` and legacy standalone remaining
items. These are not the reconciled candidate's effective policy result: the
separate offline intake validates its historical publication/equality scope.
The helper's metadata exit 0 confirms only the metadata predicates. No original
contract/status, provenance claim or candidate was rewritten to make it pass.

## Read-only Docker preflight

The [Docker record](evidence/issue-19/reconciliation/follow-up/docker-preflight.json)
keeps the initial command interval and later filesystem/host observations at their
own timestamps. It is not an atomic or reusable runtime admission.

| Area | Observation |
|---|---|
| Context/transport | `desktop-linux`, local named pipe; Engine access succeeded |
| Engine/platform | Docker 28.5.1, Linux x86_64/amd64; Compose 2.40.3-desktop.1 |
| Allocated CPU/RAM | 12 CPU; 12,244,434,944 bytes RAM (about 11.4 GiB) |
| Existing containers | 9 stopped, zero running; no resources modified |
| Prior smoke resources | Zero `cp-smoke-*` containers, networks or volumes observed |
| Frontend port | Exclusive bind to `127.0.0.1:8080` succeeded; no Docker binding observed; socket released |
| Engine filesystem | Read-only statfs through the running dockerd process root: 1,081,101,176,832 bytes total; 959,637,835,776 bytes available |
| Host storage | Existing Docker data VHD found on C:; 58,206,203,904 bytes free in the later host observation |

`docker system df` exceeded its 15-second read-only deadline. Disk usage and
reclaimable totals were therefore not obtained, and no retry/prune/cleanup was
performed. Filesystem capacity was measured separately through procfs in the
already-running Docker Desktop WSL distribution, without entering a container or
starting a distribution/Engine. The legacy DataFolder setting pointed to an absent
directory; an existing data VHD was found in the standard local WSL folder.
Mounted-VHD attachment was not independently proven. Virtual free blocks and host
free space are separate observations and neither is a storage reservation.

No workload capacity threshold was invented: CPU/RAM allocation and the absence
of running containers do not establish peak workload demand or runtime acceptance.
The disk-usage timeout remains a diagnostic warning for the next preflight.
Actual image/config identity, tmpfs ownership/security, resource enforcement,
restart/OOM state, baseline/load behavior and cleanup still require the separately
authorized runtime stage. Docker cache identities were not accepted as runtime
identity proof and no images were pulled.

## Evidence and next boundary

[SHA-256 manifest](evidence/issue-19/reconciliation/follow-up/evidence-hashes.json)
covers the four sanitized follow-up records. Personal backup paths, raw Engine ID,
unrelated resource names, credentials and response bodies from token requests are
not published. Engine identity is represented by SHA-256. These observations are
additive diagnostic materials; original producer/AML evidence, old failed records,
the immutable owner snapshot/reconciliation inputs and all candidates are unchanged.

Local CA repair passed its observation, but the next actual runtime attempt still
requires explicit owner authorization and a new invocation-bound GitHub/registry
admission, Engine/context/capacity/port checks and project-scoped cleanup readiness.
Changes in inputs/context or interruption require fresh checks. Saved preflight
JSON cannot authorize another invocation or guarantee future availability.
Issue #19 remains open and PR #20 remains Draft. No merge or release/tag is included.
