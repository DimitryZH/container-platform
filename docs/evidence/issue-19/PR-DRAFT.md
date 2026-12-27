# feat(trail-supply): integrate pinned publication set and bounded smoke

Draft PR: [#20](https://github.com/DimitryZH/container-platform/pull/20). Owner review and merge remain separate actions.

## Summary

Add explicit release schema v2 and pinned Trail Supply publication intake while
preserving historical Online Shop v1 behavior. Implement offline-tested Compose
and bounded smoke adaptations; Redis eligibility and runtime acceptance remain
blocked and visible.

Related to #19

## Changes made

- Preserve original producer/AML bytes, verify exact hashes, supported metadata
  versions, membership and per-component producing associations, and derive the
  inventory/candidate with authoritative-index linkage.
- Reuse validator, registry verifier, renderer and runner. Keep exact repository
  allowlists and reject Trail Supply inspection-only execution.
- Add Redis contract security/resource settings and ephemeral tmpfs ownership,
  baseline without loadgenerator, profile-specific shopping/currency assertions,
  separate 30-second load stage, actual identity/state observations, bounded
  sanitized diagnostics and scoped cleanup.
- Update current-facing documentation and roadmap: Trail Supply is current,
  Online Shop evidence remains historical, issue #19 is Milestone 4, GitOps is
  Milestone 5, and the first planned platform release is v1.0.0 — MVP after
  Milestones 5–6 criteria.

## Validation performed

- Python 3.13 clean installed-wheel/package checks passed, including offline
  regression tests and installed schema/profile/module/console verification.
- Historical baseline still reports 12 legacy-ineligibility diagnostics.
- Exact-byte intake graph verification and deterministic inventory comparison
  passed. Static Docker Compose configuration normalization passed.
- Read-only Redis registry observation failed with `registry_tls_error` and was
  retained as a blocker. No insecure TLS fallback or image pull was performed.
- `git diff --check` passed. See `OFFLINE-VALIDATION.md` for scope and limitations.

## Risks and limitations

Pinned Redis publication remains pending; live availability/equality is unverified.
No ordinary candidate is added to release discovery and no diagnostic execution
exception is introduced. Displayed HTML totals do not prove the exact payment RPC
amount. Runtime identity representations and mount/security behavior need actual
acceptance after eligibility/preflight/authorization are resolved. No runtime,
load execution, CI Build dispatch/publication, rebuild, cloud/SRE change or platform
release/tag is included. This PR must remain Draft pending owner review and the
documented follow-up work; it does not complete issue #19.

Owner performs review and standard merge. After the actual PR number is known,
use merge title `Merge PR #<actual number>: integrate trail supply acceptance`.
Completion comment and manual issue closure remain separate owner workflow steps.
