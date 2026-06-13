"""Async MySQL helpers for business data.

The project keeps LangGraph checkpoints on SQLite for now, but stores
product objects and conversation metadata in MySQL on this branch.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import aiomysql

from core.config import settings


_pool: aiomysql.Pool | None = None


class MySQLCursor:
    def __init__(self, cursor: aiomysql.Cursor):
        self._cursor = cursor

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    async def fetchall(self) -> list[dict]:
        rows = await self._cursor.fetchall()
        return list(rows or [])

    async def fetchone(self) -> dict | None:
        return await self._cursor.fetchone()


class MySQLConnection:
    """Small compatibility wrapper for existing aiosqlite-style calls."""

    row_factory: Any = None

    def __init__(self, conn: aiomysql.Connection):
        self._conn = conn

    async def execute(self, sql: str, params: tuple | list = ()) -> MySQLCursor:
        cursor = await self._conn.cursor(aiomysql.DictCursor)
        await cursor.execute(_convert_placeholders(sql), tuple(params or ()))
        return MySQLCursor(cursor)

    async def executescript(self, script: str) -> None:
        for statement in split_sql_script(script):
            await self.execute(statement)

    async def commit(self) -> None:
        await self._conn.commit()

    async def rollback(self) -> None:
        await self._conn.rollback()

    async def close(self) -> None:
        self._conn.close()


def _convert_placeholders(sql: str) -> str:
    return sql.replace("?", "%s")


def split_sql_script(script: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    in_single = False
    in_double = False
    escape = False
    for char in script:
        if escape:
            current.append(char)
            escape = False
            continue
        if char == "\\":
            current.append(char)
            escape = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        if char == ";" and not in_single and not in_double:
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
        else:
            current.append(char)
    tail = "".join(current).strip()
    if tail:
        statements.append(tail)
    return statements


def schema_path() -> Path:
    return Path(__file__).resolve().parents[2] / "mysql_schema.sql"


async def ensure_database() -> None:
    conn = await aiomysql.connect(
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        charset=settings.MYSQL_CHARSET,
        autocommit=False,
    )
    try:
        async with conn.cursor() as cursor:
            await cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.MYSQL_DATABASE}` "
                f"DEFAULT CHARACTER SET {settings.MYSQL_CHARSET} "
                "DEFAULT COLLATE utf8mb4_unicode_ci"
            )
        await conn.commit()
    finally:
        conn.close()


async def init_pool() -> None:
    global _pool
    if _pool is not None:
        return
    await ensure_database()
    _pool = await aiomysql.create_pool(
        host=settings.MYSQL_HOST,
        port=settings.MYSQL_PORT,
        user=settings.MYSQL_USER,
        password=settings.MYSQL_PASSWORD,
        db=settings.MYSQL_DATABASE,
        charset=settings.MYSQL_CHARSET,
        autocommit=False,
        minsize=1,
        maxsize=10,
    )


async def get_connection() -> MySQLConnection:
    if _pool is None:
        await init_pool()
    assert _pool is not None
    conn = await _pool.acquire()
    return MySQLConnection(conn)


async def release_connection(conn: MySQLConnection) -> None:
    if _pool is not None:
        _pool.release(conn._conn)


async def execute_schema_file() -> None:
    conn = await get_connection()
    script = schema_path().read_text(encoding="utf-8")
    try:
        for statement in split_sql_script(script):
            normalized = statement.strip().lower()
            if (
                normalized.startswith("drop database")
                or normalized.startswith("create database")
                or normalized.startswith("use ")
            ):
                continue
            try:
                await conn.execute(statement)
            except Exception as exc:
                message = str(exc).lower()
                if "duplicate key name" in message or "already exists" in message:
                    continue
                raise
        await conn.commit()
    except Exception:
        await conn.rollback()
        raise
    finally:
        await release_connection(conn)
