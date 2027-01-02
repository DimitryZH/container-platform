"""Bounded, versioned SLO preparation contract; never runtime admission.

Queries and external artifacts are an exact reviewed policy, not a generic
PromQL equivalence checker. Caller-supplied hashes cannot redefine that policy.
"""
from copy import deepcopy
from importlib.resources import files

from .dependency import canonical, digest
from .validation import Failure, strict_json

CHART = "preparation/trail-supply-slo/charts/platform"
POLICY = "trail-supply-slo-dev-v1"
APPLICATION = "preparation/trail-supply-slo/application.yaml"
ACCEPTANCE = "I accept this exact SLO configuration binding for GitOps review only."


def policy_bytes():
    return files("container_platform.profiles").joinpath(POLICY + ".json").read_bytes()


def policy():
    return strict_json(policy_bytes())


def binding_digest(descriptor):
    return digest(canonical({k: descriptor[k] for k in ("release", "profile", "target", "sre", "renderer", "slo")}))


def validate_binding(descriptor):
    """Also enforced when called directly, without descriptor JSON Schema."""
    raw = policy_bytes()
    expected = strict_json(raw)
    slo = descriptor.get("slo")
    if (not isinstance(slo, dict) or set(slo) != {"policy", "inputs"}
            or slo.get("policy") != {"id": POLICY, "sha256": digest(raw)}):
        raise Failure("sre_slo_policy_mismatch", "Bind the packaged, exact-byte SLO policy; no caller-defined policy or fallback is supported.")
    refs = slo.get("inputs")
    required = [{"path": path, "sha256": sha} for path, sha in sorted(expected["artifacts"].items())]
    if not isinstance(refs, list) or refs != required:
        raise Failure("sre_slo_artifact_binding_mismatch", "Bind every reviewed SLO delivery artifact exactly once in sorted path order, at the descriptor SRE revision.")
    sre = descriptor["sre"]
    if (sre.get("chart") != CHART or sre.get("values") != expected["orderedValues"]
            or sre.get("argoApplication", {}).get("path") != APPLICATION):
        raise Failure("sre_slo_input_binding_mismatch", "SLO preparation requires the reviewed chart, preparation Application and unchanged ordered runtime/selection inputs.")
    return expected


def verify_inputs(descriptor, repository, application):
    from .handoff import checked_input
    expected = validate_binding(descriptor)
    if application != expected["application"]:
        raise Failure("sre_slo_application_mismatch", "Use the exact preparation-only Application binding; automated sync, divergent sources and native delivery overrides are unsupported here.")
    # Exact reviewed bytes admit the known rules YAML aliases without relaxing
    # the strict application/chart YAML loader or accepting arbitrary YAML.
    for ref in descriptor["slo"]["inputs"]:
        checked_input(repository, descriptor["sre"]["revision"], ref)
    return {"policy": descriptor["slo"]["policy"], "bindingSha256": binding_digest(descriptor),
            "artifacts": descriptor["slo"]["inputs"], "scope": "static exact-policy preparation only",
            "limitations": ["No live selectors, routing distribution, scrape freshness, controller transitions, capacity or alerting verified.",
                            "Preparation Application contains observed review refs; native deployment must separately materialize and verify both sources at a full immutable SHA."]}


def verify_resources(resources):
    expected = policy()
    diagnostics = []
    inventory = sorted(r.get("kind", "?") + "/" + r.get("metadata", {}).get("name", "?") for r in resources)
    if inventory != expected["resourceInventory"]:
        diagnostics.append({"code": "sre_slo_resource_inventory_mismatch", "path": "resources",
                            "message": "Render exactly the bounded application/SLO resource inventory; extra hooks, analysis, routes and workloads are unsupported."})
    for wanted in expected["renderedObjects"]:
        kind, name = wanted["kind"], wanted["metadata"]["name"]
        found = [r for r in resources if (r.get("kind"), r.get("metadata", {}).get("name")) == (kind, name)]
        actual = deepcopy(found[0]) if len(found) == 1 else {}
        if kind == "Rollout":
            actual.get("spec", {}).pop("template", None)  # Existing runtime/image verifier owns all Pods.
        # JSON identity also distinguishes YAML bool/int/float scalars; Python
        # dictionary equality would incorrectly accept False as integer zero.
        if canonical(actual) != canonical(wanted):
            diagnostics.append({"code": "sre_slo_semantics_mismatch", "path": kind + "/" + name,
                                "message": "Match the reviewed SLO policy: real 10/50 routing, stable/canary selectors, distinct-hash fail-closed queries, bounded inconclusive lifecycle and owner checkpoint; no hidden overrides."})
    return diagnostics


def verify_vendored(inputs):
    actual = {name: digest(raw) for name, raw in inputs.items() if name.endswith(".tgz")}
    if actual != policy()["vendoredArchives"]:
        raise Failure("sre_slo_dependency_mismatch", "Keep the reviewed vendored archive bytes; a dependency change requires a new SLO policy review.")


def verify_approval(raw, descriptor):
    """Additional SRE/SLO acceptance; existing authority/withdrawal checks run first."""
    snapshot = strict_json(raw)
    lines = snapshot["review"]["body"].splitlines()
    if ACCEPTANCE not in lines or "SLO configuration binding SHA-256: " + binding_digest(descriptor) not in lines:
        raise Failure("approval_slo_binding_missing", "Obtain a new substantive owner formal review explicitly accepting this exact SLO configuration binding; historical release approval is not transferred.")
