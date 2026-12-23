import ast
from pathlib import Path

FORBIDDEN_UI_ROOTS = {"app", "sqlalchemy", "asyncpg", "psycopg", "pgvector"}


def test_streamlit_client_does_not_import_backend_or_database_modules() -> None:
    for path in Path("ui").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = {alias.name.split(".", maxsplit=1)[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                roots = {node.module.split(".", maxsplit=1)[0]}
            else:
                continue
            forbidden = roots.intersection(FORBIDDEN_UI_ROOTS)
            assert not forbidden, f"{path} imports a backend/database module: {forbidden}"


def test_http_routes_do_not_import_outbound_adapters_or_persistence_internals() -> None:
    for path in Path("app/adapters/inbound/http/v1").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module]
            else:
                continue
            forbidden = [
                name
                for name in modules
                if name.startswith("app.adapters.outbound")
                or name.endswith(("persistence.repositories", "persistence.orm_models"))
            ]
            assert not forbidden, f"{path} bypasses application use cases: {forbidden}"
