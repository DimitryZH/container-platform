"""Pinned Helm-3 offline verifier for the reviewed Trail Supply dev profile."""

import base64
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

import yaml

from .dependency import canonical, digest
from .handoff import chart_path, checked_input, diag, read_git, safe_path
from .validation import Failure, git_read

INSPECTION = b'''apiVersion: v1
kind: ConfigMap
metadata:
  name: container-handoff-inspection
data:
  values: {{ toJson .Values | quote }}
'''


class StrictLoader(yaml.SafeLoader):
    pass


def mapping(loader, node, deep=False):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if not isinstance(key, str) or key in result:
            raise Failure("sre_yaml_invalid", "YAML mapping keys must be unique strings.")
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)


def documents(raw):
    if len(raw) > 16 * 1024 * 1024:
        raise Failure("sre_render_limit", "Rendered output exceeds 16 MiB.")
    # Aliases can hide recursive/expanding structures; the supported inputs need none.
    try:
        if any(isinstance(t, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken)) for t in yaml.scan(raw)):
            raise Failure("sre_yaml_invalid", "YAML aliases and anchors are unsupported.")
        docs = list(yaml.load_all(raw, Loader=StrictLoader))
        if any(not isinstance(d, dict) for d in docs if d is not None):
            raise Failure("sre_yaml_invalid", "Rendered documents must be objects.")
        return [d for d in docs if d is not None]
    except (yaml.YAMLError, ValueError, RecursionError, TypeError):
        raise Failure("sre_yaml_invalid", "Unsupported or malformed YAML; rendered values are not echoed.") from None


def chart_inputs(repository, revision, chart):
    chart_path(chart)
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise Failure("handoff_revision_invalid", "A full commit SHA is required.")
    commit = git_read(repository, "cat-file", "-t", revision)
    if commit.returncode or commit.stdout != b"commit\n":
        raise Failure("handoff_commit_unavailable", "Pinned chart revision must be a locally available commit; no fetch attempted.")
    root = git_read(repository, "ls-tree", "-z", revision, "--", chart)
    if root.returncode or not root.stdout:
        raise Failure("sre_chart_unavailable", "Selected chart subtree is unavailable; no fallback or fetch attempted.")
    metadata, actual = root.stdout.rstrip(b"\0").split(b"\t", 1)
    mode, kind, _ = metadata.split()
    if actual != chart.encode("ascii") or mode != b"040000" or kind != b"tree":
        raise Failure("sre_chart_not_directory", "Selected chart must be a regular Git tree, not a symlink, file or submodule.")
    result = git_read(repository, "ls-tree", "-rz", revision, "--", chart + "/")
    if result.returncode or not result.stdout:
        raise Failure("sre_chart_unavailable", "Pinned chart objects are unavailable locally; no fetch attempted.")
    inputs = {}
    for row in result.stdout.rstrip(b"\0").split(b"\0"):
        _, name = row.split(b"\t", 1)
        path = name.decode("ascii")
        inputs[path[len(chart) + 1:]] = read_git(repository, revision, path)
    if len(inputs) > 256 or sum(map(len, inputs.values())) > 16 * 1024 * 1024:
        raise Failure("sre_chart_limit", "Chart exceeds the supported bounded input size.")
    if "Chart.yaml" not in inputs:
        raise Failure("sre_chart_unavailable", "Chart.yaml is missing.")
    return inputs


def input_hashes(inputs):
    return {p: digest(raw) for p, raw in sorted(inputs.items())}


def template_tokens(raw, name):
    """Lex the supported action syntax, never evaluate a Go template/pipeline."""
    def invalid():
        raise Failure("sre_template_lexical_invalid", "Unsupported or unfinished template lexical structure: " + name)

    try:
        text = raw.decode("utf-8")
    except UnicodeError:
        invalid()
    whitespace = " \t\r\n"
    cursor = 0
    while True:
        start = text.find("{{", cursor)
        if start < 0:
            return
        i = start + 2
        if text[i:i + 1] == "-" and i + 1 < len(text) and text[i + 1] in whitespace:
            i += 1
        while i < len(text) and text[i] in whitespace:
            i += 1
        # Go comments are standalone actions. Delimiters/quotes inside are text.
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                invalid()
            i = end + 2
            while i < len(text) and text[i] in whitespace:
                i += 1
            if text.startswith("-}}", i) and text[i - 1] in whitespace:
                i += 1
            if not text.startswith("}}", i):
                invalid()
            cursor = i + 2
            continue
        tokens, depth, content = [], 0, False
        while i < len(text):
            if text.startswith("-}}", i) and text[i - 1] in whitespace:
                i += 1
            if text.startswith("}}", i):
                if depth or not content:
                    invalid()
                cursor = i + 2
                break
            char = text[i]
            if char in whitespace:
                i += 1
                continue
            content = True
            if char == '`':
                end = text.find('`', i + 1)
                if end < 0 or '\0' in text[i + 1:end]:
                    invalid()
                i = end + 1
            elif char == '"':
                i += 1
                while i < len(text) and text[i] != '"':
                    if text[i] in "\r\n\0":
                        invalid()
                    if text[i] != "\\":
                        i += 1
                        continue
                    i += 1
                    if i >= len(text):
                        invalid()
                    escape = text[i]
                    if escape in 'abfnrtv\\"':
                        i += 1
                        continue
                    width = {"x": 2, "u": 4, "U": 8}.get(escape)
                    if width:
                        i += 1
                        digits = text[i:i + width]
                        if len(digits) != width or any(c not in "0123456789abcdefABCDEF" for c in digits):
                            invalid()
                        value = int(digits, 16)
                        if escape != "x" and (value > 0x10ffff or 0xd800 <= value <= 0xdfff):
                            invalid()
                    else:
                        width = 3
                        digits = text[i:i + width]
                        if len(digits) != width or any(c not in "01234567" for c in digits) or int(digits, 8) > 255:
                            invalid()
                    i += width
                if i >= len(text):
                    invalid()
                i += 1
            elif char.isascii() and (char.isalpha() or char == "_"):
                end = i + 1
                while end < len(text) and text[end].isascii() and (text[end].isalnum() or text[end] == "_"):
                    end += 1
                tokens.append(text[i:end])
                i = end
            elif char in "0123456789.$|,+-=():":
                if char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1
                    if depth < 0:
                        invalid()
                if char == ":" and not text.startswith(":=", i):
                    invalid()
                i += 1
            else:
                # Rune literals, inline comments, Unicode identifiers and unknown
                # syntax are unsupported; Helm still checks the full grammar.
                invalid()
        else:
            invalid()
        yield tokens


def inspect_templates(inputs):
    expanded = dict(inputs)
    for name, raw in inputs.items():
        safe_path(name)
        if name.endswith(".tgz"):
            try:
                with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
                    members = archive.getmembers()
                    if len(members) > 256 or sum(m.size for m in members) > 16 * 1024 * 1024:
                        raise Failure("sre_dependency_invalid", "Vendored archive exceeds bounded limits.")
                    for member in members:
                        safe_path(member.name.rstrip("/"))
                        if member.isdir():
                            continue
                        if not member.isfile() or member.name.endswith(".tgz"):
                            raise Failure("sre_dependency_invalid", "Vendored symlinks, nested archives and special files are unsupported.")
                        key = name + "/" + member.name
                        if key in expanded:
                            raise Failure("sre_dependency_invalid", "Duplicate vendored archive member.")
                        expanded[key] = archive.extractfile(member).read()
            except (tarfile.TarError, OSError):
                raise Failure("sre_dependency_invalid", "Vendored dependency cannot be inspected.") from None
    # Include implicit clock/random users, not just the obvious now/rand* calls.
    forbidden = set("lookup getHostByName now ago durationRound date dateInZone date_in_zone htmlDate htmlDateInZone randInt randAlphaNum randAlpha randAscii randNumeric randBytes shuffle uuidv4 genPrivateKey genCA genCAWithKey genSelfSignedCert genSelfSignedCertWithKey genSignedCert genSignedCertWithKey encryptAES bcrypt htpasswd env expandenv tpl".split())
    for name, raw in expanded.items():
        if "/templates/" in "/" + name:
            for tokens in template_tokens(raw, name):
                if forbidden.intersection(tokens):
                    raise Failure("sre_template_unsupported", "Dynamic/network/time/random template operation is unsupported: " + name)
    return {p: digest(raw) for p, raw in sorted(expanded.items()) if p not in inputs}


def helm_render(inputs, value_inputs, generated, renderer, sre, executable):
    vendored = inspect_templates(inputs)
    with tempfile.TemporaryDirectory(prefix="container-helm-") as temporary:
        root = Path(temporary)
        chart = root / "application"
        instrumented = root / "inspection"
        for target in (chart, instrumented):
            for name, raw in inputs.items():
                path = target.joinpath(*PurePosixPath(name).parts)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        inspection_path = instrumented / "templates" / "container-handoff-values.yaml"
        if inspection_path.exists():
            raise Failure("sre_inspection_collision", "Pinned chart already contains the reserved inspection template.")
        inspection_path.parent.mkdir(parents=True, exist_ok=True)
        inspection_path.write_bytes(INSPECTION)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("HELM_", "KUBE"))}
        for key in ("HELM_CONFIG_HOME", "HELM_CACHE_HOME", "HELM_DATA_HOME", "HELM_PLUGINS"):
            directory = root / key
            directory.mkdir()
            env[key] = str(directory)
        config = root / "kubeconfig"
        config.write_text("apiVersion: v1\nkind: Config\nclusters: []\ncontexts: []\nusers: []\n", encoding="utf-8")
        env["KUBECONFIG"] = str(config)

        def run(args):
            try:
                result = subprocess.run([executable, *args], env=env, cwd=root, capture_output=True, timeout=45, check=False)
            except FileNotFoundError:
                raise Failure("helm_unavailable", "Install the descriptor-pinned Helm locally; the package never downloads it.") from None
            except (OSError, subprocess.TimeoutExpired):
                raise Failure("helm_execution_failed", "Local Helm failed or exceeded 45 seconds; no network retry attempted.") from None
            if result.returncode:
                raise Failure("helm_render_failed", "Helm rejected pinned inputs. Check vendored dependencies, values and template compatibility; raw stderr is withheld.")
            return result.stdout

        actual_version = run(["version", "--template", "{{.Version}}"])
        if actual_version.decode().strip() != renderer["helmVersion"]:
            raise Failure("helm_version_mismatch", "Use the exact descriptor-pinned Helm version.")
        args = ["template", sre["releaseName"], "--namespace", sre["namespace"], "--kube-version", renderer["kubeVersion"], "--include-crds"]
        for api in renderer["apiVersions"]:
            args += ["--api-versions", api]
        for i, raw in enumerate([*value_inputs, canonical(generated) + b"\n"]):
            # Reject duplicate YAML keys and multi-document values before Helm parsing.
            if len(documents(raw)) != 1:
                raise Failure("sre_values_invalid", "Every ordered values input must contain one mapping document.")
            path = root / f"values-{i}.yaml"
            path.write_bytes(raw)
            args += ["--values", str(path)]
        # Original bytes, no inspection template in the application stream.
        application = run([*args, str(chart)])
        inspected = run([*args, str(instrumented), "--show-only", "templates/container-handoff-values.yaml"])
        inspection_docs = documents(inspected)
        if len(inspection_docs) != 1 or inspection_docs[0].get("metadata", {}).get("name") != "container-handoff-inspection":
            raise Failure("sre_inspection_invalid", "Unexpected effective-values inspection stream.")
        effective = json.loads(inspection_docs[0]["data"]["values"])
        provenance = {"chartFiles": input_hashes(inputs), "vendoredMembers": vendored,
                      "applicationManifestsSha256": digest(application), "effectiveValuesSha256": digest(canonical(effective)),
                      "inspection": {"transformation": "add templates/container-handoff-values.yaml in separate scratch chart only",
                                     "templateSha256": digest(INSPECTION), "streamSha256": digest(inspected),
                                     "applicationChartUnmodified": True},
                      "helmVersion": actual_version.decode(), "orderedValuesSha256": [digest(v) for v in value_inputs],
                      "generatedValuesSha256": digest(canonical(generated) + b"\n")}
        return effective, documents(application), provenance


def verify_resources(effective, resources, values, profile, sre):
    diagnostics = []

    def expect(ok, code, message, path):
        if not ok:
            diagnostics.append(diag(code, message, path))

    objects = {}
    for resource in resources:
        kind = resource.get("kind")
        meta = resource.get("metadata", {})
        key = (kind, meta.get("name"))
        expect(key not in objects, "sre_duplicate_resource", "Remove duplicate rendered resource identity.", str(key))
        objects[key] = resource
        expect(meta.get("namespace", sre["namespace"]) == sre["namespace"], "sre_namespace_mismatch", "Use only the isolated target namespace.", str(key))

    workloads = []

    def walk(node, resource, path):
        if isinstance(node, dict):
            if "containers" in node:
                workloads.append((resource, node, path))
            for key, value in node.items():
                walk(value, resource, path + "." + key)
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, resource, path + f"[{i}]")

    for resource in resources:
        walk(resource, resource, resource.get("kind", "?") + "/" + resource.get("metadata", {}).get("name", "?"))
    expect(effective.get("break", {}).get("enabled") is False, "fault_fixture_active", "Set break.enabled=false in a reviewed runtime overlay.", "values.break.enabled")
    expect(not any(r.get("metadata", {}).get("name", "").startswith("break-") for r in resources),
           "fault_fixture_active", "Remove all baseline fault fixture resources.", "resources")

    def environment(resource, pod, container):
        result = {}
        unresolved = False
        for source in container.get("envFrom", []):
            prefix = source.get("prefix", "")
            for ref, kind in (("configMapRef", "ConfigMap"), ("secretRef", "Secret")):
                if ref not in source:
                    continue
                document = objects.get((kind, source[ref].get("name")))
                if document is None:
                    # Even optional unresolved sources could override required settings after admission.
                    unresolved = True
                    continue
                try:
                    data = dict(document.get("data", {}))
                    if kind == "Secret":
                        data = {k: base64.b64decode(v, validate=True).decode() for k, v in data.items()}
                        data.update(document.get("stringData", {}))
                    result.update({prefix + k: str(v) for k, v in data.items()})
                except (ValueError, UnicodeError, TypeError):
                    unresolved = True
        for entry in container.get("env", []):
            if "value" in entry:
                result[entry["name"]] = str(entry["value"])
            elif "valueFrom" in entry:
                value = entry["valueFrom"]
                for ref, kind in (("configMapKeyRef", "ConfigMap"), ("secretKeyRef", "Secret")):
                    if ref in value:
                        target = value[ref]
                        document = objects.get((kind, target.get("name")), {})
                        raw = document.get("data", {}).get(target.get("key"))
                        try:
                            if raw is None:
                                raise ValueError()
                            result[entry["name"]] = base64.b64decode(raw, validate=True).decode() if kind == "Secret" else str(raw)
                        except (ValueError, UnicodeError, TypeError):
                            unresolved = True
                        break
                else:
                    unresolved = True
            else:
                unresolved = True
        expect(not unresolved, "runtime_environment_unresolved", "Render all environment sources explicitly; dynamic/missing ConfigMap/Secret/field bindings are unsupported.", resource)
        return result

    aliases = {v["alias"]: (component, v) for component, v in profile["components"].items()}
    for resource, pod, path in workloads:
        name = resource.get("metadata", {}).get("name")
        expect(name in aliases, "unexpected_workload", "Remove application/fault workloads outside the exact release mapping.", path)
        allowed = values.get(name, {}).get("image", {})
        expected_image = allowed.get("repository", "") + "@" + allowed.get("digest", "")
        for container in [*pod.get("containers", []), *pod.get("initContainers", []), *pod.get("ephemeralContainers", [])]:
            expect(container.get("image") == expected_image and container in pod.get("containers", []) and container.get("name") == name,
                   "unexpected_image" if name not in aliases or container not in pod.get("containers", []) else "digest_not_consumed",
                   "Render the exact canonical repository@manifest-digest; tags, extra containers and init images are not allowed.", path)
        if name not in aliases:
            continue
        component, settings = aliases[name]
        expect(settings["active"], "loadgenerator_active", "Disable the loadgenerator workload in the baseline while retaining its release identity.", path)
        expect(len(pod.get("containers", [])) == 1 and not pod.get("initContainers") and not pod.get("ephemeralContainers"),
               "unexpected_image", "The baseline permits exactly one application container and no init/ephemeral images.", path)
        expect(resource.get("kind") in ("Deployment", "Rollout"), "workload_kind_unsupported", "This profile supports only Deployment/Rollout application workloads.", path)
        expect(resource.get("spec", {}).get("replicas", 1) >= 1, "baseline_activation_mismatch", "Active baseline workloads require positive replicas.", path)
        expect(pod.get("nodeSelector", {}).get("kubernetes.io/os") == "linux" and pod.get("nodeSelector", {}).get("kubernetes.io/arch") == "amd64",
               "platform_constraint_missing", "Set explicit linux/amd64 node selectors in each workload path.", path)
        container = next(iter(pod.get("containers", [])), {})
        env = environment(path, pod, container)
        for key, expected in settings["environment"].items():
            expect(env.get(key) == expected, "runtime_endpoint_mismatch" if key.endswith("_ADDR") else "runtime_environment_mismatch",
                   "Set the reviewed runtime profile value for " + key + "; aliases must not rename telemetry identities.", path + ".env." + key)
        if component == "cartservice":
            # The reviewed image uses the default ASP.NET host. Other listener
            # settings can override HTTP_PORTS even when its expected value exists.
            for key in env:
                normalized = key.upper().replace("__", ":")
                for prefix in ("ASPNETCORE_", "DOTNET_"):
                    if normalized.startswith(prefix):
                        normalized = normalized[len(prefix):]
                        break
                override = normalized in ("URLS", "HTTP_PORTS", "HTTPS_PORTS") or normalized.startswith("KESTREL:")
                expect(not override or key == "ASPNETCORE_HTTP_PORTS", "runtime_endpoint_override",
                       "Cart supports only the reviewed ASPNETCORE_HTTP_PORTS listener; remove URL/port/Kestrel overrides.", path + ".env." + key)
            expect(not container.get("command") and not container.get("args"), "runtime_endpoint_override",
                   "Keep the reviewed cart image entrypoint and arguments; custom host/listener arguments are unsupported.", path)
        labels = resource.get("spec", {}).get("template", {}).get("metadata", {}).get("labels", {})
        if settings["active"] and "port" in settings:
            service = objects.get(("Service", name), {}).get("spec", {})
            expected_port = 80 if name == "frontend" else settings["port"]
            ports = service.get("ports", [])
            matching = [p for p in ports if p.get("port") == expected_port]
            target = matching[0].get("targetPort", expected_port) if len(matching) == 1 else None
            if isinstance(target, str):
                targets = [p.get("containerPort") for p in container.get("ports", []) if p.get("name") == target]
                target = targets[0] if len(targets) == 1 else None
            expect(target == settings["port"] and service.get("type", "ClusterIP") == "ClusterIP"
                   and not service.get("externalName") and not service.get("externalIPs")
                   and service.get("selector") and all(labels.get(k) == v for k, v in service.get("selector", {}).items()),
                   "runtime_service_mismatch", "Render a Service selecting the workload with the reviewed business port/targetPort.", "Service/" + name)
        if component == "redis-cart":
            redis = profile["redis"]
            spec = resource.get("spec", {})
            security = {**pod.get("securityContext", {}), **container.get("securityContext", {})}
            checks = {
                "singleton-Recreate": spec.get("replicas") == 1 and spec.get("strategy", {}).get("type") == "Recreate",
                "identity": all(security.get(k) == redis[k] for k in ("runAsUser", "runAsGroup")) and pod.get("securityContext", {}).get("fsGroup") == redis["fsGroup"],
                "security": security.get("readOnlyRootFilesystem") is True and security.get("allowPrivilegeEscalation") is False and security.get("runAsNonRoot") is True and security.get("capabilities", {}).get("drop") == ["ALL"] and not security.get("capabilities", {}).get("add") and security.get("privileged", False) is False,
                "persistence": container.get("command", []) + container.get("args", []) == redis["command"],
                "shutdown": pod.get("terminationGracePeriodSeconds") == redis["terminationGracePeriodSeconds"],
                "resources": container.get("resources") == redis["resources"],
                "isolation": not any(pod.get(k, False) for k in ("hostNetwork", "hostPID", "hostIPC"))
                             and not container.get("volumeDevices") and not container.get("lifecycle"),
            }
            mounts = [m for m in container.get("volumeMounts", []) if m.get("mountPath") == "/data"]
            volumes = [v for v in pod.get("volumes", []) if mounts and v.get("name") == mounts[0].get("name")]
            checks["isolated-memory-data"] = (len(mounts) == 1 and len(volumes) == 1 and len(pod.get("volumes", [])) == 1
                                              and len(container.get("volumeMounts", [])) == 1 and not mounts[0].get("subPath")
                                              and not mounts[0].get("subPathExpr") and not mounts[0].get("mountPropagation")
                                              and mounts[0].get("readOnly", False) is False
                                              and volumes[0].get("emptyDir") == {"medium": "Memory", "sizeLimit": "256Mi"}
                                              and not any(k in volumes[0] for k in ("hostPath", "persistentVolumeClaim")))
            for key, ok in checks.items():
                expect(ok, "redis_runtime_mismatch", "Implement reviewed Redis " + key + " settings; storage mount/ownership equivalence still needs SRE owner review.", path + "." + key)

    for component, settings in profile["components"].items():
        alias = settings["alias"]
        found = [(r, p) for r, p, _ in workloads if r.get("metadata", {}).get("name") == alias]
        expect(len(found) == (1 if settings["active"] else 0), "frontend_selection_mismatch" if alias == "frontend" else "baseline_activation_mismatch",
               "Render exactly one workload for each active component and none for disabled components.", "workloads." + alias)
        selected = effective.get(alias, {})
        expect(selected.get("image") == {**selected.get("image", {}), **values[alias]["image"]}, "effective_image_mismatch",
               "Effective Helm image values must retain generated canonical repository/digest and empty tag.", "values." + alias + ".image")
        if alias == "frontend":
            rollout = effective.get("rollouts", {}).get("enabled") is True
            expect(selected.get("rollouts", {}).get("enabled") is rollout and len(found) == 1
                   and found[0][0].get("kind") == ("Rollout" if rollout else "Deployment"),
                   "frontend_selection_mismatch", "Align umbrella Rollout switch and frontend subchart guard; render only the selected path.", "values.frontend.rollouts")
        if not settings["active"]:
            expect(selected.get("deployment", {}).get("enabled") is False, "baseline_activation_mismatch",
                   "Explicitly disable the baseline loadgenerator deployment.", "values." + alias + ".deployment.enabled")
    from . import slo_verify
    if sre.get("chart") == slo_verify.CHART:
        diagnostics.extend(slo_verify.verify_resources(resources))
    return diagnostics


def verify(descriptor, repository, values, profile, *, helm="helm"):
    result = {"id": "sre", "status": "blocked", "diagnostics": []}
    try:
        sre = descriptor["sre"]
        chart_path(sre["chart"])
        application = documents(checked_input(repository, sre["revision"], sre["argoApplication"]))
        if len(application) != 1 or application[0].get("kind") != "Application":
            raise Failure("sre_argo_inputs_unsupported", "Expected one pinned Argo Application.")
        spec = application[0].get("spec", {})
        sources = spec.get("sources", [])
        chart_sources = [s for s in sources if "path" in s]
        if len(chart_sources) == 1 and chart_sources[0]["path"] != sre["chart"]:
            raise Failure("sre_argo_chart_mismatch", "Application source.path must exactly match the selected descriptor sre.chart; no active-chart fallback is allowed.")
        values_sources = [s for s in sources if s.get("ref") == "values"]
        if (len(sources) != 2 or len(chart_sources) != 1 or len(values_sources) != 1 or "source" in spec
                or any(s.get("repoURL") != sre["repository"] or s.get("plugin") for s in sources)
                or spec.get("destination", {}).get("namespace") != sre["namespace"]):
            raise Failure("sre_argo_inputs_unsupported", "Only the pinned two-source dev chart/values Application is supported.")
        helm_inputs = chart_sources[0].get("helm", {})
        expected_files = ["$values/" + ref["path"] for ref in sre["values"]]
        if helm_inputs != {"releaseName": sre["releaseName"], "valueFiles": expected_files}:
            raise Failure("sre_argo_overrides_unsupported", "Argo Helm inputs must exactly match ordered descriptor values; parameters, inline values and other hidden overrides are forbidden.")
        from . import slo_verify
        if sre["chart"] == slo_verify.CHART:
            result["sloContract"] = slo_verify.verify_inputs(descriptor, repository, application[0])
        inputs = chart_inputs(repository, sre["revision"], sre["chart"])
        hashes = input_hashes(inputs)
        if digest(canonical(hashes)) != sre["chartInputsSha256"]:
            raise Failure("sre_chart_hash_mismatch", "Pinned chart file-set hashes differ from descriptor.")
        value_inputs = [checked_input(repository, sre["revision"], ref) for ref in sre["values"]]
        effective, resources, provenance = helm_render(inputs, value_inputs, values, descriptor["renderer"], sre, helm)
        if sre["chart"] == slo_verify.CHART:
            slo_verify.verify_vendored(inputs)
        result["rendering"] = provenance
        result["rendering"]["chart"] = sre["chart"]
        result["rendering"]["observedArgoSourceRevisions"] = [s.get("targetRevision") for s in sources]
        result["rendering"]["argoApplicationSha256"] = sre["argoApplication"]["sha256"]
        result["renderedResources"] = sorted(r.get("kind", "?") + "/" + r.get("metadata", {}).get("name", "?") for r in resources)
        result["diagnostics"] = verify_resources(effective, resources, values, profile, sre)
        result["status"] = "blocked" if result["diagnostics"] else "pass"
    except (Failure, OSError, ValueError, KeyError, TypeError, RecursionError) as failure:
        result["diagnostics"].append(diag(getattr(failure, "code", "sre_input_invalid"),
                                           str(failure) if isinstance(failure, Failure) else "Pinned chart/values/rendering structure is unsupported; no compatible result produced."))
    return result
