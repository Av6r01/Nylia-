# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                          ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

"""
3-Tier Team & No-Prefix Permission Manager for NYLIA Bot.

Tier Hierarchy:
1. Bot Owner (owner)   → Unlimited / Any duration (Lifetime, 3y, 1y, 6m, 4m, 3m, 1m, 3w, 1w, 10m)
2. Manager (manager)    → Highest 4 Months (4m, 3m, 1m, 3w, 1w, 10m)
3. Core Team (core_team) → Highest 1 Month (1m, 3w, 1w, 10m)
"""

from __future__ import annotations
import os
import sqlite3
import datetime
from pathlib import Path
from typing import Optional, Dict, List, Tuple
from utils.config import OWNER_IDS, BOT_OWNER_IDS

DB_DIR = Path(__file__).resolve().parents[1] / "db"
DB_PATH = DB_DIR / "team.db"

DB_DIR.mkdir(parents=True, exist_ok=True)

# Allowed durations per tier
TIER_DURATIONS = {
    "owner": ["10m", "1w", "3w", "1m", "3m", "4m", "6m", "1y", "3y", "lifetime"],
    "manager": ["10m", "1w", "3w", "1m", "3m", "4m"],
    "core_team": ["10m", "1w", "3w", "1m"],
}

DURATION_LABELS = {
    "10m": ("10 Minutes", "Trial for 10 minutes"),
    "1w": ("1 Week", "No prefix for 1 week"),
    "3w": ("3 Weeks", "No prefix for 3 weeks"),
    "1m": ("1 Month", "No prefix for 1 Month"),
    "3m": ("3 Months", "No prefix for 3 Months"),
    "4m": ("4 Months", "No prefix for 4 Months [Manager Max]"),
    "6m": ("6 Months", "No prefix for 6 Months"),
    "1y": ("1 Year", "No prefix for 1 Year"),
    "3y": ("3 Years", "No prefix for 3 Years"),
    "lifetime": ("Lifetime", "No prefix Permanently [Owner Only]"),
}


def _init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS team_members (
                user_id INTEGER PRIMARY KEY,
                role TEXT NOT NULL,
                added_by INTEGER,
                added_at TEXT
            )
            """
        )
        conn.commit()


_init_db()


def get_user_team_role(user_id: int) -> Optional[str]:
    """
    Returns the user's role: 'owner', 'manager', 'core_team', or None.
    """
    # Config/env owners always have 'owner' tier
    if user_id in OWNER_IDS or user_id in BOT_OWNER_IDS:
        return "owner"

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT role FROM team_members WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        if row:
            role = row[0].lower().strip()
            if role in ("owner", "manager", "core_team"):
                return role
            if role in ("core", "coreteam"):
                return "core_team"
    return None


def is_team_member(user_id: int) -> bool:
    return get_user_team_role(user_id) is not None


def get_allowed_durations(user_id: int) -> List[str]:
    """Returns the list of duration codes the user is permitted to grant."""
    role = get_user_team_role(user_id)
    if not role:
        return []
    return TIER_DURATIONS.get(role, [])


def can_grant_duration(user_id: int, duration_code: str) -> bool:
    """Check if the user is allowed to grant this specific duration."""
    allowed = get_allowed_durations(user_id)
    return duration_code in allowed


def add_team_member(user_id: int, role: str, added_by: int) -> Tuple[bool, str]:
    """Add or update a user's role in the team."""
    role_norm = role.lower().strip()
    if role_norm in ("core", "coreteam", "core-team"):
        role_norm = "core_team"

    if role_norm not in ("owner", "manager", "core_team"):
        return False, "Invalid role. Must be 'owner', 'manager', or 'core_team'."

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO team_members (user_id, role, added_by, added_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                role = excluded.role,
                added_by = excluded.added_by,
                added_at = excluded.added_at
            """,
            (user_id, role_norm, added_by, datetime.datetime.utcnow().isoformat()),
        )
        conn.commit()

    return True, f"User added as **{role_norm.replace('_', ' ').title()}**."


def remove_team_member(user_id: int) -> Tuple[bool, str]:
    """Remove a user from team."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM team_members WHERE user_id = ?", (user_id,))
        conn.commit()
        if cur.rowcount > 0:
            return True, "User removed from team."
    return False, "User was not in team database."


def get_all_team() -> Dict[str, List[int]]:
    """Get all team members grouped by category."""
    teams: Dict[str, List[int]] = {
        "owner": list(dict.fromkeys(list(OWNER_IDS) + list(BOT_OWNER_IDS))),
        "manager": [],
        "core_team": [],
    }

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT user_id, role FROM team_members")
        for uid, role in cur.fetchall():
            role_norm = role.lower().strip()
            if role_norm == "owner":
                if uid not in teams["owner"]:
                    teams["owner"].append(uid)
            elif role_norm == "manager":
                teams["manager"].append(uid)
            elif role_norm in ("core_team", "core", "coreteam"):
                teams["core_team"].append(uid)

    return teams

