# Template lexical guard correction

Related to #21 / Draft PR #22. Implementation base:
`21b66e85c7e54bde6766897cd46f4da889ce3574`. Historical reports, approval records,
runtime profile and canonical inputs remain unchanged. This directory is a new
observation; source/wheel hashes identify the implementation without a future or
self-referential commit binding. Its enclosing Git commit identifies this revision.

## Guard and limits

The former `{{.*?}}` action regex stopped at quoted delimiters. A lexical scanner
now recognizes double-quoted strings and Go escapes, raw backtick strings,
standalone Go-template comments, trim markers and balanced action parentheses.
Only a closing delimiter outside strings/comments ends an action. Forbidden
functions are checked against unquoted identifier tokens, in root and expanded
vendored templates. The existing forbidden function set is preserved.

Unfinished strings/comments/actions, invalid escapes, unbalanced parentheses,
invalid UTF-8 and unsupported syntax fail closed as
`sre_template_lexical_invalid`. Forbidden tokens produce
`sre_template_unsupported`. Both checks precede any Helm subprocess. Rune
literals, inline comments and Unicode identifiers are intentionally unsupported.
Identifier checks remain conservative for matching field/variable names.
Deterministic strings/comments may contain forbidden function names as text.

The scanner does not interpret pipelines, type-check operands, validate control
flow or prove arbitrary charts deterministic. Helm validates the full grammar;
the finite function guard is tied to the pinned Helm/profile and reviewed inputs.
It is not a general execution sandbox. Two matching renders only establish repeat
observations, not a proof of determinism.

## Regression and package evidence

`tests/test_handoff_lexical.py` covers the reproduced quoted-delimiter bypass,
raw delimiters, escaped quotes, comments/trim markers, malformed/unterminated
actions and allowed deterministic counterparts, for root and vendored templates.
The bypass tests mock the process boundary and require rejection before any Helm
execution. Positive synthetic cases use actual Helm v3.17.3, unmodified application
charts and separate inspection streams. They prove verifier behavior, not SRE
acceptance. No rendering test is skipped.

`focused.log`, `regression.log`, `package.log` and `checks.json` record focused and
full clean installed-wheel checks. Test dependencies are explicit package-check
prerequisites; neither the verifier nor package check downloads Helm/charts.
The existing Windows symlink-capability skip is separate from Helm evidence.

## Exact pinned candidate and baseline

`descriptor.json` is byte-identical to the prior approved descriptor. It retains
the canonical Container release at `03a19a5eb92dd1ea9fc4ba28007ed1c0154bbb24`,
SRE merge `f7cc97ae2b5d91ea7f3035e58d83eb0f66fcfda4`, chart
`preparation/trail-supply/charts/platform`, ordered runtime.yaml then selection.yaml
and generated image values last. Helm, Kubernetes/API capabilities and target
release/namespace remain unchanged.

- Generate: release PASS, approval verified-as-observed, SRE not evaluated;
  expected exit 1.
- Compatible candidate: release/configuration PASS, approval verified-as-observed,
  full Verify exit 0. Repeated reports match; previous reports differ only in the
  verifier-file hash. All rendered-resource provenance and generated images match.
- Original baseline `d21d2c2bc9ae01504f6973a01168bb747cb0e5f9`: blocked, with the
  same complete 110 SRE diagnostics. Its new report is stored under `baseline/`.

The eleven producing associations, original source/handoff, Redis identity and
reconciliation, runtime expectations, release schemas v1/v2, approval policy and
SRE inputs are unchanged. `provenance.json` and `evidence-hashes.json` record
installed/source equality, wheel identity, historical comparison and artifact
hashes. The evidence manifest excludes its own self-hash.

## Application release decision versus implementation review

Owner [review 6535975513](https://github.com/DimitryZH/container-platform/pull/22#pullrequestreview-6535975513)
remains the original decision at reviewed revision
`6ae94d581dcd804f39c1f2c7f44cb3287721a4dd`, with snapshot anchored at
`65a6ea773c58958c3c5a3a15d1784eee5086326e`. It provides historical acceptance
of the exact unchanged application release for GitOps review only. This lexical
correction changes the verifier implementation; it is not approved by that old
decision. Final owner review of the new implementation remains required.

No snapshot is edited/reissued and no approval is inferred from this work request
or offline PASS. Current authority/revocation/availability checks and SRE deployment
authorization remain separate. No runtime acceptance, activation, platform tag or
whole-application rollback is established. PR #22 remains Draft and issue #21 open.

## Reproduction

Build/install a wheel from the corrective commit, with local Git objects for the
canonical release, snapshot and pinned SRE merge, and local Helm v3.17.3 available.
Use fresh output directories. Full package checks create a clean temporary venv.

```text
python -m pip wheel --no-deps --no-build-isolation --wheel-dir build/lexical-wheel .
python scripts/check_package.py --repository . --wheel-directory build/lexical-wheel
python -I -B -m unittest discover -s tests -p test_handoff_lexical.py -v
python -I -B -m container_platform.handoff generate --descriptor docs/evidence/issue-21/lexical-correction/descriptor.json --container-repository . --output build/lexical-generation
python -I -B -m container_platform.handoff verify --descriptor docs/evidence/issue-21/lexical-correction/descriptor.json --container-repository . --sre-repository PATH_TO_LOCAL_SRE_GIT --output build/lexical-verification
```

CI for the resulting HEAD is checked separately after push; no future HEAD/CI
binding is embedded here. No SRE/active inputs, runtime/image/cloud operation,
dependency update/build, hook execution, cluster access or CI dispatch is involved.
