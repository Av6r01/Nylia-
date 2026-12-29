"""Regression test: route handlers that use `bot` must declare it.

Found via production 500 on PATCH /guilds/{id}/antinuke
(NameError: name 'bot' is not defined) — the handler used
`bot.get_guild(...)` without a Depends(get_bot) parameter.

Run from bot/:  python -m unittest tests.test_api_bot_wiring -v
"""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _route_functions(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        is_route = any(
            isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
            for d in node.decorator_list
        )
        if is_route:
            yield node


class ApiBotWiringTests(unittest.TestCase):
    def test_route_handlers_declaring_bot_usage_have_bot_param(self):
        problems = []
        for rel in ("api/routes/guilds.py", "api/routes/bot.py", "api/routes/admin.py"):
            for fn in _route_functions(ROOT / rel):
                args = {a.arg for a in fn.args.args} | {a.arg for a in fn.args.kwonlyargs}
                assigned = any(
                    isinstance(n, ast.Name) and n.id == "bot" and isinstance(n.ctx, ast.Store)
                    for n in ast.walk(fn)
                )
                if "bot" in args or assigned:
                    continue
                used = any(isinstance(n, ast.Name) and n.id == "bot" for n in ast.walk(fn))
                if used:
                    problems.append(f"{rel}:{fn.lineno} {fn.name} uses bot without declaring it")
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
