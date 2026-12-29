"""Authoritative slash-command synchronization (single controller).

Policy (2026-12-29, see releases/NYLIA-SLASH-COMMAND-DEDUPLICATION-REPORT.md):

- **Global is the canonical production registry.** The existing remote global
  set (100 CHAT_INPUT, the Discord maximum) is preserved as-is; global sync is
  a targeted no-op when local definitions already match remote payloads, and
  a single controlled `tree.sync()` only when they genuinely differ.
- **Guild scopes must never mirror global commands.** Guild copies of global
  commands are the duplication bug (picker shows every command twice). They
  are deleted by targeted per-command DELETEs — never by blind bulk overwrite.
- **Guild-only overflow is an explicit allow-list** (`GUILD_ONLY_OVERFLOW`).
  `snipe` is the sole local top-level hybrid command beyond the 100 global
  slots (its cog currently fails `CommandLimitReached` on load, so it is not
  registered anywhere; prefix `>snipe` alternatives still work). Any future
  overflow name must be added here deliberately, with a capacity check.
- One run at a time: a fresh `sync_started_at` in the state file blocks
  overlapping runs from a second instance for 5 minutes.
- Rate limits / daily-create quota (30034): respect `retry_after`, persist a
  cooldown timestamp, and leave working remote commands untouched.

This module is called exactly once from `on_ready` (guarded there), never
per-event or per-reconnect.
"""
from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import discord

# Names allowed to exist ONLY in guild scope (never global). See docstring.
GUILD_ONLY_OVERFLOW: frozenset[str] = frozenset({"snipe"})

_LOCK_TTL_SECONDS = 300


def _cmd_name(cmd: Any) -> str:
    return cmd["name"] if isinstance(cmd, dict) else cmd.name


def _cmd_id(cmd: Any) -> str:
    return str(cmd["id"] if isinstance(cmd, dict) else cmd.id)


def plan_guild_cleanup(remote_global_names: set[str], guild_cmds: list, overflow: frozenset[str] = GUILD_ONLY_OVERFLOW):
    """Pure decision function (unit-testable).

    Returns (to_delete_ids, keep_names): delete every guild registration that
    duplicates a global command or is not an allowed guild-only overflow.
    """
    to_delete: list[str] = []
    keep: list[str] = []
    for cmd in guild_cmds:
        name = _cmd_name(cmd)
        if name in overflow and name not in remote_global_names:
            keep.append(name)
        else:
            to_delete.append(_cmd_id(cmd))
    return to_delete, keep


def _normalize_payload(cmd: Any, tree=None) -> dict:
    """Name/description/options/type projection for local-vs-remote diffing."""
    if isinstance(cmd, dict):
        data = cmd
    elif tree is not None and hasattr(cmd, "to_dict"):
        try:
            data = cmd.to_dict(tree)
        except Exception:
            data = {}
    elif hasattr(cmd, "to_dict"):
        data = cmd.to_dict()
    else:
        data = getattr(cmd, "__dict__", {})
    return {
        "name": data.get("name"),
        "type": data.get("type", 1),
        "description": data.get("description", ""),
        "options": data.get("options", []),
        "default_member_permissions": data.get("default_member_permissions"),
        "dm_permission": data.get("dm_permission", True),
        "nsfw": data.get("nsfw", False),
    }


def payloads_equal(local_cmds: list, remote_cmds: list, tree=None) -> bool:
    def key(c):
        n = _normalize_payload(c, tree)
        return (n["name"], n["type"], json.dumps(n, sort_keys=True, default=str))

    return sorted(map(key, local_cmds)) == sorted(map(key, remote_cmds))


def find_local_duplicates(tree_cmds: list) -> list[str]:
    seen: dict[tuple, int] = {}
    for c in tree_cmds:
        key = (c.name, getattr(c, "type", 1))
        seen[key] = seen.get(key, 0) + 1
    return sorted({name for (name, _t), n in seen.items() if n > 1})


async def run_slash_sync(client, bot_dir: Path) -> dict:
    """Run the one authoritative sync. Returns a summary dict; never raises."""
    db_dir = Path(bot_dir) / "db"
    db_dir.mkdir(parents=True, exist_ok=True)
    state_file = db_dir / "slash_sync_state.json"
    summary: dict[str, Any] = {"global_before": None, "guilds": {}, "deleted_guild_ids": [], "errors": []}

    state: dict[str, Any] = {}
    if state_file.exists():
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            state = {}

    now = time.time()
    started = float(state.get("sync_started_at", 0) or 0)
    if now - started < _LOCK_TTL_SECONDS and state.get("sync_in_progress"):
        print("[SlashSync] Another sync started <5m ago (state lock); skipping this run.")
        summary["errors"].append("locked")
        return summary
    state["sync_in_progress"] = True
    state["sync_started_at"] = now
    state_file.write_text(json.dumps(state), encoding="utf-8")

    def save_state() -> None:
        state_file.write_text(json.dumps(state), encoding="utf-8")

    try:
        tree_cmds = list(client.tree.get_commands())
        top_names = [c.name for c in tree_cmds]
        dupes = find_local_duplicates(tree_cmds)
        print(
            f"[SlashSync] Local inventory: {len(tree_cmds)} top-level app commands, "
            f"duplicates: {dupes or 'none'}"
        )
        if dupes:
            summary["errors"].append(f"local duplicates: {dupes}")
            print(f"[SlashSync] ERROR duplicate local commands, aborting sync: {dupes}")
            return summary

        try:
            remote_global = await client.tree.fetch_commands()
        except discord.HTTPException as e:
            print(f"[SlashSync] Fetch global failed: HTTP {e.status} code={e.code} ({e})")
            summary["errors"].append(f"fetch global HTTP {e.status}")
            return summary
        summary["global_before"] = len(remote_global)
        global_names = {_cmd_name(c) for c in remote_global}
        print(f"[SlashSync] Remote global: {len(remote_global)} commands")

        # Manifest backup BEFORE any mutation this run.
        manifest_needed = False

        def _serialize(cmd):
            if hasattr(cmd, "to_dict"):
                try:
                    return cmd.to_dict()
                except Exception:
                    pass
            return {"name": _cmd_name(cmd), "id": _cmd_id(cmd)}

        per_guild_remote: dict[int, list] = {}
        for guild in list(client.guilds):
            try:
                per_guild_remote[guild.id] = await client.tree.fetch_commands(guild=guild)
            except discord.HTTPException as e:
                print(f"[SlashSync] Fetch guild {guild.id} failed: HTTP {e.status} ({e})")
                summary["guilds"][guild.id] = {"error": f"HTTP {e.status}"}
                per_guild_remote[guild.id] = []

        deletions_by_guild: dict[int, list[str]] = {}
        for gid, cmds in per_guild_remote.items():
            delete_ids, keep = plan_guild_cleanup(global_names, cmds)
            deletions_by_guild[gid] = delete_ids
            summary["guilds"][gid] = {"before": len(cmds), "delete": len(delete_ids), "keep": keep}
            if delete_ids:
                manifest_needed = True

        # Global sync trigger: name-set differences always matter; payload
        # differences only when they differ from the last successfully
        # synced payload hash (normalization noise between local/remote
        # representations must not cause a bulk sync on every restart,
        # which would burn the daily create quota).
        import hashlib as _hashlib

        _canon = sorted(
            (c.name, json.dumps(_normalize_payload(c, client.tree), sort_keys=True, default=str))
            for c in tree_cmds
        )
        current_hash = _hashlib.sha256(json.dumps(_canon).encode("utf-8")).hexdigest()
        remote_names = {_cmd_name(c) for c in remote_global}
        local_names = {c.name for c in tree_cmds}
        global_differs = remote_names != local_names or (
            current_hash != state.get("global_payload_hash") and not payloads_equal(tree_cmds, remote_global, client.tree)
        )
        if global_differs:
            manifest_needed = True

        if manifest_needed:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            manifest = {
                "created_at": datetime.now(timezone.utc).isoformat(),
                "application_id": str(client.application_id),
                "global": [_serialize(c) for c in remote_global],
                "guilds": {
                    str(gid): [_serialize(c) for c in cmds] for gid, cmds in per_guild_remote.items()
                },
            }
            (db_dir / f"slash_remote_manifest_{stamp}.json").write_text(
                json.dumps(manifest, indent=1, default=str), encoding="utf-8"
            )
            print("[SlashSync] Remote manifest backed up before cleanup.")

        # --- Global: targeted no-op unless payloads genuinely differ ---
        if not global_differs:
            state["global_payload_hash"] = current_hash
            print("[SlashSync] Global registry already matches local tree; skipping global sync.")
        else:
            next_attempt = float(state.get("next_global_attempt", 0) or 0)
            if now < next_attempt:
                when = datetime.fromtimestamp(next_attempt, tz=timezone.utc).isoformat()
                print(f"[SlashSync] Global sync deferred until {when} (cooldown: {state.get('last_error')})")
                summary["errors"].append("global deferred (cooldown)")
            else:
                try:
                    synced = await client.tree.sync()
                    verified = await client.tree.fetch_commands()
                    state["global_payload_hash"] = current_hash
                    summary["global_after"] = len(verified)
                    print(f"[SlashSync] Global sync complete: {len(synced)} synced, verified remote={len(verified)}")
                    state["next_global_attempt"] = 0
                    state["last_error"] = None
                except discord.HTTPException as e:
                    if getattr(e, "code", None) == 30034:
                        midnight = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
                        retry_after = (midnight + timedelta(days=1) - datetime.now(timezone.utc)).total_seconds() + 60
                    else:
                        retry_after = float(getattr(e, "retry_after", 0) or 3600)
                    state["next_global_attempt"] = now + retry_after
                    state["last_error"] = f"HTTP {e.status} code={getattr(e, 'code', None)} retry_after={retry_after:.0f}s"
                    summary["errors"].append(state["last_error"])
                    print(f"[SlashSync] Global sync blocked: {state['last_error']} ({e})")

        # --- Guild cleanup: targeted DELETEs of duplicate/stale copies ---
        app_id = client.application_id
        for guild in list(client.guilds):
            delete_ids = deletions_by_guild.get(guild.id, [])
            if not delete_ids:
                print(f"[SlashSync] Guild {guild.id} ({guild.name}): no duplicates, already clean")
                continue
            deleted = 0
            for cmd_id in delete_ids:
                for attempt in range(3):
                    try:
                        await client.http.delete_guild_command(app_id, guild.id, int(cmd_id))
                        deleted += 1
                        summary["deleted_guild_ids"].append(cmd_id)
                        break
                    except discord.HTTPException as e:
                        if e.status == 429 and attempt < 2:
                            await asyncio.sleep(min(float(getattr(e, "retry_after", 1) or 1), 30.0))
                            continue
                        if e.status == 404 or getattr(e, "code", None) == 10063:
                            # Already gone (deleted by a prior run / the legacy
                            # sync path raced us): that is the desired end state.
                            deleted += 1
                            summary["deleted_guild_ids"].append(cmd_id)
                            break
                        print(f"[SlashSync] Delete guild command {cmd_id} in {guild.id} failed: HTTP {e.status} ({e})")
                        summary["errors"].append(f"delete {cmd_id} guild {guild.id}: HTTP {e.status}")
                        break
                    except Exception as e:
                        print(f"[SlashSync] Delete guild command {cmd_id} failed: {type(e).__name__}: {e}")
                        break
            try:
                verified = await client.tree.fetch_commands(guild=guild)
                summary["guilds"][guild.id]["after"] = len(verified)
                print(
                    f"[SlashSync] Guild {guild.id} ({guild.name}): deleted {deleted} duplicate(s), "
                    f"verified remote={len(verified)}"
                )
            except discord.HTTPException as e:
                print(f"[SlashSync] Verify guild {guild.id} failed: HTTP {e.status} ({e})")

        state["last_success_at"] = datetime.now(timezone.utc).isoformat()
        state["last_summary"] = {
            "global": summary.get("global_after", summary.get("global_before")),
            "guilds": {str(k): v.get("after", v.get("before")) for k, v in summary["guilds"].items()},
            "deleted_guild_count": len(summary["deleted_guild_ids"]),
            "errors": summary["errors"],
        }
        return summary
    except Exception as e:
        print(f"[SlashSync] Unexpected error (bot continues with last valid registry): {type(e).__name__}: {e}")
        summary["errors"].append(f"{type(e).__name__}: {e}")
        return summary
    finally:
        state["sync_in_progress"] = False
        try:
            state_file.write_text(json.dumps(state), encoding="utf-8")
        except Exception:
            pass
