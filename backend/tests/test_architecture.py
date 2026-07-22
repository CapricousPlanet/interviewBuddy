"""Enforces the dependency rule by reading every module's imports."""

# architecture.md §2 says the boundaries are enforced by review plus a CI rule.
# This is that rule, expressed as tests so a violation fails the build rather
# than waiting for someone to notice it.

import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app"
VENDOR_SDKS = {"anthropic", "openai", "sqlite3", "fastapi", "starlette", "dotenv"}


def _modules(package: str) -> list[Path]:
    return sorted((APP / package).rglob("*.py"))


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module)
    return found


def _relative(path: Path) -> str:
    return str(path.relative_to(APP.parent))


@pytest.mark.parametrize("module", _modules("services"), ids=_relative)
def test_services_never_import_adapters(module):
    # The load-bearing rule: break it and principle 2 is dead regardless of
    # how many interfaces exist.
    offenders = [name for name in _imports(module) if name.startswith("app.adapters")]
    assert offenders == [], f"{_relative(module)} imports {offenders}"


@pytest.mark.parametrize("module", _modules("domain"), ids=_relative)
def test_domain_imports_nothing_but_domain(module):
    offenders = [
        name
        for name in _imports(module)
        if name.startswith("app.") and not name.startswith("app.domain")
    ]
    assert offenders == [], f"{_relative(module)} imports {offenders}"


@pytest.mark.parametrize("module", _modules("domain"), ids=_relative)
def test_domain_imports_no_third_party_io_library(module):
    offenders = [name for name in _imports(module) if name.split(".")[0] in VENDOR_SDKS]
    assert offenders == [], f"{_relative(module)} imports {offenders}"


@pytest.mark.parametrize("module", _modules("ports"), ids=_relative)
def test_ports_import_nothing_but_domain(module):
    offenders = [
        name
        for name in _imports(module)
        if name.startswith("app.") and not name.startswith("app.domain")
    ]
    assert offenders == [], f"{_relative(module)} imports {offenders}"


def test_vendor_sdks_are_imported_only_inside_adapters():
    offenders: list[str] = []
    for module in APP.rglob("*.py"):
        if "adapters" in module.parts or module.name == "main.py":
            continue
        for name in _imports(module):
            root = name.split(".")[0]
            if root in {"anthropic", "openai", "sqlite3"}:
                offenders.append(f"{_relative(module)} imports {name}")
    assert offenders == []


def test_only_the_composition_root_imports_an_adapter():
    allowed = {"app/main.py"}
    offenders: list[str] = []
    for module in APP.rglob("*.py"):
        if "adapters" in module.parts or _relative(module).replace("\\", "/") in {
            f"backend/{path}" for path in allowed
        }:
            continue
        if module.name == "main.py":
            continue
        for name in _imports(module):
            if name.startswith("app.adapters"):
                offenders.append(f"{_relative(module)} imports {name}")
    assert offenders == []


def _string_literals(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


def test_the_secrets_name_is_a_literal_only_in_config():
    # config.py declares the *name*; everything else imports the constant, so a
    # rename cannot leave a stale literal behind (ADR-0003).
    offenders = [
        _relative(module)
        for module in APP.rglob("*.py")
        if module.name != "config.py" and "LLM_API_KEY" in _string_literals(module)
    ]
    assert offenders == []


def test_the_environment_is_read_only_by_config_and_the_credentials_adapter():
    offenders: list[str] = []
    for module in APP.rglob("*.py"):
        if module.name == "config.py" or module.parent.name == "credentials":
            continue
        if "os.environ" in module.read_text(encoding="utf-8"):
            offenders.append(_relative(module))
    assert offenders == []


def test_no_model_id_literal_appears_outside_config():
    offenders = [
        _relative(module)
        for module in APP.rglob("*.py")
        if "claude-" in module.read_text(encoding="utf-8") and module.name != "config.py"
    ]
    assert offenders == [], f"model ID literal outside config.py: {offenders}"


def test_every_module_states_its_one_responsibility_in_a_docstring():
    missing = []
    for module in APP.rglob("*.py"):
        if module.name == "__init__.py":
            continue
        docstring = ast.get_docstring(ast.parse(module.read_text(encoding="utf-8")))
        if not docstring or not docstring.strip():
            missing.append(_relative(module))
    assert missing == []
