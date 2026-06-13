"""Conversation metadata stored in MySQL.

LangGraph message checkpoints still live in the SQLite checkpoint store.
This module only maintains user -> thread list metadata for the UI.
"""

from datetime import datetime, timezone

from data.mysql_store import MySQLConnection, execute_schema_file, get_connection as get_mysql_connection


_conn: MySQLConnection | None = None


async def init_db() -> None:
    global _conn
    await execute_schema_file()
    _conn = await get_mysql_connection()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _truncate(s: str, n: int = 20) -> str:
    s = s.strip().replace("\n", " ")
    return s if len(s) <= n else s[:n] + "..."


async def create_conversation(user_id: str, thread_id: str, title: str) -> None:
    now = _now()
    await _conn.execute(
        """
        INSERT INTO conversations(thread_id, user_id, title, created_at, updated_at)
        VALUES(?,?,?,?,?)
        ON DUPLICATE KEY UPDATE thread_id = thread_id
        """,
        (thread_id, user_id, _truncate(title), now, now),
    )
    await _conn.commit()


async def list_conversations(user_id: str) -> list[dict]:
    cur = await _conn.execute(
        """
        SELECT thread_id, title, created_at, updated_at
        FROM conversations
        WHERE user_id = ?
        ORDER BY updated_at DESC
        """,
        (user_id,),
    )
    return await cur.fetchall()


async def get_conversation(user_id: str, thread_id: str) -> dict | None:
    cur = await _conn.execute(
        """
        SELECT thread_id, title, created_at, updated_at
        FROM conversations
        WHERE user_id = ? AND thread_id = ?
        """,
        (user_id, thread_id),
    )
    return await cur.fetchone()


async def touch_conversation(user_id: str, thread_id: str) -> None:
    now = _now()
    await _conn.execute(
        "UPDATE conversations SET updated_at = ? WHERE user_id = ? AND thread_id = ?",
        (now, user_id, thread_id),
    )
    await _conn.commit()


async def delete_conversation(user_id: str, thread_id: str) -> bool:
    cur = await _conn.execute(
        "DELETE FROM conversations WHERE user_id = ? AND thread_id = ?",
        (user_id, thread_id),
    )
    await _conn.commit()
    return cur.rowcount > 0
