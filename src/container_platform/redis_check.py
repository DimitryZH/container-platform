"""Read-only, bounded Redis manifest/config equality observation; no layers or Docker."""

import json

from .registry import (ComponentBudget, HubClient, RunBudget, Transport, RegistryFailure,
                       MANIFESTS, CONFIGS, descriptor, check_manifest)
from .trail import REDIS_REPOSITORY, REDIS_MANIFEST, REDIS_CONFIG


def observe(transport=None):
    report = {"redisObservationVersion": 1, "manifest": REDIS_MANIFEST, "config": REDIS_CONFIG,
              "platform": "linux/amd64", "canonicalRepository": REDIS_REPOSITORY,
              "upstreamRepository": "docker.io/library/redis", "publicationStatus": "pending",
              "predicates": {"availability": False, "integrity": False, "platform": False, "equality": False},
              "predicateMeaning": "true=verified; false=not established by this observation",
              "eligibility": False, "scope": "Manifest/config metadata only; no layers, pull, provenance signature or release approval.",
              "remaining": ["Pinned AML publicationStatus=pending", "No reviewed publication-status reconciliation",
                            "No verified publisher signature or SDP attestation"], "exitCode": 1}
    try:
        transport = transport or Transport()
        run = RunBudget()
        objects = []
        for repository in (REDIS_REPOSITORY, "docker.io/library/redis"):
            client = HubClient(repository, transport, ComponentBudget(run))
            manifest, kind = client.object(REDIS_MANIFEST, "manifest")
            if kind not in MANIFESTS:
                raise RegistryFailure("registry_kind_mismatch")
            config = descriptor(manifest.get("config"), CONFIGS)
            if config["digest"] != REDIS_CONFIG:
                raise RegistryFailure("registry_digest_mismatch")
            check_manifest(client, manifest, "linux/amd64")
            objects.append(manifest)
        if objects[0] != objects[1]:
            raise RegistryFailure("registry_digest_mismatch")
        report["predicates"] = dict.fromkeys(report["predicates"], True)
        report["exitCode"] = 0
    except (RegistryFailure, OSError) as error:
        report["diagnostics"] = [error.code if isinstance(error, RegistryFailure) else "registry_execution_error"]
        report["exitCode"] = 2
    return report


def main():
    report = observe()
    print(json.dumps(report, indent=2, sort_keys=True))
    return report["exitCode"]


if __name__ == "__main__":
    raise SystemExit(main())
