"""OpenAPI-kuvauksen vienti frontendin tyyppien generointia varten (T-02, ADR-001)."""

import json
from pathlib import Path

from api.openapi_export import export_openapi, render_openapi


def test_render_openapi_contains_api_schemas() -> None:
    document = json.loads(render_openapi())

    assert document["openapi"].startswith("3.")
    schemas = document["components"]["schemas"]
    for name in ("StoryCreate", "StoryRead", "AdrCreate", "AdrRead"):
        assert name in schemas
    assert "identifier" in schemas["AdrRead"]["properties"]


def test_render_openapi_is_deterministic() -> None:
    assert render_openapi() == render_openapi()


def test_render_openapi_ends_with_newline() -> None:
    # Prettier ja .editorconfig odottavat rivinvaihdon tiedoston lopussa.
    assert render_openapi().endswith("}\n")


def test_export_openapi_writes_file(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "openapi.json"

    export_openapi(target)

    assert target.read_text(encoding="utf-8") == render_openapi()
