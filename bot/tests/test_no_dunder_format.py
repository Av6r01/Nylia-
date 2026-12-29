"""Regression test: no unwanted double-underscore formatting in user-facing text.

Scans every string literal in bot/ (AST-based, so multiline literals are
covered), plus command-group registrations whose default Discord command
name would contain ``__`` (e.g. ``async def __Moderation__`` with a
``@commands.group()`` decorator registers a command literally named
``__Moderation__``, which Help then renders verbatim).

Legitimate Python identifiers are preserved: dunder methods/attributes
(``__init__``, ``__name__``, ...), introspection strings, the ``__boost``
cog class name, the ``__list_`` internal group function, and the
``max__a`` Discord emoji name.

Run from the bot/ directory:  python -m unittest discover -s tests -v
"""
import ast
import pathlib
import re
import unittest

BOT_DIR = pathlib.Path(__file__).resolve().parents[1]

# Exact literal values that are legitimate (introspection / internal keys).
ALLOW_VALUES = {
    "__main__", "__pycache__", "__dict__", "__closure__", "__code__",
    "__qualname__", "__name__", "__boost",
}

# User-facing double-underscore formatting patterns.
BAD_PATTERNS = [
    re.compile(r"___[^_]+___"),                       # ___text___
    re.compile(r"__\*\*[^*]+\*\*__"),                 # __**text**__
    re.compile(r"\*\*__[^_]+__\*\*"),                 # **__text__**
    re.compile(r"(?<![\w])__([A-Z][A-Za-z ]{0,60}?)__(?![\w])"),  # __Text__
]


def _is_legit(value: str) -> bool:
    if value in ALLOW_VALUES:
        return True
    if ".__class__." in value or "__dict__" in value:
        return True  # format-string attribute access / introspection
    if "max__a" in value:
        return True  # Discord emoji name in markup
    return False


def find_dunder_issues():
    issues = []
    for path in sorted(BOT_DIR.rglob("*.py")):
        if "__pycache__" in path.parts or "tests" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value
                if "__" not in value or _is_legit(value):
                    continue
                for pat in BAD_PATTERNS:
                    if pat.search(value):
                        issues.append(
                            f"{path.relative_to(BOT_DIR)}:{node.lineno}: "
                            f"{pat.pattern} in {value[:80]!r}"
                        )
                        break
            # Command registrations whose default name contains __
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if re.fullmatch(r"__\w+__", node.name) and node.name != "__init__":
                    for deco in node.decorator_list:
                        src = ast.dump(deco)
                        if "group" in src or "command" in src:
                            issues.append(
                                f"{path.relative_to(BOT_DIR)}:{node.lineno}: "
                                f"command group/function named {node.name!r} "
                                f"would register a '__' command name"
                            )
                            break
    return issues


class NoDunderFormatTests(unittest.TestCase):
    def test_no_user_facing_double_underscore(self):
        issues = find_dunder_issues()
        self.assertEqual(issues, [], "\n".join(issues[:25]))

    def test_pattern_detector_sanity(self):
        # Positive controls: the detector must catch the known-bad shapes.
        bad = ["__**Server Information**__", "**__About__**", "___Type >help___", "__Humans__"]
        for pat in BAD_PATTERNS:
            self.assertTrue(any(pat.search(s) for s in bad), pat.pattern)


if __name__ == "__main__":
    unittest.main()
