"""Build output smoke test in a clean venv, independent of checkout cwd."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import venv


def run(args, cwd, env, expected=0):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, check=False, timeout=600)
    if result.returncode != expected:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise RuntimeError("Package/test command did not produce the expected exit code.")
    if "unittest" in args:
        print(result.stderr)
    return result.stdout


def check(repository, wheel_directory):
    repo = Path(repository).resolve()
    wheels = list(Path(wheel_directory).resolve().glob("container_platform-*.whl"))
    if len(wheels) != 1:
        raise RuntimeError("Exactly one Container Platform wheel is required.")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    with tempfile.TemporaryDirectory(prefix="package-check-") as temporary:
        outside = Path(temporary)
        environment = outside / "venv"
        venv.EnvBuilder(with_pip=True).create(environment)
        binaries = environment / ("Scripts" if os.name == "nt" else "bin")
        python = str(binaries / ("python.exe" if os.name == "nt" else "python"))
        console = str(binaries / ("container-release.exe" if os.name == "nt" else "container-release"))
        run([python, "-m", "pip", "install", str(wheels[0])], outside, env)
        run([python, "-m", "pip", "check"], outside, env)
        version = run([python, "-c", "from importlib.metadata import version; print(version('container-platform'))"], outside, env).strip()
        if version != tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]:
            raise RuntimeError("Installed package version differs from release metadata.")
        for entry in ("container-release", "container-compose", "container-handoff", "container-smoke"):
            run([str(binaries / (entry + ".exe" if os.name == "nt" else entry)), "--help"], outside, env)
        # Tests import the installed wheel, not an editable source package.
        run([python, "-m", "unittest", "discover", "-s", str(repo / "tests"), "-v"], repo, env)
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.schemas').joinpath('release-v1.schema.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "schemas/release-v1.schema.json").read_text(encoding="utf-8"):
            raise RuntimeError("Packaged schema differs from the canonical source.")
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.schemas').joinpath('release-v2.schema.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "schemas/release-v2.schema.json").read_text(encoding="utf-8"):
            raise RuntimeError("Packaged v2 schema differs from the canonical source.")
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.schemas').joinpath('redis-reconciliation-v1.schema.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "schemas/redis-reconciliation-v1.schema.json").read_text(encoding="utf-8"):
            raise RuntimeError("Packaged reconciliation schema differs from the canonical source.")
        run([python, "-c", "from container_platform.dependency import verify; from pathlib import Path; import sys; verify(lambda p: (Path(sys.argv[1])/p).read_bytes())", str(repo)], outside, env)
        intake = json.loads(run([python, "-m", "container_platform.intake", "--repository", str(repo)], outside, env))
        if intake["exitCode"] != 0 or intake["components"] != 11:
            raise RuntimeError("Installed immutable intake verification failed.")
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.profiles').joinpath('aml-trail-supply-compose-v1.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "src/container_platform/profiles/aml-trail-supply-compose-v1.json").read_text(encoding="utf-8"):
            raise RuntimeError("Packaged Trail Supply profile differs from its source.")
        for name in ("gitops-handoff-v1.schema.json", "gitops-release-approval-v1.schema.json"):
            resource = run([python, "-c", "from importlib.resources import files; import sys; print(files('container_platform.schemas').joinpath(sys.argv[1]).read_text(encoding='utf-8'), end='')", name], outside, env)
            if resource != (repo / "schemas" / name).read_text(encoding="utf-8"):
                raise RuntimeError("Packaged handoff schema differs from source.")
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.profiles').joinpath('trail-supply-sre-dev-v1.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "src/container_platform/profiles/trail-supply-sre-dev-v1.json").read_text(encoding="utf-8"):
            raise RuntimeError("Packaged SRE runtime profile differs from source.")
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.profiles').joinpath('trail-supply-slo-dev-v1.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "src/container_platform/profiles/trail-supply-slo-dev-v1.json").read_text(encoding="utf-8"):
            raise RuntimeError("Packaged SLO policy differs from source.")
        handoff_console = str(binaries / ("container-handoff.exe" if os.name == "nt" else "container-handoff"))
        handoffs = []
        for index, command in enumerate(([python, "-m", "container_platform.handoff"], [handoff_console])):
            destination = outside / f"handoff-{index}"
            report = json.loads(run([*command, "generate", "--descriptor", str(repo / "docs/evidence/issue-21/baseline-descriptor.json"),
                                     "--container-repository", str(repo), "--output", str(destination)], outside, env, expected=1))
            if report["result"] != "blocked" or report["checks"][1]["diagnostics"][0]["code"] != "approval_missing":
                raise RuntimeError("Installed handoff must remain blocked without explicit release approval.")
            handoffs.append(((destination / "image-values.json").read_bytes(), (destination / "binding-report.json").read_bytes()))
        if handoffs[0] != handoffs[1]:
            raise RuntimeError("Installed handoff module/console outputs differ.")
        reports = []
        for command in ([python, "-m", "container_platform"], [console]):
            output = run([*command, str(repo / "releases/baseline-2026-10-18.json"), "--repository", str(repo), "--format", "json"], outside, env, expected=1)
            report = json.loads(output)
            if (report["outputSchemaVersion"] != 1 or report["exitCode"] != 1
                    or any(stage["status"] != "pass" for stage in report["checks"][:-1])
                    or [d["code"] for d in report["checks"][-1]["diagnostics"]] != ["legacy_ineligible"] * 12):
                raise RuntimeError("Baseline regression semantics changed.")
            reports.append(report)
        if reports[0] != reports[1]:
            raise RuntimeError("Installed module and console results differ.")
        profile = "aml-online-shop-compose-v1"
        resource = run([python, "-c", "from importlib.resources import files; print(files('container_platform.profiles').joinpath('aml-online-shop-compose-v1.json').read_text(encoding='utf-8'), end='')"], outside, env)
        if resource != (repo / "src/container_platform/profiles" / (profile + ".json")).read_text(encoding="utf-8"):
            raise RuntimeError("Packaged Compose profile differs from its source.")
        compose_console = str(binaries / ("container-compose.exe" if os.name == "nt" else "container-compose"))
        artifacts = []
        for index, command in enumerate(([python, "-m", "container_platform.compose"], [compose_console])):
            destination = outside / f"compose-{index}.json"
            report = json.loads(run([*command, str(repo / "releases/baseline-2026-10-18.json"),
                                     "--repository", str(repo), "--profile", profile,
                                     "--output", str(destination), "--inspection-only"], outside, env))
            if report["exitCode"] != 0 or report["validation"]["exitCode"] != 1 or not report["inspectionOnly"]:
                raise RuntimeError("Installed Compose inspection semantics changed.")
            artifacts.append(destination.read_bytes())
        if artifacts[0] != artifacts[1]:
            raise RuntimeError("Installed rendering interfaces differ.")
        smoke_console = str(binaries / ("container-smoke.exe" if os.name == "nt" else "container-smoke"))
        for command in ([python, "-m", "container_platform.smoke"], [smoke_console]):
            report = json.loads(run([*command, str(repo / "releases/baseline-2026-10-18.json"),
                                     "--repository", str(repo), "--profile", profile], outside, env, expected=2))
            if report["diagnostics"] != ["runtime_opt_in_required"] or report["runtimeOutcome"] != "not_started":
                raise RuntimeError("Installed smoke interface must require explicit runtime opt-in.")
            report = json.loads(run([*command, "absent.json", "--repository", str(repo),
                                     "--profile", "aml-trail-supply-compose-v1"], outside, env, expected=2))
            if report["diagnostics"] != ["runtime_opt_in_required"]:
                raise RuntimeError("Trail Supply must require explicit runtime opt-in.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--wheel-directory", required=True)
    args = parser.parse_args()
    passed = False
    try:
        check(args.repository, args.wheel_directory)
        passed = True
        print("Automated tests and installed-wheel checks passed; baseline remains legacy-ineligible.")
    finally:
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(
                "### Tests and package\n\n"
                + ("Pass" if passed else "Fail")
                + ": automated offline tests; clean installed wheel; module/console and schema outside checkout.\n"
                  "Compose: installed offline renderer/profile; baseline inspection preserves negative validation.\n"
                  "Baseline: expected negative regression, not release eligibility.\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
