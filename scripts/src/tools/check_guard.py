"""Clauden Stop-hook: tarkistukset ajetaan aina, eikä testejä heikennetä huomaamatta (ADR-010).

Hook ajetaan, kun Claude yrittää lopettaa vuoronsa. Jos haarassa tai työpuussa on muutoksia,
hook ajaa ``make check`` -komennon ja estää lopettamisen, kunnes tarkistukset menevät läpi.
Lisäksi se etsii muutoksista testien heikentämisen merkkejä (ohitukset, poistetut testit ja
tarkistukset, varoitusten vaimennukset) ja pysäyttää Clauden kertomaan niistä käyttäjälle.

Moduuli käyttää vain standardikirjastoa, jotta hook toimii ilman virtuaaliympäristöä:
``python3 scripts/src/tools/check_guard.py``.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Kuinka monta kertaa peräkkäin lopettaminen estetään epäonnistuvien tarkistusten takia,
# ennen kuin Claude päästetään kertomaan tilanteesta käyttäjälle. Raja estää loputtoman silmukan.
MAX_BLOCKS = 3
CHECK_COMMAND = ["make", "check"]
CHECK_TIMEOUT_SECONDS = 1500
OUTPUT_TAIL_LINES = 80
STATE_FILE = "claude-check-guard.json"

_TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[jt]sx?$|conftest\.py$"
)
_TEST_CONFIG_PATH = re.compile(
    r"(^|/)(pyproject\.toml|pytest\.ini|setup\.cfg|vite(st)?\.config\.\w+)$"
)
_SKIP_MARKERS = re.compile(
    r"pytest\.mark\.(skip|skipif|xfail)|pytest\.(skip|xfail|importorskip)\(|unittest\.skip"
    r"|\b(it|test|describe)\.(skip|only|todo|fails)\b|\b[xf](it|test|describe)\("
)
_SUPPRESSIONS = re.compile(
    r"#\s*type:\s*ignore|#\s*noqa|#\s*pragma:\s*no\s*cover|eslint-disable|@ts-(ignore|expect-error|nocheck)"
)
_CODE_PATH = re.compile(r"\.(py|pyi|[cm]?[jt]sx?)$")
_LOOSENED_CONFIG_ADDED = re.compile(r"--deselect|--ignore|\bskip\b|\bexclude\b|-k\s")
_LOOSENED_CONFIG_REMOVED = re.compile(r"error::|testpaths|strict|include")
_TEST_DEFINITION = re.compile(r"^\s*(async\s+)?def\s+test_|^\s*(it|test)\s*\(")
_ASSERTION = re.compile(r"^\s*assert\b|\bexpect\s*\(|pytest\.raises\(")


@dataclass(frozen=True)
class Decision:
    """Hookin päätös: estetäänkö lopettaminen, mitä kerrotaan Claudelle ja mitä käyttäjälle."""

    block: bool
    reason: str = ""
    system_message: str = ""


def _is_test_path(path: str) -> bool:
    return bool(_TEST_PATH.search(path))


def find_weakening(diff: str) -> list[str]:
    """Palauttaa merkit testien tai tarkistusten heikentämisestä ``git diff`` -tulosteesta."""
    signals: list[str] = []
    path = ""
    removed_tests: dict[str, int] = {}
    removed_assertions: dict[str, int] = {}

    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path = line.split(" b/", 1)[-1]
            continue
        if line.startswith("deleted file mode") and _is_test_path(path):
            signals.append(f"{path}: testitiedosto poistettu")
            continue
        if line.startswith(("+++", "---", "@@")) or line[:1] not in ("+", "-"):
            continue

        added = line.startswith("+")
        content = line[1:]
        sign = -1 if added else 1

        if _is_test_path(path):
            if _TEST_DEFINITION.search(content):
                removed_tests[path] = removed_tests.get(path, 0) + sign
            if _ASSERTION.search(content):
                removed_assertions[path] = removed_assertions.get(path, 0) + sign
            if added and _SKIP_MARKERS.search(content):
                signals.append(f"{path}: ohitus lisätty: {content.strip()}")
        if added and _CODE_PATH.search(path) and _SUPPRESSIONS.search(content):
            signals.append(f"{path}: tarkistus vaimennettu: {content.strip()}")
        if _TEST_CONFIG_PATH.search(path):
            if added and _LOOSENED_CONFIG_ADDED.search(content):
                signals.append(f"{path}: testiasetuksia muutettu: +{content.strip()}")
            if not added and _LOOSENED_CONFIG_REMOVED.search(content):
                signals.append(f"{path}: testiasetuksia muutettu: -{content.strip()}")

    for file, count in removed_tests.items():
        if count > 0:
            signals.append(f"{file}: testejä poistettu {count} kpl")
    for file, count in removed_assertions.items():
        if count > 0:
            signals.append(f"{file}: tarkistuksia (assert/expect) poistettu {count} kpl")
    return signals


def decide(
    *, checks_ok: bool, failure: str, blocks_so_far: int, new_signals: list[str]
) -> Decision:
    """Päättää, saako Claude lopettaa."""
    reasons: list[str] = []
    messages: list[str] = []

    if new_signals:
        listing = "\n".join(f"- {signal}" for signal in new_signals)
        reasons.append(
            "Muutoksissa on merkkejä testien tai tarkistusten heikentämisestä:\n"
            f"{listing}\n"
            "Jos muutos heikentää testejä, peru se. Jos se on perusteltu (esim. testi siirretty "
            "tai käyttäjä on hyväksynyt sen), kerro käyttäjälle jokaisesta kohdasta, miksi."
        )
        messages.append(f"Testimuutoksia tarkistettavaksi:\n{listing}")

    if not checks_ok:
        if blocks_so_far < MAX_BLOCKS:
            reasons.append(
                "`make check` ei mene läpi. Korjaa vika koodissa. Älä heikennä, ohita tai poista "
                "testejä äläkä vaimenna tarkistuksia. Jos testi on mielestäsi väärä, kysy "
                f"käyttäjältä ennen kuin muutat sitä.\n\n{failure}"
            )
        else:
            messages.append(
                f"Tarkistukset (`make check`) epäonnistuvat edelleen {MAX_BLOCKS} korjausyrityksen "
                "jälkeen. Työ ei ole valmis."
            )

    return Decision(
        block=bool(reasons), reason="\n\n".join(reasons), system_message="\n\n".join(messages)
    )


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else ""


def _base(root: Path) -> str:
    for ref in ("origin/main", "main"):
        base = _git(root, "merge-base", "HEAD", ref).strip()
        if base:
            return base
    return "HEAD"


def _diff_against(root: Path, base: str) -> str:
    """Haaran ja työpuun muutokset, mukaan lukien uudet tiedostot, joita ei ole lisätty gitiin."""
    diff = _git(root, "diff", base, "--no-color", "--unified=0", "-M")
    for name in _git(root, "ls-files", "--others", "--exclude-standard").splitlines():
        # --no-index palauttaa koodin 1, kun eroja on, joten tulostetta ei suodateta koodin mukaan.
        result = subprocess.run(
            ["git", "diff", "--no-index", "--no-color", "--unified=0", "/dev/null", name],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        diff += result.stdout
    return diff


def _state_key(root: Path) -> str:
    digest = hashlib.sha256()
    digest.update(_git(root, "rev-parse", "HEAD").encode())
    digest.update(_git(root, "diff", "HEAD", "--binary").encode())
    for name in _git(root, "ls-files", "--others", "--exclude-standard").splitlines():
        digest.update(name.encode())
        file = root / name
        if file.is_file():
            digest.update(file.read_bytes())
    return digest.hexdigest()


def _run_checks(root: Path) -> tuple[bool, str]:
    docker = subprocess.run(["docker", "info"], capture_output=True, check=False)
    if docker.returncode != 0:
        return False, (
            "Docker ei ole käytettävissä, joten backendin tietokantatestit (Testcontainers) eivät "
            "voi ajautua. Käynnistä Docker (pilvisessiossa: `(nohup dockerd >/tmp/dockerd.log 2>&1 "
            "&)` ja odota, että `docker info` toimii). Jos se ei onnistu, kerro käyttäjälle, että "
            "testit jäivät ajamatta. Älä ohita testejä."
        )
    try:
        result = subprocess.run(
            CHECK_COMMAND,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=CHECK_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"`make check` ei valmistunut {CHECK_TIMEOUT_SECONDS} sekunnissa."
    if result.returncode == 0:
        return True, ""
    tail = (result.stdout + result.stderr).splitlines()[-OUTPUT_TAIL_LINES:]
    return False, "Tulosteen loppu:\n" + "\n".join(tail)


def main() -> int:
    sys.stdin.read()  # Hookin syötettä ei tarvita, mutta se luetaan pois.
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())
    git_dir = _git(root, "rev-parse", "--absolute-git-dir").strip()
    if not git_dir:
        return 0
    state_path = Path(git_dir) / STATE_FILE
    state: dict[str, Any] = {}
    if state_path.is_file():
        try:
            state = json.loads(state_path.read_text())
        except ValueError:
            state = {}

    base = _base(root)
    signals = find_weakening(_diff_against(root, base))
    acknowledged = set(state.get("acknowledged", []))
    new_signals = [signal for signal in signals if signal not in acknowledged]

    dirty = bool(_git(root, "status", "--porcelain").strip())
    ahead = _git(root, "rev-parse", "HEAD").strip() != _git(root, "rev-parse", base).strip()
    if not dirty and not ahead and not new_signals:
        return 0

    key = _state_key(root)
    if key == state.get("green_key"):
        checks_ok, failure = True, ""
    else:
        checks_ok, failure = _run_checks(root)

    blocks = int(state.get("blocks", 0))
    decision = decide(
        checks_ok=checks_ok, failure=failure, blocks_so_far=blocks, new_signals=new_signals
    )

    if checks_ok:
        state["green_key"] = key
        state["blocks"] = 0
    else:
        state["blocks"] = blocks + 1 if blocks < MAX_BLOCKS else 0
    state["acknowledged"] = sorted(acknowledged | set(new_signals))
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2))

    output: dict[str, str] = {}
    if decision.block:
        output["decision"] = "block"
        output["reason"] = decision.reason
    if decision.system_message:
        output["systemMessage"] = decision.system_message
    if output:
        print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
