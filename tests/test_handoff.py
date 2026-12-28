"""Offline handoff tests. All invented approvals/charts remain synthetic test data."""

import copy
import gzip
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tarfile
import unittest
from unittest.mock import patch

from container_platform import handoff
from container_platform.dependency import canonical, digest
from container_platform.release_approval import ACCEPTANCE, OWNER, schema_check, verify_snapshot
from container_platform.sre_verify import (chart_inputs, documents, helm_render, input_hashes,
                                           inspect_templates, verify, verify_resources)
from container_platform.validation import Failure

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/evidence/issue-21/baseline-descriptor.json"
FIXTURE = ROOT / "tests/fixtures/gitops/synthetic-compatible"
HELM = shutil.which("helm")


def descriptor():
    return json.loads(BASELINE.read_bytes())


def failure(test, code, function, *args):
    with test.assertRaises(Failure) as caught:
        function(*args)
    test.assertEqual(caught.exception.code, code)


def synthetic_snapshot():
    """Fabricated API observation solely for unit tests, never release evidence."""
    d = descriptor()
    decision = {"scope": "gitops-review-only", "release": d["release"], "reviewedImplementationRevision": "a" * 40}
    body = "SYNTHETIC TEST ONLY\n" + ACCEPTANCE + "\n```json\n" + json.dumps(decision) + "\n```"
    review = {"id": 123, "url": "https://github.com/DimitryZH/container-platform/pull/999#pullrequestreview-123",
              "authorId": OWNER, "commitId": "a" * 40, "body": body, "bodySha256": digest(body.encode()), "state": "COMMENTED"}
    snapshot = {"approvalSnapshotVersion": 1, "repository": "DimitryZH/container-platform", "ownerId": OWNER,
                "ownerType": "User", "prNumber": 999, "observedAt": "2026-12-27T00:00:00Z",
                "reviewedImplementationRevision": "a" * 40, "collectionsComplete": True,
                "review": review, "dismissedReviewIds": [], "subsequentOwnerDecisions": []}
    return snapshot


def approval_reference(snapshot):
    return {"sha256": digest(canonical(snapshot)), "url": snapshot["review"]["url"], "reviewId": snapshot["review"]["id"]}


class ApprovalTests(unittest.TestCase):
    def test_explicit_commented_owner_review_is_historical_only(self):
        s = synthetic_snapshot()
        r = verify_snapshot(canonical(s), approval_reference(s), descriptor()["release"])
        self.assertEqual(r["status"], "verified-as-observed")
        self.assertEqual(r["currentAuthorization"], "not checked offline")
        self.assertEqual(r["deploymentAuthorization"], "not granted")

    def test_rejects_authority_state_hash_scope_body_and_bindings(self):
        for mutation, code in [
            (lambda s: s.update(ownerId=42), "approval_authority_unsupported"),
            (lambda s: s["review"].update(authorId=42), "approval_authority_unsupported"),
            (lambda s: s["review"].update(state="DISMISSED"), "approval_review_mismatch"),
            (lambda s: s["review"].update(bodySha256="0" * 64), "approval_review_mismatch"),
            (lambda s: s["review"].update(commitId="b" * 40), "approval_review_mismatch"),
            (lambda s: s.update(collectionsComplete=False), "approval_observation_incomplete"),
            (lambda s: s.update(dismissedReviewIds=[123]), "approval_withdrawn"),
        ]:
            with self.subTest(code=code):
                s = synthetic_snapshot(); mutation(s)
                failure(self, code, verify_snapshot, canonical(s), approval_reference(s), descriptor()["release"])
        for replacement, code in [("I approve implementation only.", "approval_acceptance_missing"),
                                  (ACCEPTANCE.replace("only.", "and deployment."), "approval_acceptance_missing")]:
            s = synthetic_snapshot(); s["review"]["body"] = s["review"]["body"].replace(ACCEPTANCE, replacement)
            s["review"]["bodySha256"] = digest(s["review"]["body"].encode())
            failure(self, code, verify_snapshot, canonical(s), approval_reference(s), descriptor()["release"])
        s = synthetic_snapshot(); release = descriptor()["release"]; release["sha256"] = "b" * 64
        failure(self, "approval_binding_mismatch", verify_snapshot, canonical(s), approval_reference(s), release)
        failure(self, "approval_hash_mismatch", verify_snapshot, canonical(s), {**approval_reference(s), "sha256": "0" * 64}, descriptor()["release"])

    def test_explicit_withdrawal_and_supersession(self):
        for action in ("withdrawn", "superseded"):
            s = synthetic_snapshot()
            s["subsequentOwnerDecisions"] = [{"authorId": OWNER, "replacesReviewId": 123,
                                               "action": action, "url": "https://github.com/test", "bodySha256": "a" * 64}]
            failure(self, "approval_" + action, verify_snapshot, canonical(s), approval_reference(s), descriptor()["release"])


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values, cls.identities, cls.profile = handoff.release_inputs(descriptor(), ROOT)

    def test_canonical_identity_complete_mapping_and_disabled_identity(self):
        self.assertEqual(len(self.values), 12)
        self.assertEqual(sum(i["class"] == "first-party" for i in self.identities), 11)
        self.assertFalse(next(i for i in self.identities if i["component"] == "loadgenerator")["active"])
        self.assertEqual(self.values["redis"]["image"]["digest"], "sha256:1cf73a2f04808e55a8bd2f5706c2aa0ebb0f71938f93deb7af79f48311cd5cb9")

    def test_descriptor_strict_no_hidden_overrides_or_membership(self):
        schema_check(descriptor(), "gitops-handoff-v1.schema.json")
        for scope, key in [(None, "images"), ("sre", "parameters"), ("renderer", "set"), ("release", "components")]:
            d = descriptor(); (d[scope] if scope else d)[key] = []
            failure(self, "handoff_schema_invalid", schema_check, d, "gitops-handoff-v1.schema.json")

    def test_wrong_release_and_profile_hash(self):
        d = descriptor(); d["release"]["revision"] = "b" * 40
        failure(self, "handoff_release_mismatch", handoff.release_inputs, d, ROOT)
        d = descriptor(); d["profile"]["sha256"] = "b" * 64
        with patch.object(handoff, "validate", return_value={"exitCode": 0}):
            failure(self, "handoff_profile_mismatch", handoff.release_inputs, d, ROOT)

    def test_profile_missing_extra_duplicate_mapping(self):
        for mutation in [lambda p: p["components"].pop("cartservice"),
                         lambda p: p["components"].update(extra={"alias": "extra"}),
                         lambda p: p["components"]["cartservice"].update(alias="frontend")]:
            p = copy.deepcopy(self.profile); mutation(p); raw = canonical(p)
            d = descriptor(); d["profile"]["sha256"] = digest(raw)
            with patch.object(handoff, "profile_bytes", return_value=raw), patch.object(handoff, "validate", return_value={"exitCode": 0}):
                failure(self, "handoff_mapping_mismatch", handoff.release_inputs, d, ROOT)

    def test_offline_determinism_and_approval_missing(self):
        # Avoid repeating existing immutable validation here; setUpClass verifies it above.
        with patch.object(handoff, "release_inputs", return_value=(self.values, self.identities, self.profile)), patch("socket.socket", side_effect=AssertionError("network forbidden")):
            a = handoff.evaluate(BASELINE, ROOT); b = handoff.evaluate(BASELINE, ROOT)
        self.assertEqual(canonical(a), canonical(b))
        self.assertEqual(a[1]["result"], "blocked")
        self.assertEqual(a[1]["checks"][1]["diagnostics"][0]["code"], "approval_missing")


@unittest.skipUnless(HELM, "Explicit local Helm prerequisite unavailable; no download attempted")
class HelmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="synthetic-sre-tests-")
        cls.repo = Path(cls.temporary.name)
        shutil.copytree(FIXTURE, cls.repo, dirs_exist_ok=True)
        def git(*args):
            env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
            env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
            return subprocess.check_output(["git", "-C", str(cls.repo), *args], env=env, stderr=subprocess.DEVNULL).decode().strip()
        git("init"); git("add", "."); git("-c", "user.name=Synthetic Test", "-c", "user.email=synthetic@example.invalid", "commit", "-m", "synthetic fixture only")
        cls.d = descriptor(); cls.d["sre"]["revision"] = git("rev-parse", "HEAD")
        cls.inputs = chart_inputs(cls.repo, cls.d["sre"]["revision"], "charts/platform")
        cls.d["sre"]["chartInputsSha256"] = digest(canonical(input_hashes(cls.inputs)))
        for ref in [*cls.d["sre"]["values"], cls.d["sre"]["argoApplication"]]:
            ref["sha256"] = digest(handoff.read_git(cls.repo, cls.d["sre"]["revision"], ref["path"]))
        cls.d["renderer"]["helmVersion"] = subprocess.check_output([HELM, "version", "--template", "{{.Version}}"], text=True).strip()
        cls.profile = json.loads(handoff.profile_bytes())
        manifest = json.loads((ROOT / handoff.MANIFEST).read_bytes())
        cls.values = {cls.profile["components"][c["id"]]["alias"]: {"image": {"repository": c["image"]["repository"], "digest": c["image"]["digest"], "tag": ""}} for c in manifest["components"]}
        cls.effective, cls.resources, cls.provenance = cls.render()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    @classmethod
    def render(cls, inputs=None, overlays=None, renderer=None):
        return helm_render(inputs or cls.inputs, overlays or [b"{}"], cls.values, renderer or cls.d["renderer"], cls.d["sre"], HELM)

    def codes(self, resources=None, effective=None):
        return {d["code"] for d in verify_resources(effective or self.effective, resources or self.resources, self.values, self.profile, self.d["sre"])}

    def test_synthetic_compatible_vendored_chart_and_separate_frontend(self):
        self.assertEqual(self.codes(), set())
        self.assertTrue(self.provenance["vendoredMembers"])
        self.assertTrue(self.provenance["inspection"]["applicationChartUnmodified"])
        self.assertFalse(any(r["metadata"]["name"] == "container-handoff-inspection" for r in self.resources))
        self.assertEqual(verify(self.d, self.repo, self.values, self.profile, helm=HELM)["status"], "pass")

    def test_true_coalescing_order_and_generated_images_last(self):
        e, r, p = self.render(overlays=[b'{"cart":{"environment":{"PORT":"wrong"},"image":{"digest":"wrong"}}}', b'{"cart":{"environment":{"PORT":"7070"}}}'])
        self.assertEqual(e["cart"]["environment"]["PORT"], "7070")
        self.assertEqual(e["cart"]["image"]["digest"], self.values["cart"]["image"]["digest"])
        self.assertEqual(e["cart"]["nodeSelector"]["kubernetes.io/arch"], "amd64")
        self.assertEqual(len(p["orderedValuesSha256"]), 2)

    def test_deterministic_uninstrumented_application_render(self):
        e, r, p = self.render()
        self.assertEqual(p, self.provenance)
        self.assertEqual(r, self.resources)

    def test_vendored_digest_consumption_not_source_template(self):
        inputs = dict(self.inputs)
        archive_name = "charts/synthetic-service-0.1.0.tgz"
        output = io.BytesIO()
        with tarfile.open(fileobj=io.BytesIO(inputs[archive_name]), mode="r:gz") as source, tarfile.open(fileobj=output, mode="w") as target:
            for member in source.getmembers():
                raw = source.extractfile(member).read()
                if member.name.endswith("_helpers.tpl"):
                    self.assertIn(b'printf "%s@%s" .image.repository .image.digest', raw)
                    raw = raw.replace(b'printf "%s@%s" .image.repository .image.digest', b'printf "%s:%s" .image.repository "mutable-tag"')
                member.size = len(raw); target.addfile(member, io.BytesIO(raw))
        inputs[archive_name] = gzip.compress(output.getvalue(), mtime=0)
        # A correct unused source sibling cannot repair the actual vendored templates.
        sibling = self.repo / "charts/synthetic-service/templates/_helpers.tpl"
        sibling.parent.mkdir(parents=True, exist_ok=True)
        sibling.write_text('{{ define "unused.source" }}correct digest support{{ end }}', encoding="utf-8")
        _, resources, _ = self.render(inputs=inputs)
        self.assertIn("digest_not_consumed", self.codes(resources=resources))
        inputs = {k: v for k, v in self.inputs.items() if not k.endswith(".tgz")}
        failure(self, "helm_render_failed", self.render, inputs)

    def test_missing_helm_and_version_mismatch(self):
        from container_platform.sre_verify import helm_render
        failure(self, "helm_unavailable", helm_render, self.inputs, [b"{}"], self.values, self.d["renderer"], self.d["sre"], str(self.repo / "absent-helm"))
        failure(self, "helm_version_mismatch", self.render, None, None, {**self.d["renderer"], "helmVersion": "v3.0.0"})

    def test_rendered_resource_failures(self):
        def workload(rs, name):return next(r for r in rs if r["metadata"]["name"] == name and r["kind"] in ("Deployment", "Rollout"))
        cases = [
            ("digest_not_consumed", lambda r: workload(r,"cart")["spec"]["template"]["spec"]["containers"][0].update(image="docker.io/other:latest")),
            ("unexpected_image", lambda r: workload(r,"cart")["spec"]["template"]["spec"].update(initContainers=[{"name":"extra","image":"example.invalid/init@sha256:"+"a"*64}])),
            ("platform_constraint_missing", lambda r: workload(r,"cart")["spec"]["template"]["spec"].pop("nodeSelector")),
            ("redis_runtime_mismatch", lambda r: workload(r,"redis")["spec"].update(replicas=2)),
            ("redis_runtime_mismatch", lambda r: workload(r,"redis")["spec"]["template"]["spec"]["containers"][0]["securityContext"].update(allowPrivilegeEscalation=True)),
            ("redis_runtime_mismatch", lambda r: workload(r,"redis")["spec"]["template"]["spec"].update(volumes=[{"name":"redis-data","hostPath":{"path":"/data"}}])),
            ("runtime_service_mismatch", lambda r: next(x for x in r if x["kind"]=="Service" and x["metadata"]["name"]=="cart")["spec"]["ports"][0].update(targetPort=9999)),
            ("runtime_endpoint_mismatch", lambda r: next(x for x in r if x["kind"]=="ConfigMap" and x["metadata"]["name"]=="frontend-config")["data"].update(CART_SERVICE_ADDR="cartservice:7070")),
            ("runtime_environment_unresolved", lambda r: workload(r,"frontend")["spec"]["template"]["spec"]["containers"][0].update(env=[{"name":"PORT","valueFrom":{"fieldRef":{"fieldPath":"metadata.name"}}}])),
            ("frontend_selection_mismatch", lambda r: r.append(copy.deepcopy(workload(r,"frontend")))),
            ("baseline_activation_mismatch", lambda r: r.remove(workload(r,"cart"))),
        ]
        for code, mutation in cases:
            with self.subTest(code=code):
                rs=copy.deepcopy(self.resources);mutation(rs);self.assertIn(code,self.codes(resources=rs))

    def test_activation_and_frontend_overrides(self):
        for overlay, code in [(b'{"loadgenerator":{"deployment":{"enabled":true}}}', "loadgenerator_active"),
                              (b'{"frontend":{"rollouts":{"enabled":false}}}', "frontend_selection_mismatch"),
                              (b'{"break":{"enabled":true}}', "fault_fixture_active"),
                              (b'{"redis":{"command":["redis-server"]}}', "redis_runtime_mismatch")]:
            e,r,_=self.render(overlays=[overlay]);self.assertIn(code,self.codes(resources=r,effective=e))

    def test_cart_listener_overrides_from_real_helm_rendering(self):
        # Synthetic chart behavior, not acceptance of an SRE runtime deployment.
        for key in ("ASPNETCORE_URLS", "DOTNET_URLS", "URLS", "urls",
                    "HTTP_PORTS", "DOTNET_HTTP_PORTS", "ASPNETCORE_HTTPS_PORTS",
                    "Kestrel__Endpoints__Grpc__Url", "ASPNETCORE_Kestrel__Endpoints__Grpc__Url"):
            with self.subTest(key=key):
                overlay = canonical({"cart": {"environment": {key: "http://+:9999"}}})
                effective, resources, _ = self.render(overlays=[overlay])
                config = next(r for r in resources if r["kind"] == "ConfigMap" and r["metadata"]["name"] == "cart-config")
                self.assertEqual(config["data"]["ASPNETCORE_HTTP_PORTS"], "7070")
                self.assertEqual(config["data"][key], "http://+:9999")
                self.assertIn("runtime_endpoint_override", self.codes(resources=resources, effective=effective))

    def test_cart_direct_env_and_host_argument_overrides(self):
        for field, value in (("env", [{"name": "ASPNETCORE_URLS", "value": "http://+:9999"}]),
                             ("args", ["--urls", "http://+:9999"]),
                             ("command", ["dotnet", "cartservice.dll", "--urls=http://+:9999"])):
            with self.subTest(field=field):
                resources = copy.deepcopy(self.resources)
                cart = next(r for r in resources if r["kind"] == "Deployment" and r["metadata"]["name"] == "cart")
                cart["spec"]["template"]["spec"]["containers"][0][field] = value
                self.assertIn("runtime_endpoint_override", self.codes(resources=resources))

    def test_chart_and_input_hashes_and_argo_overrides(self):
        d=copy.deepcopy(self.d);d["sre"]["chartInputsSha256"]="0"*64
        self.assertEqual(verify(d,self.repo,self.values,self.profile,helm=HELM)["diagnostics"][0]["code"],"sre_chart_hash_mismatch")
        d=copy.deepcopy(self.d);d["sre"]["values"][0]["sha256"]="0"*64
        self.assertEqual(verify(d,self.repo,self.values,self.profile,helm=HELM)["diagnostics"][0]["code"],"handoff_hash_mismatch")
        from container_platform import sre_verify
        original=sre_verify.checked_input
        def hidden(repo,rev,ref):
            raw=original(repo,rev,ref)
            if ref==self.d["sre"]["argoApplication"]:
                app=json.loads(raw);app["spec"]["sources"][0]["helm"]["parameters"]=[{"name":"cart.image.tag","value":"hidden"}];return canonical(app)
            return raw
        with patch.object(sre_verify,"checked_input",side_effect=hidden):
            self.assertEqual(verify(self.d,self.repo,self.values,self.profile,helm=HELM)["diagnostics"][0]["code"],"sre_argo_overrides_unsupported")


class ParsingTests(unittest.TestCase):
    def test_missing_helm_is_explicit_without_download(self):
        with tempfile.TemporaryDirectory() as temporary:
            failure(self, "helm_unavailable", helm_render, {"Chart.yaml": b"apiVersion: v2\nname: synthetic\nversion: 0.1.0\n"},
                    [b"{}"], {}, descriptor()["renderer"], descriptor()["sre"], str(Path(temporary) / "absent-helm"))

    def test_yaml_duplicate_keys_and_aliases(self):
        for raw in (b"a: 1\na: 2\n", b"a: &x [1]\nb: *x\n"):
            failure(self,"sre_yaml_invalid",documents,raw)

    def test_dynamic_templates_rejected(self):
        expressions = (b"lookup", b"now", b"randAlphaNum", b"getHostByName", b"tpl",
                       b"randInt 0 100000", b'ago (toDate "2006-01-02" "2020-01-01")',
                       b'durationRound (toDate "2006-01-02" "2020-01-01")',
                       b'date "2006" nil', b'dateInZone "2006" nil "UTC"',
                       b'date_in_zone "2006" nil "UTC"', b'htmlDate nil', b'htmlDateInZone nil "UTC"',
                       b'shuffle "abc"', b'genPrivateKey "rsa"', b'genCAWithKey "ca" 365 "key"',
                       b'genSelfSignedCertWithKey "cn" nil nil 365 "key"',
                       b'genSignedCertWithKey "cn" nil nil 365 .ca "key"',
                       b'encryptAES "key" "value"', b'bcrypt "value"', b'htpasswd "user" "password"')
        for expression in expressions:
            raw = b"{{ " + expression + b" }}"
            for vendored in (False, True):
                with self.subTest(expression=expression, vendored=vendored):
                    if vendored:
                        output = io.BytesIO()
                        with tarfile.open(fileobj=output, mode="w:gz") as archive:
                            member = tarfile.TarInfo("service/templates/a.yaml")
                            member.size = len(raw)
                            archive.addfile(member, io.BytesIO(raw))
                        inputs = {"charts/service.tgz": output.getvalue()}
                    else:
                        inputs = {"templates/a.yaml": raw}
                    failure(self, "sre_template_unsupported", inspect_templates, inputs)

    def test_explicit_date_transformation_remains_supported(self):
        self.assertEqual(inspect_templates({"templates/a.yaml": b'{{ toDate "2006-01-02" "2020-01-01" | unixEpoch }}'}), {})


if __name__ == "__main__":
    unittest.main()
