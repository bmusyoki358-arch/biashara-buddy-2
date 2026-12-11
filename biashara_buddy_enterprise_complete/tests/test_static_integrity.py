import ast
import re
import sqlite3
from pathlib import Path

from jinja2 import DictLoader, Environment

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
SOURCE = APP.read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)


def _literal(node, templates=None):
    templates = templates if templates is not None else {}
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Dict):
        return {_literal(k, templates): _literal(v, templates) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "EMBEDDED_TEMPLATES":
        return templates[_literal(node.slice, templates)]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "replace":
        base = _literal(node.func.value, templates)
        args = [_literal(arg, templates) for arg in node.args]
        return base.replace(*args)
    raise ValueError(f"Unsupported AST node: {type(node).__name__}")


def _load_embedded_templates():
    templates = {}
    for node in TREE.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "EMBEDDED_TEMPLATES":
                templates.update(_literal(node.value, templates))
            elif isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id == "EMBEDDED_TEMPLATES":
                templates[_literal(target.slice, templates)] = _literal(node.value, templates)
    return templates


def test_python_source_compiles():
    compile(SOURCE, str(APP), "exec")


def test_all_embedded_templates_parse():
    templates = _load_embedded_templates()
    env = Environment(loader=DictLoader(templates), autoescape=True)
    env.filters["phone_display"] = lambda value: value or ""
    for source in templates.values():
        env.from_string(source)
    assert len(templates) >= 35


def test_sqlite_schema_executes_and_enterprise_tables_exist():
    schema = None
    for node in TREE.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SCHEMA" for t in node.targets):
            schema = _literal(node.value)
            break
    assert schema
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"users", "shops", "products", "orders", "mpesa_payments", "audit_events", "api_keys", "webhook_endpoints", "webhook_outbox"} <= tables


def test_template_url_for_endpoints_exist():
    templates = _load_embedded_templates()
    endpoints = set()
    for node in TREE.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                if (isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                        and isinstance(decorator.func.value, ast.Name) and decorator.func.value.id == "app"):
                    endpoints.add(node.name)
    refs = set(re.findall(r"url_for\(['\"]([A-Za-z_][A-Za-z0-9_]*)", "\n".join(templates.values())))
    assert not (refs - endpoints), sorted(refs - endpoints)


def test_enterprise_controls_are_present():
    for marker in (
        "X-Biashara-Signature", "WEBHOOK_ENCRYPTION_KEY", "catalog:read",
        "_valid_webhook_url", "_dispatch_webhook_batch", "/api/v1/seller/catalog",
        "/seller/integrations", "/admin/audit", "/discover",
    ):
        assert marker in SOURCE
