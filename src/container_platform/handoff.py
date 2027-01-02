"""Deterministic preparation of the issue-21 GitOps review handoff. No deployment."""

import argparse
import json
import re
import tempfile
from importlib.resources import files
from pathlib import Path, PurePosixPath

from .dependency import canonical, digest
from .release_approval import schema_check, verify_snapshot
from .validation import Failure, git_read, strict_json, validate

CONTAINER = "https://github.com/DimitryZH/container-platform"
RELEASE_REVISION = "03a19a5eb92dd1ea9fc4ba28007ed1c0154bbb24"
MANIFEST = "releases/trail-supply-redis-reconciled-v2.json"
MANIFEST_HASH = "9d3c5c49433137a755bfb5c659fa36df58a1f060fb8926cd7215a6674b299e05"
RELEASE_ID = "trail-supply-1.0.0-reconciled-1edc5da9dbbbbcb7d612034dcf4ed214"
SET_ID = "trail-supply-1.0.0-set-sha256-af58981a7cc3a0fe3f74a0e2c48eac130f4cf452574221ff9e57a00369a2d0f2"
PROFILE = "trail-supply-sre-dev-v1"
CHART_PATHS = ("charts/platform", "preparation/trail-supply/charts/platform", "preparation/trail-supply-slo/charts/platform")


def safe_path(path):
    if (not isinstance(path, str) or not re.fullmatch(r"[A-Za-z0-9_./-]+", path)
            or any(p in ("", ".", "..") for p in path.split("/"))):
        raise Failure("handoff_path_invalid", "Only safe repository-relative regular file paths are supported.")
    return PurePosixPath(path)


def chart_path(path):
    safe_path(path)
    if path not in CHART_PATHS:
        raise Failure("handoff_chart_unsupported", "Select an explicitly supported active, preparation or SLO preparation chart path.")
    return path


def read_git(repository, revision, path):
    safe_path(path)
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise Failure("handoff_revision_invalid", "A full commit SHA is required.")
    kind = git_read(repository, "cat-file", "-t", revision)
    if kind.returncode or kind.stdout != b"commit\n":
        raise Failure("handoff_commit_unavailable", "Pinned commit is unavailable locally; no fetch was attempted.")
    record = git_read(repository, "ls-tree", "-z", revision, "--", path)
    if record.returncode or not record.stdout:
        raise Failure("handoff_input_unavailable", "Required pinned input is absent: " + path)
    metadata, actual = record.stdout.rstrip(b"\0").split(b"\t", 1)
    mode, kind, oid = metadata.split()
    if actual != path.encode() or mode not in (b"100644", b"100755") or kind != b"blob":
        raise Failure("handoff_input_not_regular", "Symlinks, submodules and directories are unsupported: " + path)
    blob = git_read(repository, "cat-file", "blob", oid.decode())
    if blob.returncode or len(blob.stdout) > 8 * 1024 * 1024:
        raise Failure("handoff_input_unavailable", "Pinned blob missing or exceeds 8 MiB: " + path)
    return blob.stdout


def checked_input(repository, revision, ref):
    raw = read_git(repository, revision, ref["path"])
    if digest(raw) != ref["sha256"]:
        raise Failure("handoff_hash_mismatch", "Exact bytes differ: " + ref["path"])
    return raw


def profile_bytes():
    return files("container_platform.profiles").joinpath(PROFILE + ".json").read_bytes()


def release_inputs(descriptor, repository):
    ref = descriptor["release"]
    if (ref["repository"], ref["revision"], ref["path"], ref["sha256"], ref["releaseId"], ref["publicationSetId"]) != (
            CONTAINER, RELEASE_REVISION, MANIFEST, MANIFEST_HASH, RELEASE_ID, SET_ID):
        raise Failure("handoff_release_mismatch", "This first profile supports only the issue-21 canonical release binding.")
    raw = checked_input(repository, ref["revision"], ref)
    # Reuse the existing validator, which resolves inventory/producer/Redis evidence by commit.
    with tempfile.TemporaryDirectory(prefix="container-release-input-") as temporary:
        candidate = Path(temporary) / "release.json"
        candidate.write_bytes(raw)
        validation = validate(candidate, repository)
    if validation["exitCode"]:
        raise Failure("handoff_release_invalid", "Existing canonical release validation failed; inspect container-release diagnostics.")
    for evidence in ref["evidence"]:
        checked_input(repository, evidence["revision"], evidence)
    if not ref["evidence"]:
        raise Failure("handoff_evidence_missing", "Release approval requires explicit immutable evidence bindings.")
    profile_raw = profile_bytes()
    if descriptor["profile"] != {"id": PROFILE, "sha256": digest(profile_raw)}:
        raise Failure("handoff_profile_mismatch", "Profile version or packaged exact-byte hash differs.")
    manifest = strict_json(raw)
    profile = strict_json(profile_raw)
    components = {c["id"]: c for c in manifest["components"]}
    mapping = profile["components"]
    aliases = [v["alias"] for v in mapping.values()]
    if set(components) != set(mapping) or len(set(aliases)) != len(aliases):
        raise Failure("handoff_mapping_mismatch", "Profile must cover exactly the canonical release with unique SRE aliases.")
    values = {v["alias"]: {"image": {"repository": components[k]["image"]["repository"],
                                                  "digest": components[k]["image"]["digest"], "tag": ""}}
              for k, v in sorted(mapping.items())}
    identities = [{"component": k, "alias": v["alias"], "class": components[k]["class"],
                   "image": components[k]["image"], "active": v["active"]} for k, v in sorted(mapping.items())]
    return values, identities, profile


def evaluate(descriptor_path, repository, *, sre_repository=None, helm="helm"):
    descriptor = strict_json(Path(descriptor_path).read_bytes())
    schema_check(descriptor, "gitops-handoff-v1.schema.json")
    chart_path(descriptor["sre"]["chart"])
    from . import slo_verify
    is_slo = descriptor["sre"]["chart"] == slo_verify.CHART
    if is_slo:
        slo_verify.validate_binding(descriptor)
    values, identities, profile = release_inputs(descriptor, repository)
    report = {"handoffReportVersion": 1, "operation": "verify" if sre_repository else "generate",
              "verifierFiles": {name: digest(files("container_platform").joinpath(name).read_bytes())
                                for name in ("handoff.py", "sre_verify.py", "release_approval.py")},
              "descriptorSha256": digest(Path(descriptor_path).read_bytes()),
              "release": descriptor["release"], "profile": descriptor["profile"], "target": descriptor["target"],
              "sre": descriptor["sre"], "renderer": descriptor["renderer"], "identities": identities,
              "imageValuesSha256": digest(canonical(values) + b"\n"), "checks": [],
              "currentAuthorization": "not checked offline", "deploymentAuthorization": "not granted",
              "limitations": ["Snapshot consistency is not current admission or runtime acceptance.",
                              "Redis checks establish static settings only; mount flags, ownership and runtime equivalence require separate SRE owner review.",
                              "Synthetic positive fixtures do not establish real SRE compatibility."]}
    if is_slo:
        report["verifierFiles"]["slo_verify.py"] = digest(files("container_platform").joinpath("slo_verify.py").read_bytes())
        report["slo"] = descriptor["slo"]
        report["sloBindingSha256"] = slo_verify.binding_digest(descriptor)
    report["checks"].append({"id": "release", "status": "pass", "diagnostics": []})
    approval = descriptor["approval"]
    try:
        if approval is None:
            raise Failure("approval_missing", "Obtain a separate substantive owner formal PR review accepting the exact release for GitOps review only.")
        approval_raw = checked_input(repository, approval["revision"], approval)
        approval_result = verify_snapshot(approval_raw, approval, descriptor["release"])
        if is_slo:
            slo_verify.verify_approval(approval_raw, descriptor)
        report["approvalAsObserved"] = approval_result
        report["checks"].append({"id": "approval", "status": "pass", "diagnostics": []})
    except Failure as failure:
        report["checks"].append({"id": "approval", "status": "blocked", "diagnostics": [diag(failure.code, str(failure))]})
    if sre_repository:
        from .sre_verify import verify
        report["checks"].append(verify(descriptor, sre_repository, values, profile, helm=helm))
    else:
        report["checks"].append({"id": "sre", "status": "not-evaluated", "diagnostics": [diag("sre_not_evaluated", "Run verify with a local pinned SRE repository.")]})
    ready = all(c["status"] == "pass" for c in report["checks"])
    report.update(result="snapshot_handoff_verified" if ready else "blocked", exitCode=0 if ready else 1)
    return values, report


def diag(code, message, path="$"):
    return {"code": code, "path": path, "message": message}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("generate", "verify"))
    parser.add_argument("--descriptor", required=True)
    parser.add_argument("--container-repository", required=True)
    parser.add_argument("--sre-repository")
    parser.add_argument("--helm", default="helm", help="Explicit local Helm executable; never downloaded")
    parser.add_argument("--output", required=True, help="New output directory; existing output is never overwritten")
    args = parser.parse_args(argv)
    if args.operation == "verify" and not args.sre_repository:
        parser.error("verify requires --sre-repository")
    try:
        values, report = evaluate(args.descriptor, args.container_repository,
                                  sre_repository=args.sre_repository if args.operation == "verify" else None, helm=args.helm)
        output = Path(args.output)
        output.mkdir(parents=True, exist_ok=False)
        (output / "image-values.json").write_bytes(canonical(values) + b"\n")
        (output / "binding-report.json").write_bytes(canonical(report) + b"\n")
    except (Failure, OSError, ValueError, KeyError, TypeError) as failure:
        report = {"handoffReportVersion": 1, "result": "blocked", "exitCode": 1,
                  "diagnostics": [diag(getattr(failure, "code", "handoff_input_error"),
                                       str(failure) if isinstance(failure, Failure) else "Input/output unavailable or invalid; no approved handoff produced.")]}
    print(json.dumps(report, indent=2, sort_keys=True))
    return report["exitCode"]


if __name__ == "__main__":
    raise SystemExit(main())
