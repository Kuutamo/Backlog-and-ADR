"""Julkaisun portti (D-05, ADR-014): milloin julkaistaan ja mikä commit."""

import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from tools.deploy_gate import evaluate, main

REPOSITORY = "Kuutamo/Backlog-and-ADR"
TESTED_SHA = "a" * 40
NEWER_SHA = "b" * 40
WORKFLOWS = Path(__file__).parents[2] / ".github" / "workflows"


def _ci_run(**overrides: Any) -> dict[str, Any]:
    run: dict[str, Any] = {
        "conclusion": "success",
        "event": "push",
        "head_branch": "main",
        "head_sha": TESTED_SHA,
        "head_repository": {"full_name": REPOSITORY},
    }
    return {"workflow_run": run | overrides}


def _evaluate_ci_run(event: dict[str, Any], *, main_sha: str = TESTED_SHA) -> tuple[bool, str]:
    result = evaluate(
        event_name="workflow_run",
        event=event,
        ref="refs/heads/main",
        sha=NEWER_SHA,
        repository=REPOSITORY,
        main_sha=main_sha,
    )
    return result.deploy, result.sha


def _evaluate_manual(ref: str) -> tuple[bool, str]:
    result = evaluate(
        event_name="workflow_dispatch",
        event={},
        ref=ref,
        sha=TESTED_SHA,
        repository=REPOSITORY,
        main_sha=TESTED_SHA,
    )
    return result.deploy, result.sha


def test_green_ci_on_main_deploys_the_commit_ci_tested() -> None:
    # GITHUB_SHA on workflow_run-tapahtumassa päähaaran uusin commit, ei CI:n testaama.
    assert _evaluate_ci_run(_ci_run()) == (True, TESTED_SHA)


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "timed_out", "skipped", None])
def test_ci_that_did_not_succeed_does_not_deploy(conclusion: str | None) -> None:
    assert _evaluate_ci_run(_ci_run(conclusion=conclusion))[0] is False


def test_pull_request_ci_does_not_deploy() -> None:
    assert _evaluate_ci_run(_ci_run(event="pull_request", head_branch="feature/x"))[0] is False


def test_fork_pull_request_from_branch_named_main_does_not_deploy() -> None:
    fork = _ci_run(event="pull_request", head_repository={"full_name": "joku/Backlog-and-ADR"})
    assert _evaluate_ci_run(fork)[0] is False


def test_run_from_another_repository_does_not_deploy() -> None:
    fork = _ci_run(head_repository={"full_name": "joku/Backlog-and-ADR"})
    assert _evaluate_ci_run(fork)[0] is False


def test_deleted_fork_does_not_deploy() -> None:
    assert _evaluate_ci_run(_ci_run(head_repository=None))[0] is False


def test_push_to_another_branch_does_not_deploy() -> None:
    assert _evaluate_ci_run(_ci_run(head_branch="feature/x"))[0] is False


def test_older_commit_does_not_replace_newer_one() -> None:
    assert _evaluate_ci_run(_ci_run(), main_sha=NEWER_SHA)[0] is False


def test_invalid_commit_does_not_deploy() -> None:
    sha = "main\ndeploy=true"
    assert _evaluate_ci_run(_ci_run(head_sha=sha), main_sha=sha)[0] is False


def test_manual_run_from_main_deploys() -> None:
    assert _evaluate_manual("refs/heads/main") == (True, TESTED_SHA)


def test_manual_run_from_another_branch_does_not_deploy() -> None:
    assert _evaluate_manual("refs/heads/feature/x")[0] is False


def test_unknown_event_does_not_deploy() -> None:
    result = evaluate(
        event_name="pull_request",
        event=_ci_run(),
        ref="refs/heads/main",
        sha=TESTED_SHA,
        repository=REPOSITORY,
        main_sha=TESTED_SHA,
    )
    assert result.deploy is False


@pytest.mark.parametrize(("conclusion", "deploy"), [("success", "true"), ("failure", "false")])
def test_main_writes_outputs_and_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, conclusion: str, deploy: str
) -> None:
    event, output, summary = (tmp_path / name for name in ("event.json", "output", "summary"))
    event.write_text(json.dumps(_ci_run(conclusion=conclusion)), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_run")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event))
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("GITHUB_SHA", NEWER_SHA)
    monkeypatch.setenv("GITHUB_REPOSITORY", REPOSITORY)
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))

    assert main(["--main-sha", TESTED_SHA]) == 0

    lines = output.read_text(encoding="utf-8").splitlines()
    assert lines == [f"deploy={deploy}", f"sha={TESTED_SHA if deploy == 'true' else ''}"]
    assert summary.read_text(encoding="utf-8").strip()


# --- Työnkulun kytkennät: portti ei auta, jos deploy.yml ei käytä sitä. ---


def _workflow(name: str) -> dict[Any, Any]:
    loaded: dict[Any, Any] = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    return loaded


def _triggers(workflow: dict[Any, Any]) -> dict[str, Any]:
    # YAML 1.1 lukee avaimen "on" totuusarvona.
    triggers: dict[str, Any] = workflow[True]
    return triggers


def test_deploy_starts_when_ci_on_main_completes_or_manually() -> None:
    triggers = _triggers(_workflow("deploy.yml"))
    assert set(triggers) == {"workflow_run", "workflow_dispatch"}
    assert triggers["workflow_run"] == {
        "workflows": [_workflow("ci.yml")["name"]],
        "types": ["completed"],
        "branches": ["main"],
    }


def test_ci_runs_on_push_to_main() -> None:
    assert _triggers(_workflow("ci.yml"))["push"]["branches"] == ["main"]


def test_deploy_job_requires_gate() -> None:
    deploy = _workflow("deploy.yml")["jobs"]["deploy"]
    assert deploy["needs"] == "gate"
    assert deploy["if"] == "needs.gate.outputs.deploy == 'true'"


def test_deploy_job_uses_only_the_commit_from_gate() -> None:
    deploy = _workflow("deploy.yml")["jobs"]["deploy"]
    gate_sha = "${{ needs.gate.outputs.sha }}"
    checkout = next(s for s in deploy["steps"] if s.get("uses", "").startswith("actions/checkout@"))
    assert checkout["with"]["ref"] == gate_sha
    assert deploy["env"]["IMAGE_TAG"] == gate_sha
    assert deploy["env"]["TF_VAR_image_tag"] == gate_sha
    text = json.dumps(deploy)
    assert "github.sha" not in text
    assert "GITHUB_SHA" not in text


def test_only_deploy_job_can_get_cloud_credentials() -> None:
    workflow = _workflow("deploy.yml")
    assert "id-token" not in workflow["permissions"]
    assert "id-token" not in workflow["jobs"]["gate"].get("permissions", {})
    assert workflow["jobs"]["deploy"]["permissions"]["id-token"] == "write"


def test_rejected_run_cannot_displace_a_waiting_deploy() -> None:
    # Ryhmä on julkaisujobissa: koko työnkulun ryhmässä hylättykin ajo syrjäyttäisi jonottavan.
    workflow = _workflow("deploy.yml")
    assert "concurrency" not in workflow
    assert workflow["jobs"]["deploy"]["concurrency"] == {
        "group": "deploy-test",
        "cancel-in-progress": False,
    }
