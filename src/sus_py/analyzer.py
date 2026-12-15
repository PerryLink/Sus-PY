"""AST-based security analyzer."""
import ast
from typing import List, Dict, Any


class SecurityVisitor(ast.NodeVisitor):
    """AST visitor that detects dangerous imports and calls."""

    def __init__(self, rules: dict):
        self.rules = rules
        self.issues: List[Dict[str, Any]] = []
        # Local name -> fully qualified name, e.g. {"system": "os.system"}.
        # Used to resolve calls that go through imports or import aliases.
        self.imports: Dict[str, str] = {}

    def visit_Import(self, node: ast.Import):
        """Check for dangerous imports like 'import os'."""
        for alias in node.names:
            if alias.asname:
                self.imports[alias.asname] = alias.name
            else:
                # "import os.path" binds the top-level name "os".
                self.imports[alias.name.split('.')[0]] = alias.name.split('.')[0]
            if alias.name in self.rules.get('dangerous_imports', {}):
                rule = self.rules['dangerous_imports'][alias.name]
                self.issues.append({
                    'line': node.lineno,
                    'type': 'import',
                    'name': alias.name,
                    'severity': rule['severity'],
                    'reason': rule['reason']
                })
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        """Check for dangerous from imports like 'from os import system'."""
        if node.module and node.module in self.rules.get('dangerous_imports', {}):
            rule = self.rules['dangerous_imports'][node.module]
            self.issues.append({
                'line': node.lineno,
                'type': 'import',
                'name': node.module,
                'severity': rule['severity'],
                'reason': rule['reason']
            })
        if node.module and node.level == 0:
            for alias in node.names:
                if alias.name == '*':
                    continue
                local_name = alias.asname or alias.name
                self.imports[local_name] = f"{node.module}.{alias.name}"
        self.generic_visit(node)

    @staticmethod
    def _dotted_parts(node: ast.AST):
        """Return the dotted parts of a Name/Attribute chain, or None."""
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if not isinstance(node, ast.Name):
            return None
        parts.append(node.id)
        parts.reverse()
        return parts

    def _resolved_call_names(self, node: ast.AST):
        """Yield the raw and import-resolved names of a call target."""
        if isinstance(node, ast.Name):
            names = [node.id]
            resolved = self.imports.get(node.id)
            if resolved and resolved not in names:
                names.append(resolved)
            return names
        if isinstance(node, ast.Attribute):
            parts = self._dotted_parts(node)
            if parts is None:
                return []
            raw_name = ".".join(parts)
            names = [raw_name]
            resolved_parts = list(parts)
            resolved_parts[0] = self.imports.get(resolved_parts[0], resolved_parts[0])
            resolved_name = ".".join(resolved_parts)
            if resolved_name not in names:
                names.append(resolved_name)
            return names
        return []

    def visit_Call(self, node: ast.Call):
        """Check for dangerous function calls like 'eval()' or 'os.system()'."""
        dangerous_calls = self.rules.get('dangerous_calls', {})
        for call_name in self._resolved_call_names(node.func):
            if call_name in dangerous_calls:
                rule = dangerous_calls[call_name]
                self.issues.append({
                    'line': node.lineno,
                    'type': 'call',
                    'name': call_name,
                    'severity': rule['severity'],
                    'reason': rule['reason']
                })
                break
        self.generic_visit(node)


def analyze_code(code: str, rules: dict) -> List[Dict[str, Any]]:
    """Analyze Python code and return list of security issues."""
    tree = ast.parse(code)
    visitor = SecurityVisitor(rules)
    visitor.visit(tree)
    return visitor.issues
