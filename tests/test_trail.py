"""Pinned intake regression and fake runtime tests. Never contact Docker or registry."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import socket
import tempfile
import unittest
from unittest.mock import patch

import test_validation as fixtures
from test_smoke import Clock
from container_platform import compose, intake, smoke, trail, trail_smoke, redis_check
from container_platform.validation import Failure, load_schema, schema_validator, traceability_errors, validate

ROOT = Path(__file__).resolve().parents[1]


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.read = lambda p: (ROOT / p).read_bytes()

    def test_original_bytes_membership_and_associations(self):
        index = intake.verify(self.read)
        self.assertEqual(len(index["results"]), 11)
        self.assertEqual(len({r["build"]["runId"] for r in index["results"]}), 11)
        self.assertEqual(hashlib.sha256(self.read(intake.EVIDENCE + "/producer/publication-index.json")).hexdigest(), intake.INDEX_HASH)

    def test_changed_exact_bytes_and_missing_original_fail(self):
        for suffix in ("producer/publication-index.json", "producer/full-plan.json", "producer/source-release.json"):
            with self.subTest(suffix=suffix), self.assertRaises(Failure):
                intake.verify(lambda p: self.read(p) + (b" " if p.endswith(suffix) else b""))
        with self.assertRaises(FileNotFoundError):
            intake.verify(lambda p: b"" if p.endswith("absent") else self.missing(p))

    def missing(self, p):
        if p.endswith("frontend.result.json"):
            raise FileNotFoundError()
        return self.read(p)

    def test_unsupported_metadata_and_wrong_producing_association(self):
        # Change a parsed view after hashing to exercise semantic checks independently
        # of the stronger immutable-byte trust anchor.
        from container_platform.validation import strict_json
        for field in ("buildResultVersion", "build", "sourceRevision", "planSha256"):
            def changed(data):
                obj = strict_json(data)
                if isinstance(obj, dict) and obj.get("componentId") == "frontend" and "buildResultVersion" in obj:
                    if field == "build":
                        obj[field]["runId"] = 1
                    else:
                        obj[field] = 999
                return obj
            with self.subTest(field=field), patch.object(intake, "strict_json", side_effect=changed), self.assertRaises(Failure):
                intake.verify(self.read)

    def test_safe_paths(self):
        for value in ("../x", "/x", "C:/x", "a\\b", "a//b", "a/./b"):
            with self.subTest(value=value), self.assertRaises(Failure):
                intake.safe_path(value)

    def test_deterministic_derivation_pending_and_schema_separation(self):
        candidate, inventory = intake.derive(self.read, "a" * 40)
        self.assertEqual((candidate, inventory), intake.derive(self.read, "a" * 40))
        self.assertEqual(inventory, json.loads((ROOT / "inventories/trail-supply-v1.json").read_bytes()))
        self.assertEqual(candidate["intake"], inventory["intake"])
        candidate["intake"]["sourceRevision"] = "b" * 40
        self.assertEqual(inventory["intake"]["sourceRevision"], intake.SOURCE)
        self.assertEqual(intake.LINK["sourceRevision"], intake.SOURCE)
        candidate, inventory = intake.derive(self.read, "a" * 40)
        self.assertFalse(list(schema_validator(load_schema(2)).iter_errors(candidate)))
        self.assertTrue(list(schema_validator(load_schema(1)).iter_errors(candidate)))
        self.assertEqual([e["code"] for e in traceability_errors(candidate)],
                         ["dependency_publication_pending", "dependency_equality_unverified"])
        with self.assertRaises(Failure):
            intake.derive(lambda p: self.read(p) + (b" " if p.endswith("redis.runtime.json") else b""), "a" * 40)

    def test_trail_model_security_and_load_isolation(self):
        c, i = intake.derive(self.read, "a" * 40)
        p = compose.load_profile(trail.PROFILE)
        model = compose.model(c, i, p, False)
        redis = model["services"]["redis-cart"]
        source = json.loads(self.read(intake.EVIDENCE + "/aml/redis.source-v2.json"))
        runtime = json.loads(self.read(intake.EVIDENCE + "/aml/redis.runtime.json"))
        self.assertEqual(redis["image"], source["canonical"]["repository"] + "@" + source["canonical"]["manifestDigest"])
        self.assertEqual(redis["user"], runtime["user"])
        self.assertEqual(redis["read_only"], runtime["readOnlyRoot"])
        self.assertEqual(redis["command"], runtime["command"])
        self.assertEqual(redis["cpus"], int(runtime["resources"]["limits"]["cpu"].removesuffix("m")) / 1000)
        self.assertEqual(redis["mem_limit"], runtime["resources"]["limits"]["memory"].replace("Mi", "m"))
        self.assertEqual(redis["stop_grace_period"], str(runtime["shutdownSeconds"]) + "s")
        self.assertEqual(redis["cap_drop"], ["ALL"])
        self.assertEqual(redis["security_opt"], ["no-new-privileges:true"])
        uid, gid = runtime["user"].split(":")
        self.assertIn("uid=" + uid + ",gid=" + gid + ",mode=0700", redis["tmpfs"][0])
        self.assertNotIn("volumes", redis)
        self.assertEqual(model["services"]["loadgenerator"]["profiles"], ["load"])
        self.assertEqual(model["services"]["loadgenerator"]["environment"]["USERS"], "2")
        self.assertFalse(any("build" in s for s in model["services"].values()))
        with self.assertRaises(Failure):
            compose.model(c, i, p, True)
        report = compose.render("absent", ".", trail.PROFILE, "absent", inspection_only=True)
        self.assertEqual(report["diagnostics"], ["inspection_profile_unsupported"])


class V2GitTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.ValidationTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.repo = self.fixture.repo
        self.fixture.git("config", "core.longpaths", "true")
        shutil.copytree(ROOT / intake.EVIDENCE, self.repo / intake.EVIDENCE)
        candidate, inventory = intake.derive(lambda p: (ROOT / p).read_bytes(), "a" * 40)
        p = self.repo / "inventories/trail-supply-v1.json"
        p.write_text(json.dumps(inventory))
        # -text keeps the original LF bytes on Windows as well.
        (self.repo / ".gitattributes").write_text("docs/evidence/issue-19/** -text\n")
        self.fixture.git("add", ".")
        self.fixture.git("commit", "-qm", "test: pin intake")
        candidate["inventory"]["revision"] = self.fixture.git("rev-parse", "HEAD").decode().strip()
        self.candidate = candidate

    def evaluate(self):
        self.fixture.input.write_text(json.dumps(self.candidate))
        return validate(self.fixture.input, self.repo)

    def test_immutable_evidence_eligibility_no_exception_and_no_docker(self):
        report = self.evaluate()
        self.assertTrue(all(c["status"] == "pass" for c in report["checks"][:-1]), report)
        self.assertEqual(report["exitCode"], 1)
        self.assertEqual([d["code"] for d in report["checks"][-1]["diagnostics"]],
                         ["dependency_publication_pending", "dependency_equality_unverified"])
        # Working-tree modifications must not replace immutable evidence.
        (self.repo / intake.EVIDENCE / "producer/publication-index.json").write_text("invalid")
        self.assertEqual(report, self.evaluate())
        with patch.object(smoke, "Docker", side_effect=AssertionError("Docker forbidden")):
            result = smoke.run(self.fixture.input, self.repo, trail.PROFILE, execute=True,
                               docker_factory=lambda *a: self.fail("Docker forbidden"))
        self.assertEqual(result["runtimeOutcome"], "validation_failed")
        self.assertEqual(result["cleanup"]["outcome"], "not_required")

    def test_forged_pending_status_and_wrong_allowlist_rejected(self):
        for field, value in (("publicationStatus", "published"), ("equality", "verified")):
            original = copy.deepcopy(self.candidate)
            self.candidate["dependencies"]["redis-cart"][field] = value
            self.assertIn("intake_mismatch", json.dumps(self.evaluate()))
            self.candidate = original
        self.candidate["components"][0]["image"]["repository"] = "docker.io/dmitryzhuravlev/trail-supply-unreviewed"
        self.assertIn("repository_disallowed", json.dumps(self.evaluate()))


class TrailSession:
    def __init__(self, bad=False):
        self.quantity, self.currency, self.bad = 0, "USD", bad

    def request(self, path, deadline, form=None):
        if path == "/":
            return '<h1>Trail Supply</h1><a href="/product/0PUK6V6EV0">Trail Lantern</a>'
        if path.startswith("/product/"):
            return '<h1>Trail Lantern</h1><input name="product_id" value="0PUK6V6EV0">'
        if path == "/setCurrency":
            self.currency = form["currency_code"]
        if path == "/cart/empty":
            self.quantity = 0
        if path == "/cart" and form:
            self.quantity += int(form["quantity"])
        if path == "/cart/checkout":
            self.quantity = 0
            return '<h1>Adventure, confirmed.</h1><dl><dt>Confirmation #</dt><dd>12345678-abcd</dd><dt>Simulated tracking #</dt><dd>TRACK123</dd><dt>Demo total</dt><dd>76.95 EUR</dd></dl>'
        if self.quantity:
            total = "0.00" if self.bad else "86.99" if self.currency == "USD" else "76.95"
            return f'Trail Lantern SKU 0PUK6V6EV0 Quantity: 2 <dl><dt>Total <span>{self.currency}</span></dt><dd>{total}</dd><dt>Shipping estimate</dt><dd>7.95</dd></dl>'
        return "Your cart is taking a breather."


class IdentityDocker:
    """One existing container/image's selected Docker metadata; no subprocesses."""
    project = "cp-smoke-test"

    def __init__(self, name="frontend", labels=True):
        self.labels = labels
        self.state = {"image": "sha256:" + "a" * 64, "reference": "docker.io/example/" + name + "@sha256:" + "b" * 64,
                      "project": self.project, "service": name, "restarts": 0, "oom": False, "state": "running", "exit": 0}
        self.image = {"id": self.state["image"], "digests": [self.state["reference"]],
                      "os": "linux", "arch": "amd64", "source": intake.SOURCE if labels else None}

    def compose(self, args, deadline):
        return 0, b"a" * 64

    def raw(self, args, deadline):
        if args[0] == "image" and not self.labels and "index .Config.Labels" in args[-2]:
            # Docker's Go template fails on an index into null image labels.
            return 1, b""
        return 0, json.dumps(self.state if args[0] == "inspect" else self.image).encode()


class TrailRuntimeTests(unittest.TestCase):
    def test_runner_stages_identities_and_cleanup_on_load_boundaries(self):
        # Ordinary eligibility remains blocked in real-input tests above. This fake
        # renderer supplies a synthetic eligible boundary solely to test orchestration.
        read = lambda p: (ROOT / p).read_bytes()
        candidate, inventory = intake.derive(read, "a" * 40)
        index = intake.verify(read)
        model = compose.model(candidate, inventory, compose.load_profile(trail.PROFILE), False)
        configs = trail.expected_configs(index)
        class Fake:
            def __init__(self, project, directory, clock):
                self.project, self.calls, self.started, self.stopped = project, [], set(), False
                self.clock, self.latency_applied = clock, False
            def compose(self, args, deadline):
                self.calls.append(args)
                if args[:2] == ["--profile", "load"]:
                    return 0, json.dumps(model).encode()
                if args[0] == "up":
                    names = set(args[args.index("never") + 1:]) - {"--no-deps"}
                    self.started.update(names)
                    if "loadgenerator" in names and mode == "interrupt":
                        raise KeyboardInterrupt()
                if args[0] == "stop":
                    self.stopped = True
                if args[0] == "ps":
                    if "--quiet" in args:
                        return 0, hashlib.sha256(args[-1].encode()).hexdigest().encode()
                    names = ["loadgenerator"] if args[-1] == "loadgenerator" else sorted(self.started)
                    return 0, json.dumps([{"Service": n, "State": "exited" if n == "loadgenerator" and self.stopped else "running",
                                           "Image": model["services"][n]["image"], "ExitCode": 0} for n in names]).encode()
                if args[0] == "logs":
                    return 0, b'{"severity":"INFO","message":"private"}'
                return 0, b""
            def raw(self, args, deadline):
                if args[0] == "version":
                    return 0, b'{"Os":"linux","Arch":"amd64"}'
                if args[0] == "context":
                    return 0, b'"npipe:////./pipe/dockerDesktopLinuxEngine"'
                if args[0] == "inspect":
                    n = next(n for n in self.started if hashlib.sha256(n.encode()).hexdigest() == args[-1])
                    if n == "loadgenerator" and not self.stopped and not self.latency_applied:
                        self.latency_applied = True
                        self.clock.now += {"late_inspect": 31, "load_timeout": 76}.get(mode, 0)
                    return 0, json.dumps({"image": configs[n], "reference": model["services"][n]["image"], "restarts": 0,
                        "oom": False, "state": "exited" if n == "loadgenerator" and self.stopped else "running",
                        "exit": 0, "project": self.project, "service": n}).encode()
                if args[0] == "image":
                    n = next(n for n in self.started if model["services"][n]["image"] == args[-1])
                    return 0, json.dumps({"id": configs[n], "digests": [args[-1]], "source": intake.SOURCE,
                                          "os": "linux", "arch": "amd64"}).encode()
                return 0, b""
        for mode in ("success", "interrupt", "late_inspect", "load_timeout"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                p = Path(temp) / "candidate.json"
                p.write_text(json.dumps(candidate))
                def rendered(candidate_path, repository, profile, output, **kwargs):
                    Path(output).write_text(json.dumps(model))
                    return {"exitCode": 0, "validation": {"exitCode": 0, "checks": [{"status": "pass"}] * 8}}
                clock, instances = Clock(), []
                def factory(*args):
                    d = Fake(*args)
                    instances.append(d)
                    return d
                with patch.object(smoke, "render", side_effect=rendered), patch.object(smoke, "port_available"), patch.object(intake, "verify", return_value=index):
                    report = smoke.run(p, ROOT, trail.PROFILE, execute=True, docker_factory=factory,
                                       session_factory=lambda c: TrailSession(), clock=clock, sleep=clock.sleep)
                self.assertEqual(report["exitCode"], {"interrupt": 130, "load_timeout": 3}.get(mode, 0), report)
                self.assertEqual(report["cleanup"]["outcome"], "success")
                json.dumps(report)  # Failures still return a serializable report.
                d = instances[0]
                startup = next(c for c in d.calls if c[0] == "up")
                self.assertNotIn("loadgenerator", startup)
                self.assertIn(["down", "--volumes", "--remove-orphans", "--timeout", "20"], d.calls)
                if mode in ("success", "late_inspect"):
                    self.assertEqual(clock.now, 31 if mode == "late_inspect" else 30)
                    self.assertEqual(report["loadStage"]["termination"], "verified")
                    self.assertEqual(len(report["identityObservations"]), 11)
                    self.assertNotIn("private", json.dumps(report))
                if mode == "load_timeout":
                    self.assertIn("deadline_exceeded", report["diagnostics"])

    def test_semantics_and_wrong_currency_amount(self):
        results = []
        trail_smoke.flow(TrailSession(), 60, results)
        self.assertEqual(len(results), 6)
        self.assertFalse(any("payment" in r for r in results))
        with self.assertRaisesRegex(smoke.SmokeError, "usd_total_failed"):
            trail_smoke.flow(TrailSession(bad=True), 60, [])
        for value in ("-76.95", "1,076.95", "1076.95", "76.950", "76.95 1", "secret 76.95"):
            self.assertFalse(trail_smoke.amount(value, "76.95"), value)

    def test_bounded_sanitized_diagnostics(self):
        class Fake:
            def compose(self, args, deadline):
                assert "50" in args
                return 0, b'{"severity":"ERROR","category":"dependency","message":"secret cookie customer"}\n{"severity":"WARN"}\nraw secret'
        report = trail_smoke.diagnostics(Fake(), ["frontend"], 60)
        self.assertEqual(report[0]["severityCounts"]["ERROR"], 1)
        self.assertNotIn("secret", json.dumps(report))

    def test_actual_identity_restart_and_oom(self):
        d = IdentityDocker()
        images, configs = {"frontend": d.state["reference"]}, {"frontend": d.state["image"]}
        self.assertEqual(trail_smoke.identities(d, images, configs, 60)[0]["restartCount"], 0)
        for key, value in (("restarts", 1), ("oom", True), ("image", "sha256:" + "c" * 64), ("project", "other")):
            original = d.state
            d.state = {**original, key: value}
            with self.subTest(key=key), self.assertRaises(smoke.SmokeError):
                trail_smoke.identities(d, images, configs, 60)
            d.state = original

    def test_docker_hub_repo_digest_alias_keeps_exact_identity(self):
        d = IdentityDocker()
        images, configs = {"frontend": d.state["reference"]}, {"frontend": d.state["image"]}
        for digest in (images["frontend"], images["frontend"].removeprefix("docker.io/")):
            d.image["digests"] = [digest]
            self.assertEqual(len(trail_smoke.identities(d, images, configs, 60)), 1)
        for digest in ("docker.io.evil/example/frontend@sha256:" + "b" * 64,
                       "other.example/example/frontend@sha256:" + "b" * 64,
                       "example/other@sha256:" + "b" * 64,
                       "example/frontend@sha256:" + "c" * 64,
                       "example/frontend:latest", None, {}):
            d.image["digests"] = [digest]
            with self.subTest(digest=digest), self.assertRaisesRegex(smoke.SmokeError, "actual_image_identity_mismatch"):
                trail_smoke.identities(d, images, configs, 60)
        d.image["digests"] = [images["frontend"].removeprefix("docker.io/")]
        for field, value, code in (("id", "sha256:" + "c" * 64, "actual_image_identity_mismatch"),
                                   ("source", "c" * 40, "actual_source_identity_mismatch")):
            original = d.image[field]
            d.image[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(smoke.SmokeError, code):
                trail_smoke.identities(d, images, configs, 60)
            d.image[field] = original

    def test_redis_null_labels_and_first_party_source_requirement(self):
        d = IdentityDocker("redis-cart", labels=False)
        self.assertEqual(len(trail_smoke.identities(d, {"redis-cart": d.state["reference"]},
                                                   {"redis-cart": d.state["image"]}, 60)), 1)
        d = IdentityDocker(labels=False)
        with self.assertRaisesRegex(smoke.SmokeError, "image_inspect_failed"):
            trail_smoke.identities(d, {"frontend": d.state["reference"]}, {"frontend": d.state["image"]}, 60)

    def test_load_inspection_crosses_interval_without_negative_sleep(self):
        clock, sleeps, calls = Clock(), [], []
        class Fake:
            def compose(self, args, deadline):
                calls.append(args)
                if args[0] == "ps":
                    return 0, b'[{"Service":"loadgenerator","State":"exited","ExitCode":0}]'
                return 0, b""
        def inspect(*args, **kwargs):
            clock.now += 31
        def sleep(delay):
            self.assertGreater(delay, 0)
            sleeps.append(delay)
            clock.sleep(delay)
        with patch.object(trail_smoke, "identities", side_effect=inspect):
            trail_smoke.load(Fake(), {}, {}, 75, clock, sleep, [])
        self.assertEqual(sleeps, [])
        self.assertIn(["stop", "--timeout", "20", "loadgenerator"], calls)

    def test_load_duration_stop_and_failure(self):
        clock = Clock()
        class Fake:
            def __init__(self):
                self.calls = []
            def compose(self, args, deadline):
                self.calls.append(args)
                if args[0] == "ps":
                    return 0, b'[{"Service":"loadgenerator","State":"exited","ExitCode":0}]'
                return 0, b""
        d, observations = Fake(), []
        with patch.object(trail_smoke, "identities", return_value=[{"state": "running"}]):
            trail_smoke.load(d, {}, {}, 75, clock, clock.sleep, observations)
        self.assertEqual(clock.now, 30)
        self.assertIn(["stop", "--timeout", "20", "loadgenerator"], d.calls)
        with patch.object(trail_smoke, "identities", side_effect=smoke.SmokeError("bad_image")), self.assertRaises(smoke.SmokeError):
            trail_smoke.load(d, {}, {}, 100, clock, clock.sleep, [])


class RedisObservationTests(unittest.TestCase):
    def test_integrity_platform_equality_without_layers_or_eligibility(self):
        import test_registry as r
        from container_platform import registry
        image, outcomes, manifest = r.fixture()
        class Transport:
            def get(self, url, headers, kind, budget, blob_path=None):
                self.calls.append((url, kind))
                return outcomes[url.rsplit("/", 1)[-1]]
            def __init__(self):
                self.calls = []
        transport = Transport()
        with patch.object(redis_check, "REDIS_MANIFEST", image["digest"]), patch.object(redis_check, "REDIS_CONFIG", manifest["config"]["digest"]):
            report = redis_check.observe(transport)
        self.assertEqual(report["exitCode"], 0, report)
        self.assertTrue(all(report["predicates"].values()))
        self.assertFalse(report["eligibility"])
        self.assertEqual(report["publicationStatus"], "pending")
        self.assertEqual(len(transport.calls), 4)
        self.assertEqual({kind for _, kind in transport.calls}, {"manifest", "config"})
        with patch.object(redis_check, "Transport", side_effect=registry.RegistryFailure("registry_tls_error")):
            report = redis_check.observe()
        self.assertEqual(report["diagnostics"], ["registry_tls_error"])


if __name__ == "__main__":
    unittest.main()
