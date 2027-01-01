# Container Platform

**v1.0.0 — MVP release candidate.** Container Platform validates independently
published image sets, renders digest-pinned Compose configurations and prepares
an approval-bound, offline-verifiable GitOps handoff. Trail Supply is the current
workload; Online Shop remains a historical negative regression fixture.

See [installation and operations](docs/operations.md),
[v1.0.0 release notes](docs/release-notes/v1.0.0.md) and the
[sanitized SRE dev integration summary](docs/sre-dev-integration.md).
This is a bounded MVP: no production readiness, application telemetry acceptance,
SLO-gated delivery or demonstrated whole-application rollback is claimed.

Platform/package version 1.0.0 is independent of Trail Supply application versions,
contract schema versions and application release manifests. Candidate preparation
does not authorize tagging, publication or deployment.

## Why this platform exists

A microservice workload consists of multiple independently built services. A successful build of each image does not by itself prove that the images form one compatible application release.

The implemented release boundary provides:

- defines which images and immutable digests make up a release;
- validates that the release is complete and follows container-release rules;
- provides a local Compose-based integration harness for the published images;
- hands an approved release to the SRE Platform for GitOps deployment.

## Platform ecosystem

```mermaid
flowchart LR
    AML["Application Modernization Lab\nsource code and Dockerfiles"]
    CI["CI Build Platform\nbuild, test, scan, publish"]
    DH["Docker Hub\nindividual workload images"]
    CP["Container Platform\nrelease contract and validation"]
    SRE["SRE Platform\nGitOps, Argo CD, GKE"]

    AML --> CI
    CI --> DH
    CI -.->|build metadata| CP
    CP -->|approved release handoff| SRE
    DH -->|direct image distribution| SRE
```

The two paths into the SRE Platform have different roles:

- Docker Hub is the data path: Kubernetes nodes pull the exact approved repository/digest set selected by a reviewed workload inventory.
- Container Platform is the release-control path: it identifies the exact image digests that are approved together as one workload release.

The diagram describes target relationships. Offline, opt-in Docker Hub metadata, PR checks and Compose rendering are implemented; the active main-protection ruleset requires the three PR checks. Runtime evidence and approval boundaries are reported separately in the integration summary.

## Responsibilities

| Component | Owns | Does not own |
|---|---|---|
| Application Modernization Lab | Workload source code, Dockerfiles, instrumentation | image distribution or runtime deployment |
| CI Build Platform | per-service build, tests, scans, source/build metadata, Docker Hub publication | release approval or Kubernetes deployment |
| Container Platform | release manifest, release-policy validation, published-image integration checks | application source, image builds, a long-lived environment, or Kubernetes deployment |
| SRE Platform | environment-specific GitOps configuration, rollout, rollback, observability, and runtime operation | rebuilding or retagging the approved release |

## Release lifecycle

1. CI Build Platform builds and publishes individual workload images to Docker Hub.
2. A full release manifest records immutable digests and per-component source/build references under the contract, with explicit legacy gaps and separate third-party dependency rules.
3. Container Platform validates the manifest and the published image references through pull-request checks.
4. A release PR may represent approval only after authorized review and all documented mandatory checks pass; merge alone is not validation. Checks and main protection are configured; release authorization remains a separate decision.
5. A promotion change updates the SRE Platform's GitOps configuration to the exact digests from that release.
6. Argo CD applies the GitOps change, and GKE pulls the same images from Docker Hub.

Container Platform does not sit in the network path between GKE and Docker Hub. It improves the decision and audit path **before** deployment.

## MVP scope

The bounded MVP provides:

- a machine-readable, workload-specific release manifest;
- immutable Docker Hub digest references for all required services;
- deterministic release-policy checks;
- Docker Hub availability verification;
- a Compose-based validation path that uses published images rather than local builds;
- a documented, reviewable handoff to the SRE Platform;
- documented rollback selection semantics; whole-application rollback has not been demonstrated.

The MVP intentionally excludes a new registry, a Kubernetes cluster, a long-lived development or staging environment, and automatic deployment.

## Related projects

- [Application Modernization Lab](https://github.com/DimitryZH/application-modernization-lab)
- [CI Build Platform](https://github.com/DimitryZH/ci-build-platform)
- [SRE Platform](https://github.com/DimitryZH/sre-platform)
- [Docker Hub profile](https://hub.docker.com/u/dmitryzhuravlev)

See the [roadmap](docs/roadmap.md) for implemented scope and deferred work.
The first platform release candidate is **v1.0.0 — MVP**. Tagging and publication
require a separate owner instruction after review and standard merge.

## Release Contract artifacts

- [Architecture](docs/architecture.md)
- [Canonical release contract](docs/release-contract.md)
- [Version 1 JSON Schema — historical Online Shop](schemas/release-v1.schema.json)
- [Version 2 JSON Schema — Trail Supply](schemas/release-v2.schema.json)
- [Pinned Trail Supply intake and current limitations](docs/trail-supply-intake.md)
- [Non-deployable synthetic example](examples/release-v1.example.json)

The existing Dockerfiles and build/push scripts are empty; root Compose contains legacy local-build placeholders. Use the [generated Compose workflow](docs/compose-rendering.md) for the supported profile. The scaffold is not a working release pipeline.

## Baseline candidate

See the [baseline discovery](docs/baseline.md), [profile inventory](inventories/online-shop-sre-dev-v1.json), [candidate](releases/baseline-2026-10-18.json), and [registry observations](releases/baseline-2026-10-18.observations.json). The selected dev profile includes 10 application services, Redis and a load generator. These namespace-published artifacts are third-party upstream copies/dependencies with legacy traceability gaps; this candidate is not approved or deployment-authorized.

Canonical Online Shop source and Dockerfiles are available in [Application Modernization Lab](https://github.com/DimitryZH/application-modernization-lab/blob/9960484b5c7f1568688fa6fc8eb256976d6c18a4/workloads/online-shop/README.md). Its adapted profile confirms the selected image mappings; the pinned SRE configuration remains authoritative for this baseline. Existing images were not built from that canonical path and retain legacy source/build gaps.

## Offline validation

Install with `python -m pip install .` (Python 3.11+ and Git), then run:

```text
python -m container_platform releases/baseline-2026-10-18.json --repository . --format json
```

The committed baseline passes structure and inventory checks but returns exit code **1** with 12 legacy-ineligibility diagnostics. Passing offline rules does not establish approval or deployment authorization. See [installation, checks and output/exit-code semantics](docs/offline-validation.md).

## Optional Docker Hub verification

Add `--registry` to inspect immutable manifest/config bytes and declared platforms after local prerequisites pass. Legacy failures remain visible and keep the baseline unsuccessful. No layers are downloaded, and metadata success grants no approval or deployment authorization. See [transport restrictions, output v2 and limits](docs/registry-verification.md).

## Pull request checks

[GitHub Actions validation](docs/pull-request-validation.md) runs tests/package checks on Python 3.11 and 3.13 and a stable release check. New candidates receive opt-in registry validation; merged release files are immutable. No candidate changes produces an explicit successful result. The historical legacy baseline remains a negative regression fixture. [Main protection](docs/main-protection.md) records read-only observations, owner settings and the PR enforcement checklist; green CI alone does not prove protected merges or grant release approval.

## Compose configuration

[Offline Compose rendering](docs/compose-rendering.md) generates all 12 digest-pinned services from a candidate and the packaged AML profile. Legacy baseline rendering requires explicit `--inspection-only`; its validation remains negative. Static `docker compose config` checks do not establish runtime compatibility or release approval.

## GitOps release handoff

[Offline preparation and Helm verification](docs/gitops-handoff.md) bind the
release, SRE inputs and observed owner decision. The approved handoff is preserved
at Container revision `0621983401fcc0e29561f1745962a3d4b13e15ce`, descriptor
`docs/evidence/issue-21/approved-sre-81240e8/descriptor.json`, targeting SRE
`81240e8262f25d66bd2d69c18e5bf8b37987bd5d`.

The [integration summary](docs/sre-dev-integration.md) distinguishes that approved
candidate from deployed revision and later SRE corrections. Offline approval
verification is an observation, not current environment admission. Historical
reports remain unchanged; generate alone does not establish SRE compatibility.

## Optional runtime smoke

[Bounded runtime smoke](docs/runtime-smoke.md) requires explicit `--execute`, consumes the rendered candidate snapshot and cleans up its unique Compose project. It checks service process state and a synthetic catalog/cart/checkout flow. Inspection-only baseline execution preserves legacy ineligibility. See the recorded live outcome and limitations; runtime success is separate from release approval and deployment authorization.

[Manual hosted smoke](docs/manual-smoke-workflow.md) is registered and has a [successful baseline dispatch](https://github.com/DimitryZH/container-platform/actions/runs/40046455406): 12 exact-image services, readiness, five semantic assertions and verified cleanup. Inspection-only preserved validation exit 1 and 12 legacy failures. Runtime smoke is not a mandatory PR check or release approval; live cancellation recovery remains unverified.
