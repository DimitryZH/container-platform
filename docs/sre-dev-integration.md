# Completed SRE dev integration — sanitized summary

This summarizes the authorized 2026-12-31 dev observations from private SRE
operator records. Those records are intentionally not public links or release
attachments. No credentials, session values, infrastructure addresses, resource
identifiers or raw runtime logs are reproduced here. This is a historical summary,
not a rerun or current environment admission.

## Revision and approval boundaries

| Record | Immutable revision and meaning |
| --- | --- |
| Approved Container handoff | `0621983401fcc0e29561f1745962a3d4b13e15ce`, `docs/evidence/issue-21/approved-sre-81240e8/descriptor.json` |
| Approved SRE candidate | `81240e8262f25d66bd2d69c18e5bf8b37987bd5d`, exactly the descriptor target |
| Deployed SRE revision observed during smoke | `bf39bbaf1ec655114c755fcd3056c13af193f5bb`, recorded in both Application source pins and synchronized revisions |

The [approved descriptor at the accepted Container revision](https://github.com/DimitryZH/container-platform/blob/0621983401fcc0e29561f1745962a3d4b13e15ce/docs/evidence/issue-21/approved-sre-81240e8/descriptor.json)
and its [original approval observation](evidence/issue-21/approved-sre-81240e8/README.md)
remain unchanged. They preserve release/image identities, profile, verifier and
approval pins. The approved candidate is not relabeled as the deployed revision.
The [SRE candidate commit](https://github.com/DimitryZH/sre-platform/commit/81240e8262f25d66bd2d69c18e5bf8b37987bd5d)
and [delivery commit](https://github.com/DimitryZH/sre-platform/commit/bf39bbaf1ec655114c755fcd3056c13af193f5bb)
are independently addressable.
The frontend probe-handler correction is part of the approved SRE candidate
(PR #40); delivery binding was merged separately in PR #41. Later SRE corrections
were persisted through [PR #42](https://github.com/DimitryZH/sre-platform/pull/42),
merge `ac2c133b0a1cf1051a103c4676d4dc88fd8de9fb` (scoped DNS policy), and
[PR #43](https://github.com/DimitryZH/sre-platform/pull/43), merge
`13d87ad01675d8c102d09d68424387c7db8bfc3e` (controller RBAC/cache discovery).
These are separate SRE changes, not new Container handoff approvals or evidence
that those later repository revisions were deployed as the smoke's source pins.
Runtime support corrections and their persistence do not retroactively expand
the original Container approval.

## Application smoke and session isolation

The bounded smoke passed storefront, two product pages and currency requests.
Two independent cookie jars exercised cart persistence and isolation across
mutation and empty-cart operations. Each session completed one simulated checkout
and its own cart reset without clearing the other session's cart. Captured requests
returned HTTP 200. These were simulated application operations, not real payment
or email delivery acceptance. Initial readiness alone was not used as proof of
functional acceptance.

## Recovery observations and stop conditions

One frontend replacement recovered in approximately 18.41 seconds and preserved
both test carts. One Redis replacement shut down normally after SIGTERM within
the configured grace period. Its observed old-exit to replacement-Ready interval
was approximately 13 seconds, not a measured end-user outage SLA.

Frontend readiness/liveness timeouts occurred while Redis was unavailable. The
first recovery report correctly stopped before further functional requests;
post-Redis reconnect, cart loss and checkout were still unverified at that point.
A subsequent read-only review found no recurring probe timeout after restoration,
but two later redacted frontend application-failure diagnostics required a further
stop. Their exact cause was not proven; they must not be attributed to Redis.

After separate owner acceptance of the known dev startup diagnostics (probable
background metadata lookup failures, exact exception unproven), bounded functional
completion passed. Original session IDs were retained and both old test carts were
empty after Redis replacement, consistent with this ephemeral Redis configuration.
Two fresh sessions then demonstrated isolated carts and one simulated checkout each.
This does not prove persistence or inspect every Redis key.

The final functional observation recorded 11 ready application pods, ready service
endpoints, healthy Application/Rollout state, no unexpected restarts, observed OOM
terminations or new warning events, and unchanged pod identities/images/configuration
during that final check. Earlier stopped reports remain valid historical evidence;
the final pass does not rewrite them.

## Material limits

This demonstrates bounded dev functionality and component replacement recovery.
It does not demonstrate whole-application rollback, HA, sustained load, memory-growth
behavior, production readiness, application telemetry acceptance or SLO-gated
delivery. Known startup diagnostics remain a dev limitation. Redis cart loss is
expected for this configuration and is not a durability guarantee. Infrastructure
and controller readiness are not application observability acceptance.

No integration rerun, image build/retag, deployment, cloud operation or environment
cleanup is part of Container v1.0.0 candidate preparation. The running environment,
cost ownership and cleanup remain separate SRE work.
