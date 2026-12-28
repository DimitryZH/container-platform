# Fail-closed verifier correction

Related to #21 / Draft PR #22. This observation supersedes neither the historical
blocked observations nor the owner decision/API snapshot. Existing evidence is
unchanged. The implementation base is
`7cbf4b61689d3486e5a53d9e5a6801c2347af373`; the corrected verifier is identified by
the source hashes and wheel hash in `provenance.json`, and by the Git commit
containing this directory. No future/self-referential commit is embedded.

## Corrections

- Reject implicit random/time operations (`randInt`, `ago`, `durationRound`, `shuffle`, private
  key/certificate generation, randomized password hashing and AES encryption),
  in root and vendored Helm templates. Date-formatting helpers with implicit
  current-time fallback for unsupported input types are also rejected, including
  the `date_in_zone` alias. Explicit `toDate`/`unixEpoch` conversion remains
  supported. These static restrictions are intentionally conservative.
- Reject alternative cart URL/HTTP/HTTPS/Kestrel environment configuration,
  including case/prefix variants, and custom cart command/args. The expected
  `ASPNETCORE_HTTP_PORTS=7070` alone cannot prove endpoint compatibility when
  higher-priority listener settings are present. Custom listener configuration
  is unsupported, even if it might be equivalent.

Synthetic negative tests use real Helm rendering of the clearly synthetic chart
for ConfigMap/envFrom overrides, plus rendered-resource tests for direct env and
host arguments. They demonstrate verifier behavior, not SRE runtime acceptance.

## Exact candidate and results

`descriptor.json` is byte-identical to the existing approved descriptor. It binds
the canonical Container release at `03a19a5eb92dd1ea9fc4ba28007ed1c0154bbb24`,
SRE merge `f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4`, the preparation chart,
ordered runtime.yaml then selection.yaml, and generated image values last.
Helm v3.17.3, Kubernetes/API capabilities and profile inputs are unchanged.

- Generate: release PASS, approval verified-as-observed, SRE not evaluated;
  expected exit 1.
- Two independent installed-wheel full verifies with actual Helm: release PASS,
  approval verified-as-observed, SRE PASS, exit 0. Repeated output/report bytes
  agree. Prior approved reports differ only in the corrected verifier-file hash;
  generated images, rendering provenance, bindings and check results agree.
- The original pinned SRE baseline remains blocked, with its complete runtime/
  configuration diagnostic set preserved; the new report is stored separately.
- Full regression and clean installed-wheel/package results are recorded in
  `checks.json`. A skipped Helm test is not counted as rendering evidence.

An initial restricted-sandbox full-suite attempt failed (17 failures, 2 errors)
on output writes and temporary Git fixtures. It is recorded in `checks.json`,
separately from the subsequent full run with temporary-directory access and the
successful clean package-check. No implementation changes were made to bypass
those fixture/environment restrictions. Smoke/runtime tests use mocks; no real
runtime was started.

The new checks do not change release membership, repositories/digests, the eleven
producing associations, original source/handoff, Redis reconciliation, runtime
expectations, approval policy or any SRE file. Rendering only uses isolated
scratch copies, without dependency update/build, hooks, cluster access or plugins.

## Owner decision applicability

Formal owner review [6535975513](https://github.com/DimitryZH/container-platform/pull/22#pullrequestreview-6535975513)
binds reviewed revision `6ae94d581dcd804f39c1f2c7f44cb3287721a4dd`, verifier
`44420428f554215205de926cbb9477e5b4ee1d94`, and the exact release/profile/SRE
candidate. The snapshot remains at `65a6ea773c58958c3c5a3a15d1784eee5086326e`.

This correction changes verifier implementation; byte-equivalence to that reviewed
verifier must no longer be claimed. Its restrictions only reject additional
unsupported inputs. The actual reviewed release, runtime profile, ordered SRE
inputs and rendered output remain identical. The existing decision therefore
continues to evidence historical acceptance of that exact application release
for GitOps review. It does not approve the new verifier implementation. Owner
review of this correction remains required before merge; no new owner decision
or current authorization is inferred from the offline PASS or this work request.
The snapshot is not edited or reissued. Fresh authority/revocation/availability
checks and explicit SRE deployment authorization remain separate later steps.

## Reproduction

Build a wheel from the corrective commit and install it in a clean environment.
Install test dependencies explicitly; use an already installed Helm v3.17.3.
The package does not download Helm or chart dependencies. Local Git objects for
the canonical release, snapshot and SRE revision must already be available.

```text
python -m pip wheel --no-deps --no-build-isolation --wheel-dir build/correction-wheel .
python scripts/check_package.py --repository . --wheel-directory build/correction-wheel
python -I -B -m container_platform.handoff generate --descriptor docs/evidence/issue-21/p2-correction/descriptor.json --container-repository . --output build/correction-generation
python -I -B -m container_platform.handoff verify --descriptor docs/evidence/issue-21/p2-correction/descriptor.json --container-repository . --sre-repository PATH_TO_LOCAL_SRE_GIT --output build/correction-verification
```

Use fresh output directories. `provenance.json` hashes installed/source resources,
descriptor, unchanged original reports and wheel; `evidence-hashes.json` hashes
this observation's artifacts, excluding itself. CI for the resulting commit is
reported separately in the PR/operator handoff, avoiding a self-referential HEAD.
No runtime, GitOps activation, deployment acceptance or platform release/tag is
established. PR #22 remains Draft and issue #21 remains open for owner action.
