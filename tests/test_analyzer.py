"""Tests for the AST analyzer."""
from sus_py.analyzer import analyze_code
from sus_py.rules import STRICT_RULES, MODERATE_RULES


def test_detect_dangerous_import():
    """Test detection of dangerous import statement."""
    code = "import os"
    issues = analyze_code(code, STRICT_RULES)
    assert len(issues) == 1
    assert issues[0]['type'] == 'import'
    assert issues[0]['name'] == 'os'
    assert issues[0]['severity'] == 'CRITICAL'


def test_detect_dangerous_from_import():
    """Test detection of dangerous from-import statement."""
    code = "from subprocess import call"
    issues = analyze_code(code, STRICT_RULES)
    assert len(issues) == 1
    assert issues[0]['type'] == 'import'
    assert issues[0]['name'] == 'subprocess'


def test_detect_dangerous_call():
    """Test detection of dangerous function call."""
    code = "eval('1+1')"
    issues = analyze_code(code, STRICT_RULES)
    assert len(issues) == 1
    assert issues[0]['type'] == 'call'
    assert issues[0]['name'] == 'eval'


def test_detect_attribute_call():
    """Test detection of dangerous attribute call like os.system()."""
    code = "import os\nos.system('ls')"
    issues = analyze_code(code, STRICT_RULES)
    assert len(issues) == 2
    assert any(issue['name'] == 'os.system' for issue in issues)


def test_safe_code():
    """Test that safe code returns no issues."""
    code = "import json\nprint('hello')"
    issues = analyze_code(code, STRICT_RULES)
    assert len(issues) == 0


def test_moderate_rules():
    """Test that moderate rules detect fewer issues."""
    code = "import os"
    issues = analyze_code(code, MODERATE_RULES)
    assert len(issues) == 0  # os not in MODERATE_RULES


def test_moderate_detects_from_import_call():
    """A from-imported dangerous function must be caught in default (moderate) mode."""
    code = "from os import system\nsystem('rm -rf /')\n"
    issues = analyze_code(code, MODERATE_RULES)
    calls = [issue for issue in issues if issue['type'] == 'call']
    assert len(calls) == 1
    assert calls[0]['name'] == 'os.system'
    assert calls[0]['severity'] == 'CRITICAL'


def test_detect_from_import_alias_call():
    """from-import aliases (from os import system as run) must resolve to the rule."""
    code = "from os import system as run\nrun('rm -rf /')\n"
    issues = analyze_code(code, MODERATE_RULES)
    calls = [issue for issue in issues if issue['type'] == 'call']
    assert len(calls) == 1
    assert calls[0]['name'] == 'os.system'


def test_detect_import_alias_call():
    """Module import aliases (import os as operating) must resolve to the rule."""
    code = "import os as operating\noperating.system('ls')\n"
    issues = analyze_code(code, MODERATE_RULES)
    calls = [issue for issue in issues if issue['type'] == 'call']
    assert len(calls) == 1
    assert calls[0]['name'] == 'os.system'


def test_strict_reports_from_import_and_call():
    """Strict mode reports the dangerous import together with the resolved call."""
    code = "from os import system\nsystem('rm -rf /')\n"
    issues = analyze_code(code, STRICT_RULES)
    assert {issue['type'] for issue in issues} == {'import', 'call'}
    assert any(issue['name'] == 'os.system' for issue in issues)


def test_from_imported_safe_function_not_flagged():
    """Importing a harmless function from a dangerous module must not be reported
    unless that function is actually called and matches a rule."""
    code = "from os import getcwd\ngetcwd()\n"
    issues = analyze_code(code, MODERATE_RULES)
    assert issues == []
