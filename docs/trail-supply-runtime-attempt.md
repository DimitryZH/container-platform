# First local Trail Supply runtime attempt

This is the preserved first-attempt record. The subsequent
[profile-aware cleanup fix](trail-supply-cleanup-fix.md) is separate; the failure
and recovery below retain their original meaning.
The later [successful rerun](trail-supply-cleanup-rerun.md) verifies the fix without
rewriting this first attempt's exit 2 or recovery.

Related to #19 / Draft PR #20. The owner authorized image pull, one local baseline
without loadgenerator, a 30-second target load stage and exact-project cleanup.
The tested implementation was `52deb0915ea5e2728ca610063cda589e6438038f`.
No application rebuild, publication, policy/transport change, release/tag, cloud/SRE
change, merge or issue closure was performed.

## Bound invocation

- Candidate: `trail-supply-1.0.0-reconciled-1edc5da9dbbbbcb7d612034dcf4ed214`.
- Candidate SHA-256: `9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05`.
- Profile: `aml-trail-supply-compose-v1`; ordinary validation, no inspection exception.
- Project: `cp-smoke-c8eb3b813ce34b98b0686e5c8a463a80`.
- Invocation: `2026-12-27T15:58:57Z` through `2026-12-27T16:00:51Z`.
- Fresh owner authorization observed at `2026-12-27T15:59:22.326468Z`; receipt
  bound candidate/input/context/project/attempt. Registry metadata and final
  Engine/Compose context recheck passed before the first pull.

The current checkout runner, profiles and schemas were compared with the tested
Git revision. The exact candidate came from that immutable Git object. The existing
runner performed validation, rendering, admission, pull, startup, baseline, load,
bounded diagnostics and finally cleanup. An audit-only Docker adapter recorded
safe operation names/results without changing commands, transport or deadlines.
Recovery state was saved locally before pull. It is not published as an executable
attachment. No archived consumer capture attachment was executed.

## Successful observations

The [unchanged runner report](evidence/issue-19/runtime/20261227T155857Z/runtime-report.json)
and [operation events](evidence/issue-19/runtime/20261227T155857Z/execution-events.json)
show passing render, prerequisites, fresh admission, pull, startup, readiness,
semantic smoke and load stages.

Baseline `up` selected eleven services and excluded loadgenerator. Assertions
passed for Trail Supply catalog/product, USD cart, removal/re-add, expected
currency displays and checkout/confirmation flow. HTML totals remain display
evidence; they do not prove the exact checkout-to-payment RPC amount.

Loadgenerator was started only after baseline smoke passed, with USERS=2/RATE=1.
The runner's monotonic target was 30 seconds within its 75-second load deadline;
the audited interval between load `up` completion and stop invocation was
32.142891 seconds because identity inspections have overhead. This is not claimed
as exactly 30 seconds of wall time. Successful termination was checked before
the final identity/state observations.

Actual repository digests/config IDs/platform matched pinned inputs; first-party
source labels passed. Final baseline and load records show zero restarts and no
OOM. The bounded sanitized diagnostic sample contained zero counted
ERROR/FATAL/WARN entries; this is not an assertion about every possible log.

Independent scoped Redis observations confirm configured user `1000:1000`,
read-only root, 256 MiB memory, 0.125 CPU, ALL capabilities dropped,
no-new-privileges and a 15-second stop timeout. Direct container-user `stat` of
`/data` returned `1000:1000:700`. Direct statfs and the `/proc/mounts` entry
confirmed tmpfs, 256 MiB and rw/noexec/nosuid/nodev. Only metadata was read; no
helper image, root override or data write was introduced.

Docker inspect exposed `HostConfig.Tmpfs` but an empty `Mounts` array. The
[initial observer result](evidence/issue-19/runtime/20261227T155857Z/redis-runtime-inspection.initial.json)
is retained, including its false tmpfs check based only on that array. The
[supplemented assessment](evidence/issue-19/runtime/20261227T155857Z/redis-runtime-inspection.json)
uses separately recorded [actual filesystem evidence](evidence/issue-19/runtime/20261227T155857Z/redis-data-filesystem.json).
The contract was not relaxed and the original observation was not erased.

## P1: automatic cleanup incomplete

**The invocation did not pass end to end.** The runner correctly retained
`runtimeOutcome=success`, but returned **exit 2** with
`cleanup.outcome=failed`, reason `cleanup_resources_remaining`.

The finally call at [smoke.py](../src/container_platform/smoke.py) uses ordinary
`compose down --volumes --remove-orphans` without activating the Trail Supply
`load` profile. On the tested Compose version, the stopped, successful
loadgenerator remained. Repeating the same ordinary down in scoped recovery
also left that container. This is a cleanup mechanism defect, not a Redis
eligibility failure or a reason to weaken the remaining-resource check.

The remaining container's exact project/service labels were checked: it was only
this invocation's loadgenerator, exited with code 0. A separately recorded
[recovery with the load profile active](evidence/issue-19/runtime/20261227T155857Z/scoped-cleanup-recovery.json)
then removed it. The [final independent check](evidence/issue-19/runtime/20261227T155857Z/final-cleanup-verification.json)
at `2026-12-27T16:02:55Z` confirmed **0 containers, 0 networks, 0 volumes** for the
exact project. The Engine again had the original nine stopped containers and
zero running containers. No foreign resources or cached images were deleted.

Recovery success does not rewrite the runner's failed cleanup or promote its
exit code to zero. Automatic cleanup acceptance remains blocked. Proposed next
implementation scope: activate the load profile in Trail Supply finally cleanup,
preserve historical profile behavior, add profile-aware cleanup regression tests
for success/failure/interruption, then perform another freshly admitted run.
No runner fix or second runtime invocation is included in this evidence update.

## Evidence and acceptance boundary

[Evidence SHA-256 manifest](evidence/issue-19/runtime/20261227T155857Z/evidence-hashes.json)
covers the binding, original runner report, audit events, both Redis observer
records, direct filesystem proof, scoped recovery, final resource verification
and [explicit partial-acceptance summary](evidence/issue-19/runtime/20261227T155857Z/summary.json).
Credentials, customer/session/payment payloads, raw logs and personal paths are
not published. Original source/handoff/publication inputs, candidates and
historical negative results are unchanged.

This supplies one point-in-time baseline/load/identity/security observation and
successful scoped recovery. It supplies neither complete automatic runner
acceptance nor release/deployment approval, full provenance or telemetry/SDP
acceptance. The saved admission cannot be reused. PR #20 remains Draft and
issue #19 remains open.
