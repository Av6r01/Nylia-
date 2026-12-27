# ╔══════════════════════════════════════════════════════════════════╗
# ║                                                                  ║
# ║   ░█▀▀░█▀█░█▀▄░█▀▀░█░█   ░█▀▄░█▀▀░█░█░█▀▀                     ║
# ║   ░█░░░█░█░█░█░█▀▀░▄▀▄   ░█░█░█▀▀░▀▄▀░▀▀█                     ║
# ║   ░▀▀▀░▀▀▀░▀▀░░▀▀▀░▀░▀   ░▀▀░░▀▀▀░░▀░░▀▀▀                     ║
# ║                                                                  ║
# ║            © 2026 NYLIA Devs — All Rights Reserved              ║
# ║                                                                  ║
# ║   discord  ──  https://discord.gg/TWtY6JDnVr                      ║
# ║   youtube  ──  https://youtube.com/@NYLIADevs                   ║
# ║   github   ──  https://github.com/RayExo                        ║
# ║                                                                  ║
# ╚══════════════════════════════════════════════════════════════════╝

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import os
import time
import json
import logging
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from utils.config import *


from api.routes import bot, guilds, admin
from api.dependencies import verify_api_key, limiter
from api.db_manager import db_manager

# Configure logging
logger = logging.getLogger("api_request_logs")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(handler)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup: Nothing special needed for now
    yield
    # Shutdown: Close all shared database connections
    await db_manager.close_all()

def create_app() -> FastAPI:
    """
    Initializes the FastAPI application for the CodeX Bot Dashboard.
    The bot instance will be attached to app.state.bot in CodeX.py at runtime.
    """
    app = FastAPI(
        title=f"{BRAND_NAME} Bot API",
        description=f"REST API to manage the {BRAND_NAME} Discord Bot features",
        version="1.0",
        dependencies=[Depends(verify_api_key)],
        lifespan=lifespan
    )

    # Structured Logging Middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        
        log_data = {
            "timestamp": time.strftime('%Y-%m-%d %H:%M:%S'),
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": round(process_time * 1000, 2),
            "client_ip": request.client.host if request.client else "unknown"
        }
        
        logger.info(json.dumps(log_data))

        # Append-only audit trail for successful dashboard mutations.
        # Actor/module/guild are derived from the verified request state and
        # path only — never from client-supplied bodies. Failures here must
        # never break the API response.
        if (
            request.method.upper() not in ("GET", "HEAD", "OPTIONS")
            and request.url.path.startswith("/api/v1/")
            and response.status_code < 400
        ):
            try:
                import re as _re

                import aiosqlite as _aiosqlite

                guild_match = _re.match(r"^/api/v1/guilds/(\d+)(?:/([^/]+))?", request.url.path)
                guild_id = guild_match.group(1) if guild_match else None
                module = guild_match.group(2) if guild_match and guild_match.group(2) else request.url.path.split("/")[3] if len(request.url.path.split("/")) > 3 else "api"
                actor = getattr(request.state, "auth_user_id", None) or getattr(request.state, "auth_type", "server")
                scope = "guild" if guild_id else "global"
                _segments = [s for s in request.url.path.split("/") if s]
                target_id = _segments[-1] if len(_segments) > 4 and _segments[-1] != module else None
                import json as _json

                metadata = _json.dumps({"method": request.method, "path": request.url.path, "status": response.status_code})
                async with _aiosqlite.connect("db/admin_config.db") as adb:
                    await adb.execute(
                        "CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, actor_id TEXT, action TEXT, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, guild_id TEXT, module TEXT, result TEXT, scope TEXT DEFAULT 'guild', target_id TEXT, metadata TEXT)"
                    )
                    async with adb.execute("PRAGMA table_info(audit_log)") as _cur:
                        _cols = {row[1] for row in await _cur.fetchall()}
                    for _col, _ddl in (
                        ("guild_id", "ALTER TABLE audit_log ADD COLUMN guild_id TEXT"),
                        ("module", "ALTER TABLE audit_log ADD COLUMN module TEXT"),
                        ("result", "ALTER TABLE audit_log ADD COLUMN result TEXT"),
                        ("scope", "ALTER TABLE audit_log ADD COLUMN scope TEXT DEFAULT 'guild'"),
                        ("target_id", "ALTER TABLE audit_log ADD COLUMN target_id TEXT"),
                        ("metadata", "ALTER TABLE audit_log ADD COLUMN metadata TEXT"),
                    ):
                        if _col not in _cols:
                            await adb.execute(_ddl)
                    await adb.execute("CREATE INDEX IF NOT EXISTS idx_audit_guild ON audit_log (guild_id, created_at)")
                    await adb.execute(
                        "INSERT INTO audit_log (actor_id, action, detail, guild_id, module, result, scope, target_id, metadata) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (str(actor), f"{request.method} {request.url.path}", f"status={response.status_code}", guild_id, module, "success", scope, target_id, metadata),
                    )
                    await adb.commit()
            except Exception:
                pass
        return response

    # Attach limiter and handler
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)

    # Build allowed origins from env + hardcoded fallbacks
    _extra_origins = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "").split(",")
        if o.strip()
    ]
    _allowed_origins = list(dict.fromkeys([
        "http://localhost:3000",
        "http://localhost:3001",
        "https://localhost:3000",
        "https://your-vercel-url-here.vercel.app",
        *_extra_origins,
    ]))

    # Security: never combine allow_credentials=True with a wildcard origin.
    # Fail fast at startup instead of shipping an unsafe configuration.
    if "*" in _allowed_origins:
        raise ValueError(
            "Invalid CORS configuration: wildcard '*' cannot be used with allow_credentials=True. "
            "Set CORS_ORIGINS to an explicit comma-separated list of dashboard origins."
        )

    # Compress large JSON responses (command registry is ~550KB uncompressed).
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    # Enable CORS for Next.js dashboard
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Security headers on every response
    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response

    # Never leak internal error details (stack traces, paths) to clients.
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled API error on %s %s", request.method, request.url.path)
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error."},
        )

    # Register Routers
    app.include_router(bot.router, prefix="/api/v1/bot", tags=["Bot"])
    app.include_router(guilds.router, prefix="/api/v1/guilds", tags=["Guilds"])
    app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])

    @app.get("/", summary="API Root", description="Returns basic API information and online status.")
    async def root():
        return {
            "status": "online",
            "bot_name": BRAND_NAME,
            "api_version": "1.0"
        }

    @app.get("/health", summary="Health Check", description="Performs a health check for container orchestration and uptime monitoring.")
    async def health():
        return {"status": "ok"}

    return app
