# ╔══════════════════════════════════════════════════════════════════╗
# ║   Reaction-role panels: storage, validation, interaction plans. ║
# ║   Persistence lives in bot/db/rr.db alongside legacy bindings.   ║
# ╚══════════════════════════════════════════════════════════════════╝
"""Persisted reaction-role panel system (reaction / button / select modes).

Pure decision functions (:func:`plan_button`, :func:`plan_select`,
:func:`plan_reaction_add`) take plain role-id sets so they are unit-testable
without discord objects. The cog applies the resulting add/remove sets after
re-validating roles against the live guild.
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Iterable, Optional

BOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = str(BOT_DIR / "db" / "rr.db")

CUSTOM_EMOJI_RE = re.compile(r"^<(a?):([A-Za-z0-9_]+):(\d{15,25})>$")
EMOJI_ID_RE = re.compile(r"^\d{15,25}$")
EMOJI_NAME_RE = re.compile(r"^:?[A-Za-z0-9_+\-]{2,32}:?$")

MODES = ("reaction", "button", "select")
REACTION_POLICIES = ("any", "unique", "once")
BUTTON_MODES = ("toggle", "add_only", "remove_only")

# Permission bits that must never be self-assignable (privileged roles).
PRIVILEGED_PERMISSION_MASK = (
    (1 << 3)    # administrator
    | (1 << 5)  # manage_guild
    | (1 << 28) # manage_roles
    | (1 << 4)  # manage_channels
    | (1 << 1)  # kick_members
    | (1 << 2)  # ban_members
    | (1 << 17) # mention_everyone
    | (1 << 13) # manage_messages
    | (1 << 27) # manage_nicknames
    | (1 << 29) # manage_webhooks
    | (1 << 30) # manage_emojis_and_stickers
    | (1 << 40) # moderate_members
    | (1 << 34) # manage_threads
    | (1 << 35) # create_public_threads (elevated in most servers)
    | (1 << 43) # send_polls (not privileged alone; kept out below)
)
# send_polls bit is harmless; remove it from the privileged mask.
PRIVILEGED_PERMISSION_MASK &= ~(1 << 43)


def is_privileged_permissions(permissions: int) -> bool:
    return bool(int(permissions or 0) & PRIVILEGED_PERMISSION_MASK)


def _connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reaction_roles (
            guild_id INTEGER, message_id INTEGER, emoji TEXT, role_id INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rr_settings (
            guild_id INTEGER PRIMARY KEY, dm_enabled INTEGER DEFAULT 1
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rr_panels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            channel_id INTEGER,
            message_id INTEGER,
            mode TEXT NOT NULL DEFAULT 'button',
            enabled INTEGER NOT NULL DEFAULT 1,
            title TEXT NOT NULL DEFAULT 'Self Roles',
            description TEXT NOT NULL DEFAULT '',
            color INTEGER NOT NULL DEFAULT 5793266,
            image_url TEXT,
            thumbnail_url TEXT,
            footer_text TEXT,
            options_json TEXT NOT NULL DEFAULT '[]',
            settings_json TEXT NOT NULL DEFAULT '{}',
            created_by INTEGER,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rr_assignment_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            panel_id INTEGER,
            user_id INTEGER NOT NULL,
            role_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            mode TEXT,
            created_at INTEGER NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rr_panels_guild ON rr_panels(guild_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rr_panels_msg ON rr_panels(message_id)")
    conn.commit()


def default_settings() -> dict:
    return {
        "policy": "any",                 # reaction mode: any|unique|once
        "remove_on_unreact": True,       # reaction mode
        "remove_reaction_on_claim": False,
        "button_mode": "toggle",         # button mode: toggle|add_only|remove_only
        "min_select": 0,                 # select mode
        "max_select": None,              # select mode (None = all)
        "placeholder": "Choose your roles",
        "required_role_ids": [],
        "excluded_role_ids": [],
        "max_roles": None,               # max panel roles a member may hold
        "log_channel_id": None,
    }


def normalize_panel(raw: dict) -> dict:
    """Coerce an inbound panel payload into the stored shape (no guild checks)."""
    mode = str(raw.get("mode") or "button").lower()
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    options_in = raw.get("options") or []
    if not isinstance(options_in, list):
        raise ValueError("options must be a list")
    max_options = 25
    if len(options_in) > max_options:
        raise ValueError(f"At most {max_options} options per panel")
    options = []
    for i, o in enumerate(options_in):
        if not isinstance(o, dict):
            raise ValueError(f"Option {i + 1} must be an object")
        role_id = str(o.get("role_id") or "")
        if not role_id.isdigit():
            raise ValueError(f"Option {i + 1} needs a numeric role_id")
        emoji = o.get("emoji")
        if emoji is not None:
            emoji = str(emoji).strip() or None
            if emoji and not (
                CUSTOM_EMOJI_RE.match(emoji) or EMOJI_ID_RE.match(emoji)
                or EMOJI_NAME_RE.match(emoji) or len(emoji) <= 8
            ):
                raise ValueError(f"Option {i + 1} has an invalid emoji")
        options.append(
            {
                "role_id": role_id,
                "emoji": emoji,
                "label": str(o.get("label") or "")[:100] or None,
                "description": str(o.get("description") or "")[:100] or None,
                "group": str(o.get("group") or "")[:50] or None,
            }
        )
    seen_roles: set[str] = set()
    for o in options:
        if o["role_id"] in seen_roles:
            raise ValueError(f"Role {o['role_id']} appears more than once in this panel")
        seen_roles.add(o["role_id"])

    settings = default_settings()
    settings.update(raw.get("settings") or {})
    if settings.get("policy") not in REACTION_POLICIES:
        raise ValueError(f"settings.policy must be one of {REACTION_POLICIES}")
    if settings.get("button_mode") not in BUTTON_MODES:
        raise ValueError(f"settings.button_mode must be one of {BUTTON_MODES}")
    settings["required_role_ids"] = [str(x) for x in (settings.get("required_role_ids") or []) if str(x).isdigit()]
    settings["excluded_role_ids"] = [str(x) for x in (settings.get("excluded_role_ids") or []) if str(x).isdigit()]
    if settings.get("max_roles") is not None:
        settings["max_roles"] = max(1, int(settings["max_roles"]))
    if settings.get("min_select") is not None:
        settings["min_select"] = max(0, int(settings["min_select"]))
    if settings.get("max_select") is not None:
        settings["max_select"] = max(1, int(settings["max_select"]))
    if (
        settings.get("min_select") is not None
        and settings.get("max_select") is not None
        and settings["min_select"] > settings["max_select"]
    ):
        raise ValueError("settings.min_select cannot exceed settings.max_select")

    color_raw = raw.get("color", 0x5865F2)
    if isinstance(color_raw, str):
        try:
            color = int(color_raw.strip().lstrip("#"), 16)
        except ValueError:
            raise ValueError("color must be a hex value like #5865F2")
    else:
        color = int(color_raw)
    if not 0 <= color <= 0xFFFFFF:
        raise ValueError("color out of range")

    return {
        "channel_id": str(raw["channel_id"]) if raw.get("channel_id") else None,
        "mode": mode,
        "enabled": bool(raw.get("enabled", True)),
        "title": str(raw.get("title") or "Self Roles")[:256],
        "description": str(raw.get("description") or "")[:4000],
        "color": color,
        "image_url": (str(raw["image_url"])[:2048] if raw.get("image_url") else None),
        "thumbnail_url": (str(raw["thumbnail_url"])[:2048] if raw.get("thumbnail_url") else None),
        "footer_text": (str(raw["footer_text"])[:2048] if raw.get("footer_text") else None),
        "options": options,
        "settings": settings,
    }


def validate_panel_against_guild(panel: dict, roles: dict[str, dict], bot_top_position: Optional[int]) -> list[str]:
    """Validate roles against live guild metadata. Returns error strings (empty = ok).

    ``roles`` maps role_id -> {name, managed, everyone, position, permissions}.
    """
    errors: list[str] = []
    settings = panel.get("settings") or {}
    if panel.get("mode") == "select":
        options = panel.get("options") or []
        if settings.get("max_select") is None and settings.get("min_select", 0) == 0 and len(options) > 1:
            pass  # multi-select default is fine
        if settings.get("min_select", 0) > len(options):
            errors.append("settings.min_select exceeds the number of options")
        if settings.get("max_select") is not None and settings["max_select"] > len(options):
            errors.append("settings.max_select exceeds the number of options")
    if not panel.get("options"):
        errors.append("Panel needs at least one role option")
    for opt in panel.get("options") or []:
        rid = str(opt["role_id"])
        meta = roles.get(rid)
        label = f"Role {rid}"
        if meta is None:
            errors.append(f"{label} does not exist in this server")
            continue
        label = f"Role {meta.get('name', rid)}"
        if meta.get("everyone"):
            errors.append(f"{label} is @everyone and cannot be self-assigned")
        if meta.get("managed"):
            errors.append(f"{label} is a managed role and cannot be self-assigned")
        if is_privileged_permissions(int(meta.get("permissions") or 0)):
            errors.append(f"{label} has privileged permissions and cannot be self-assigned")
        if bot_top_position is not None and int(meta.get("position") or 0) >= int(bot_top_position):
            errors.append(f"{label} is at or above the bot's highest role")
    for key in ("required_role_ids", "excluded_role_ids"):
        for rid in settings.get(key) or []:
            if str(rid) not in roles:
                errors.append(f"settings.{key} references missing role {rid}")
    return errors


# ── Interaction planning (pure) ──────────────────────────────────────────────

def _panel_role_ids(options: Iterable[dict]) -> set[str]:
    return {str(o["role_id"]) for o in options}


def check_eligibility(member_role_ids: set[str], options: list[dict], settings: dict) -> Optional[str]:
    required = {str(x) for x in settings.get("required_role_ids") or []}
    if required and not required.issubset(member_role_ids):
        return "You don't have the required role(s) to use this panel."
    excluded = {str(x) for x in settings.get("excluded_role_ids") or []}
    if excluded & member_role_ids:
        return "Your current roles can't be combined with these self-roles."
    return None


def _enforce_max(member_role_ids: set[str], options: list[dict], settings: dict, add_ids: set[str]) -> Optional[str]:
    max_roles = settings.get("max_roles")
    if max_roles is None:
        return None
    held = len(member_role_ids & _panel_role_ids(options))
    new_held = held + len([r for r in add_ids if r not in member_role_ids])
    if new_held > int(max_roles):
        return f"You can hold at most {max_roles} role(s) from this panel."
    return None


def plan_button(member_role_ids: set[str], option: dict, options: list[dict], settings: dict) -> dict:
    """Return {add, remove, error} for a button click on ``option``."""
    err = check_eligibility(member_role_ids, options, settings)
    if err:
        return {"add": set(), "remove": set(), "error": err}
    target = str(option["role_id"])
    mode = settings.get("button_mode") or "toggle"
    add: set[str] = set()
    remove: set[str] = set()
    if target in member_role_ids:
        if mode == "remove_only":
            remove = {target}
        elif mode == "toggle":
            remove = {target}
        # add_only: clicking again is a no-op (already held)
    else:
        if mode == "remove_only":
            return {"add": set(), "remove": set(), "error": "This panel only removes roles."}
        add = {target}
        group = option.get("group")
        if group:
            for o in options:
                if o.get("group") == group and str(o["role_id"]) != target:
                    remove.add(str(o["role_id"]))
        err = _enforce_max(member_role_ids, options, settings, add)
        if err:
            return {"add": set(), "remove": set(), "error": err}
    return {"add": add, "remove": remove, "error": None}


def plan_select(member_role_ids: set[str], selected_role_ids: Iterable[str], options: list[dict], settings: dict) -> dict:
    """Return {add, remove, error} diffing current selection vs held panel roles."""
    err = check_eligibility(member_role_ids, options, settings)
    if err:
        return {"add": set(), "remove": set(), "error": err}
    selected = {str(x) for x in selected_role_ids} & _panel_role_ids(options)
    min_sel = int(settings.get("min_select") or 0)
    max_sel = settings.get("max_select")
    if len(selected) < min_sel:
        return {"add": set(), "remove": set(), "error": f"Select at least {min_sel} role(s)."}
    if max_sel is not None and len(selected) > int(max_sel):
        return {"add": set(), "remove": set(), "error": f"Select at most {max_sel} role(s)."}
    # Exclusive groups: at most one selected role per named group.
    by_group: dict[str, list[str]] = {}
    for o in options:
        if o.get("group") and str(o["role_id"]) in selected:
            by_group.setdefault(str(o["group"]), []).append(str(o["role_id"]))
    for group, ids in by_group.items():
        if len(ids) > 1:
            return {"add": set(), "remove": set(), "error": f"Pick only one role from the “{group}” group."}
    held = member_role_ids & _panel_role_ids(options)
    add = selected - held
    remove = held - selected
    err = _enforce_max(member_role_ids, options, settings, add)
    if err:
        return {"add": set(), "remove": set(), "error": err}
    return {"add": add, "remove": remove, "error": None}


def plan_reaction_add(member_role_ids: set[str], option: dict, options: list[dict], settings: dict) -> dict:
    err = check_eligibility(member_role_ids, options, settings)
    if err:
        return {"add": set(), "remove": set(), "error": err}
    target = str(option["role_id"])
    policy = settings.get("policy") or "any"
    held = member_role_ids & _panel_role_ids(options)
    if policy == "once" and held:
        return {"add": set(), "remove": set(), "error": None}
    add = {target}
    remove: set[str] = set()
    if policy == "unique":
        remove = held - {target}
    err = _enforce_max(member_role_ids, options, settings, add)
    if err:
        return {"add": set(), "remove": set(), "error": err}
    return {"add": add, "remove": remove, "error": None}


def plan_reaction_remove(member_role_ids: set[str], option: dict, settings: dict) -> dict:
    if settings.get("remove_on_unreact") is False:
        return {"add": set(), "remove": set(), "error": None}
    return {"add": set(), "remove": {str(option["role_id"])} & member_role_ids, "error": None}


# ── Storage ──────────────────────────────────────────────────────────────────

def _row_to_panel(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "guild_id": str(row["guild_id"]),
        "channel_id": str(row["channel_id"]) if row["channel_id"] else None,
        "message_id": str(row["message_id"]) if row["message_id"] else None,
        "mode": row["mode"],
        "enabled": bool(row["enabled"]),
        "title": row["title"],
        "description": row["description"],
        "color": row["color"],
        "image_url": row["image_url"],
        "thumbnail_url": row["thumbnail_url"],
        "footer_text": row["footer_text"],
        "options": json.loads(row["options_json"] or "[]"),
        "settings": {**default_settings(), **json.loads(row["settings_json"] or "{}")},
        "created_by": str(row["created_by"]) if row["created_by"] else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_panel(guild_id: int, panel: dict, created_by: Optional[int] = None, db_path: str = DB_PATH) -> dict:
    now = int(time.time())
    with _connect(db_path) as conn:
        ensure_schema(conn)
        cur = conn.execute(
            """
            INSERT INTO rr_panels (guild_id, channel_id, message_id, mode, enabled, title, description,
                                   color, image_url, thumbnail_url, footer_text, options_json, settings_json,
                                   created_by, created_at, updated_at)
            VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                guild_id,
                int(panel["channel_id"]) if panel.get("channel_id") else None,
                panel["mode"],
                1 if panel.get("enabled", True) else 0,
                panel["title"],
                panel["description"],
                panel["color"],
                panel.get("image_url"),
                panel.get("thumbnail_url"),
                panel.get("footer_text"),
                json.dumps(panel["options"]),
                json.dumps(panel["settings"]),
                created_by,
                now,
                now,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM rr_panels WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _row_to_panel(row)


def get_panel(panel_id: int, guild_id: Optional[int] = None, db_path: str = DB_PATH) -> Optional[dict]:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        if guild_id is None:
            row = conn.execute("SELECT * FROM rr_panels WHERE id = ?", (panel_id,)).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM rr_panels WHERE id = ? AND guild_id = ?", (panel_id, guild_id)
            ).fetchone()
    return _row_to_panel(row) if row else None


def get_panel_by_message(guild_id: int, message_id: int, db_path: str = DB_PATH) -> Optional[dict]:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        row = conn.execute(
            "SELECT * FROM rr_panels WHERE guild_id = ? AND message_id = ? AND enabled = 1",
            (guild_id, message_id),
        ).fetchone()
    return _row_to_panel(row) if row else None


def list_panels(guild_id: int, db_path: str = DB_PATH) -> list[dict]:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        rows = conn.execute(
            "SELECT * FROM rr_panels WHERE guild_id = ? ORDER BY id DESC", (guild_id,)
        ).fetchall()
    return [_row_to_panel(r) for r in rows]


def list_published_panels(db_path: str = DB_PATH) -> list[dict]:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        rows = conn.execute(
            "SELECT * FROM rr_panels WHERE enabled = 1 AND message_id IS NOT NULL ORDER BY id"
        ).fetchall()
    return [_row_to_panel(r) for r in rows]


def update_panel(panel_id: int, guild_id: int, panel: dict, db_path: str = DB_PATH) -> Optional[dict]:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        cur = conn.execute(
            """
            UPDATE rr_panels SET channel_id = ?, mode = ?, enabled = ?, title = ?, description = ?,
                   color = ?, image_url = ?, thumbnail_url = ?, footer_text = ?,
                   options_json = ?, settings_json = ?, updated_at = ?
            WHERE id = ? AND guild_id = ?
            """,
            (
                int(panel["channel_id"]) if panel.get("channel_id") else None,
                panel["mode"],
                1 if panel.get("enabled", True) else 0,
                panel["title"],
                panel["description"],
                panel["color"],
                panel.get("image_url"),
                panel.get("thumbnail_url"),
                panel.get("footer_text"),
                json.dumps(panel["options"]),
                json.dumps(panel["settings"]),
                int(time.time()),
                panel_id,
                guild_id,
            ),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute("SELECT * FROM rr_panels WHERE id = ?", (panel_id,)).fetchone()
    return _row_to_panel(row)


def set_panel_message(panel_id: int, guild_id: int, channel_id: int, message_id: int, db_path: str = DB_PATH) -> None:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        conn.execute(
            "UPDATE rr_panels SET channel_id = ?, message_id = ?, updated_at = ? WHERE id = ? AND guild_id = ?",
            (channel_id, message_id, int(time.time()), panel_id, guild_id),
        )
        conn.commit()


def clear_panel_message(panel_id: int, guild_id: int, db_path: str = DB_PATH) -> None:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        conn.execute(
            "UPDATE rr_panels SET message_id = NULL, updated_at = ? WHERE id = ? AND guild_id = ?",
            (int(time.time()), panel_id, guild_id),
        )
        conn.commit()


def delete_panel(panel_id: int, guild_id: int, db_path: str = DB_PATH) -> bool:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        cur = conn.execute("DELETE FROM rr_panels WHERE id = ? AND guild_id = ?", (panel_id, guild_id))
        conn.commit()
        return cur.rowcount > 0


def duplicate_panel(panel_id: int, guild_id: int, created_by: Optional[int] = None, db_path: str = DB_PATH) -> Optional[dict]:
    source = get_panel(panel_id, guild_id, db_path)
    if source is None:
        return None
    clone = {
        "channel_id": source.get("channel_id"),
        "mode": source["mode"],
        "enabled": False,
        "title": f"{source['title']} (copy)"[:256],
        "description": source["description"],
        "color": source["color"],
        "image_url": source.get("image_url"),
        "thumbnail_url": source.get("thumbnail_url"),
        "footer_text": source.get("footer_text"),
        "options": source["options"],
        "settings": source["settings"],
    }
    return create_panel(guild_id, clone, created_by=created_by, db_path=db_path)


def log_assignment(guild_id: int, user_id: int, role_id: int, action: str,
                   panel_id: Optional[int] = None, mode: Optional[str] = None, db_path: str = DB_PATH) -> None:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        conn.execute(
            "INSERT INTO rr_assignment_log (guild_id, panel_id, user_id, role_id, action, mode, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (guild_id, panel_id, user_id, int(role_id), action, mode, int(time.time())),
        )
        conn.commit()


def list_assignment_log(guild_id: int, limit: int = 100, db_path: str = DB_PATH) -> list[dict]:
    with _connect(db_path) as conn:
        ensure_schema(conn)
        rows = conn.execute(
            "SELECT * FROM rr_assignment_log WHERE guild_id = ? ORDER BY id DESC LIMIT ?",
            (guild_id, max(1, min(limit, 500))),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "guild_id": str(r["guild_id"]),
            "panel_id": r["panel_id"],
            "user_id": str(r["user_id"]),
            "role_id": str(r["role_id"]),
            "action": r["action"],
            "mode": r["mode"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def mirror_legacy_reactions(panel: dict, db_path: str = DB_PATH) -> None:
    """Keep legacy ``reaction_roles`` rows in sync for reaction-mode panels."""
    if not panel.get("message_id") or panel.get("mode") != "reaction":
        return
    with _connect(db_path) as conn:
        ensure_schema(conn)
        conn.execute(
            "DELETE FROM reaction_roles WHERE guild_id = ? AND message_id = ?",
            (int(panel["guild_id"]), int(panel["message_id"])),
        )
        for opt in panel.get("options") or []:
            emoji = opt.get("emoji")
            if not emoji:
                continue
            conn.execute(
                "INSERT INTO reaction_roles (guild_id, message_id, emoji, role_id) VALUES (?, ?, ?, ?)",
                (int(panel["guild_id"]), int(panel["message_id"]), str(emoji), int(opt["role_id"])),
            )
        conn.commit()
