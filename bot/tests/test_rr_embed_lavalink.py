"""Tests for RR panels, the shared embed builder, and Lavalink diagnostics."""

import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils import embed_builder as eb
from utils import lavalink_diag
from utils import rr_panels as rr


class EmbedBuilderTests(unittest.TestCase):
    def test_validate_and_color(self):
        out = eb.validate_embed({"title": "Hi", "description": "Body", "color": "#FF0000", "fields": []})
        self.assertEqual(out["color"], 0xFF0000)
        out2 = eb.validate_embed({"title": "Hi", "color": 123})
        self.assertEqual(out2["color"], 123)

    def test_limits_enforced(self):
        with self.assertRaises(ValueError):
            eb.validate_embed({"title": "x" * 257})
        with self.assertRaises(ValueError):
            eb.validate_embed({"title": "t", "fields": [{"name": "a", "value": "b"}] * 26})
        with self.assertRaises(ValueError):
            eb.validate_embed({"description": "d", "thumbnail": "ftp://bad"})

    def test_variables_whitelist(self):
        ctx = {"server": "Zeinx", "user": "<@42>"}
        self.assertEqual(eb.substitute_variables("in {server} {user}", ctx), "in Zeinx <@42>")
        # Publish-time: unknown/missing falls back to "Unknown" (spec safe fallback).
        self.assertEqual(eb.substitute_variables("{eval_code}", ctx), "Unknown")
        # Save-time validation still rejects unknown names when a context is given.
        with self.assertRaises(ValueError):
            eb.validate_embed({"title": "{nope}"}, ctx)

    def test_templates_exist(self):
        for name in ("welcome", "leave", "moderation", "announcement", "giveaway", "ticket", "verification", "server_info"):
            self.assertIn(name, eb.BUILTIN_TEMPLATES)
            eb.validate_embed(eb.BUILTIN_TEMPLATES[name], {"server": "S", "member_count": "3", "guild_owner": "<@1>", "date": "2026-01-01", "time": "00:00 UTC", "user": "<@2>", "username": "u"})

    def test_variables_preserved_without_context(self):
        # Saving a template must not wipe variable-only values.
        out = eb.validate_embed({"title": "T", "fields": [{"name": "Owner", "value": "{guild_owner}", "inline": True}]})
        self.assertEqual(out["fields"][0]["value"], "{guild_owner}")
        with self.assertRaises(ValueError):
            eb.validate_embed({"title": "{bogus}"})

    def test_build_embed_footer_without_icon(self):
        # Regression: discord.Embed.Empty does not exist in discord.py >= 2.6.
        embed = eb.build_embed({"title": "Hi", "footer": {"text": "foot"}, "author": {"name": "Me"}}, {"server": "S"})
        self.assertEqual(embed.footer.text, "foot")
        self.assertEqual(embed.author.name, "Me")

    def test_template_storage_roundtrip(self):
        db = os.path.join(tempfile.mkdtemp(), "rr.db")
        saved = eb.save_template(777, "Rules", {"title": "Rules", "description": "Be kind"}, created_by=42, db_path=db)
        listed = eb.list_templates(777, db)
        self.assertEqual([t["name"] for t in listed], ["Rules"])
        self.assertEqual(saved["embed"]["title"], "Rules")
        # guild isolation: another guild cannot see/delete it
        self.assertEqual(eb.list_templates(888, db), [])
        self.assertFalse(eb.delete_template(saved["id"], 888, db))
        self.assertTrue(eb.delete_template(saved["id"], 777, db))


class VariableSystemTests(unittest.TestCase):
    def test_dotted_case_insensitive_and_aliases(self):
        ctx = {"user.mention": "<@42>", "user": "<@42>", "server.name": "Zeinx", "channel": "<#7>"}
        self.assertEqual(eb.substitute_variables("{USER.MENTION} in {Server.Name}", ctx), "<@42> in Zeinx")
        self.assertEqual(eb.substitute_variables("{user}", ctx), "<@42>")

    def test_missing_recognized_falls_back_unknown(self):
        self.assertEqual(eb.substitute_variables("{ticket.number}", {}), "Unknown")
        self.assertEqual(eb.substitute_variables("{totally_made_up}", {}), "Unknown")

    def test_unknown_rejected_at_save_time(self):
        with self.assertRaises(ValueError):
            eb.validate_embed({"title": "{totally_made_up}"})
        # recognized names pass without context and stay literal
        out = eb.validate_embed({"title": "{server.name} #{ticket.number}"})
        self.assertEqual(out["title"], "{server.name} #{ticket.number}")

    def test_filters(self):
        ctx = {"user.name": "alice", "server.member_count": "12345", "reason": "x" * 150, "date": "2027-01-02"}
        self.assertEqual(eb.substitute_variables("{user.name|upper}", ctx), "ALICE")
        self.assertEqual(eb.substitute_variables("{user.name|capitalize}", ctx), "Alice")
        self.assertEqual(eb.substitute_variables("{server.member_count|number}", ctx), "12,345")
        self.assertTrue(eb.substitute_variables("{reason|truncate:10}", ctx).endswith("…"))
        self.assertEqual(eb.substitute_variables("{date|DD/MM/YYYY}", ctx), "02/01/2027")

    def test_conditionals(self):
        ctx = {"user.bot": "True", "user.name": "Robo"}
        self.assertEqual(eb.substitute_variables("{#if user.bot}B:{user.name}{#else}H{/if}", ctx), "B:Robo")
        self.assertEqual(eb.substitute_variables("{#if user.bot}B{#else}H{/if}", {"user.bot": "False"}), "H")
        self.assertEqual(eb.substitute_variables("{#if ticket.id}T{#else}none{/if}", {}), "none")

    def test_random_and_specials(self):
        for _ in range(30):
            v = int(eb.substitute_variables("{random.5.9}", {}))
            self.assertTrue(5 <= v <= 9)
        self.assertEqual(eb.substitute_variables("a{newline}b{space}c{empty}d", {}), "a\nb cd")
        self.assertEqual(eb.substitute_variables("{args.2}", {"args": ["x", "y"]}), "y")
        self.assertTrue(eb.substitute_variables("{random_color}", {}).startswith("#"))

    def test_custom_variables_storage_and_substitution(self):
        db = os.path.join(tempfile.mkdtemp(), "rr.db")
        eb.save_custom_variable(777, "SupportChannel", "<#123>", db_path=db)
        custom = eb.list_custom_variables(777, db)
        self.assertEqual(custom, {"supportchannel": "<#123>"})
        ctx = {"_custom": custom}
        self.assertEqual(eb.substitute_variables("ask {supportchannel}", ctx), "ask <#123>")
        # template validation accepts the custom name
        out = eb.validate_embed({"title": "{supportchannel}"}, custom_names=set(custom))
        self.assertEqual(out["title"], "{supportchannel}")
        with self.assertRaises(ValueError):
            eb.save_custom_variable(777, "server.name", "x", db_path=db)
        self.assertTrue(eb.delete_custom_variable(777, "supportchannel", db_path=db))
        self.assertEqual(eb.list_custom_variables(777, db), {})

    def test_catalog_spot_checks(self):
        names = {v["name"] for v in eb.VARIABLE_CATALOG}
        for expected in ("user.mention", "server.member_count", "ticket.owner.mention",
                         "giveaway.prize", "random.1.100", "member.account_age", "bot.latency"):
            self.assertIn(expected, names)


class EmbedScheduleTests(unittest.TestCase):
    def test_schedule_roundtrip_due_and_cancel(self):
        import time as _time

        db = os.path.join(tempfile.mkdtemp(), "rr.db")
        now = int(_time.time())
        saved = eb.save_schedule(777, 555, now - 10, {"title": "Due", "description": "x"}, created_by=42, db_path=db)
        future = eb.save_schedule(777, 555, now + 3600, {"title": "Later"}, db_path=db)
        due = eb.due_schedules(now, db)
        self.assertEqual([d["id"] for d in due], [saved["id"]])
        self.assertEqual(len(eb.list_schedules(777, db)), 2)
        self.assertEqual(eb.list_schedules(888, db), [])
        eb.mark_schedule(saved["id"], "sent", message_id=999, db_path=db)
        self.assertEqual(eb.due_schedules(now, db), [])
        self.assertTrue(eb.cancel_schedule(future["id"], 777, db))
        # guild isolation: another guild cannot cancel it afterwards
        self.assertFalse(eb.cancel_schedule(future["id"], 888, db))


class RRPanelTests(unittest.TestCase):
    def setUp(self):
        self.db = os.path.join(tempfile.mkdtemp(), "rr.db")
        self.panel = rr.normalize_panel(
            {
                "mode": "button",
                "title": "Pick",
                "options": [
                    {"role_id": "111", "label": "A", "group": "colour"},
                    {"role_id": "222", "label": "B", "group": "colour"},
                    {"role_id": "333", "label": "C"},
                ],
                "settings": {"max_roles": 2},
            }
        )
        self.opts = self.panel["options"]
        self.settings = self.panel["settings"]

    def test_normalize_rejects_duplicates_and_bad_mode(self):
        with self.assertRaises(ValueError):
            rr.normalize_panel({"mode": "button", "options": [{"role_id": "1"}, {"role_id": "1"}]})
        with self.assertRaises(ValueError):
            rr.normalize_panel({"mode": "smoke-signal", "options": []})

    def test_validation_against_guild(self):
        roles = {
            "111": {"name": "Red", "managed": False, "everyone": False, "position": 1, "permissions": 0},
            "222": {"name": "Mod", "managed": False, "everyone": False, "position": 2, "permissions": (1 << 3)},
            "333": {"name": "Bot Role", "managed": True, "everyone": False, "position": 3, "permissions": 0},
        }
        errors = rr.validate_panel_against_guild(self.panel, roles, bot_top_position=5)
        self.assertTrue(any("privileged" in e for e in errors), errors)
        self.assertTrue(any("managed" in e for e in errors), errors)
        roles["222"]["permissions"] = 0
        roles["333"]["managed"] = False
        self.assertEqual(rr.validate_panel_against_guild(self.panel, roles, 5), [])
        # hierarchy: bot top at 2 -> role at position 2+ refused
        errors = rr.validate_panel_against_guild(self.panel, roles, bot_top_position=2)
        self.assertTrue(any("highest role" in e for e in errors), errors)

    def test_button_toggle_and_exclusive_group(self):
        plan = rr.plan_button(set(), self.opts[0], self.opts, self.settings)
        self.assertEqual(plan["add"], {"111"})
        plan = rr.plan_button({"111"}, self.opts[1], self.opts, self.settings)
        self.assertEqual(plan["add"], {"222"})
        self.assertEqual(plan["remove"], {"111"})
        plan = rr.plan_button({"111"}, self.opts[0], self.opts, self.settings)
        self.assertEqual(plan["remove"], {"111"})

    def test_button_modes(self):
        settings = {**self.settings, "button_mode": "add_only"}
        plan = rr.plan_button({"111"}, self.opts[0], self.opts, settings)
        self.assertEqual(plan["add"], set())
        self.assertEqual(plan["remove"], set())
        settings = {**self.settings, "button_mode": "remove_only"}
        plan = rr.plan_button(set(), self.opts[0], self.opts, settings)
        self.assertIsNotNone(plan["error"])

    def test_select_plan_and_group_conflict(self):
        settings = {**self.settings, "max_roles": None, "min_select": 1, "max_select": 2}
        plan = rr.plan_select({"333"}, ["111", "333"], self.opts, settings)
        self.assertEqual(plan["add"], {"111"})
        self.assertEqual(plan["remove"], set())
        plan = rr.plan_select(set(), ["111", "222"], self.opts, settings)
        self.assertIsNotNone(plan["error"])  # same exclusive group
        plan = rr.plan_select(set(), [], self.opts, settings)
        self.assertIsNotNone(plan["error"])  # below min_select

    def test_eligibility_required_excluded_max(self):
        settings = {**self.settings, "required_role_ids": ["999"], "max_roles": None}
        self.assertIsNotNone(rr.plan_button(set(), self.opts[0], self.opts, settings)["error"])
        settings = {**self.settings, "required_role_ids": [], "excluded_role_ids": ["999"], "max_roles": None}
        self.assertIsNotNone(rr.plan_button({"999"}, self.opts[0], self.opts, settings)["error"])
        settings = {**self.settings, "max_roles": 1}
        plan = rr.plan_button({"333"}, self.opts[0], self.opts, settings)
        self.assertIsNotNone(plan["error"])

    def test_reaction_policies(self):
        unique = {**self.settings, "policy": "unique", "max_roles": None}
        plan = rr.plan_reaction_add({"111"}, self.opts[1], self.opts, unique)
        self.assertEqual(plan["add"], {"222"})
        self.assertEqual(plan["remove"], {"111"})
        once = {**self.settings, "policy": "once", "max_roles": None}
        plan = rr.plan_reaction_add({"111"}, self.opts[1], self.opts, once)
        self.assertEqual(plan["add"], set())
        plan = rr.plan_reaction_remove({"111"}, self.opts[0], {"remove_on_unreact": True})
        self.assertEqual(plan["remove"], {"111"})
        plan = rr.plan_reaction_remove({"111"}, self.opts[0], {"remove_on_unreact": False})
        self.assertEqual(plan["remove"], set())

    def test_storage_roundtrip_and_guild_isolation(self):
        created = rr.create_panel(777, self.panel, created_by=42, db_path=self.db)
        self.assertEqual(created["guild_id"], "777")
        self.assertIsNone(created["message_id"])
        rr.set_panel_message(created["id"], 777, 555, 666, self.db)
        by_msg = rr.get_panel_by_message(777, 666, self.db)
        self.assertEqual(by_msg["id"], created["id"])
        self.assertIsNone(rr.get_panel_by_message(888, 666, self.db))
        clone = rr.duplicate_panel(created["id"], 777, db_path=self.db)
        self.assertFalse(clone["enabled"])
        self.assertIsNone(clone["message_id"])
        rr.log_assignment(777, 1001, 111, "add", created["id"], "button", self.db)
        logs = rr.list_assignment_log(777, db_path=self.db)
        self.assertEqual(len(logs), 1)
        self.assertTrue(rr.delete_panel(created["id"], 777, self.db))
        self.assertFalse(rr.delete_panel(created["id"], 888, self.db))


class PermissionsValueTests(unittest.TestCase):
    def test_perm_value_handles_permissions_object(self):
        # Regression: discord.Role.permissions is a Permissions object;
        # int(Permissions) raised TypeError in the live create-panel path.
        import discord
        from cogs.commands.reactionroles import _perm_value

        role = type("R", (), {"permissions": discord.Permissions(administrator=True)})()
        self.assertTrue(_perm_value(role) & (1 << 3))
        role2 = type("R", (), {"permissions": discord.Permissions.none()})()
        self.assertEqual(_perm_value(role2), 0)
        role3 = type("R", (), {"permissions": 8})()
        self.assertEqual(_perm_value(role3), 8)


class GiveawayCv2Tests(unittest.TestCase):
    def test_giveaway_never_mixes_content_with_cv2_view(self):
        # Regression: ctx.send(content=..., view=CV2(...)) -> Discord 400/50035
        # "The 'content' field cannot be used with IS_COMPONENTS_V2", which
        # surfaced to users as a bare "interaction failed" on /gstart.
        src = pathlib.Path(__file__).resolve().parents[1].joinpath(
            "cogs", "commands", "giveaway.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("edit(content=", src)
        self.assertNotIn('send(f"{TADAA} **GIVEAWAY**', src)
        self.assertNotIn("send(content=", src)


class LavalinkMultiNodeTests(unittest.TestCase):
    def _env(self, **kw):
        keys = ["LAVALINK_NODES", "LAVALINK_HOST", "LAVALINK_PASSWORD", "LAVALINK_SECURE", "LAVALINK_PORT", "LAVALINK_NODE_NAME", "LL_PW_A", "LL_PW_B"]
        saved = {k: os.environ.get(k) for k in keys}
        for k in keys:
            os.environ.pop(k, None)
        os.environ.update(kw)
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in saved.items()])
        return saved

    def test_legacy_single_node_fallback(self):
        self._env(LAVALINK_HOST="lavalink.jirayu.net", LAVALINK_PASSWORD="pw", LAVALINK_SECURE="true", LAVALINK_PORT="443")
        nodes = lavalink_diag.parse_nodes()
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0]["node_name"], "jirayu")
        self.assertEqual(nodes[0]["port"], 443)
        self.assertTrue(nodes[0]["configured"])

    def test_multi_node_from_env_json(self):
        self._env(
            LL_PW_A="secret-a", LL_PW_B="secret-b",
            LAVALINK_NODES='[{"identifier":"a","host":"one.example","port":443,"secure":true,"password_env":"LL_PW_A"},{"identifier":"b","host":"https://two.example:2333","secure":false,"password_env":"LL_PW_B"}]',
        )
        nodes = lavalink_diag.parse_nodes()
        self.assertEqual([n["node_name"] for n in nodes], ["a", "b"])
        self.assertEqual(nodes[0]["password"], "secret-a")
        self.assertEqual(nodes[1]["host"], "two.example")
        self.assertEqual(nodes[1]["port"], 80)  # insecure default when port omitted
        self.assertTrue(all(n["configured"] for n in nodes))

    def test_invalid_nodes_json_falls_back_to_legacy(self):
        self._env(LAVALINK_NODES="not-json", LAVALINK_HOST="h.example", LAVALINK_PASSWORD="pw")
        nodes = lavalink_diag.parse_nodes()
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0]["host"], "h.example")


class LavalinkDiagTests(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(lavalink_diag.classify_http_status(200), "ok")
        self.assertEqual(lavalink_diag.classify_http_status(401), "auth_failure")
        self.assertEqual(lavalink_diag.classify_http_status(404), "unsupported_version")
        self.assertEqual(lavalink_diag.classify_http_status(503), "node_unavailable")

    def test_not_configured(self):
        keys = ("LAVALINK_HOST", "LAVALINK_PASSWORD", "LAVALINK_PORT")
        saved = {k: os.environ.pop(k, None) for k in keys}
        try:
            import asyncio

            result = asyncio.run(lavalink_diag.diagnose())
            self.assertFalse(result["configured"])
            self.assertEqual(result["error_category"], "not_configured")
            self.assertNotIn("password", result)
        finally:
            for k, v in saved.items():
                if v is not None:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main()
