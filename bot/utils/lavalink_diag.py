# ╔══════════════════════════════════════════════════════════════════╗
# ║   Lavalink node diagnostics: DNS / TCP / TLS / auth / version.   ║
# ║   Never returns or logs the node password.                      ║
# ╚══════════════════════════════════════════════════════════════════╝
"""Categorised Lavalink connectivity diagnostics.

Reads the same server-side environment the music cog uses
(``LAVALINK_HOST`` / ``LAVALINK_PASSWORD`` / ``LAVALINK_SECURE`` /
``LAVALINK_PORT`` / ``LAVALINK_NODE_NAME``) and probes the node with plain
``asyncio`` sockets + HTTPS so failures are classified precisely instead of
"music is unavailable".
"""

from __future__ import annotations

import asyncio
import json
import os
import socket
import ssl
import time
from typing import Optional
from urllib.parse import quote


def _legacy_node() -> dict:
    host = os.getenv("LAVALINK_HOST", "").strip()
    password = os.getenv("LAVALINK_PASSWORD", "").strip()
    secure = os.getenv("LAVALINK_SECURE", "true").strip().lower() == "true"
    port_raw = os.getenv("LAVALINK_PORT", "").strip()
    try:
        port = int(port_raw) if port_raw else (443 if secure else 80)
    except ValueError:
        port = 0
    return {
        "host": host,
        "password_present": bool(password),
        "password": password,  # internal only; never serialised by callers
        "secure_explicit": secure,
        "port": port,
        "port_explicit": bool(port_raw),
        "node_name": os.getenv("LAVALINK_NODE_NAME", "").strip() or "jirayu",
        "configured": bool(host and password and port),
    }


def parse_nodes() -> list[dict]:
    """All configured Lavalink nodes.

    Primary source: ``LAVALINK_NODES`` — a JSON list of objects
    ``{"identifier": "...", "host": "...", "port": 443, "secure": true,
    "password_env": "VAR_NAME"}`` (passwords are referenced by env-var name,
    never embedded). Falls back to the legacy single-node
    ``LAVALINK_HOST/PORT/SECURE/PASSWORD`` configuration when unset/invalid.
    """
    raw = os.getenv("LAVALINK_NODES", "").strip()
    if raw:
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            parsed = None
        if isinstance(parsed, list) and parsed:
            nodes = []
            for i, entry in enumerate(parsed[:5]):
                if not isinstance(entry, dict):
                    continue
                host = str(entry.get("host") or "").strip()
                # strip scheme if a full uri was supplied instead of host
                for scheme in ("https://", "http://"):
                    if host.startswith(scheme):
                        host = host[len(scheme):].split("/")[0].split(":")[0]
                        break
                secure = entry.get("secure", True)
                secure = secure if isinstance(secure, bool) else str(secure).lower() == "true"
                try:
                    port = int(entry.get("port") or (443 if secure else 80))
                except (TypeError, ValueError):
                    port = 0
                pw_env = str(entry.get("password_env") or "").strip()
                password = os.getenv(pw_env, "").strip() if pw_env else ""
                nodes.append({
                    "host": host,
                    "password_present": bool(password),
                    "password": password,
                    "secure_explicit": secure,
                    "port": port,
                    "port_explicit": bool(entry.get("port")),
                    "node_name": str(entry.get("identifier") or entry.get("node_name") or f"node{i + 1}"),
                    "configured": bool(host and password and port),
                })
            if nodes:
                return nodes
    return [_legacy_node()]


def lavalink_config() -> dict:
    """Primary-node config (first configured node) for backward compatibility."""
    return parse_nodes()[0]


def _stage(name: str, ok: bool, detail: str = "") -> dict:
    return {"name": name, "ok": ok, "detail": detail}


TIMEOUT = 8.0


async def _probe_http(host: str, port: int, secure: bool, password: str, path: str) -> tuple[int, str]:
    """Minimal HTTP/1.1 GET over raw socket; returns (status, body[:2000])."""
    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(host, port, ssl=ssl.create_default_context() if secure else None, server_hostname=host if secure else None),
        timeout=TIMEOUT,
    )
    try:
        req = (
            f"GET {path} HTTP/1.1\r\nHost: {host}\r\nAuthorization: {password}\r\n"
            f"User-Agent: Mozilla/5.0\r\nClient-Name: NyliaDiag/1.0\r\n"
            f"Accept: application/json\r\nConnection: close\r\n\r\n"
        )
        writer.write(req.encode())
        await writer.drain()
        raw = await asyncio.wait_for(reader.read(8192), timeout=TIMEOUT)
        text = raw.decode("utf-8", errors="replace")
        first = text.splitlines()[0] if text else ""
        parts = first.split(" ")
        status = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        body = text.split("\r\n\r\n", 1)[1] if "\r\n\r\n" in text else ""
        return status, body[:2000]
    finally:
        writer.close()


def classify_http_status(status: int) -> str:
    if status == 200:
        return "ok"
    if status in (401, 403):
        return "auth_failure"
    if status == 404:
        return "unsupported_version"
    if status == 429:
        return "rate_limited"
    if 500 <= status < 600:
        return "node_unavailable"
    return "http_error"


async def diagnose() -> dict:
    """Probe every configured node; top-level fields mirror the primary node."""
    nodes = parse_nodes()
    results = []
    for cfg in nodes:
        results.append(await _diagnose_one(cfg))
    primary = results[0] if results else await _diagnose_one(_legacy_node())
    primary = dict(primary)
    primary["nodes"] = [
        {
            "node_name": r["node_name"],
            "host": r["host"],
            "port": r["port"],
            "secure": r["secure"],
            "password_present": r["password_present"],
            "configured": r["configured"],
            "reachable": r["reachable"],
            "authenticated": r["authenticated"],
            "error_category": r["error_category"],
        }
        for r in results
    ]
    return primary


async def _diagnose_one(cfg: dict) -> dict:
    """Run the full probe sequence for one node. Result contains no credentials."""
    started = int(time.time())
    result: dict = {
        "configured": cfg["configured"],
        "node_name": cfg["node_name"],
        "host": cfg["host"] or None,
        "port": cfg["port"] or None,
        "secure": cfg["secure_explicit"],
        "password_present": cfg["password_present"],
        "reachable": False,
        "authenticated": False,
        "version": None,
        "error_category": None,
        "error_detail": None,
        "stages": [],
        "checked_at": started,
    }
    if not cfg["configured"]:
        if not cfg["host"]:
            result["error_category"] = "not_configured"
            result["error_detail"] = "LAVALINK_HOST is not set"
        elif not cfg["password_present"]:
            result["error_category"] = "not_configured"
            result["error_detail"] = "LAVALINK_PASSWORD is not set"
        else:
            result["error_category"] = "invalid_config"
            result["error_detail"] = "LAVALINK_PORT is not numeric"
        result["stages"].append(_stage("config", False, result["error_detail"]))
        return result

    host, port, secure, password = cfg["host"], cfg["port"], cfg["secure_explicit"], cfg["password"]
    result["stages"].append(_stage("config", True, f"{cfg['node_name']} · {host}:{port} · {'TLS' if secure else 'plain'}"))

    # 1) DNS
    try:
        loop = asyncio.get_running_loop()
        infos = await asyncio.wait_for(loop.getaddrinfo(host, port, type=socket.SOCK_STREAM), timeout=TIMEOUT)
        if not infos:
            raise socket.gaierror("no addresses")
        result["stages"].append(_stage("dns", True, infos[0][4][0]))
    except asyncio.TimeoutError:
        result.update(error_category="dns_failure", error_detail="DNS lookup timed out")
        result["stages"].append(_stage("dns", False, "timeout"))
        return result
    except Exception as exc:  # socket.gaierror and friends
        result.update(error_category="dns_failure", error_detail=f"{type(exc).__name__}: {exc}")
        result["stages"].append(_stage("dns", False, str(exc)[:160]))
        return result

    # 2) TCP (+ TLS handshake when secure)
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port, ssl=ssl.create_default_context() if secure else None, server_hostname=host if secure else None),
            timeout=TIMEOUT,
        )
        writer.close()
        result["stages"].append(_stage("tls" if secure else "tcp", True, "handshake ok" if secure else "connected"))
    except asyncio.TimeoutError:
        result.update(error_category="connection_timeout", error_detail=f"TCP connect to {host}:{port} timed out")
        result["stages"].append(_stage("tcp", False, "timeout"))
        return result
    except ssl.SSLError as exc:
        result.update(error_category="tls_failure", error_detail=f"{type(exc).__name__}: {exc}")
        result["stages"].append(_stage("tls", False, str(exc)[:160]))
        return result
    except Exception as exc:
        category = "connection_refused" if "refused" in str(exc).lower() or "111" in str(exc) else "tcp_failure"
        result.update(error_category=category, error_detail=f"{type(exc).__name__}: {exc}")
        result["stages"].append(_stage("tcp", False, str(exc)[:160]))
        return result

    result["reachable"] = True

    # 3) Lavalink HTTP API: /v4/info, then /v4/stats (some public nodes sit
    # behind a proxy whose /v4/info route is broken while stats/ws work),
    # then /version as a last resort.
    last_status, last_body = 0, ""
    for path in ("/v4/info", "/v4/stats", "/version"):
        try:
            status, body = await _probe_http(host, port, secure, password, path)
        except Exception as exc:
            result.update(error_category="node_unavailable", error_detail=f"{type(exc).__name__}: {exc}")
            result["stages"].append(_stage("http", False, str(exc)[:160]))
            return result
        last_status, last_body = status, body
        if status == 200:
            result["authenticated"] = True
            try:
                data = json.loads(body)
                if isinstance(data, dict):
                    result["version"] = str(data.get("version") or data.get("build") or "v4")
            except Exception:
                result["version"] = "v4"
            result["stages"].append(_stage("auth", True, path + " 200"))
            result["error_category"] = None
            return result
        if status in (401, 403):
            break
    category = classify_http_status(last_status)
    result["error_category"] = category
    result["error_detail"] = f"Lavalink HTTP {last_status} on /v4/info, /v4/stats, /version"
    result["stages"].append(_stage("auth", False, f"HTTP {last_status}"))
    return result
