# Roadmap

## Roadmap principle

Container Platform is a narrow release-management layer for independently published container workloads. Trail Supply is the current workload; Online Shop remains a historical baseline and regression fixture. It turns independently published OCI images into a reviewed, immutable, and reusable release definition without taking ownership of source code, CI execution, registry hosting, or Kubernetes runtime operation.

The implementation sequence follows the release path: define the release contract first, establish a real baseline from the existing Docker Hub images, make the contract executable through validation, prove that the published images work together, and then hand approved releases to the SRE Platform through GitOps.

The platform must remain focused on image-release composition and validation. It must not become a second CI system, a replacement container registry, a generic deployment platform, or a second SRE environment.

---

## Current release status

**v1.0.0 — bounded MVP candidate**, tracked by
[issue #24](https://github.com/DimitryZH/container-platform/issues/24).
Issues #19 and #21 are closed following owner review. Local Compose integration,
approved offline GitOps handoff and subsequent SRE dev integration are recorded
with separate scopes in the [integration summary](sre-dev-integration.md).
Milestones below retain the implementation sequence; historical observations are
not expanded by the later acceptance. Milestone 6 candidate packaging and docs
require owner review; no tag or publication is authorized by this document.

---

## Milestone 1 — Release Contract

**Goal:** Define the platform's responsibilities and the version-one Online Shop release contract before adding automation.

### Scope

- replace the legacy README with the Container Platform purpose, boundaries, and ecosystem relationship;
- document the producer, distribution, release-control, and runtime responsibilities;
- define the release-manifest schema and required metadata;
- define service inventory and allowlist ownership and rules; establish the verified inventory in Milestone 2;
- define the promotion and rollback semantics at a repository level;
- define MVP non-goals and trust boundaries.

Artifacts: [architecture](architecture.md), [canonical contract](release-contract.md), [v1 schema](../schemas/release-v1.schema.json), and [non-deployable example](../examples/release-v1.example.json). Offline validation and opt-in registry metadata verification are implemented; PR checks and main protection are configured; bounded integration evidence is recorded separately, while release approval and SRE handoff remain separate decisions.

### Target outcome

A reader can distinguish a successful image build from an approved multi-service release, and can identify which platform owns each decision.

---

## Milestone 2 — Baseline Release Inventory

**Goal:** Capture the existing Online Shop images as the first reproducible release candidate.

### Scope

- inventory the required Online Shop services in Docker Hub;
- resolve and record the immutable digest of each required image;
- record the available source revision and CI build references;
- create the first release candidate from the existing published image set; compatibility requires later integration checks;
- document any image or metadata gaps instead of inventing provenance.

### Target outcome

The repository contains one real, fully enumerated Online Shop release candidate based on published images rather than placeholder tags.

Baseline artifacts proposed for review: [discovery and limitations](baseline.md), [profile inventory](../inventories/online-shop-sre-dev-v1.json), and [digest-pinned candidate](../releases/baseline-2026-10-18.json). Registry availability and structural consistency do not establish compatibility or approval.

---

## Milestone 3 — Executable Release Validation

**Goal:** Turn the release contract into deterministic policy checks.

The [offline CLI](offline-validation.md) implements strict JSON/schema checks, immutable local inventory evaluation and traceability eligibility with automated tests. [Opt-in Docker Hub metadata verification](registry-verification.md) adds bounded manifest/config integrity and platform checks. PR workflows and bounded integration evidence are now available; milestone closure remains a separate owner decision.

### Scope

- implement a local validation CLI and unit tests;
- validate manifest structure, required services, and duplicate or missing entries;
- enforce exact first-party allowlist entries under `dmitryzhuravlev/online-shop-*` and a separate third-party dependency allowlist;
- prohibit mutable image selection such as `latest` and require immutable digest references;
- validate source and CI metadata where it is required by the contract;
- verify that each referenced manifest digest resolves in Docker Hub, checking manifest/config integrity and target-platform metadata without downloading layers;
- expose clear, fail-closed error messages.

### Target outcome

Invalid, incomplete, mutable, or unavailable releases cannot be presented as valid candidates.

---

## Milestone 4 — Pull Request Gates & Integration Validation

**Goal:** Make release validation repeatable and prove that the published images compose into an application.

[Pull request checks](pull-request-validation.md) provide tests/package and new-candidate validation. [Offline Compose rendering](compose-rendering.md) provides deterministic configuration from digest-pinned candidates. The [opt-in bounded runtime runner](runtime-smoke.md) has local and hosted evidence for a selected demo flow. [Main protection](main-protection.md) is confirmed active with the three required checks and owner-confirmed Required labels on PR #18. Pending-check blocking remains unobserved; neither green CI nor Draft blocking proves that behavior.

The [manual hosted workflow](manual-smoke-workflow.md) is registered; [run 40046455406](https://github.com/DimitryZH/container-platform/actions/runs/40046455406) passed all 12 exact-image services, readiness, five semantic assertions and verified cleanup. Inspection-only retained validation exit 1 and 12 legacy failures. Live cancellation recovery remains unverified. Runtime smoke is optional, and this evidence does not close the milestone or grant release approval.

Current Trail Supply acceptance reuses these capabilities and adds explicit schema v2, immutable producer intake, reviewed inventory/profile and separate baseline/load stages. Offline mechanisms alone do not establish runtime acceptance. A subsequent authorized local rerun passed baseline/load and automatic project-scoped cleanup; [recorded evidence and exact Compose configuration](trail-supply-cleanup-rerun.md) retain the tested revision and limitations. Subsequent owner acceptance is recorded above; these historical observations retain their original scope. Historical Online Shop observations below retain their original scope; they do not complete the historical CI Build live scenario.

### Scope

- add GitHub Actions checks for release-manifest pull requests;
- run static validation and registry-resolution checks in CI;
- add a Compose definition that consumes published images only and never builds from local source;
- render and validate the Compose configuration from a selected release manifest;
- add a bounded integration smoke test when the full baseline can be run reliably in an ephemeral runner;
- document local validation commands for contributors and operators.

### Target outcome

Merge is protected by repeatable release checks, and the approved image set can be validated as a coherent local application without rebuilding it.

---

## Milestone 5 — GitOps Release Handoff

**Status: implemented and owner accepted under issue #21.** The immutable
approved descriptor targets SRE `81240e8262f25d66bd2d69c18e5bf8b37987bd5d`;
see [integration scope and revision distinctions](sre-dev-integration.md).
Deployment authorization remains SRE-owned and separate from offline verification.

**Goal:** Connect an approved Container Platform release to SRE Platform deployment without bypassing GitOps review.

### Scope

- define a stable reference from SRE GitOps configuration to an immutable Container Platform release;
- implement a release-to-SRE rendering or promotion helper;
- create a reviewable promotion pull request that updates SRE image digests as one release;
- validate that SRE deployment values match the selected release manifest;
- document environment selection, promotion, and rollback to an earlier approved release;
- keep deployment authorization and Argo CD synchronization in the SRE Platform.

### Target outcome

SRE Platform can promote a named, approved release through a reviewed Git change, while GKE continues to pull the same images directly from Docker Hub.

---

## Milestone 6 — MVP Release & Operational Documentation

**Goal:** Package the validated release-control path as a reproducible MVP.

### Scope

- align README, architecture, release contract, and runbook with implemented behavior;
- document normal release creation, validation failure, promotion, and rollback paths;
- verify public links, examples, and Docker Hub references;
- capture validation evidence that is safe to publish;
- prepare release notes and tag criteria for a separate operator decision.

### Target outcome

The repository tells one accurate end-to-end story: independently built images become a validated container release, which is then promoted into the SRE Platform through GitOps.

---

## Completion criteria

The MVP is complete when it can demonstrate that:

1. every required service in the reviewed current workload inventory is represented by an immutable Docker Hub digest;
2. a release manifest records the image set and available build/source identity;
3. executable checks reject incomplete, mutable, malformed, or unavailable releases;
4. the published image set can be rendered and validated through Docker Compose without local builds;
5. an approved release can be selected for SRE deployment through a reviewable GitOps change;
6. the SRE deployment image digests can be verified against the selected release manifest;
7. rollback selects a prior approved release without rebuilding or retagging images;
8. CI Build, Container Platform, and SRE Platform retain separate and understandable responsibilities.

## Platform release candidate

The first release candidate is **v1.0.0 — MVP**, independently versioned from
Trail Supply, schemas and application manifests. See [release notes](release-notes/v1.0.0.md)
and the [manual release procedure](operations.md). Owner review and standard merge
precede a separate instruction to tag/publish. Completion comment and manual issue
closure follow publication. No automatic closing references are used.

Rollback selection in the criteria above is a documented model, not a demonstrated
whole-application recovery capability. Production readiness, application telemetry
acceptance and SLO-gated delivery remain outside this release's acceptance.

## Deferred after MVP

- automatic release creation from CI Build Platform;
- automatic promotion or rollback;
- cross-registry import into Artifact Registry;
- image signing and attestation verification beyond metadata references supplied by CI;
- a dedicated API, database, or long-running control-plane service;
- a permanent Container Platform development, staging, or Kubernetes environment.
