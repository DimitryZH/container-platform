# Successful profile-aware cleanup rerun

Related to #19 / Draft PR #20. The owner authorized the minimal cleanup fix,
offline/package checks, commit/push and a subsequent fresh-admission local smoke.
The fix was committed and pushed as
`11ddbafd3a18eeaef22460aa68e37251a6534a30` before this runtime invocation.

The existing runner now activates the reviewed load profile only for Trail Supply
finally cleanup. [Fix rationale and regressions](trail-supply-cleanup-fix.md) describe
the unchanged legacy behavior and fail-closed cleanup verification. The previous
[exit-2 attempt and scoped recovery](trail-supply-runtime-attempt.md) are historical
evidence and remain unmodified.

## Verification before runtime

The old implementation failed the profile-aware regression. After the fix,
27 focused smoke/transport tests passed, including eleven Trail Supply scenarios
and explicit legacy cleanup command assertions. Clean installed-wheel/package
checks passed the full 136-test offline suite on local Python 3.13 (one Windows
symlink-privilege skip), schemas/profiles/interfaces and historical baseline.
All mandatory Python 3.11/3.13 package and Release check jobs passed for the fix
commit in [CI run 52137089087](https://github.com/DimitryZH/container-platform/actions/runs/52137089087).

A separate installed-wheel venv ran this invocation. Before execution, its modules
were compared with the committed Git revision and its schemas/profiles with the
clean checkout. No working-tree implementation or archived capture attachment was
executed. An audit-only adapter recorded operation names/results without changing
commands, transport, deadlines or return values. Local recovery state was retained
before pull; it was not used to perform recovery.

## Fresh bound invocation and result

| Field | Observation |
|---|---|
| Tested implementation | `11ddbafd3a18eeaef22460aa68e37251a6534a30` |
| Candidate | `trail-supply-1.0.0-reconciled-1edc5da9dbbbbcb7d612034dcf4ed214` |
| Candidate SHA-256 | `9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05` |
| Profile | `aml-trail-supply-compose-v1`; ordinary eligibility, no inspection exception |
| Project | `cp-smoke-0cb93240b70d46f28718d037b40bb536` |
| Invocation interval | `2026-12-27T16:23:35.612183Z` to `2026-12-27T16:25:23.815987Z` |
| Fresh scoped owner observation | `2026-12-27T16:24:00.120480Z` |
| Runtime outcome / exit | **success / 0** |
| Automatic cleanup | **success** |
| Independent project resources | **0 containers / 0 networks / 0 volumes** |
| Manual recovery | **not performed** |

Fresh GitHub owner-decision verification, Redis canonical/upstream manifest/config
metadata checks and final Engine/Compose context recheck passed within this new
invocation before pull. Its attempt ID, project and context hash differ from the
first run; no previous receipt was reused.

The [runner report](evidence/issue-19/runtime/20261227T162335Z/runtime-report.json)
records passing render, prerequisites, admission, pull, startup, readiness, smoke
and load. [Audited events](evidence/issue-19/runtime/20261227T162335Z/execution-events.json)
show eleven-service baseline startup without loadgenerator, followed by separate
loadgenerator startup only after baseline passed.

Catalog/product, USD cart/removal, expected currency displays and checkout/
confirmation assertions passed. Actual repository/config/platform/source identity
checks passed; final baseline/load observations had zero restarts and no OOM.
Load used USERS=2/RATE=1 and a 30-second monotonic target in the 75-second stage
budget. Up completion to stop command was 31.274017 seconds including identity
inspection overhead; exactly 30 seconds of wall time is not claimed. Load stopped
successfully with exit 0 before cleanup. HTML totals still do not prove the exact
checkout-to-payment RPC amount.

Finally cleanup issued `down --volumes --remove-orphans --timeout 20` with the
`load` profile active, returned 0 and passed the runner's remaining-resource check.
The [independent post-run verification](evidence/issue-19/runtime/20261227T162335Z/cleanup-verification.json)
also found 0/0/0 and explicitly records `recoveryPerformed=false`. The Engine had
the original nine stopped containers and zero running containers afterwards.
Cached images remain. No unrelated resources or images were pruned.

## Evidence and remaining boundary

The exact [generated Compose input](evidence/issue-19/runtime/20261227T162335Z/configuration/compose.json)
is now archived as an additive configuration record. Its SHA-256 is
`cf7ee686a452c342ea9d25a7a291f903bf2fbd1f530c3a80b8f22e8114647857`.
The [configuration binding](evidence/issue-19/runtime/20261227T162335Z/configuration/binding.json)
records its exact match with the local recovery copy saved before pull and the
deterministic renderer, tested revision, candidate, profile and runtime project.
No redaction was needed after sanitization review, so executed input bytes were
preserved. It is rendered input, not normalized Docker Compose config output;
the project and private working directory were selected by explicit CLI arguments.
The later archive is not another runtime observation or an admission credential.
[Separate configuration hashes](evidence/issue-19/runtime/20261227T162335Z/configuration/evidence-hashes.json)
leave the original runtime binding/report/hash manifest unchanged.

[SHA-256 manifest](evidence/issue-19/runtime/20261227T162335Z/evidence-hashes.json)
covers the installed-implementation binding, original successful runner report,
audit events, independent cleanup verification and
[summary](evidence/issue-19/runtime/20261227T162335Z/summary.json).
Credentials, raw application logs, customer/payment/session payloads and personal
paths are not published. Original failed-cleanup evidence is preserved, not
rewritten or promoted to success.

The P1 automatic-cleanup defect is resolved for this tested invocation, with
offline success/failure/interruption coverage and unchanged legacy command behavior.
This is one successful local acceptance observation, not a release/deployment
approval, full provenance assertion, telemetry/SDP acceptance or future admission.
The earlier independent Redis tmpfs/security proof remains a separate first-run
observation; Redis settings and immutable dependency inputs were not changed by
the cleanup fix. Historical Online Shop runtime was not executed by this task.
Any future runtime still requires authorization and a new bound admission.
PR #20 remains Draft, issue #19 remains open, and no merge or release/tag occurred.
