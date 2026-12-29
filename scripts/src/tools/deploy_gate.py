"""Julkaisun portti: julkaistaanko tämä ajo testiympäristöön ja mikä commit (D-05, ADR-014).

Julkaisutyönkulku (``.github/workflows/deploy.yml``) käynnistyy, kun CI valmistuu, tai käsin.
CI:n valmistuminen ei yksin riitä: ajo voi olla epäonnistunut, peräisin forkin PR:stä tai koskea
commitia, jota uudempi on jo päähaarassa. Julkaisulla on oikeudet Google Cloudiin, joten kaikki,
mitä ei erikseen hyväksytä, hylätään.

Moduuli käyttää vain standardikirjastoa, jotta se toimii ilman virtuaaliympäristöä:
``python3 scripts/src/tools/deploy_gate.py --main-sha <päähaaran uusin commit>``.
"""

import argparse
import json
import os
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAIN_BRANCH = "main"
_COMMIT_SHA = re.compile(r"[0-9a-f]{40}")


@dataclass(frozen=True)
class GateResult:
    """Portin päätös. ``sha`` on tyhjä, kun ei julkaista."""

    deploy: bool
    reason: str
    sha: str = ""


def _accept(sha: str, reason: str) -> GateResult:
    if not _COMMIT_SHA.fullmatch(sha):
        return GateResult(False, "Commitin tunniste ei ole kelvollinen.")
    return GateResult(True, reason, sha)


def _evaluate_ci_run(run: Mapping[str, Any], repository: str, main_sha: str) -> GateResult:
    head_repository = run.get("head_repository") or {}
    if (
        run.get("event") != "push"
        or run.get("head_branch") != MAIN_BRANCH
        or head_repository.get("full_name") != repository
    ):
        return GateResult(False, "CI-ajo ei koske tämän repon päähaaraa.")
    if run.get("conclusion") != "success":
        return GateResult(False, "Päähaaran CI ei mennyt läpi.")
    sha = str(run.get("head_sha", ""))
    if sha != main_sha:
        return GateResult(
            False, "Päähaarassa on uudempi commit. Se julkaistaan, kun sen CI menee läpi."
        )
    return _accept(sha, "Päähaaran CI meni läpi.")


def evaluate(
    *,
    event_name: str,
    event: Mapping[str, Any],
    ref: str,
    sha: str,
    repository: str,
    main_sha: str,
) -> GateResult:
    """Päättää, julkaistaanko, ja palauttaa julkaistavan commitin."""
    if event_name == "workflow_run":
        # GITHUB_SHA olisi tässä päähaaran uusin commit, ei välttämättä CI:n testaama.
        return _evaluate_ci_run(event.get("workflow_run") or {}, repository, main_sha)
    if event_name == "workflow_dispatch":
        if ref != f"refs/heads/{MAIN_BRANCH}":
            return GateResult(False, "Käsin voi julkaista vain päähaaran.")
        return _accept(sha, "Julkaisu käynnistettiin käsin päähaarasta.")
    return GateResult(False, "Tapahtuma ei käynnistä julkaisua.")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--main-sha", required=True, help="Päähaaran uusin commit")
    args = parser.parse_args(argv)

    result = evaluate(
        event_name=os.environ["GITHUB_EVENT_NAME"],
        event=json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")),
        ref=os.environ["GITHUB_REF"],
        sha=os.environ["GITHUB_SHA"],
        repository=os.environ["GITHUB_REPOSITORY"],
        main_sha=args.main_sha,
    )
    heading = f"Julkaistaan `{result.sha[:7]}`" if result.deploy else "Ei julkaista"
    print(f"{heading}: {result.reason}")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"deploy={str(result.deploy).lower()}\nsha={result.sha}\n")
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        summary.write(f"### {heading}\n\n{result.reason}\n\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
