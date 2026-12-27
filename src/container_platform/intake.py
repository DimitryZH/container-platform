"""Deterministic, offline intake of the pinned Trail Supply publication graph.

Original files are read as bytes. This module never fetches or rewrites evidence.
"""

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath

from .validation import Failure, strict_json

SOURCE = "e6a3be1aedebbca3573e7811bda8ceeb7f986c29"
HANDOFF = "b9f7f5ca943de284cc751441586aa8fb3a47fc99"
PRODUCER = "b6ea0d2f85d5bdf6b57144f3185e53038ce53456"
INDEX_HASH = "6287fe20a426d25ac04c7b4fe87131a667e748ee45c29887f8b5e2b12336f45d"
SET_ID = "trail-supply-1.0.0-set-sha256-af58981a7cc3a0fe3f74a0e2c48eac130f4cf452574221ff9e57a00369a2d0f2"
EVIDENCE = "docs/evidence/issue-19"
LINK = {"producerRevision": PRODUCER, "indexSha256": INDEX_HASH,
        "indexPath": "docs/evidence/issue-3/partial-frontend-adservice/publication-index.json",
        "publicationSetId": SET_ID, "sourceRevision": SOURCE, "handoffRevision": HANDOFF}


def require(value):
    if not value:
        raise Failure("intake_mismatch", "Pinned producer evidence is incomplete or inconsistent.")


def safe_path(value):
    require(isinstance(value, str) and value and "\\" not in value
            and not value.startswith("/") and ":" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")))
    return PurePosixPath(value)


def verify(read):
    """read accepts repository-relative paths; callers control filesystem/Git boundary."""
    def document(path, expected=None):
        safe_path(path)
        data = read(EVIDENCE + "/" + path)
        require(len(data) <= 2 * 1024 * 1024)
        if expected is not None:
            require(hashlib.sha256(data).hexdigest() == expected)
        return strict_json(data)

    index = document("producer/publication-index.json", INDEX_HASH)
    require(type(index.get("publicationIndexVersion")) is int and index["publicationIndexVersion"] == 2)
    require(index.get("publicationSetIdentityVersion") == 1 and index.get("indexKind") == "publication-set")
    require(index.get("publicationSetId") == SET_ID and index.get("complete") is True
            and index.get("missingComponents") == [] and index.get("status") == "complete")
    contract = document("aml/build.contract.json", index["contractSha256"])
    require(contract.get("contractVersion") == 1)
    expected = [c["id"] for c in contract["components"]]
    require(len(expected) == 11 and len(set(expected)) == 11)
    require(sorted(expected) == index["expectedComponents"] == index["publishedComponents"])
    require(index["sourceRevision"] == SOURCE and index["handoffRevision"] == HANDOFF
            and index["version"] == "1.0.0" and index["platform"] == "linux/amd64"
            and index["sourceRepository"] == contract["repository"]
            and index["workload"] == contract["workloadPath"] == "workloads/trail-supply")
    full = document("producer/" + index["fullPlan"]["path"], index["fullPlan"]["sha256"])
    release = document("producer/" + index["releaseRecord"]["path"], index["releaseRecord"]["sha256"])
    require(full["planVersion"] == 1 and full["contractVersion"] == 1
            and full["sourceRevision"] == SOURCE and full["platform"] == "linux/amd64"
            and sorted(c["id"] for c in full["components"]) == sorted(expected))
    require(release["sourceReleaseVersion"] == 1 and release["sourceRevision"] == SOURCE
            and release["tag"] == "trail-supply/v1.0.0" and release["version"] == "1.0.0"
            and release["planSha256"] == index["fullPlan"]["sha256"] == index["fullPlanSha256"])
    identity = index["publicationSetIdentity"]
    for key, value in {"sourceRevision": SOURCE, "handoffRevision": HANDOFF,
                       "contractSha256": index["contractSha256"], "fullPlanSha256": index["fullPlanSha256"],
                       "releaseRecordSha256": index["releaseRecord"]["sha256"],
                       "platform": "linux/amd64", "version": "1.0.0", "publicationSetIdentityVersion": 1,
                       "repository": contract["repository"], "workloadPath": contract["workloadPath"],
                       "destinationPrefix": "docker.io/dmitryzhuravlev/trail-supply-"}.items():
        require(identity.get(key) == value)
    bundles = {}
    for ref in index["bundles"]:
        require(ref["path"] not in bundles)
        bundles[ref["path"]] = document("producer/" + ref["path"], ref["sha256"])
    results = index["results"]
    require(len(results) == len(expected) and sorted(r["componentId"] for r in results) == sorted(expected))
    require(identity["results"] == [{"componentId": r["componentId"], "sha256": r["sha256"]} for r in results])
    for row in results:
        original = document("producer/" + row["path"], row["sha256"])
        plan = document("producer/" + row["selectionPlan"]["path"], row["selectionPlan"]["sha256"])
        bundle = bundles.get(str(safe_path(row["path"]).parent / "publication-index.json"))
        require(bundle is not None)
        if row["componentId"] == "frontend":
            require(type(bundle.get("publicationIndexVersion")) is int and bundle["publicationIndexVersion"] == 1
                    and bundle.get("profile") == "trail-supply-v1.0.0-frontend")
        else:
            require(type(bundle.get("publicationIndexVersion")) is int and bundle["publicationIndexVersion"] == 2
                    and bundle.get("indexKind") == "dispatch" and bundle.get("producerOutcome") == "success")
        require(original.get("buildResultVersion") == 1 and original.get("status") == "published-and-verified")
        for key in ("componentId", "image", "sourceRepository", "sourceRevision", "workloadPath", "platform", "build", "request"):
            require(original.get(key) == row.get(key))
        require(row["sourceRevision"] == SOURCE and original["handoffRevision"] == HANDOFF
                and row["sourceRepository"] == contract["repository"] and row["workloadPath"] == contract["workloadPath"]
                and row["platform"] == "linux/amd64" and row["registryManifestRetained"] is True)
        require(original["contract"]["version"] == 1 and original["contract"]["sha256"] == index["contractSha256"]
                and original["fullPlanSha256"] == index["fullPlanSha256"]
                and original["planSha256"] == row["selectionPlan"]["sha256"])
        require(plan["planVersion"] == 1 and plan["contractVersion"] == 1
                and plan["sourceRevision"] == SOURCE and plan["platform"] == "linux/amd64"
                and [c["id"] for c in plan["components"]] == [row["componentId"]])
        for association in ("build", "request"):
            run = row[association]
            require(run == bundle[association] and type(run["attempt"]) is int and run["attempt"] >= 1
                    and type(run["runId"]) is int and run["runId"] > 0
                    and run["repository"] == "DimitryZH/ci-build-platform"
                    and run["url"] == "https://github.com/DimitryZH/ci-build-platform/actions/runs/" + str(run["runId"]))
        require(any(r["componentId"] == row["componentId"] and r["sha256"] == row["sha256"]
                    and r["image"] == row["image"] for r in bundle["results"]))
        require(row["image"]["repository"] == "docker.io/dmitryzhuravlev/trail-supply-" + row["componentId"]
                and row["image"]["indexDigest"] is None)
    return index


def derive(read, inventory_revision, *, reconcile=False):
    require(isinstance(inventory_revision, str) and re.fullmatch(r"[0-9a-f]{40}", inventory_revision))
    index = verify(read)
    redis_bytes = read(EVIDENCE + "/aml/redis.source-v2.json")
    runtime_bytes = read(EVIDENCE + "/aml/redis.runtime.json")
    require(hashlib.sha256(redis_bytes).hexdigest() == "050c315a444a936eacc31da9b5409810f3be8bfd1a986fcd0faae16d0653c37a")
    require(hashlib.sha256(runtime_bytes).hexdigest() == "12324ccfae81d46eaead0f17f7fa2453e9b293fd647382252b60bcd2a0e41682")
    redis = strict_json(redis_bytes)
    runtime = strict_json(runtime_bytes)
    require(redis["version"] == runtime["version"] == 2 and redis["platform"] == runtime["platform"] == "linux/amd64"
            and redis["canonical"]["manifestDigest"] == redis["upstream"]["manifestDigest"]
            and runtime["configDigest"] == redis["upstream"]["configDigest"])
    components = [{"id": r["componentId"], "class": "first-party",
                   "image": {"repository": r["image"]["repository"], "digest": r["image"]["manifestDigest"],
                             "kind": "manifest", "platforms": [r["platform"]]},
                   "traceability": {"status": "recorded", "source": {"repository": r["sourceRepository"], "commit": r["sourceRevision"]},
                                    "build": {"url": r["build"]["url"]}, "upstream": None, "reason": None}}
                  for r in index["results"]]
    components.append({"id": "redis-cart", "class": "third-party", "image": {
        "repository": redis["canonical"]["repository"], "digest": redis["canonical"]["manifestDigest"],
        "kind": "manifest", "platforms": [redis["platform"]]}, "traceability": {
            "status": "upstream", "source": {"repository": redis["source"]["repository"], "commit": redis["source"]["revision"]},
            "build": None, "upstream": "https://github.com/redis/docker-library-redis/tree/" + redis["source"]["revision"], "reason": None}})
    inventory = {"inventoryVersion": 2, "application": "trail-supply", "profile": "aml-trail-supply-v1",
                 "targetPlatforms": ["linux/amd64"], "intake": dict(LINK),
                 "components": [{"id": c["id"], "class": c["class"], "required": True,
                                 "allowedRepositories": [c["image"]["repository"]], "targetPlatforms": c["image"]["platforms"]}
                                for c in components]}
    candidate = {"schemaVersion": 2, "purpose": "candidate", "notice": "DIAGNOSTIC DERIVATION; Redis publication remains pending; not eligible or approved",
                 "releaseId": "trail-supply-1.0.0-intake-001", "application": {"name": "trail-supply", "upstreamVersion": "1.0.0"},
                 "inventory": {"revision": inventory_revision, "path": "inventories/trail-supply-v1.json"},
                 "intake": dict(LINK), "dependencies": {"redis-cart": {"publicationStatus": redis["publicationStatus"],
                   "equality": "unverified", "configDigest": runtime["configDigest"]}}, "components": components}
    if reconcile:
        from . import dependency
        dependency.verify(read)
        raw = read(dependency.BASE + "reconciliation.json")
        reference = {"revision": inventory_revision, "path": dependency.BASE + "reconciliation.json", "sha256": dependency.digest(raw)}
        candidate["dependencies"]["redis-cart"] = {"configDigest": runtime["configDigest"], "reconciliation": reference}
        identity = dependency.digest(dependency.canonical({"inventory": candidate["inventory"], "intake": candidate["intake"], "dependency": reference}))
        candidate["releaseId"] = "trail-supply-1.0.0-reconciled-" + identity[:32]
        candidate["notice"] = "Historical Redis publication/equality authorization as observed in immutable snapshot; online admission, runtime acceptance and release approval remain separate."
    return candidate, inventory


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--format", choices=("report", "candidate", "inventory"), default="report")
    parser.add_argument("--inventory-revision")
    parser.add_argument("--reconcile", action="store_true", help="Derive reviewed additive Redis reconciliation from immutable inputs")
    args = parser.parse_args(argv)
    try:
        read = lambda p: (Path(args.repository) / p).read_bytes()
        if args.reconcile:
            from .validation import resolve_inventory
            require(isinstance(args.inventory_revision, str) and re.fullmatch(r"[0-9a-f]{40}", args.inventory_revision))
            read = lambda p: resolve_inventory(args.repository, {"revision": args.inventory_revision, "path": p}, evidence=True)
        if args.format == "report":
            index = verify(read)
            report = {"intakeReportVersion": 1, "exitCode": 0, "components": len(index["results"]), "intake": LINK}
            if args.reconcile:
                from .dependency import verify as reconcile_inputs
                _, snapshot = reconcile_inputs(read)
                report["authorizationAsObservedAtUtc"] = snapshot["finishedAtUtc"]
        else:
            candidate, inventory = derive(read, args.inventory_revision, reconcile=args.reconcile)
            report = candidate if args.format == "candidate" else inventory
    except (Failure, OSError, KeyError, TypeError, ValueError):
        report = {"intakeReportVersion": 1, "exitCode": 1, "diagnostics": ["intake_mismatch"]}
    print(json.dumps(report, indent=2, sort_keys=True))
    return report.get("exitCode", 0)


if __name__ == "__main__":
    raise SystemExit(main())
