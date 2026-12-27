"""Issue-21 owner release decision snapshots, not deployment admission."""

import re
from importlib.resources import files

from .validation import Failure, schema_validator, strict_json
from .dependency import digest

OWNER = 146372946
REPOSITORY = "DimitryZH/container-platform"
ACCEPTANCE = "I approve this exact application release for GitOps review only."


def schema_check(document, name):
    schema = strict_json(files("container_platform.schemas").joinpath(name).read_bytes())
    if list(schema_validator(schema).iter_errors(document)):
        raise Failure("handoff_schema_invalid", "Input violates " + name + "; unknown fields and overrides are forbidden.")


def verify_snapshot(raw, reference, release):
    """A reviewed API observation proves historical consistency only; never current authority."""
    if digest(raw) != reference["sha256"]:
        raise Failure("approval_hash_mismatch", "Approval snapshot bytes differ from the descriptor.")
    snapshot = strict_json(raw)
    schema_check(snapshot, "gitops-release-approval-v1.schema.json")
    review = snapshot["review"]
    expected_url = f'https://github.com/{REPOSITORY}/pull/{snapshot["prNumber"]}#pullrequestreview-{review["id"]}'
    if (snapshot["repository"] != REPOSITORY or snapshot["ownerId"] != OWNER
            or snapshot["ownerType"] != "User" or review["authorId"] != OWNER):
        raise Failure("approval_authority_unsupported", "Only the stable repository user-owner ID is supported; delegation is unsupported.")
    if (reference["url"] != review["url"] or review["url"] != expected_url
            or reference["reviewId"] != review["id"] or review["state"] not in ("COMMENTED", "APPROVED")):
        raise Failure("approval_review_mismatch", "Expected substantive formal PR review, COMMENTED or APPROVED, at the exact review URL.")
    if (review["commitId"] != snapshot["reviewedImplementationRevision"]
            or review["bodySha256"] != digest(review["body"].encode("utf-8"))):
        raise Failure("approval_review_mismatch", "Review implementation revision or exact body hash differs.")
    blocks = re.findall(r"```json\s*\n(.*?)\n```", review["body"], re.S)
    if ACCEPTANCE not in review["body"].splitlines() or len(blocks) != 1:
        raise Failure("approval_acceptance_missing", "Formal review must contain the explicit release acceptance and one JSON binding block.")
    decision = strict_json(blocks[0].encode("utf-8"))
    expected = {"scope": "gitops-review-only", "release": release,
                "reviewedImplementationRevision": snapshot["reviewedImplementationRevision"]}
    if decision != expected:
        raise Failure("approval_binding_mismatch", "Explicit release decision must bind the exact descriptor release, including evidence references.")
    if not snapshot["collectionsComplete"]:
        raise Failure("approval_observation_incomplete", "Reviews, comments and timeline pagination must be complete.")
    if review["id"] in snapshot["dismissedReviewIds"]:
        raise Failure("approval_withdrawn", "The selected formal review was dismissed in the observed timeline.")
    for event in snapshot["subsequentOwnerDecisions"]:
        if event["authorId"] != OWNER:
            raise Failure("approval_authority_unsupported", "Owner-decision observation has an unsupported author.")
        if event["replacesReviewId"] == review["id"]:
            raise Failure("approval_" + event["action"], "Owner withdrew or superseded the selected release approval in this snapshot.")
    return {"status": "verified-as-observed", "reviewId": review["id"],
            "observedAt": snapshot["observedAt"], "currentAuthorization": "not checked offline",
            "deploymentAuthorization": "not granted"}
