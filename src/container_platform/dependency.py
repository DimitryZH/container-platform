"""Issue-19 scoped dependency authorization; never a generic approval engine.

Snapshot files are reviewed consumer evidence, not signed GitHub attestations.
Only the explicit online collector establishes a current API observation.
"""

import base64
import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import ssl
import tempfile
import time
from urllib import error, request
import uuid

from .validation import Failure, strict_json

REPOSITORY = "DimitryZH/application-modernization-lab"
API = "https://api.github.com/repos/" + REPOSITORY
OWNER = 146372946
REVIEW = 6519129574
HEAD = "a24245820a7632f17fbab9787238629137ed34c1"
MERGED = "6187b9473b148a275d715d4e0966216a13ebff09"
HANDOFF = "b9f7f5ca943de284cc751441586aa8fb3a47fc99"
BASE = "docs/evidence/issue-19/reconciliation/"
FILES = {
    "workloads/trail-supply/redis.publication-confirmation-v1.json": "80aba81c54908ddea2c4168f7f844da6fcc4385c91781af006d7f24addb03378",
    "workloads/trail-supply/docs/REDIS-PUBLICATION-CONFIRMATION.md": "de930da0378c69a1b3967e24e8576aebc9e03a3095316b3a6aa7903de7f0c2c8",
}
# Exact owner text reviewed by the consumer; COMMENTED is intentional.
BODY_HASH = "0d04c8bc435aeb44b4331120899b5f096585e5be0d1fd0c0792a5bedebc5d109"
COLLECTIONS = ("pulls/40/reviews", "issues/40/comments", "pulls/40/comments", "issues/40/timeline")
RULE = "issue-19-event-bound-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def require(ok, code):
    if not ok:
        raise Failure(code, "Scoped dependency verification failed: " + code + ".")


def instant(value):
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(result.tzinfo is not None and result.utcoffset().total_seconds() == 0, "dependency_time_invalid")
        return result
    except (AttributeError, ValueError, TypeError):
        raise Failure("dependency_time_invalid", "Dependency evidence requires explicit UTC timestamps.") from None


def review_view(obj):
    return {key: obj.get(key) for key in ("id", "body", "state", "html_url", "pull_request_url", "author_association", "submitted_at", "commit_id")} | {"authorId": obj.get("user", {}).get("id")}


def view(path, obj):
    """Retain decision-bearing fields; exclude credentials and unrelated API data."""
    if path == "":
        return {"full_name": obj.get("full_name"), "ownerId": obj.get("owner", {}).get("id"), "ownerType": obj.get("owner", {}).get("type")}
    if path == "pulls/40":
        return {key: obj.get(key) for key in ("number", "state", "merged", "merge_commit_sha", "merged_at", "updated_at", "html_url")} | {"head": obj.get("head", {}).get("sha"), "headRepository": (obj.get("head", {}).get("repo") or {}).get("full_name"), "baseRepository": obj.get("base", {}).get("repo", {}).get("full_name")}
    if path == "pulls/40/reviews/" + str(REVIEW):
        return review_view(obj)
    if path.startswith("git/commits/"):
        return {"sha": obj.get("sha"), "parents": [p.get("sha") for p in obj.get("parents", [])]}
    if path.startswith("contents/"):
        require(obj.get("encoding") == "base64" and obj.get("type") == "file", "dependency_file_invalid")
        try:
            raw = base64.b64decode(re.sub(r"\s", "", obj["content"]), validate=True)
        except (ValueError, KeyError):
            raise Failure("dependency_file_invalid", "GitHub content is not a regular base64 file.") from None
        return {"path": obj.get("path"), "sha256": digest(raw), "bytes": len(raw)}
    if path == "pulls/40/reviews":
        return [review_view(o) for o in obj]
    if path in ("issues/40/comments", "pulls/40/comments"):
        return [{key: o.get(key) for key in ("id", "body", "created_at", "updated_at", "pull_request_review_id")} | {"authorId": o.get("user", {}).get("id")} for o in obj]
    if path == "issues/40/timeline":
        return [{key: o.get(key) for key in ("event", "created_at", "commit_id", "review_id", "dismissed_review")} | {"actorId": (o.get("actor") or {}).get("id")} for o in obj]
    raise Failure("dependency_endpoint_invalid", "Endpoint is outside scoped dependency verification.")


def validate_observation(obs):
    expected = {"", "pulls/40", "pulls/40/reviews/" + str(REVIEW), "git/commits/" + MERGED, *COLLECTIONS}
    expected.update("contents/" + p + "?ref=" + rev for p in FILES for rev in (HEAD, MERGED))
    require(set(obs) == expected, "dependency_observation_incomplete")
    repo, pr, review = obs[""], obs["pulls/40"], obs["pulls/40/reviews/" + str(REVIEW)]
    require(repo == {"full_name": REPOSITORY, "ownerId": OWNER, "ownerType": "User"}, "dependency_authority_unconfirmed")
    require(pr["number"] == 40 and pr["baseRepository"] == pr["headRepository"] == REPOSITORY
            and pr["html_url"] == "https://github.com/" + REPOSITORY + "/pull/40"
            and pr["head"] == HEAD, "dependency_pr_head_mismatch")
    require(pr["merged"] is True and pr["state"] == "closed" and pr["merge_commit_sha"] == MERGED,
            "dependency_merge_mismatch")
    require(obs["git/commits/" + MERGED] == {"sha": MERGED, "parents": [HANDOFF, HEAD]}, "dependency_merge_mismatch")
    require(review["id"] == REVIEW and review["authorId"] == OWNER and review["author_association"] == "OWNER", "dependency_authority_unconfirmed")
    require(review["pull_request_url"] == API + "/pulls/40" and review["html_url"] == "https://github.com/" + REPOSITORY + "/pull/40#pullrequestreview-" + str(REVIEW)
            and review["commit_id"] == HEAD, "dependency_review_binding_mismatch")
    require(review["state"] == "COMMENTED" and digest(review["body"].encode("utf-8")) == BODY_HASH, "dependency_decision_missing_or_changed")
    require(obs["pulls/40/reviews"].count(review) == 1, "dependency_decision_missing_or_changed")
    for other in obs["pulls/40/reviews"]:
        require(type(other["authorId"]) is int and other["authorId"] > 0 and isinstance(other["body"], str), "dependency_observation_incomplete")
        require(other == review or other["authorId"] != OWNER, "dependency_decision_ambiguous")
    for path in ("issues/40/comments", "pulls/40/comments"):
        for comment in obs[path]:
            require(type(comment["authorId"]) is int and comment["authorId"] > 0 and isinstance(comment["body"], str), "dependency_observation_incomplete")
            created, updated = instant(comment["created_at"]), instant(comment["updated_at"])
            require(created <= updated, "dependency_time_invalid")
            # Do not interpret natural-language withdrawal/replacement heuristically.
            # Any subsequent or edited owner statement needs a new scoped review.
            require(comment["authorId"] != OWNER or updated < instant(review["submitted_at"]), "dependency_decision_ambiguous")
    require(not any(o["event"] == "review_dismissed" for o in obs["issues/40/timeline"]), "dependency_decision_dismissed")
    require(any(o["event"] == "merged" and o["commit_id"] == MERGED for o in obs["issues/40/timeline"]), "dependency_merge_mismatch")
    require(instant(review["submitted_at"]) <= instant(pr["merged_at"]), "dependency_time_invalid")
    for p, sha in FILES.items():
        for rev in (HEAD, MERGED):
            item = obs["contents/" + p + "?ref=" + rev]
            require(item["path"] == p and item["sha256"] == sha and type(item["bytes"]) is int and item["bytes"] > 0, "dependency_merged_bytes_mismatch")


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class GitHub:
    """Default Python TLS, direct HTTPS only, <=60 GETs/90s/2MiB each.

    GITHUB_TOKEN is optional, never persisted or echoed. No redirects, retry,
    netrc, proxy credentials, shell credential helpers, or TLS fallback.
    """
    def __init__(self):
        self.started = time.monotonic()
        self.requests = 0
        self.opener = request.build_opener(request.ProxyHandler({}), NoRedirect(), request.HTTPSHandler(context=ssl.create_default_context()))

    def get(self, path):
        require(time.monotonic() - self.started < 90 and self.requests < 60, "dependency_api_budget_exhausted")
        self.requests += 1
        headers = {"Accept": "application/vnd.github+json", "Accept-Encoding": "identity", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "container-platform-issue-19"}
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            # RFC 6750 b64token; installation tokens need not be alphanumeric.
            # Bounds and the closed alphabet prevent header/control injection.
            require(len(token) <= 8192 and re.fullmatch(r"[A-Za-z0-9._~+/\-]+=*", token) is not None, "dependency_credentials_invalid")
            headers["Authorization"] = "Bearer " + token
        try:
            with self.opener.open(request.Request(API + ("/" + path if path else ""), headers=headers), timeout=min(10, max(.01, 90 - (time.monotonic() - self.started)))) as response:
                require(response.status == 200, "dependency_api_status")
                require(response.headers.get("Content-Encoding", "identity").lower() == "identity", "dependency_api_encoding")
                length = response.headers.get("Content-Length")
                require(length is None or (re.fullmatch(r"[0-9]{1,8}", length) is not None and int(length) <= 2097152), "dependency_api_size_limit")
                data = bytearray()
                while True:
                    require(time.monotonic() - self.started < 90, "dependency_api_budget_exhausted")
                    block = response.read1(65536)
                    require(time.monotonic() - self.started < 90, "dependency_api_budget_exhausted")
                    if not block:
                        break
                    data.extend(block)
                    require(len(data) <= 2097152, "dependency_api_size_limit")
                require(length is None or len(data) == int(length), "dependency_api_incomplete_response")
                return strict_json(bytes(data)), response.headers.get("Link", "")
        except error.HTTPError as exc:
            code = "dependency_api_rate_or_permission" if exc.code in (403, 429) else "dependency_api_status"
            raise Failure(code, "GitHub GET failed; no response body or credentials retained.", execution=True) from None
        except error.URLError as exc:
            code = "dependency_api_tls" if isinstance(exc.reason, ssl.SSLError) else "dependency_api_transport"
            raise Failure(code, "Verified GitHub TLS/transport unavailable; no fallback attempted.", execution=True) from None
        except (OSError, ssl.SSLError, http.client.HTTPException):
            raise Failure("dependency_api_transport", "Verified GitHub TLS/transport unavailable; no fallback attempted.", execution=True) from None


def observation(client):
    result = {}
    for path in ("", "pulls/40", "pulls/40/reviews/" + str(REVIEW), "git/commits/" + MERGED, *COLLECTIONS,
                 *("contents/" + p + "?ref=" + rev for p in FILES for rev in (HEAD, MERGED))):
        if path not in COLLECTIONS:
            obj, link = client.get(path)
            require(not link, "dependency_pagination_unexpected")
        else:
            obj = []
            for page in range(1, 6):
                batch, link = client.get(path + "?per_page=100&page=" + str(page))
                require(isinstance(batch, list) and len(batch) <= 100, "dependency_pagination_invalid")
                obj.extend(batch)
                # Never follow server-controlled URLs. Verify exactly the expected next link.
                next_links = re.findall(r'<([^>]+)>; rel="next"', link)
                if next_links:
                    require(next_links == [API + "/" + path + "?per_page=100&page=" + str(page + 1)], "dependency_pagination_invalid")
                if len(batch) < 100:
                    require(not next_links, "dependency_pagination_incomplete")
                    break
                require(page < 5, "dependency_pagination_limit")
                # A full page requires another numbered request even without Link.
            else:
                raise Failure("dependency_pagination_incomplete", "Collection did not terminate within bounds.")
        result[path] = view(path, obj)
    return result


def capture(client=None):
    try:
        return _capture(client)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        raise Failure("dependency_api_malformed", "Incomplete or malformed GitHub observation; admission denied.") from None


def _capture(client=None):
    started = datetime.now(timezone.utc).isoformat()
    client = client or GitHub()
    first = observation(client)
    second = observation(client)
    require(first == second, "dependency_observation_changed")
    validate_observation(second)
    return {"snapshotVersion": 1, "freshnessRule": RULE, "startedAtUtc": started,
            "finishedAtUtc": datetime.now(timezone.utc).isoformat(), "transport": "python-default-tls-direct-https",
            "observations": second}


def validate_snapshot(snapshot):
    try:
        _validate_snapshot(snapshot)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        raise Failure("dependency_snapshot_invalid", "Snapshot is incomplete or malformed.") from None


def _validate_snapshot(snapshot):
    require(set(snapshot) == {"snapshotVersion", "freshnessRule", "startedAtUtc", "finishedAtUtc", "transport", "observations"}, "dependency_snapshot_invalid")
    require(type(snapshot["snapshotVersion"]) is int and snapshot["snapshotVersion"] == 1 and snapshot["freshnessRule"] == RULE
            and snapshot["transport"] in ("python-default-tls-direct-https", "github-connector-verified-https"), "dependency_snapshot_invalid")
    start, end = instant(snapshot["startedAtUtc"]), instant(snapshot["finishedAtUtc"])
    require(0 <= (end - start).total_seconds() <= 90 and instant(snapshot["observations"]["pulls/40"]["merged_at"]) <= start, "dependency_freshness_invalid")
    validate_observation(snapshot["observations"])


def verify(read):
    """No network or clock. All bytes must be reviewed immutable Git inputs."""
    from .validation import schema_validator
    from importlib.resources import files
    record = strict_json(read(BASE + "reconciliation.json"))
    schema = strict_json(files("container_platform.schemas").joinpath("redis-reconciliation-v1.schema.json").read_bytes())
    require(not list(schema_validator(schema).iter_errors(record)), "dependency_record_schema")
    for path, sha in record["inputs"].items():
        require(digest(read(path)) == sha, "dependency_input_hash_mismatch")
    for path, sha in FILES.items():
        require(record["inputs"][BASE + "aml/" + path.rsplit("/", 1)[1]] == sha, "dependency_reference_mismatch")
    snapshot = strict_json(read(BASE + "owner-decision.json"))
    validate_snapshot(snapshot)
    proposal = strict_json(read(BASE + "aml/redis.publication-confirmation-v1.json"))
    historical = strict_json(read("docs/evidence/issue-19/consumer/redis-verification.json"))
    from .trail import REDIS_REPOSITORY, REDIS_MANIFEST, REDIS_CONFIG
    require(proposal["identity"]["platform"] == "linux/amd64" and proposal["identity"]["manifestDigest"] == REDIS_MANIFEST
            and proposal["identity"]["configDigest"] == REDIS_CONFIG and proposal["identity"]["canonicalRepository"] == REDIS_REPOSITORY
            and proposal["identity"]["upstreamRepository"] == "docker.io/library/redis", "dependency_identity_mismatch")
    require(proposal["ownerDecision"]["status"] == "proposed" and proposal["ownerDecision"]["authorization"] == "incomplete"
            and proposal["ownerDecision"]["authorizingDecision"] is None, "dependency_proposal_rewritten")
    require(historical["metadataVerificationPassed"] is True and historical["equality"]["config"] is True and historical["equality"]["manifest"] is True,
            "dependency_equality_unconfirmed")
    require(instant(historical["startedAtUtc"]) <= instant(historical["finishedAtUtc"]) <= instant(snapshot["startedAtUtc"]), "dependency_time_invalid")
    for artifact in proposal["consumerEvidence"]["artifacts"]:
        require(record["inputs"].get(artifact["path"]) == artifact["sha256"], "dependency_reference_mismatch")
    return record, snapshot


class Admission:
    """Invocation-local, single-use receipt. Not serializable authorization."""
    def __init__(self, data, context, collector=None):
        self.attempt = uuid.uuid4().hex
        self.context = canonical(context)
        self.candidate = digest(data)
        self.snapshot = (collector or capture)()
        validate_snapshot(self.snapshot)
        self.used = False

    def consume(self, data, context, attempt):
        unused = not self.used
        self.used = True  # Any attempted consumption invalidates this invocation receipt.
        require(unused and attempt == self.attempt and self.candidate == digest(data)
                and self.context == canonical(context), "dependency_admission_binding_mismatch")
        return {"attemptId": self.attempt, "candidateSha256": self.candidate, "contextSha256": digest(self.context),
                "authorizationObservedAtUtc": self.snapshot["finishedAtUtc"], "freshnessRule": RULE,
                "limitation": "No guarantee against revocation after observation; not release or runtime approval."}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explicit bounded GitHub dependency adoption preflight; no registry or runtime.")
    parser.add_argument("candidate")
    parser.add_argument("--repository", required=True)
    args = parser.parse_args(argv)
    from .validation import validate
    result = {"dependencyPreflightVersion": 1, "startedAtUtc": datetime.now(timezone.utc).isoformat(), "exitCode": 2,
              "transport": "python-default-tls-direct-https", "diagnostics": []}
    try:
        data = Path(args.candidate).read_bytes()
        with tempfile.TemporaryDirectory(prefix="dependency-adoption-") as temporary:
            frozen = Path(temporary) / "candidate.json"
            frozen.write_bytes(data)
            require(validate(frozen, args.repository)["exitCode"] == 0, "dependency_candidate_invalid")
        candidate = strict_json(data)
        require("reconciliation" in candidate.get("dependencies", {}).get("redis-cart", {}), "dependency_candidate_invalid")
        context = {"mode": "adoption", "inventory": candidate["inventory"], "dependency": candidate["dependencies"]["redis-cart"]["reconciliation"]}
        admission = Admission(data, context)
        result["admission"] = admission.consume(data, context, admission.attempt)
        result["exitCode"] = 0
    except Failure as failure:
        result["diagnostics"] = [failure.code]
    except OSError:
        result["diagnostics"] = ["dependency_input_unavailable"]
    result["finishedAtUtc"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(result, indent=2))
    return result["exitCode"]


if __name__ == "__main__":
    raise SystemExit(main())
