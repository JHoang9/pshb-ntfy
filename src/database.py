import sqlite3
import logging
from pathlib import Path

log = logging.getLogger(__name__)

class Database:
    def __init__(self, database_file: Path):
        self._conn = sqlite3.connect(database_file)
        self._conn.execute("PRAGMA busy_timeout=5000") # in milliseconds
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._cursor = self._conn.cursor()

        self._cursor.execute("""CREATE TABLE IF NOT EXISTS channels(
            	"id"	TEXT NOT NULL UNIQUE,
                "name"  TEXT,
                "expires_at" INTEGER,
                PRIMARY KEY("id")
        )""")

        self._cursor.execute("""CREATE TABLE IF NOT EXISTS hashes(
            filepath TEXT PRIMARY KEY,
            sha256_hash TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

    def add_channel(self, channel_id: str, name: str) -> None:
        """
        Adds given channel_id and given nick name to database of channels
        """
        query = """INSERT OR IGNORE INTO channels(id, name) VALUES (?,?)"""
        self._exec_comm(query, (channel_id,name))
        log.debug(f"Added {name} with channel id: {channel_id}")

    def update_channel(self, channel_id: str, expires_at: str) -> None:
        """
        Updates when the subscription of the channel with given channel_id will expire with given expires_at
        """
        query = """UPDATE channels SET expires_at=? WHERE id=?"""
        self._exec_comm(query, (expires_at, channel_id))
        log.debug(f"Updated {channel_id} to expire at {expires_at}")
        
    def upcoming_expires(self, get_name = False) -> list[tuple[str]] | list[tuple[str, str]]:
        """
        Returns a list of tuple(s) of channel_id and name, if get_name is True, of channels expiring in the next 24 hours
        """
        retrieve_info = "id" if not get_name else "id, name"
        log.debug(f"Returning {retrieve_info} for upcoming expires")
        return self._cursor.execute(f"""SELECT {retrieve_info} FROM channels WHERE expires_at <= datetime('now', '+24 hours') 
                                        ORDER BY expires_at ASC""").fetchall()

    def expires_next(self, count=1, get_name=False) -> tuple[str, str] | list[tuple[str,str]]:
        """
        Returns one or given count of channels that are to expire next
        """
        retrieve_info = "id" if not get_name else "id, name"
        data = self._cursor.execute(f"SELECT {retrieve_info}, expires_at FROM channels ORDER BY expires_at ASC")
        log.debug(f"Returning {count} {retrieve_info} of channels for upcoming expires")
        if count == 1:
            return data.fetchone()[0]
        else:
            return data.fetchmany(count)

    def update_file_hash(self, path: str, in_hash: str) -> None:
        """
        Updates database's hash of given path of file with given in_hash
        """
        self._exec_comm("""INSERT INTO hashes(filepath, sha256_hash, updated_at) VALUES (?,?, datetime('now'))
                           ON CONFLICT (filepath) DO UPDATE SET 
                           sha256_hash=excluded.sha256_hash,
                           updated_at = datetime('now')
                           """, (path, in_hash))
        log.debug(f"Hash of {path} updated to: {in_hash}")

    def check_file_hash(self, path: str) -> str:
        """
        Returns database's stored hash of given path of file
        """
        log.debug(f"Returned hash of {path}")
        hash_str  = self._cursor.execute("SELECT sha256_hash FROM hashes WHERE filepath=?", (path,)).fetchone()
        if hash_str:
            return hash_str[0]
        return ""

    def _exec_comm(self, query, data):
        self._cursor.execute(query,data)
        self._conn.commit()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self._conn.close()