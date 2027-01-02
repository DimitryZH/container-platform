"""Synthetic preparation-path tests; these do not establish SRE profile agreement."""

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
from contextlib import redirect_stdout
from unittest.mock import patch

from container_platform import handoff
from container_platform.dependency import canonical, digest
from container_platform.release_approval import schema_check
from container_platform.sre_verify import chart_inputs, input_hashes, inspect_templates, verify
from container_platform.validation import Failure
from test_handoff import BASELINE, FIXTURE, HELM, ROOT, descriptor, failure

PREPARATION = "preparation/trail-supply/charts/platform"


class ChartPathTests(unittest.TestCase):
    def test_schema_and_runtime_preserve_paths_and_require_slo_contract(self):
        self.assertEqual(handoff.CHART_PATHS, ("charts/platform", PREPARATION, "preparation/trail-supply-slo/charts/platform"))
        for chart in handoff.CHART_PATHS[:2]:
            d = descriptor(); d["sre"]["chart"] = chart
            schema_check(d, "gitops-handoff-v1.schema.json")
            self.assertEqual(handoff.chart_path(chart), chart)
        d = descriptor(); d["sre"]["chart"] = handoff.CHART_PATHS[2]
        self.assertEqual(handoff.chart_path(d["sre"]["chart"]), d["sre"]["chart"])
        failure(self, "handoff_schema_invalid", schema_check, d, "gitops-handoff-v1.schema.json")
        for chart in ("charts/other", "preparation/other/charts/platform", "Charts/platform",
                      "charts/platform/", "/charts/platform", "C:/charts/platform",
                      "../charts/platform", "preparation/../charts/platform", "charts//platform",
                      "charts/./platform", "charts\\platform", "charts/platform\n"):
            with self.subTest(chart=chart):
                d = descriptor(); d["sre"]["chart"] = chart
                failure(self, "handoff_schema_invalid", schema_check, d, "gitops-handoff-v1.schema.json")
                with self.assertRaises(Failure):
                    handoff.chart_path(chart)
                # Direct runtime entry points cannot bypass the allowlist by omitting schema validation.
                with patch("container_platform.sre_verify.git_read", side_effect=AssertionError("unsafe Git access")):
                    with self.assertRaises(Failure):
                        chart_inputs("absent", "a" * 40, chart)
                    result = verify(d, "absent", {}, {})
                    self.assertEqual(result["status"], "blocked")

    def test_archive_escape_and_special_members_remain_rejected(self):
        for name in ("../escape", "/absolute", "service/../../escape", "C:/escape", "service\\escape"):
            with self.subTest(name=name):
                data = io.BytesIO()
                with tarfile.open(fileobj=data, mode="w:gz") as archive:
                    member = tarfile.TarInfo(name); member.size = 1
                    archive.addfile(member, io.BytesIO(b"x"))
                failure(self, "handoff_path_invalid", inspect_templates, {"charts/service.tgz": data.getvalue()})
        for kind in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE, tarfile.CHRTYPE):
            with self.subTest(kind=kind):
                data = io.BytesIO()
                with tarfile.open(fileobj=data, mode="w:gz") as archive:
                    member = tarfile.TarInfo("service/unsafe"); member.type = kind; member.linkname = "../../escape"
                    archive.addfile(member)
                failure(self, "sre_dependency_invalid", inspect_templates, {"charts/service.tgz": data.getvalue()})
        failure(self, "handoff_path_invalid", inspect_templates, {"../escape.yaml": b"{}"})


class PreparationRepositoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="synthetic-preparation-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.repo = Path(cls.temporary.name)
        shutil.copytree(FIXTURE, cls.repo, dirs_exist_ok=True)
        shutil.copytree(cls.repo / "charts/platform", cls.repo / PREPARATION)
        # A regression to active inputs must fail, not accidentally render the same fixture.
        (cls.repo / "charts/platform/templates/active-only.yaml").write_bytes(b'{{ fail "active chart must never render for preparation" }}\n')
        (cls.repo / PREPARATION / "templates/preparation-marker.yaml").write_bytes(
            b'apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: preparation-path-marker\ndata:\n  selectedChart: preparation-only\n')
        cls.d = descriptor(); sre = cls.d["sre"]; sre["chart"] = PREPARATION
        sre["values"] = [{"path": "preparation/trail-supply/values/first.json"},
                         {"path": "preparation/trail-supply/values/runtime.json"}]
        for ref, value in zip(sre["values"], ("wrong-before-ordered-override", "dev")):
            path = cls.repo / ref["path"]; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(canonical({"cart": {"environment": {"ONLINE_SHOP_ENVIRONMENT": value}}}))
        application = json.loads((cls.repo / sre["argoApplication"]["path"]).read_bytes())
        application["spec"]["sources"][0]["path"] = PREPARATION
        application["spec"]["sources"][0]["helm"]["valueFiles"] = ["$values/" + ref["path"] for ref in sre["values"]]
        sre["argoApplication"] = {"path": "preparation/trail-supply/argocd/application.json"}
        path = cls.repo / sre["argoApplication"]["path"]; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(canonical(application))
        cls.git("init", "-q"); cls.git("add", "."); cls.git("commit", "-qm", "synthetic preparation fixture")
        cls.revision = cls.git("rev-parse", "HEAD").decode().strip(); sre["revision"] = cls.revision
        cls.inputs = chart_inputs(cls.repo, cls.revision, PREPARATION)
        sre["chartInputsSha256"] = digest(canonical(input_hashes(cls.inputs)))
        for ref in [*sre["values"], sre["argoApplication"]]:
            ref["sha256"] = digest(handoff.read_git(cls.repo, cls.revision, ref["path"]))
        cls.profile = json.loads(handoff.profile_bytes())
        manifest = json.loads((ROOT / handoff.MANIFEST).read_bytes())
        cls.identities = []
        cls.values = {cls.profile["components"][c["id"]]["alias"]: {"image": {
            "repository": c["image"]["repository"], "digest": c["image"]["digest"], "tag": ""}}
            for c in manifest["components"]}
        if HELM:
            cls.d["renderer"]["helmVersion"] = subprocess.check_output([HELM, "version", "--template", "{{.Version}}"], text=True).strip()

    @classmethod
    def git(cls, *args, data=None):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
        return subprocess.check_output(["git", "-c", "user.name=Synthetic Test", "-c", "user.email=synthetic@example.invalid",
                                        "-C", str(cls.repo), *args], input=data, env=env, stderr=subprocess.DEVNULL)

    def setUp(self):
        self.git("read-tree", self.revision)

    def commit_index(self):
        self.git("commit", "--allow-empty", "-qm", "synthetic unsafe object")
        return self.git("rev-parse", "HEAD").decode().strip()

    @unittest.skipUnless(HELM, "Real preparation rendering requires explicit local Helm; no download attempted")
    def test_preparation_real_helm_selected_subtree_and_vendored_inputs(self):
        result = verify(self.d, self.repo, self.values, self.profile, helm=HELM)
        self.assertEqual(result["status"], "pass", result["diagnostics"])
        self.assertIn("ConfigMap/preparation-path-marker", result["renderedResources"])
        self.assertEqual(result["rendering"]["chartFiles"], input_hashes(self.inputs))
        self.assertTrue(result["rendering"]["vendoredMembers"])
        active = chart_inputs(self.repo, self.revision, "charts/platform")
        self.assertNotEqual(input_hashes(active), result["rendering"]["chartFiles"])
        self.assertEqual(result["rendering"]["orderedValuesSha256"], [ref["sha256"] for ref in self.d["sre"]["values"]])
        # The selected archive, not any active/source package, is required by real Helm.
        archive = PREPARATION + "/charts/synthetic-service-0.1.0.tgz"
        self.git("update-index", "--force-remove", archive)
        d = copy.deepcopy(self.d); d["sre"]["revision"] = self.commit_index()
        inputs = chart_inputs(self.repo, d["sre"]["revision"], PREPARATION)
        d["sre"]["chartInputsSha256"] = digest(canonical(input_hashes(inputs)))
        missing = verify(d, self.repo, self.values, self.profile, helm=HELM)
        self.assertEqual(missing["diagnostics"][0]["code"], "helm_render_failed")

    @unittest.skipUnless(HELM, "Real CLI preparation verification requires explicit local Helm")
    def test_generate_and_verify_interfaces_accept_preparation_without_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); d = root / "descriptor.json"; d.write_bytes(canonical(self.d))
            reports = []
            for operation in ("generate", "verify"):
                args = [operation, "--descriptor", str(d), "--container-repository", str(ROOT), "--output", str(root / operation)]
                if operation == "verify":
                    args += ["--sre-repository", str(self.repo), "--helm", HELM]
                with patch.object(handoff, "release_inputs", return_value=(self.values, self.identities, self.profile)), redirect_stdout(io.StringIO()):
                    self.assertEqual(handoff.main(args), 1)
                report = json.loads((root / operation / "binding-report.json").read_bytes()); reports.append(report)
                self.assertEqual(report["checks"][1]["diagnostics"][0]["code"], "approval_missing")
                self.assertEqual(report["sre"]["chart"], PREPARATION)
            self.assertEqual(reports[1]["checks"][2]["status"], "pass")
            self.assertEqual((root / "generate/image-values.json").read_bytes(), (root / "verify/image-values.json").read_bytes())

    def test_application_chart_mismatch_and_selected_hash_mismatch(self):
        d = copy.deepcopy(self.d); d["sre"]["chart"] = "charts/platform"
        result = verify(d, self.repo, self.values, self.profile)
        self.assertEqual(result["diagnostics"][0]["code"], "sre_argo_chart_mismatch")
        d = copy.deepcopy(self.d)
        d["sre"]["chartInputsSha256"] = digest(canonical(input_hashes(chart_inputs(self.repo, self.revision, "charts/platform"))))
        result = verify(d, self.repo, self.values, self.profile)
        self.assertEqual(result["diagnostics"][0]["code"], "sre_chart_hash_mismatch")

    def test_missing_selected_chart_never_falls_back(self):
        self.git("rm", "-r", "--cached", PREPARATION)
        failure(self, "sre_chart_unavailable", chart_inputs, self.repo, self.commit_index(), PREPARATION)

    def test_selected_root_and_children_reject_unsafe_git_objects(self):
        blob = self.git("hash-object", "-w", "--stdin", data=b"../../../../charts/platform").decode().strip()
        for mode, oid, path, expected in (
            ("120000", blob, PREPARATION, "sre_chart_not_directory"),
            ("160000", self.revision, PREPARATION, "sre_chart_not_directory"),
            ("100644", blob, PREPARATION, "sre_chart_not_directory"),
            ("120000", blob, PREPARATION + "/templates/unsafe.yaml", "handoff_input_not_regular"),
            ("160000", self.revision, PREPARATION + "/charts/submodule", "handoff_input_not_regular"),
        ):
            with self.subTest(mode=mode, path=path):
                self.git("read-tree", self.revision)
                if path == PREPARATION:
                    self.git("rm", "-r", "--cached", PREPARATION)
                self.git("update-index", "--add", "--cacheinfo", mode, oid, path)
                failure(self, expected, chart_inputs, self.repo, self.commit_index(), PREPARATION)
        failure(self, "handoff_commit_unavailable", chart_inputs, self.repo, blob, PREPARATION)


if __name__ == "__main__":
    unittest.main()
