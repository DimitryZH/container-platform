"""Offline SLO contract regressions; fixtures are pinned bytes, never approvals."""
import copy
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from container_platform import handoff, slo_verify
from container_platform.dependency import canonical, digest
from container_platform.release_approval import schema_check, verify_snapshot
from container_platform.sre_verify import chart_inputs, input_hashes, inspect_templates, verify, verify_resources
from test_handoff import ROOT, HELM, descriptor, synthetic_snapshot, approval_reference, failure

EVIDENCE = ROOT / "docs/evidence/slo-contract/sre-6b3e15d/descriptor.json"
FIXTURE = ROOT / "tests/fixtures/gitops/pinned-slo"


def slo_descriptor():
    return json.loads(EVIDENCE.read_bytes())


class SloPolicyTests(unittest.TestCase):
    def test_schema_and_runtime_require_complete_exact_policy(self):
        d = slo_descriptor()
        schema_check(d, "gitops-handoff-v1.schema.json")
        slo_verify.validate_binding(d)
        for mutation, code in [
            (lambda x: x.pop("slo"), "sre_slo_policy_mismatch"),
            (lambda x: x["slo"]["policy"].update(sha256="0" * 64), "sre_slo_policy_mismatch"),
            (lambda x: x["slo"]["inputs"].pop(), "sre_slo_artifact_binding_mismatch"),
            (lambda x: x["slo"]["inputs"].append(x["slo"]["inputs"][0]), "sre_slo_artifact_binding_mismatch"),
            (lambda x: x["slo"]["inputs"][0].update(sha256="0" * 64), "sre_slo_artifact_binding_mismatch"),
            (lambda x: x["sre"]["values"].reverse(), "sre_slo_input_binding_mismatch"),
            (lambda x: x["sre"]["argoApplication"].update(path="argocd/apps/online-shop.yaml"), "sre_slo_input_binding_mismatch"),
        ]:
            with self.subTest(code=code):
                changed = copy.deepcopy(d); mutation(changed)
                failure(self, code, slo_verify.validate_binding, changed)
        for mutation in (lambda x: x.pop("slo"), lambda x: x["slo"].update(overrides={}),
                         lambda x: x["slo"]["inputs"].pop(), lambda x: x["slo"]["inputs"][0].update(path="../escape")):
            changed = copy.deepcopy(d); mutation(changed)
            failure(self, "handoff_schema_invalid", schema_check, changed, "gitops-handoff-v1.schema.json")
        changed = copy.deepcopy(d); changed["sre"]["chart"] = "charts/platform"
        failure(self, "handoff_schema_invalid", schema_check, changed, "gitops-handoff-v1.schema.json")

    def test_exact_policy_is_explicit_about_lifecycle_routing_and_no_image_list(self):
        p = slo_verify.policy()
        analysis = next(r for r in p["renderedObjects"] if r["kind"] == "AnalysisTemplate")
        for metric in analysis["spec"]["metrics"]:
            self.assertEqual([metric[k] for k in ("count", "inconclusiveLimit", "failureLimit", "consecutiveSuccessLimit", "consecutiveErrorLimit")], [10, 9, 0, 3, 0])
        rollout = next(r for r in p["renderedObjects"] if r["kind"] == "Rollout")
        self.assertEqual([s["setWeight"] for s in rollout["spec"]["strategy"]["canary"]["steps"] if "setWeight" in s], [10, 50, 100])
        self.assertEqual(rollout["spec"]["strategy"]["canary"]["trafficRouting"], {"traefik": {"weightedTraefikServiceName": "trail-supply-weighted"}})
        self.assertNotIn("image", json.dumps(p))  # No second image membership/digest list.

    def test_historical_approval_cannot_transfer_to_slo_binding(self):
        d = slo_descriptor(); snapshot = synthetic_snapshot()
        verify_snapshot(canonical(snapshot), approval_reference(snapshot), d["release"])
        failure(self, "approval_slo_binding_missing", slo_verify.verify_approval, canonical(snapshot), d)
        with tempfile.TemporaryDirectory() as temporary:
            bound = copy.deepcopy(d)
            bound["approval"] = {**approval_reference(snapshot), "revision": "a" * 40, "path": "synthetic-test-only.json"}
            path = Path(temporary) / "descriptor.json"; path.write_bytes(canonical(bound))
            with patch.object(handoff, "release_inputs", return_value=({}, [], {})), patch.object(handoff, "checked_input", return_value=canonical(snapshot)):
                _, report = handoff.evaluate(path, ROOT)
            self.assertEqual(report["checks"][1]["diagnostics"][0]["code"], "approval_slo_binding_missing")
        # Invented evidence is used only in this unit test, never committed as approval.
        snapshot["review"]["body"] += "\n" + slo_verify.ACCEPTANCE + "\nSLO configuration binding SHA-256: " + slo_verify.binding_digest(d)
        snapshot["review"]["bodySha256"] = digest(snapshot["review"]["body"].encode())
        verify_snapshot(canonical(snapshot), approval_reference(snapshot), d["release"])
        slo_verify.verify_approval(canonical(snapshot), d)
        changed = copy.deepcopy(d); changed["sre"]["revision"] = "b" * 40
        failure(self, "approval_slo_binding_missing", slo_verify.verify_approval, canonical(snapshot), changed)


@unittest.skipUnless(HELM, "Pinned real Helm is an explicit local prerequisite")
class SloVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="pinned-slo-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.repo = Path(cls.temporary.name)
        shutil.copytree(FIXTURE, cls.repo, dirs_exist_ok=True)
        provenance = json.loads((cls.repo / "SOURCE.json").read_bytes())
        assert provenance["revision"] == "6b3e15dede750dd77a07e15678a91f05d0c33bf8"
        for path, sha in provenance["files"].items():
            assert digest((cls.repo / path).read_bytes()) == sha
        for path in ("charts/platform", "preparation/trail-supply/charts/platform"):
            root = cls.repo / path / "templates"; root.mkdir(parents=True)
            (root.parent / "Chart.yaml").write_text("apiVersion: v2\nname: forbidden-fallback\nversion: 1.0.0\n")
            (root / "fail.yaml").write_text('{{ fail "unselected chart must never render" }}')
        cls.git("init", "-q"); cls.git("add", "."); cls.git("commit", "-qm", "pinned test input only")
        cls.revision = cls.git("rev-parse", "HEAD").decode().strip()
        cls.d = slo_descriptor(); cls.d["sre"]["revision"] = cls.revision
        cls.values, cls.identities, cls.profile = handoff.release_inputs(descriptor(), ROOT)
        cls.positive = verify(cls.d, cls.repo, cls.values, cls.profile, helm=HELM)
        assert cls.positive["status"] == "pass", cls.positive["diagnostics"]
        # Use an actual independent rendering stream for negative semantic cases.
        from container_platform.sre_verify import helm_render
        inputs = chart_inputs(cls.repo, cls.revision, slo_verify.CHART)
        value_inputs = [handoff.checked_input(cls.repo, cls.revision, r) for r in cls.d["sre"]["values"]]
        cls.effective, cls.resources, _ = helm_render(inputs, value_inputs, cls.values, cls.d["renderer"], cls.d["sre"], HELM)

    @classmethod
    def git(cls, *args, data=None):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
        return subprocess.check_output(["git", "-c", "user.name=Synthetic Test", "-c", "user.email=synthetic@example.invalid", "-C", str(cls.repo), *args], input=data, env=env, stderr=subprocess.DEVNULL)

    def setUp(self):
        self.git("read-tree", self.revision)

    def changed(self, path, raw, mode="100644"):
        oid = self.git("hash-object", "-w", "--stdin", data=raw).decode().strip()
        self.git("update-index", "--add", "--cacheinfo", mode, oid, path)
        self.git("commit", "--allow-empty", "-qm", "synthetic negative input")
        d = copy.deepcopy(self.d); d["sre"]["revision"] = self.git("rev-parse", "HEAD").decode().strip()
        d["sre"]["chartInputsSha256"] = digest(canonical(input_hashes(chart_inputs(self.repo, d["sre"]["revision"], slo_verify.CHART))))
        return d

    def test_real_helm_checks_selected_subtree_and_vendored_bytes(self):
        result = self.positive
        self.assertEqual(len(result["renderedResources"]), 35)
        self.assertEqual(result["rendering"]["chart"], slo_verify.CHART)
        self.assertTrue(result["rendering"]["vendoredMembers"])
        self.assertEqual(result["rendering"]["chartFiles"], input_hashes(chart_inputs(self.repo, self.revision, slo_verify.CHART)))
        self.assertEqual(result["rendering"]["orderedValuesSha256"], [r["sha256"] for r in self.d["sre"]["values"]])
        self.assertEqual(result["rendering"]["generatedValuesSha256"], digest(canonical(self.values) + b"\n"))
        self.assertEqual(result["sloContract"]["policy"], self.d["slo"]["policy"])
        d = self.changed("charts/platform/templates/fail.yaml", b'{{ fail "changed irrelevant active chart" }}')
        self.assertEqual(d["sre"]["chartInputsSha256"], self.d["sre"]["chartInputsSha256"])
        self.assertEqual(verify(d, self.repo, self.values, self.profile, helm=HELM)["status"], "pass")

    def test_rendered_routing_and_analysis_mutations_cannot_skip_verifier(self):
        for kind, change in [
            ("Rollout", lambda r: r["spec"]["strategy"]["canary"].pop("trafficRouting")),
            ("Rollout", lambda r: r["spec"]["strategy"]["canary"]["steps"][1].update(setWeight=9)),
            ("Rollout", lambda r: r["spec"]["strategy"]["canary"]["steps"].pop(2)),
            ("Rollout", lambda r: r["spec"]["strategy"]["canary"].update(dynamicStableScale=True)),
            ("TraefikService", lambda r: r["spec"]["weighted"]["services"][1].update(name="frontend")),
            ("TraefikService", lambda r: r["spec"]["weighted"]["services"][1].update(nativeLB=True)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].pop("inconclusiveLimit")),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(inconclusiveLimit=0)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(count=0)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(consecutiveSuccessLimit=0)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(failureLimit=-1)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(failureLimit=False)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(consecutiveErrorLimit=4)),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0].update(successCondition="true")),
            ("AnalysisTemplate", lambda r: r["spec"]["metrics"][0]["provider"]["prometheus"].update(query="vector(1)")),
            ("AnalysisTemplate", lambda r: r["spec"].update(dryRun=[{"metricName": ".*"}])),
        ]:
            with self.subTest(kind=kind, mutation=change):
                resources = copy.deepcopy(self.resources)
                change(next(r for r in resources if r["kind"] == kind))
                codes = {d["code"] for d in verify_resources(self.effective, resources, self.values, self.profile, self.d["sre"])}
                self.assertIn("sre_slo_semantics_mismatch", codes)
        extra = copy.deepcopy(self.resources) + [{"apiVersion": "argoproj.io/v1alpha1", "kind": "AnalysisRun", "metadata": {"name": "bypass"}}]
        self.assertIn("sre_slo_resource_inventory_mismatch", {d["code"] for d in slo_verify.verify_resources(extra)})

    def test_rehashed_real_chart_with_weakened_analysis_is_blocked(self):
        path = slo_verify.CHART + "/templates/slo-analysis.yaml"
        raw = handoff.read_git(self.repo, self.revision, path).replace(b"inconclusiveLimit: 9", b"inconclusiveLimit: 0")
        d = self.changed(path, raw)
        result = verify(d, self.repo, self.values, self.profile, helm=HELM)
        self.assertIn("sre_slo_semantics_mismatch", {r["code"] for r in result["diagnostics"]})

    def test_external_rules_route_monitor_and_rbac_bindings_fail_closed(self):
        for ref in self.d["slo"]["inputs"]:
            with self.subTest(path=ref["path"]):
                self.git("read-tree", self.revision)
                d = self.changed(ref["path"], handoff.read_git(self.repo, self.revision, ref["path"]) + b"\n# changed\n")
                result = verify(d, self.repo, self.values, self.profile, helm=HELM)
                self.assertEqual(result["diagnostics"][0]["code"], "handoff_hash_mismatch")
                changed = next(r for r in d["slo"]["inputs"] if r["path"] == ref["path"])
                changed["sha256"] = digest(handoff.read_git(self.repo, d["sre"]["revision"], ref["path"]))
                result = verify(d, self.repo, self.values, self.profile, helm=HELM)
                self.assertEqual(result["diagnostics"][0]["code"], "sre_slo_artifact_binding_mismatch")

    def test_application_binding_and_no_hidden_activation(self):
        ref = self.d["sre"]["argoApplication"]
        for mutation in [lambda a: a["spec"].update(syncPolicy={"automated": {"prune": True}}),
                         lambda a: a["spec"]["sources"][1].update(targetRevision="main"),
                         lambda a: a["spec"]["sources"][0].update(path="charts/platform")]:
            self.git("read-tree", self.revision)
            app = copy.deepcopy(slo_verify.policy()["application"]); mutation(app)
            raw = canonical(app); d = self.changed(ref["path"], raw)
            d["sre"]["argoApplication"]["sha256"] = digest(raw)
            result = verify(d, self.repo, self.values, self.profile, helm=HELM)
            self.assertIn(result["diagnostics"][0]["code"], ("sre_slo_application_mismatch", "sre_argo_chart_mismatch"))

    def test_vendored_safety_and_missing_selected_root_have_no_fallback(self):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w:gz") as archive:
            raw = b'{{ printf "%s%s" "}}" (randAlphaNum 32) }}'
            member = tarfile.TarInfo("online-shop-service/templates/unsafe.yaml"); member.size = len(raw)
            archive.addfile(member, io.BytesIO(raw))
        d = self.changed(slo_verify.CHART + "/charts/online-shop-service-0.1.0.tgz", data.getvalue())
        self.assertEqual(verify(d, self.repo, self.values, self.profile, helm=HELM)["diagnostics"][0]["code"], "sre_template_unsupported")
        self.git("read-tree", self.revision); self.git("rm", "-r", "--cached", slo_verify.CHART)
        self.git("commit", "--allow-empty", "-qm", "synthetic missing selected subtree")
        failure(self, "sre_chart_unavailable", chart_inputs, self.repo, self.git("rev-parse", "HEAD").decode().strip(), slo_verify.CHART)

    def test_changed_vendored_bytes_are_rejected_even_with_identical_render(self):
        path = slo_verify.CHART + "/charts/online-shop-service-0.1.0.tgz"
        output = io.BytesIO()
        with tarfile.open(fileobj=io.BytesIO(handoff.read_git(self.repo, self.revision, path))) as source, tarfile.open(fileobj=output, mode="w:gz") as target:
            for member in source.getmembers():
                target.addfile(member, source.extractfile(member) if member.isfile() else None)
            raw = b"benign archive change; templates unchanged"
            member = tarfile.TarInfo("online-shop-service/contract-note.txt"); member.size = len(raw)
            target.addfile(member, io.BytesIO(raw))
        d = self.changed(path, output.getvalue())
        self.assertEqual(verify(d, self.repo, self.values, self.profile, helm=HELM)["diagnostics"][0]["code"], "sre_slo_dependency_mismatch")

    def test_new_selected_path_rejects_unsafe_git_nodes(self):
        blob = self.git("hash-object", "-w", "--stdin", data=b"../../charts/platform").decode().strip()
        for mode, oid, path, code in [("120000", blob, slo_verify.CHART, "sre_chart_not_directory"),
                                     ("160000", self.revision, slo_verify.CHART, "sre_chart_not_directory"),
                                     ("100644", blob, slo_verify.CHART, "sre_chart_not_directory"),
                                     ("120000", blob, slo_verify.CHART + "/templates/unsafe.yaml", "handoff_input_not_regular"),
                                     ("160000", self.revision, slo_verify.CHART + "/charts/submodule", "handoff_input_not_regular")]:
            with self.subTest(mode=mode, path=path):
                self.git("read-tree", self.revision)
                if path == slo_verify.CHART:
                    self.git("rm", "-r", "--cached", path)
                self.git("update-index", "--add", "--cacheinfo", mode, oid, path)
                self.git("commit", "--allow-empty", "-qm", "synthetic unsafe node")
                failure(self, code, chart_inputs, self.repo, self.git("rev-parse", "HEAD").decode().strip(), slo_verify.CHART)

    def test_full_handoff_remains_blocked_only_on_missing_approval(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "descriptor.json"; path.write_bytes(canonical(self.d))
            with patch.object(handoff, "release_inputs", return_value=(self.values, self.identities, self.profile)):
                images, report = handoff.evaluate(path, ROOT, sre_repository=self.repo, helm=HELM)
        self.assertEqual(report["exitCode"], 1)
        self.assertEqual([c["status"] for c in report["checks"]], ["pass", "blocked", "pass"])
        self.assertEqual(report["checks"][1]["diagnostics"][0]["code"], "approval_missing")
        self.assertEqual(report["checks"][2]["diagnostics"], [])
        self.assertEqual(images, self.values)
