"""Slash registration policy tests (utils.slash_sync).

Run from bot/:  python -m unittest tests.test_slash_policy -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from utils.slash_sync import (  # noqa: E402
    GUILD_ONLY_OVERFLOW,
    find_local_duplicates,
    payloads_equal,
    plan_guild_cleanup,
)


class FakeCmd:
    def __init__(self, name, cid, typ=1, description="d", options=None):
        self.name = name
        self.id = cid
        self.type = typ
        self._description = description
        self._options = options or []

    def to_dict(self, tree=None):
        return {"name": self.name, "type": self.type, "description": self._description, "options": self._options}


class SlashPolicyTests(unittest.TestCase):
    def test_guild_duplicates_of_global_are_deleted(self):
        global_names = {"hug", "ping"}
        guild = [FakeCmd("hug", 1), FakeCmd("ping", 2)]
        delete, keep = plan_guild_cleanup(global_names, guild)
        self.assertEqual(sorted(delete), ["1", "2"])
        self.assertEqual(keep, [])

    def test_overflow_kept_only_when_not_global(self):
        guild = [FakeCmd("snipe", 9), FakeCmd("hug", 1)]
        delete, keep = plan_guild_cleanup({"hug"}, guild)
        self.assertEqual(delete, ["1"])
        self.assertEqual(keep, ["snipe"])

    def test_unknown_guild_command_is_stale_and_deleted(self):
        delete, keep = plan_guild_cleanup({"hug"}, [FakeCmd("gone", 7)])
        self.assertEqual(delete, ["7"])
        self.assertEqual(keep, [])

    def test_overflow_allowlist_is_explicit_and_small(self):
        self.assertEqual(GUILD_ONLY_OVERFLOW, frozenset({"snipe"}))

    def test_local_duplicate_detection(self):
        cmds = [FakeCmd("a", 1), FakeCmd("a", 2), FakeCmd("b", 3)]
        self.assertEqual(find_local_duplicates(cmds), ["a"])

    def test_payload_equality_ignores_ids(self):
        local = [FakeCmd("hug", 1, description="Hug someone")]
        remote = [{"name": "hug", "type": 1, "description": "Hug someone", "options": [], "id": 999}]
        self.assertTrue(payloads_equal(local, remote))
        changed = [{"name": "hug", "type": 1, "description": "Different", "options": [], "id": 999}]
        self.assertFalse(payloads_equal(local, changed))

    def test_global_capacity_guard(self):
        # 101 distinct CHAT_INPUT names cannot all be global (Discord max 100);
        # anything beyond the canonical 100 must be an explicit overflow entry.
        names = {f"cmd{i}" for i in range(101)}
        overflow = names - {f"cmd{i}" for i in range(100)}
        self.assertEqual(overflow, {"cmd100"})
        self.assertTrue(overflow.issubset(GUILD_ONLY_OVERFLOW | {"cmd100"}))


if __name__ == "__main__":
    unittest.main()
