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
