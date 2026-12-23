"""Automated guardrails: layers point inward, and SQL stays in the repositories."""
import ast
from pathlib import Path

SRC = Path(__file__).parents[1] / "src" / "sanad"
ALLOWED = {"domain": {"domain"}, "application": {"domain", "application"}, "adapters": {"domain", "adapters", "config"}}
VENDORS = {"httpx", "qdrant_client", "fastapi", "sqlite3", "pydantic"}


def files(layer):
    return (SRC / layer).rglob("*.py")


def imported_modules(path):
    """Yields (inside sanad?, top-level name) for every import."""
    package = path.relative_to(SRC).parts[:-1]
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from ((False, a.name.split(".")[0]) for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                yield True, (package[: len(package) - node.level + 1] + tuple((node.module or "").split(".")))[0]
            else:
                yield False, node.module.split(".")[0]


def test_layers_point_inward():
    for layer, allowed in ALLOWED.items():
        for path in files(layer):
            for inside, name in imported_modules(path):
                assert not inside or name in allowed, f"{layer}/{path.name} imports {name}"


def test_business_layers_name_no_vendor():
    for layer in ("domain", "application"):
        for path in files(layer):
            assert not VENDORS & {name for _, name in imported_modules(path)}, path.name


def test_sql_lives_only_in_persistence():
    for path in SRC.rglob("*.py"):
        if "persistence" not in path.parts:
            assert "sqlite3" not in {name for _, name in imported_modules(path)}, path.name


def test_routes_do_not_call_use_cases_directly():
    for path in (SRC / "api" / "routes").glob("*.py"):
        assert "application" not in {name for _, name in imported_modules(path)}, path.name
