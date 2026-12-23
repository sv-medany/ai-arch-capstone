"""Automated guardrails for the structure described in the README."""
import ast
from pathlib import Path

SRC = Path(__file__).parents[1] / "src" / "sanad"
SERVICES = ("assistant", "campaigns", "personalization", "store")
INWARD = {"domain": {"domain"}, "services": {"domain", "services"}, "adapters": {"domain", "adapters"}}
VENDORS = {"confluent_kafka", "clickhouse_connect", "redis", "fastembed", "httpx", "qdrant_client", "fastapi", "sqlite3", "psycopg", "psycopg_pool"}


def imports(path):
    """Yields the full path of everything a file imports, such as ('sanad', 'shared', 'text')."""
    package = ("sanad", *path.relative_to(SRC).parts[:-1])
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (tuple(a.name.split(".")) for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = tuple((node.module or "").split("."))
            yield package[: len(package) - node.level + 1] + module if node.level else module


def test_services_do_not_know_each_other():
    for service in SERVICES:
        others = set(SERVICES) - {service}
        for path in (SRC / service).rglob("*.py"):
            assert not any(i[0] == "sanad" and i[1:2] and i[1] in others for i in imports(path)), path


def test_shared_core_knows_no_service():
    for path in (SRC / "shared").rglob("*.py"):
        assert not any(i[0] == "sanad" and i[1] in SERVICES for i in imports(path)), path


def test_layers_point_inward():
    for service in SERVICES:
        for layer, allowed in INWARD.items():
            for path in (SRC / service / layer).rglob("*.py"):
                assert all(i[2] in allowed for i in imports(path) if i[:2] == ("sanad", service)), path


def test_business_layers_name_no_vendor():
    for service in SERVICES:
        for layer in ("domain", "services"):
            for path in (SRC / service / layer).rglob("*.py"):
                assert not any(i[0] in VENDORS for i in imports(path)), path


def test_sql_lives_only_in_repositories():
    for path in SRC.rglob("*.py"):
        if any(i[0] in {"sqlite3", "psycopg", "psycopg_pool"} for i in imports(path)):
            assert "persistence" in path.parts, path


def test_routes_only_reach_use_cases_through_a_controller():
    for service in SERVICES:
        for path in (SRC / service / "api" / "routes").glob("*.py"):
            assert not any(i[2:3] == ("services",) for i in imports(path)), path


def test_docstrings_are_one_line():
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)):
                assert "\n" not in (ast.get_docstring(node) or ""), f"{path}: {getattr(node, 'name', 'module')}"
