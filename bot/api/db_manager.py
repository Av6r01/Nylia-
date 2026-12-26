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

import aiosqlite
import asyncio
from pathlib import Path
from typing import Dict

BOT_DIR = Path(__file__).resolve().parents[1]

# Bounded connection pool: every open SQLite file uses a file descriptor and
# a worker thread, so the pool must not grow without limit.
MAX_CONNECTIONS = 32

class DatabaseManager:
    """
    A simple manager for persistent SQLite connections to avoid 
    opening/closing files on every API request.
    """
    def __init__(self):
        self._connections: Dict[str, aiosqlite.Connection] = {}
        self._lock = asyncio.Lock()

    async def get_connection(self, db_path: str) -> aiosqlite.Connection:
        """
        Retrieves an existing connection or creates a new one for the given path.
        """
        path = Path(db_path)
        if not path.is_absolute():
            path = BOT_DIR / path
        path.parent.mkdir(parents=True, exist_ok=True)
        connection_key = str(path.resolve())

        if len(self._connections) >= MAX_CONNECTIONS and connection_key not in self._connections:
            raise RuntimeError(
                f"SQLite connection pool limit ({MAX_CONNECTIONS}) exceeded. "
                "Refusing to open additional database connections."
            )

        async with self._lock:
            if connection_key not in self._connections:
                # aiosqlite performs SQLite operations in its own worker thread.
                conn = await aiosqlite.connect(connection_key, check_same_thread=False)
                conn.row_factory = aiosqlite.Row
                # Avoid hard "database is locked" failures when several API
                # requests write to the same file concurrently.
                await conn.execute("PRAGMA busy_timeout = 5000")
                self._connections[connection_key] = conn
            return self._connections[connection_key]

    async def close_all(self):
        """
        Closes all open connections. Called on API shutdown.
        """
        async with self._lock:
            for path, conn in self._connections.items():
                try:
                    await conn.close()
                except:
                    pass
            self._connections.clear()

# Singleton instance
db_manager = DatabaseManager()
