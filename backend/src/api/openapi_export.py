"""Kirjoittaa rajapinnan OpenAPI-kuvauksen tiedostoon frontendin tyyppien generointia varten.

Frontendin TypeScript-tyypit generoidaan tästä tiedostosta (ADR-001, ADR-008).
Käyttö: ``uv run python -m api.openapi_export [kohdetiedosto]``. Tietokantaa ei tarvita.
"""

import json
import sys
from pathlib import Path

from api.main import app

DEFAULT_TARGET = Path("frontend/openapi.json")


def render_openapi() -> str:
    """Palauttaa OpenAPI-kuvauksen vakaassa JSON-muodossa, jotta diffit pysyvät pieninä."""
    return json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"


def export_openapi(target: Path = DEFAULT_TARGET) -> None:
    """Kirjoittaa OpenAPI-kuvauksen kohdetiedostoon."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_openapi(), encoding="utf-8")


if __name__ == "__main__":
    export_openapi(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET)
