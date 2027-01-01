# Architecture

Current workload: Trail Supply. See [pinned intake, Redis reconciliation and local integration evidence](trail-supply-intake.md). Online Shop v1 fixtures and recorded observations below remain historical with their original limitations.

Container Platform defines the release boundary for independently published workloads. Trail Supply is the current workload, with explicit schema v2 and pinned producer intake. The [Online Shop baseline](baseline.md) remains historical. Offline validation, opt-in registry verification, PR gates and bounded Compose mechanisms are implemented. Scoped Redis reconciliation and one [fresh-admission local Trail Supply rerun](trail-supply-cleanup-rerun.md) passed, including baseline/load, identities and automatic cleanup. The approved GitOps handoff and subsequent SRE dev integration are recorded in the [sanitized summary](sre-dev-integration.md); deployment authorization remains a separate SRE decision.

## Target responsibilities and trust boundaries

| Owner | Responsibility |
|---|---|
| Application Modernization Lab | Application source, Dockerfiles, application changes and instrumentation |
| CI Build Platform | Independent image builds, tests, scanning, publication and source/build metadata |
| Docker Hub | Public image storage and distribution |
| Container Platform | Release composition, immutable references, release policy, integration evidence and container-release review |
| SRE Platform | Environment-specific GitOps, Argo CD, Kubernetes/GKE, rollout, runtime observability and operational decisions |

```mermaid
flowchart LR
    AML[Application Modernization Lab] -->|source and Dockerfiles| CI[CI Build Platform]
    CI -->|publish images| DH[Docker Hub]
    CI -.->|source and build metadata| CP[Container Platform]
    CP -.->|reviewed GitOps handoff| SRE[SRE Platform GitOps]
    SRE -->|Argo CD configuration| GKE[Kubernetes / GKE]
    DH -->|direct image distribution to nodes| GKE
```

Solid image-distribution arrows and the dashed release-control path have different purposes. Container Platform is not a network proxy: Kubernetes pulls directly from Docker Hub. The diagram describes ownership and data/control paths; the integration summary bounds demonstrated behavior. First-party publications use exact inventory-allowlisted repositories in the selected workload namespace, currently `dmitryzhuravlev/trail-supply-*`. Historical v1 retains its `online-shop-*` policy. Namespace alone does not establish ownership: the discovered baseline contains upstream copies and a Redis dependency classified as third-party.

No Container Platform cluster or permanent dev/stage environment is required. The bounded Compose runner consumes published digest references and never builds application images. The authorized Trail Supply baseline/load rerun passed after a profile-aware cleanup fix; the first failed attempt remains archived. Its exact [generated Compose input](evidence/issue-19/runtime/20261227T162335Z/configuration/compose.json) and [hash/binding](evidence/issue-19/runtime/20261227T162335Z/configuration/binding.json) are public evidence. Original AML pending is unchanged; every future execution still requires owner authorization and fresh invocation-bound admission. Secure Delivery Platform uses Artifact Registry and has Astronomy Shop as its future workload; that integration is outside this MVP.

## Decisions and evidence

The [release contract](release-contract.md) is canonical for manifest fields and rules. Structural validation, policy/registry checks, integration evidence, container-release approval, SRE environment authorization, and deployment/runtime evaluation are separate stages. None is implied by the preceding stage alone.

The implemented offline handoff binds the manifest at an immutable Container Git commit, exact SRE inputs and the observed owner decision. SRE delivery selects that approved image set through a separately reviewed GitOps change. Offline equivalence verification does not enforce live deployment or establish current admission. Container Platform PR checks/main protection are separate from those SRE controls; maintainer review remains necessary. Environment authorization and runtime evaluation belong to SRE.

## Existing scaffold and disposition

`services/` currently contains five empty Dockerfiles; this is not a verified service inventory. `scripts/build-all.sh` and `scripts/push-all.sh` are empty. The root `docker-compose.yaml` uses local builds, mutable `dev` tags and `<username>` placeholders. It cannot serve as release integration evidence.

These files remain unchanged in this milestone. Application Dockerfiles and build/publish ownership belong to Application Modernization Lab and CI Build Platform respectively. A later scoped change may retire or relocate obsolete scaffold after confirming consumers. The implemented generated-JSON renderer is already the published-image path; the root scaffold is not used. No service count or runnable baseline is inferred from these files.
