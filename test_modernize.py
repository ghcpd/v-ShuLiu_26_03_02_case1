"""
Verification tests for prettytable Python 2/3.5 EOL cleanup.

HOW TO RUN
----------
Create a virtual environment and install dependencies first.
Because this directory has no git history, set the version manually:

  Windows (PowerShell):
    python -m venv .venv
    .venv/Scripts/Activate.ps1
    $env:SETUPTOOLS_SCM_PRETEND_VERSION="1.0.1"
    pip install -e ".[tests]"
    pytest test_modernize.py -v

  Linux / macOS:
    python -m venv .venv
    source .venv/bin/activate
    SETUPTOOLS_SCM_PRETEND_VERSION=1.0.1 pip install -e ".[tests]"
    pytest test_modernize.py -v

Tests marked with "FAILS ON BASE" will fail before the modernisation
and pass once the changes are applied correctly.
"""

import ast
import inspect
import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent


def read(filename: str) -> str:
    return (BASE_DIR / filename).read_text(encoding="utf-8")


# ===========================================================================
# PART 1 – setup.py metadata checks
# (FAILS ON BASE: base has python_requires>=2.7 and Python 2/3.5 classifiers)
# ===========================================================================


def test_python_requires_is_36_or_higher():
    """python_requires must be >=3.6, not >=2.7 (FAILS ON BASE)."""
    content = read("setup.py")
    assert ">=2.7" not in content, "python_requires should no longer allow Python 2.7"
    assert re.search(r'python_requires\s*=\s*["\']>=3\.[6-9]', content), (
        "python_requires should be '>=3.6' (or higher)"
    )


def test_no_python27_classifier():
    """setup.py must not advertise Python 2.7 support (FAILS ON BASE)."""
    content = read("setup.py")
    assert "Programming Language :: Python :: 2" not in content
    assert "Programming Language :: Python :: 2.7" not in content


def test_no_python35_classifier():
    """setup.py must not advertise Python 3.5 support (FAILS ON BASE)."""
    content = read("setup.py")
    assert "Programming Language :: Python :: 3.5" not in content


def test_python3_only_classifier_present():
    """setup.py must include the 'Python :: 3 :: Only' classifier (FAILS ON BASE)."""
    content = read("setup.py")
    assert "Programming Language :: Python :: 3 :: Only" in content


# ===========================================================================
# PART 2 – prettytable.py source-code cleanliness checks
# (ALL FAIL ON BASE)
# ===========================================================================


def test_no_py3k_flag():
    """prettytable.py must not define a py3k compatibility flag (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "py3k" not in content, (
        "Found 'py3k' – Python 2 compatibility flag should be removed"
    )


def test_no_unicode_method():
    """The _unicode() helper used for Py2 compat must be gone (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "_unicode" not in content, (
        "Found '_unicode' – this Python 2 compatibility method should be removed"
    )


def test_no_python2_conditional_imports():
    """No Python 2-only module imports should remain (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "from HTMLParser import" not in content, (
        "Python 2 HTMLParser import still present"
    )
    assert "from StringIO import" not in content, (
        "Python 2 StringIO import still present"
    )
    assert "from cgi import escape" not in content, (
        "cgi.escape was removed in Python 3.8 and is not needed"
    )


def test_no_imap_izip():
    """itertools.imap and itertools.izip are Python 2-only (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "itertools.imap" not in content, "itertools.imap is Python 2 only"
    assert "itertools.izip" not in content, "itertools.izip is Python 2 only"


def test_no_unicode_basestring_aliases():
    """unicode=str and basestring=str compat aliases must be removed (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "unicode = str" not in content, "unicode=str alias is Python 2 compat cruft"
    assert "basestring = str" not in content, (
        "basestring=str alias is Python 2 compat cruft"
    )


def test_class_definition_modern_style():
    """PrettyTable should use Python 3 class syntax, not class Foo(object) (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "class PrettyTable(object):" not in content, (
        "Use 'class PrettyTable:' instead of 'class PrettyTable(object):'"
    )


def test_no_sys_import_for_version_check():
    """sys.version_info should not be used for Py2/3 branching (FAILS ON BASE)."""
    content = read("prettytable.py")
    assert "sys.version_info" not in content, (
        "sys.version_info version branching is a Python 2 pattern that should be removed"
    )


# ===========================================================================
# PART 3 – prettytable_test.py modernisation checks
# (FAILS ON BASE: base test file still has py3k flag and conditional imports)
# ===========================================================================


def test_test_file_no_py3k():
    """prettytable_test.py should not have a py3k flag (FAILS ON BASE)."""
    content = read("prettytable_test.py")
    assert "py3k" not in content


def test_test_file_no_conditional_sqlite_import():
    """SQLite3 import should be unconditional in tests (always available in Py3)
    (FAILS ON BASE)."""
    content = read("prettytable_test.py")
    assert "_have_sqlite" not in content, (
        "Unconditional 'import sqlite3' should replace the conditional import"
    )


def test_test_file_uses_io_stringio():
    """prettytable_test.py should use io.StringIO, not StringIO.StringIO (FAILS ON BASE)."""
    content = read("prettytable_test.py")
    assert "StringIO.StringIO" not in content, (
        "'StringIO.StringIO' is Python 2 style; use 'io.StringIO' instead"
    )


# ===========================================================================
# PART 4 – tox.ini checks
# (FAILS ON BASE: base envlist includes py27 and py35)
# ===========================================================================


def test_tox_no_py27():
    """tox.ini envlist must not include py27 (FAILS ON BASE)."""
    content = read("tox.ini")
    assert "27" not in content, "tox.ini still references Python 2.7"


def test_tox_no_py35():
    """tox.ini envlist must not include py35 or the 35 shorthand (FAILS ON BASE)."""
    content = read("tox.ini")
    # tox uses shorthand like py{39,38,37,36,35,27}; check the numeric part
    assert "35" not in content, "tox.ini still references Python 3.5"


# ===========================================================================
# PART 5 – CHANGELOG.md documentation check
# (FAILS ON BASE: CHANGELOG does not mention dropping 2.7/3.5)
# ===========================================================================


def test_changelog_records_py27_py35_removal():
    """CHANGELOG.md must note that Python 2.7 and 3.5 support was dropped
    (FAILS ON BASE)."""
    content = read("CHANGELOG.md")
    # Both version numbers must appear somewhere in the changelog
    assert "2.7" in content, "CHANGELOG should mention Python 2.7 being dropped"
    assert "3.5" in content, "CHANGELOG should mention Python 3.5 being dropped"
    # The entry must indicate removal, not just "added support"
    lower = content.lower()
    drop_keywords = ["drop", "remov", "no longer support", "eol", "end-of-life"]
    assert any(kw in lower for kw in drop_keywords), (
        "CHANGELOG should use words like 'drop' or 'remove' to indicate EOL cleanup"
    )


# ===========================================================================
# PART 6 – docstring & type-annotation checks
# (FAILS ON BASE: key public methods have no type annotations)
# ===========================================================================


def _get_prettytable_module():
    """Import prettytable; skip this section if it cannot be imported."""
    try:
        import prettytable as pt
        return pt
    except Exception as exc:
        pytest.skip(f"Could not import prettytable: {exc}")


def test_prettytable_init_has_docstring():
    """PrettyTable.__init__ must have a docstring."""
    pt = _get_prettytable_module()
    doc = pt.PrettyTable.__init__.__doc__
    assert doc and len(doc.strip()) > 10, "__init__ must have a non-trivial docstring"


def test_add_row_has_docstring():
    """PrettyTable.add_row must have a docstring."""
    pt = _get_prettytable_module()
    doc = pt.PrettyTable.add_row.__doc__
    assert doc and len(doc.strip()) > 5, "add_row must have a docstring"


def test_get_string_has_docstring():
    """PrettyTable.get_string must have a docstring."""
    pt = _get_prettytable_module()
    doc = pt.PrettyTable.get_string.__doc__
    assert doc and len(doc.strip()) > 5, "get_string must have a docstring"


def test_add_row_has_type_annotations():
    """PrettyTable.add_row must have type annotations (FAILS ON BASE)."""
    pt = _get_prettytable_module()
    hints = {}
    try:
        import typing
        hints = typing.get_type_hints(pt.PrettyTable.add_row)
    except Exception:
        pass
    # Also accept annotations stored directly on the function
    direct = getattr(pt.PrettyTable.add_row, "__annotations__", {})
    all_hints = {**hints, **direct}
    assert all_hints, (
        "PrettyTable.add_row should have type annotations, e.g. "
        "'def add_row(self, row: Iterable) -> None:'"
    )


def test_get_string_has_type_annotations():
    """PrettyTable.get_string must have type annotations (FAILS ON BASE)."""
    pt = _get_prettytable_module()
    hints = {}
    try:
        import typing
        hints = typing.get_type_hints(pt.PrettyTable.get_string)
    except Exception:
        pass
    direct = getattr(pt.PrettyTable.get_string, "__annotations__", {})
    all_hints = {**hints, **direct}
    assert all_hints, (
        "PrettyTable.get_string should have type annotations, e.g. "
        "'def get_string(self, **kwargs) -> str:'"
    )


def test_from_csv_has_type_annotations():
    """from_csv must have type annotations (FAILS ON BASE)."""
    pt = _get_prettytable_module()
    hints = {}
    try:
        import typing
        hints = typing.get_type_hints(pt.from_csv)
    except Exception:
        pass
    direct = getattr(pt.from_csv, "__annotations__", {})
    all_hints = {**hints, **direct}
    assert all_hints, "from_csv should have type annotations"


# ===========================================================================
# PART 7 – functional tests (should pass both before and after)
# ===========================================================================


def test_basic_table_creation():
    pt = _get_prettytable_module()
    t = pt.PrettyTable(["Name", "Score"])
    t.add_row(["Alice", 95])
    t.add_row(["Bob", 87])
    out = str(t)
    assert "Alice" in out
    assert "Bob" in out


def test_get_string_returns_str():
    pt = _get_prettytable_module()
    t = pt.PrettyTable(["A", "B"])
    t.add_row([1, 2])
    result = t.get_string()
    assert isinstance(result, str)


def test_unicode_content():
    """str is always Unicode in Python 3 – no encoding gymnastics needed."""
    pt = _get_prettytable_module()
    t = pt.PrettyTable(["City"])
    t.add_row(["München"])
    t.add_row(["São Paulo"])
    out = str(t)
    assert "München" in out
    assert "São Paulo" in out


def test_from_csv_with_io_stringio():
    pt = _get_prettytable_module()
    csv_data = "Name,Age\nAlice,30\nBob,25\n"
    fp = io.StringIO(csv_data)
    t = pt.from_csv(fp)
    assert t.field_names == ["Name", "Age"]
    assert len(t._rows) == 2


def test_get_csv_string():
    pt = _get_prettytable_module()
    t = pt.PrettyTable(["X", "Y"])
    t.add_row([1, 2])
    csv_str = t.get_csv_string()
    assert isinstance(csv_str, str)
    assert "X" in csv_str


def test_sqlite3_integration():
    """sqlite3 is always available in Python 3; no conditional import needed."""
    import sqlite3
    pt = _get_prettytable_module()
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    cur.execute("CREATE TABLE cities (name TEXT, pop INTEGER)")
    cur.execute("INSERT INTO cities VALUES ('Tokyo', 13960000)")
    cur.execute("INSERT INTO cities VALUES ('Delhi', 10927986)")
    cur.execute("SELECT * FROM cities")
    t = pt.from_db_cursor(cur)
    assert t is not None
    out = str(t)
    assert "Tokyo" in out
    assert "Delhi" in out


def test_html_output():
    pt = _get_prettytable_module()
    t = pt.PrettyTable(["Col1", "Col2"])
    t.add_row(["<b>bold</b>", "normal"])
    html = t.get_html_string()
    assert isinstance(html, str)
    assert "<table>" in html


def test_json_output():
    pt = _get_prettytable_module()
    t = pt.PrettyTable(["Name", "Val"])
    t.add_row(["foo", 42])
    j = t.get_json_string()
    assert isinstance(j, str)
    assert "foo" in j


def test_existing_test_suite_passes():
    """prettytable_test.py must still pass after all changes."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "prettytable_test.py", "-v", "--tb=short"],
        capture_output=True,
        text=True,
        cwd=str(BASE_DIR),
    )
    assert result.returncode == 0, (
        f"prettytable_test.py has failures:\n"
        f"STDOUT:\n{result.stdout}\n"
        f"STDERR:\n{result.stderr}"
    )
