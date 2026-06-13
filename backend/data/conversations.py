"""
会话元数据存储 - 维护 user_id -> thread_id 的映射 + 标题。
消息本体仍由 LangGraph AsyncSqliteSaver 持有（见 graph/builder.py）。
"""
import os
import aiosqlite
from datetime import datetime, timezone
from core.config import settings


# 放在与 checkpoints.db 同一目录，便于运维与备份
DB_PATH = os.path.join(os.path.dirname(settings.CHECKPOINT_DB), "conversations.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
  thread_id   TEXT PRIMARY KEY,
  user_id     TEXT NOT NULL,
  title       TEXT NOT NULL,
  created_at  TEXT NOT NULL,
  updated_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_conv_user ON conversations(user_id, updated_at DESC);
"""


_conn: aiosqlite.Connection | None = None


async def init_db() -> None:
    """启动时调用：建表 + 打开长连接。"""
    global _conn
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    _conn = await aiosqlite.connect(DB_PATH)
    await _conn.executescript(SCHEMA)
    await _conn.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _truncate(s: str, n: int = 20) -> str:
    s = s.strip().replace("\n", " ")
    return s if len(s) <= n else s[:n] + "..."


async def create_conversation(user_id: str, thread_id: str, title: str) -> None:
    """首次见到 thread_id 时落库；后续重复调用不覆盖标题。"""
    now = _now()
    await _conn.execute(
        "INSERT OR IGNORE INTO conversations(thread_id, user_id, title, created_at, updated_at) "
        "VALUES(?,?,?,?,?)",
        (thread_id, user_id, _truncate(title), now, now),
    )
    await _conn.commit()


async def list_conversations(user_id: str) -> list[dict]:
    cur = await _conn.execute(
        "SELECT thread_id, title, created_at, updated_at FROM conversations "
        "WHERE user_id = ? ORDER BY updated_at DESC",
        (user_id,),
    )
    rows = await cur.fetchall()
    return [
        {"thread_id": r[0], "title": r[1], "created_at": r[2], "updated_at": r[3]}
        for r in rows
    ]


async def get_conversation(user_id: str, thread_id: str) -> dict | None:
    """校验某 thread 是否属于某用户，供详情/删除端点做权限判断。"""
    cur = await _conn.execute(
        "SELECT thread_id, title, created_at, updated_at FROM conversations "
        "WHERE user_id = ? AND thread_id = ?",
        (user_id, thread_id),
    )
    row = await cur.fetchone()
    if not row:
        return None
    return {"thread_id": row[0], "title": row[1], "created_at": row[2], "updated_at": row[3]}


async def touch_conversation(user_id: str, thread_id: str) -> None:
    """已有会话续聊时刷新 updated_at，让列表按最近活动排序。"""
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
