"""Offline dependency reconciliation and invocation-bound admission regressions."""

import base64
import copy
import contextlib
import io
import json
from pathlib import Path
import shutil
import time
import tempfile
import unittest
from urllib import error
from unittest.mock import patch

from container_platform import dependency as d, intake, validation, smoke, trail
from container_platform.smoke_transport import SmokeError
from container_platform.validation import Failure
import test_validation as fixtures

ROOT = Path(__file__).resolve().parents[1]


def snapshot():
    return json.loads((ROOT / d.BASE / "owner-decision.json").read_bytes())


class Client:
    def __init__(self):
        self.calls = []
        self.raw = {}
        for path, obj in snapshot()["observations"].items():
            obj = copy.deepcopy(obj)
            if path == "":
                obj = {"full_name": d.REPOSITORY, "owner": {"id": d.OWNER, "type": "User"}}
            elif path == "pulls/40":
                obj["head"] = {"sha": obj["head"], "repo": {"full_name": obj.pop("headRepository")}}
                obj["base"] = {"repo": {"full_name": obj.pop("baseRepository")}}
            elif path.startswith("git/commits/"):
                obj["parents"] = [{"sha": v} for v in obj["parents"]]
            elif path.startswith("contents/"):
                raw = (ROOT / d.BASE / "aml" / obj["path"].rsplit("/", 1)[1]).read_bytes()
                obj = {"path": obj["path"], "type": "file", "encoding": "base64", "content": base64.b64encode(raw).decode()}
            elif path in d.COLLECTIONS or path.endswith(str(d.REVIEW)):
                for row in obj if isinstance(obj, list) else [obj]:
                    if "authorId" in row:
                        row["user"] = {"id": row.pop("authorId")}
                    if "actorId" in row:
                        row["actor"] = {"id": row.pop("actorId")}
            self.raw[path] = obj

    def get(self, path):
        self.calls.append(path)
        key = path.split("?per_page=")[0]
        return copy.deepcopy(self.raw[key]), ""


class DependencyTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_bytes()

    def test_exact_inputs_commented_acceptance_and_determinism(self):
        record, snap = d.verify(self.read)
        self.assertEqual(snap["observations"]["pulls/40/reviews/" + str(d.REVIEW)]["state"], "COMMENTED")
        self.assertEqual(record["mergedRevision"], d.MERGED)
        original, inventory = intake.derive(self.read, "a" * 40)
        candidate, same_inventory = intake.derive(self.read, "a" * 40, reconcile=True)
        self.assertEqual((candidate, same_inventory), intake.derive(self.read, "a" * 40, reconcile=True))
        self.assertEqual(candidate["components"], original["components"])
        self.assertEqual(candidate["intake"], original["intake"])
        self.assertEqual(inventory, same_inventory)
        self.assertEqual(len([c for c in candidate["components"] if c["class"] == "first-party"]), 11)
        self.assertEqual(validation.traceability_errors(candidate), [])
        self.assertEqual(len(validation.traceability_errors(original)), 2)
        self.assertFalse(list(validation.schema_validator(validation.load_schema(2)).iter_errors(candidate)))
        candidate["dependencies"]["redis-cart"]["publicationStatus"] = "published"
        self.assertTrue(list(validation.schema_validator(validation.load_schema(2)).iter_errors(candidate)))

    def test_all_exact_bytes_including_never_executed_attachment(self):
        record, _ = d.verify(self.read)
        for path in record["inputs"]:
            with self.subTest(path=path), self.assertRaises(Failure):
                d.verify(lambda p: self.read(p) + (b" " if p == path else b""))

    def test_authority_review_head_merge_and_changed_merged_bytes(self):
        cases = [
            ("", "ownerId", 1), ("", "ownerType", "Organization"),
            ("pulls/40", "number", 41), ("pulls/40", "head", "b" * 40),
            ("pulls/40", "merged", False), ("pulls/40", "merge_commit_sha", "b" * 40),
            ("pulls/40/reviews/" + str(d.REVIEW), "authorId", 1),
            ("pulls/40/reviews/" + str(d.REVIEW), "id", 1),
            ("pulls/40/reviews/" + str(d.REVIEW), "commit_id", "b" * 40),
            ("pulls/40/reviews/" + str(d.REVIEW), "state", "DISMISSED"),
            ("pulls/40/reviews/" + str(d.REVIEW), "body", "I withdraw this decision"),
            ("pulls/40/reviews/" + str(d.REVIEW), "pull_request_url", d.API + "/pulls/39"),
        ]
        for path, key, value in cases:
            s = snapshot()
            s["observations"][path][key] = value
            with self.subTest(path=path, key=key), self.assertRaises(Failure):
                d.validate_snapshot(s)
        s = snapshot()
        p = "contents/" + next(iter(d.FILES)) + "?ref=" + d.MERGED
        s["observations"][p]["sha256"] = "b" * 64
        with self.assertRaises(Failure):
            d.validate_snapshot(s)

    def test_missing_withdrawn_superseded_ambiguous_and_dismissed(self):
        for mode in ("missing", "withdrawn", "superseded", "ambiguous", "dismissed"):
            s = snapshot()
            obs = s["observations"]
            if mode == "missing":
                obs["pulls/40/reviews"] = []
            elif mode == "dismissed":
                obs["issues/40/timeline"].append({"event": "review_dismissed"})
            elif mode == "superseded":
                review = copy.deepcopy(obs["pulls/40/reviews"][0])
                review["id"] += 1
                obs["pulls/40/reviews"].append(review)
            else:
                obs["issues/40/comments"].append({"authorId": d.OWNER, "body": "withdraw" if mode == "withdrawn" else "new scoped decision", "created_at": s["startedAtUtc"], "updated_at": s["startedAtUtc"]})
            with self.subTest(mode=mode), self.assertRaises(Failure):
                d.validate_snapshot(s)

    def test_invalid_freshness_and_snapshot_structure(self):
        for key, value in (("freshnessRule", "ttl-one-day"), ("startedAtUtc", "2020-01-01"), ("finishedAtUtc", "2026-12-28T00:00:00Z"), ("transport", "insecure")):
            s = snapshot()
            s[key] = value
            with self.subTest(key=key), self.assertRaises(Failure):
                d.validate_snapshot(s)
        s = snapshot()
        s["observations"].pop("pulls/40")
        with self.assertRaises((Failure, KeyError)):
            d.validate_snapshot(s)

    def test_identity_platform_reference_checks_after_hash_validation(self):
        real = d.strict_json
        for field, value in (("platform", "linux/arm64"), ("canonicalRepository", "docker.io/library/redis"), ("manifestDigest", "sha256:" + "b" * 64), ("configDigest", "sha256:" + "b" * 64)):
            def parsed(data):
                obj = real(data)
                if isinstance(obj, dict) and "confirmationVersion" in obj:
                    obj["identity"][field] = value
                return obj
            with self.subTest(field=field), patch.object(d, "strict_json", parsed), self.assertRaises(Failure):
                d.verify(self.read)

    def test_snapshot_checks_have_no_network_or_wall_clock(self):
        class OfflineDate:
            fromisoformat = staticmethod(__import__("datetime").datetime.fromisoformat)
            @staticmethod
            def now(*a, **kw):
                raise AssertionError("wall clock")
        with patch.object(d, "GitHub", side_effect=AssertionError("network")), patch.object(d, "datetime", OfflineDate):
            d.verify(self.read)

    def test_complete_double_observation(self):
        client = Client()
        s = d.capture(client)
        d.validate_snapshot(s)
        self.assertEqual(len(client.calls), 24)

    def test_changing_api_and_incomplete_pagination(self):
        client = Client()
        real = client.get
        def changed(path):
            obj, link = real(path)
            if len(client.calls) > 12 and path == "pulls/40":
                obj["updated_at"] = "2026-12-28T00:00:00Z"
            return obj, link
        client.get = changed
        with self.assertRaisesRegex(Failure, "dependency_observation_changed"):
            d.capture(client)
        client = Client()
        real = client.get
        def incomplete(path):
            obj, link = real(path)
            if "reviews?" in path:
                return obj, '<' + d.API + '/pulls/40/reviews?per_page=100&page=2>; rel="next"'
            return obj, link
        client.get = incomplete
        with self.assertRaisesRegex(Failure, "dependency_pagination_incomplete"):
            d.capture(client)

    def test_full_page_requires_next_numbered_request(self):
        client = Client()
        real = client.get
        def pages(path):
            if path.startswith("issues/40/comments?"):
                client.calls.append(path)
                return ([{"id": i, "body": "external", "user": {"id": 2}, "created_at": "2026-12-27T04:00:00Z", "updated_at": "2026-12-27T04:00:00Z"} for i in range(100)], "") if path.endswith("&page=1") else ([], "")
            return real(path)
        client.get = pages
        d.capture(client)
        self.assertEqual(client.calls.count("issues/40/comments?per_page=100&page=2"), 2)

    def test_invocation_candidate_context_and_single_use_binding(self):
        data = b'{"immutable":"candidate"}'
        context = {"inventory": "immutable-input-set", "mode": "runtime"}
        a = d.Admission(data, context, snapshot)
        b = d.Admission(data, context, snapshot)
        for supplied, ctx, attempt in ((data, context, b.attempt), (data+b" ", context, a.attempt), (data, dict(context, mode="release-check"), a.attempt)):
            with self.assertRaisesRegex(Failure, "dependency_admission_binding_mismatch"):
                a.consume(supplied, ctx, attempt)
        a = d.Admission(data, context, snapshot)
        receipt = a.consume(data, context, a.attempt)
        self.assertEqual(receipt["candidateSha256"], d.digest(data))
        with self.assertRaises(Failure):
            a.consume(data, context, a.attempt)

    def test_api_permissions_rate_limits_and_credentials_are_sanitized(self):
        secret = "synthetic_bearer.token-with~plus+/=="
        for status in (401, 403, 429, 500):
            class Denied:
                def open(self, req, **kw):
                    self.assertion = req.get_header("Authorization")
                    raise error.HTTPError(req.full_url, status, secret, {}, None)
            with patch.dict("os.environ", {"GITHUB_TOKEN": secret}), patch.object(d.request, "build_opener", return_value=Denied()):
                client = d.GitHub()
                with self.assertRaises(Failure) as failure:
                    client.get("")
                self.assertNotIn(secret, str(failure.exception))
                self.assertEqual(failure.exception.code, "dependency_api_rate_or_permission" if status in (403, 429) else "dependency_api_status")
        with patch.dict("os.environ", {"GITHUB_TOKEN": "invalid\nheader"}):
            with self.assertRaisesRegex(Failure, "dependency_credentials_invalid"):
                d.GitHub().get("")

    def test_runtime_context_includes_actual_engine_and_transport(self):
        from container_platform import compose
        candidate, inventory = intake.derive(self.read, "a" * 40)
        model = compose.model(candidate, inventory, compose.load_profile(trail.PROFILE), False)
        images = {n: service["image"] for n, service in model["services"].items()}
        class Fake:
            env = {"DOCKER_CONTEXT": "desktop-linux"}
            def raw(self, args, deadline):
                return 0, {"version": b'{"Os":"linux","Arch":"amd64"}', "context": b'"npipe:////./pipe/native"', "info": b'"engine-identity"', "compose": b'"2.0"'}[args[0]]
            def compose(self, args, deadline):
                return 0, json.dumps(model).encode()
        with patch.object(smoke, "resources", return_value={}), patch.object(smoke, "port_available"):
            context = smoke.prerequisites(Fake(), images, time.monotonic()+5, trail_profile=True, bind_engine=True)
        self.assertEqual(context["engineId"], "engine-identity")
        self.assertEqual(context["transportEnvironment"]["DOCKER_CONTEXT"], "desktop-linux")

    def test_adoption_validates_the_same_frozen_bytes_it_binds(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            data = d.canonical({"dependencies": {"redis-cart": {"reconciliation": {"revision": "a" * 40}}}, "inventory": {"revision": "a" * 40}})
            source.write_bytes(data)
            def validate(frozen, repository):
                self.assertNotEqual(Path(frozen), source)
                self.assertEqual(Path(frozen).read_bytes(), data)
                source.write_bytes(b"changed external file")
                return {"exitCode": 0}
            output = io.StringIO()
            with patch.object(validation, "validate", validate), patch.object(d, "capture", snapshot), contextlib.redirect_stdout(output):
                code = d.main([str(source), "--repository", "."])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue())["admission"]["candidateSha256"], d.digest(data))

    def test_pagination_limit_and_untrusted_next_link_fail_closed(self):
        for mode in ("limit", "external_link"):
            client = Client()
            real = client.get
            def pages(path):
                if path.startswith("issues/40/comments?"):
                    if mode == "external_link":
                        return [], '<https://example.invalid/token>; rel="next"'
                    return [{"id": i} for i in range(100)], ""
                return real(path)
            client.get = pages
            with self.subTest(mode=mode), self.assertRaises(Failure):
                d.capture(client)


class ReconciledGitTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ValidationTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.repo = self.fixture.repo
        self.fixture.git("config", "core.longpaths", "true")
        shutil.copytree(ROOT / intake.EVIDENCE, self.repo / intake.EVIDENCE)
        (self.repo / "docs/redis-reconciliation-proposal.md").write_bytes((ROOT / "docs/redis-reconciliation-proposal.md").read_bytes())
        (self.repo / "inventories/trail-supply-v1.json").write_bytes((ROOT / "inventories/trail-supply-v1.json").read_bytes())
        (self.repo / ".gitattributes").write_text("docs/** -text\n")
        self.fixture.git("add", ".")
        self.fixture.git("commit", "-m", "test: record immutable dependency inputs")
        self.revision = self.fixture.git("rev-parse", "HEAD").decode().strip()
        self.candidate, _ = intake.derive(lambda p: (ROOT / p).read_bytes(), self.revision, reconcile=True)

    def evaluate(self, **kw):
        self.fixture.input.write_text(json.dumps(self.candidate), encoding="utf-8")
        return validation.validate(self.fixture.input, self.repo, **kw)

    def test_offline_snapshot_effective_result_and_identity_forgery(self):
        with patch.object(d, "GitHub", side_effect=AssertionError("network forbidden")):
            report = self.evaluate()
        self.assertEqual(report["exitCode"], 0, report)
        self.assertEqual(report["dependencyAuthorization"]["originalPublicationStatus"], "pending")
        self.assertEqual(report["dependencyAuthorization"]["currentAuthorization"], "not checked offline")
        self.candidate["releaseId"] += "-forged"
        self.assertEqual(self.evaluate()["exitCode"], 1)

    def test_online_check_requires_fresh_authority_and_blocks_registry_on_failure(self):
        with patch.object(d, "capture", side_effect=Failure("dependency_api_rate_or_permission", "denied")), patch("container_platform.registry.inspect_components", side_effect=AssertionError("registry forbidden")):
            # Default collector is resolved at invocation, not captured in a default argument.
            report = self.evaluate(registry=True)
        self.assertEqual(report["exitCode"], 2)
        self.assertIn("dependency_api_rate_or_permission", json.dumps(report))

    def test_changed_dependency_reference_fails(self):
        for field, value in (("revision", "b" * 40), ("sha256", "b" * 64), ("path", d.BASE + "owner-decision.json")):
            original = copy.deepcopy(self.candidate)
            self.candidate["dependencies"]["redis-cart"]["reconciliation"][field] = value
            self.assertEqual(self.evaluate()["exitCode"], 1)
            self.candidate = original

    def test_runtime_admission_blocks_before_mutation_and_rechecks_context(self):
        self.evaluate()
        index = intake.verify(lambda p: (ROOT / p).read_bytes())
        for mode in ("authority_failure", "registry_failure", "context_changed", "interrupted", "admitted"):
            events = []
            def collect():
                events.append("authority")
                if mode == "authority_failure":
                    raise Failure("dependency_api_rate_or_permission", "denied")
                if mode == "interrupted":
                    raise KeyboardInterrupt()
                return snapshot()
            def registry():
                events.append("registry")
                return {"exitCode": 2 if mode == "registry_failure" else 0}
            def prerequisites(*args, **kw):
                events.append("context")
                return {"endpoint": "changed" if mode == "context_changed" and events.count("context") > 1 else "native-engine"}
            class FakeDocker:
                def __init__(self, *args):
                    pass
                def compose(self, args, deadline):
                    events.append(args[0])
                    raise SmokeError("fake_stop_after_admission")
            rendered = {"validation": None, "exitCode": 0, "diagnostics": []}
            with patch.object(d, "capture", collect), patch("container_platform.redis_check.observe", registry), patch.object(smoke, "prerequisites", prerequisites), patch.object(smoke, "render", return_value=rendered), patch.object(intake, "verify", return_value=index):
                result = smoke.run(self.fixture.input, self.repo, trail.PROFILE, execute=True, docker_factory=FakeDocker)
            self.assertEqual("pull" in events, mode == "admitted", (mode, result))
            if mode == "admitted":
                self.assertEqual(events, ["context", "authority", "registry", "context", "pull"])
                self.assertIn("attemptId", result["dependencyAdmission"])
            if mode == "interrupted":
                self.assertEqual(result["exitCode"], 130)
            self.assertEqual(result["cleanup"]["outcome"], "not_required")
