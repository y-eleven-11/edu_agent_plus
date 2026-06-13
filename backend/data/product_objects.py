"""
Product object storage.

This module stores the system's core data objects:
- users
- question sets
- course plans
- homework submissions
- review tasks

Legacy teaching-management objects like classes/students/assignments have been removed.
"""

from __future__ import annotations

import aiosqlite
import hashlib
import json
import os
import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core.config import settings


def _resolve_db_path() -> str:
    checkpoint_path = Path(settings.CHECKPOINT_DB)
    if not checkpoint_path.is_absolute():
        backend_dir = Path(__file__).resolve().parents[1]
        checkpoint_path = backend_dir / checkpoint_path
    return str(checkpoint_path.parent / "product.db")


DB_PATH = _resolve_db_path()

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id            TEXT PRIMARY KEY,
  username      TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  password_salt TEXT NOT NULL,
  role          TEXT NOT NULL DEFAULT 'teacher'
                CHECK (role IN ('admin', 'teacher', 'student')),
  full_name     TEXT NOT NULL DEFAULT '',
  active        INTEGER NOT NULL DEFAULT 1,
  created_by    TEXT,
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_role_active
  ON users(role, active);
CREATE INDEX IF NOT EXISTS idx_users_updated
  ON users(updated_at DESC);

CREATE TABLE IF NOT EXISTS resource_courses (
  id             TEXT PRIMARY KEY,
  owner_user_id  TEXT NOT NULL,
  title          TEXT NOT NULL,
  subject        TEXT NOT NULL DEFAULT 'Python',
  description    TEXT NOT NULL DEFAULT '',
  favorite       INTEGER NOT NULL DEFAULT 0,
  created_at     TEXT NOT NULL,
  updated_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_resource_courses_owner_updated
  ON resource_courses(owner_user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS resource_chapters (
  id             TEXT PRIMARY KEY,
  owner_user_id  TEXT NOT NULL,
  course_id      TEXT NOT NULL,
  title          TEXT NOT NULL,
  description    TEXT NOT NULL DEFAULT '',
  sort_order     INTEGER NOT NULL DEFAULT 0,
  created_at     TEXT NOT NULL,
  updated_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_resource_chapters_course
  ON resource_chapters(owner_user_id, course_id, sort_order, updated_at DESC);

CREATE TABLE IF NOT EXISTS knowledge_points (
  id             TEXT PRIMARY KEY,
  owner_user_id  TEXT NOT NULL,
  course_id      TEXT NOT NULL,
  chapter_id     TEXT,
  title          TEXT NOT NULL,
  description    TEXT NOT NULL DEFAULT '',
  tags_json      TEXT NOT NULL DEFAULT '[]',
  sort_order     INTEGER NOT NULL DEFAULT 0,
  created_at     TEXT NOT NULL,
  updated_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_knowledge_points_course
  ON knowledge_points(owner_user_id, course_id, chapter_id, sort_order, updated_at DESC);

CREATE TABLE IF NOT EXISTS knowledge_documents (
  id                 TEXT PRIMARY KEY,
  owner_user_id      TEXT NOT NULL,
  title              TEXT NOT NULL,
  subject            TEXT NOT NULL DEFAULT 'Python',
  course_id          TEXT,
  chapter_id         TEXT,
  knowledge_point_id TEXT,
  filename           TEXT NOT NULL DEFAULT '',
  content            TEXT NOT NULL DEFAULT '',
  summary            TEXT NOT NULL DEFAULT '',
  favorite           INTEGER NOT NULL DEFAULT 0,
  created_at         TEXT NOT NULL,
  updated_at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_knowledge_documents_owner_updated
  ON knowledge_documents(owner_user_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_knowledge_documents_scope
  ON knowledge_documents(owner_user_id, course_id, chapter_id, knowledge_point_id);

CREATE TABLE IF NOT EXISTS teaching_assignments (
  id                 TEXT PRIMARY KEY,
  owner_user_id      TEXT NOT NULL,
  title              TEXT NOT NULL,
  subject            TEXT NOT NULL DEFAULT 'Python',
  question           TEXT NOT NULL,
  standard_answer    TEXT NOT NULL DEFAULT '',
  knowledge_point_id TEXT,
  due_at             TEXT NOT NULL DEFAULT '',
  status             TEXT NOT NULL DEFAULT 'draft'
                     CHECK (status IN ('draft', 'published', 'grading', 'completed')),
  created_at         TEXT NOT NULL,
  updated_at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_teaching_assignments_owner_updated
  ON teaching_assignments(owner_user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS assignment_submissions (
  id                 TEXT PRIMARY KEY,
  owner_user_id      TEXT NOT NULL,
  assignment_id      TEXT NOT NULL,
  student_name       TEXT NOT NULL,
  student_identifier TEXT NOT NULL DEFAULT '',
  answer             TEXT NOT NULL,
  status             TEXT NOT NULL DEFAULT 'pending'
                     CHECK (status IN ('pending', 'graded', 'review_required', 'reviewed')),
  total_score        INTEGER,
  confidence         REAL,
  feedback           TEXT NOT NULL DEFAULT '',
  rubric_json        TEXT NOT NULL DEFAULT '[]',
  suggestions_json   TEXT NOT NULL DEFAULT '[]',
  review_feedback    TEXT NOT NULL DEFAULT '',
  reviewed_at        TEXT,
  created_at         TEXT NOT NULL,
  updated_at         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_assignment_submissions_assignment
  ON assignment_submissions(owner_user_id, assignment_id, status, updated_at DESC);

CREATE TABLE IF NOT EXISTS class_groups (
  id             TEXT PRIMARY KEY,
  owner_user_id  TEXT NOT NULL,
  name           TEXT NOT NULL,
  subject        TEXT NOT NULL DEFAULT '',
  grade          TEXT NOT NULL DEFAULT '',
  description    TEXT NOT NULL DEFAULT '',
  invite_code    TEXT NOT NULL DEFAULT '',
  active         INTEGER NOT NULL DEFAULT 1,
  created_at     TEXT NOT NULL,
  updated_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_class_groups_owner_updated
  ON class_groups(owner_user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS class_students (
  id                  TEXT PRIMARY KEY,
  owner_user_id       TEXT NOT NULL,
  class_id            TEXT NOT NULL,
  user_id             TEXT NOT NULL,
  student_name        TEXT NOT NULL,
  student_identifier  TEXT NOT NULL DEFAULT '',
  username            TEXT NOT NULL,
  active              INTEGER NOT NULL DEFAULT 1,
  created_at          TEXT NOT NULL,
  updated_at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_class_students_class
  ON class_students(owner_user_id, class_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_class_students_user
  ON class_students(user_id, active);

CREATE TABLE IF NOT EXISTS class_assignment_links (
  id             TEXT PRIMARY KEY,
  owner_user_id  TEXT NOT NULL,
  class_id       TEXT NOT NULL,
  assignment_id  TEXT NOT NULL,
  created_at     TEXT NOT NULL,
  updated_at     TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_class_assignment_unique
  ON class_assignment_links(owner_user_id, class_id, assignment_id);
CREATE INDEX IF NOT EXISTS idx_class_assignment_assignment
  ON class_assignment_links(owner_user_id, assignment_id);

CREATE TABLE IF NOT EXISTS submissions (
  id               TEXT PRIMARY KEY,
  owner_user_id    TEXT NOT NULL,
  title            TEXT NOT NULL DEFAULT '作业批改记录',
  subject          TEXT NOT NULL DEFAULT 'Python',
  question         TEXT NOT NULL DEFAULT '',
  content          TEXT NOT NULL,
  standard_answer  TEXT NOT NULL DEFAULT '',
  submitted_at     TEXT,
  status           TEXT NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'graded', 'review_required', 'reviewed')),
  total_score      INTEGER,
  confidence       REAL,
  feedback         TEXT NOT NULL DEFAULT '',
  rubric_json      TEXT NOT NULL DEFAULT '[]',
  suggestions_json TEXT NOT NULL DEFAULT '[]',
  favorite         INTEGER NOT NULL DEFAULT 0,
  thread_id        TEXT,
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_submissions_owner_status
  ON submissions(owner_user_id, status, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_submissions_thread
  ON submissions(thread_id);

CREATE TABLE IF NOT EXISTS question_sets (
  id               TEXT PRIMARY KEY,
  owner_user_id    TEXT NOT NULL,
  title            TEXT NOT NULL,
  subject          TEXT NOT NULL DEFAULT 'Python',
  topic            TEXT NOT NULL DEFAULT '',
  difficulty       TEXT NOT NULL DEFAULT 'medium'
                   CHECK (difficulty IN ('easy', 'medium', 'hard')),
  question_type    TEXT NOT NULL DEFAULT 'choice',
  question_count   INTEGER NOT NULL DEFAULT 0,
  questions_json   TEXT NOT NULL DEFAULT '[]',
  favorite         INTEGER NOT NULL DEFAULT 0,
  knowledge_point_id TEXT,
  source_thread_id TEXT,
  created_at       TEXT NOT NULL,
  updated_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_question_sets_owner_updated
  ON question_sets(owner_user_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_question_sets_subject_topic
  ON question_sets(owner_user_id, subject, topic);

CREATE TABLE IF NOT EXISTS course_plans (
  id                TEXT PRIMARY KEY,
  owner_user_id     TEXT NOT NULL,
  title             TEXT NOT NULL,
  subject           TEXT NOT NULL DEFAULT 'Python',
  topic             TEXT NOT NULL DEFAULT '',
  target_audience   TEXT NOT NULL DEFAULT '',
  duration          TEXT NOT NULL DEFAULT '',
  objectives_json   TEXT NOT NULL DEFAULT '[]',
  outline_json      TEXT NOT NULL DEFAULT '[]',
  materials_json    TEXT NOT NULL DEFAULT '[]',
  assessment        TEXT NOT NULL DEFAULT '',
  notes             TEXT NOT NULL DEFAULT '',
  content           TEXT NOT NULL DEFAULT '',
  favorite          INTEGER NOT NULL DEFAULT 0,
  knowledge_point_id TEXT,
  source_thread_id  TEXT,
  document_filename TEXT NOT NULL DEFAULT '',
  created_at        TEXT NOT NULL,
  updated_at        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_course_plans_owner_updated
  ON course_plans(owner_user_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_course_plans_subject_topic
  ON course_plans(owner_user_id, subject, topic);

CREATE TABLE IF NOT EXISTS review_tasks (
  id             TEXT PRIMARY KEY,
  owner_user_id  TEXT NOT NULL,
  object_type    TEXT NOT NULL
                 CHECK (object_type IN ('submission', 'exam', 'course_plan', 'question_set')),
  object_id      TEXT NOT NULL,
  thread_id      TEXT,
  reason         TEXT NOT NULL DEFAULT '',
  status         TEXT NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'approved', 'modified', 'rejected')),
  score_before   INTEGER,
  score_after    INTEGER,
  feedback       TEXT NOT NULL DEFAULT '',
  created_at     TEXT NOT NULL,
  reviewed_at    TEXT,
  updated_at     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_review_tasks_owner_status
  ON review_tasks(owner_user_id, status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_review_tasks_object
  ON review_tasks(object_type, object_id);
CREATE INDEX IF NOT EXISTS idx_review_tasks_thread
  ON review_tasks(thread_id);
"""

DROP_OLD_TABLES = """
DROP TABLE IF EXISTS assignments;
DROP TABLE IF EXISTS classes;
DROP TABLE IF EXISTS students;
"""


_conn: aiosqlite.Connection | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _to_json(value) -> str:
    return json.dumps(value if value is not None else [], ensure_ascii=False)


def _hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    )
    return salt, digest.hex()


def _verify_password(password: str, salt: str, password_hash: str) -> bool:
    _, digest = _hash_password(password, salt)
    return secrets.compare_digest(digest, password_hash)


async def get_connection() -> aiosqlite.Connection:
    """Get the shared SQLite connection."""
    global _conn
    if _conn is None:
        await init_db()
    return _conn


async def _fetch_all(sql: str, params: tuple = ()) -> list[dict]:
    conn = await get_connection()
    conn.row_factory = aiosqlite.Row
    cur = await conn.execute(sql, params)
    rows = await cur.fetchall()
    return [dict(row) for row in rows]


async def init_db() -> None:
    """Initialize the product database."""
    global _conn
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    _conn = await aiosqlite.connect(DB_PATH)
    await _conn.executescript(DROP_OLD_TABLES)
    await _migrate_legacy_submissions(_conn)
    await _migrate_users_for_student_role(_conn)
    await _conn.executescript(SCHEMA)
    await _ensure_product_columns(_conn)
    await _seed_default_admin()
    await _conn.commit()


async def _column_exists(conn: aiosqlite.Connection, table: str, column: str) -> bool:
    conn.row_factory = aiosqlite.Row
    cur = await conn.execute(f"PRAGMA table_info({table})")
    rows = await cur.fetchall()
    return any(row["name"] == column for row in rows)


async def _ensure_column(
    conn: aiosqlite.Connection,
    table: str,
    column: str,
    definition: str,
) -> None:
    if not await _column_exists(conn, table, column):
        await conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


async def _ensure_product_columns(conn: aiosqlite.Connection) -> None:
    """Add lightweight columns needed by the resource-management UI."""
    await _ensure_column(conn, "submissions", "title", "TEXT NOT NULL DEFAULT '作业批改记录'")
    await _ensure_column(conn, "submissions", "subject", "TEXT NOT NULL DEFAULT 'Python'")
    await _ensure_column(conn, "submissions", "question", "TEXT NOT NULL DEFAULT ''")
    await _ensure_column(conn, "submissions", "standard_answer", "TEXT NOT NULL DEFAULT ''")
    await _ensure_column(conn, "submissions", "favorite", "INTEGER NOT NULL DEFAULT 0")
    await _ensure_column(conn, "question_sets", "favorite", "INTEGER NOT NULL DEFAULT 0")
    await _ensure_column(conn, "question_sets", "knowledge_point_id", "TEXT")
    await _ensure_column(conn, "course_plans", "favorite", "INTEGER NOT NULL DEFAULT 0")
    await _ensure_column(conn, "course_plans", "knowledge_point_id", "TEXT")
    await _ensure_column(conn, "assignment_submissions", "student_user_id", "TEXT")
    await _ensure_column(conn, "assignment_submissions", "class_id", "TEXT")


async def _migrate_users_for_student_role(conn: aiosqlite.Connection) -> None:
    """Rebuild users when an old CHECK constraint only allows admin/teacher."""
    conn.row_factory = aiosqlite.Row
    cur = await conn.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'users'")
    row = await cur.fetchone()
    if not row or "'student'" in (row["sql"] or ""):
        return

    await conn.executescript(
        """
        ALTER TABLE users RENAME TO users_legacy_role;

        CREATE TABLE users (
          id            TEXT PRIMARY KEY,
          username      TEXT NOT NULL UNIQUE,
          password_hash TEXT NOT NULL,
          password_salt TEXT NOT NULL,
          role          TEXT NOT NULL DEFAULT 'teacher'
                        CHECK (role IN ('admin', 'teacher', 'student')),
          full_name     TEXT NOT NULL DEFAULT '',
          active        INTEGER NOT NULL DEFAULT 1,
          created_by    TEXT,
          created_at    TEXT NOT NULL,
          updated_at    TEXT NOT NULL
        );

        INSERT INTO users(
          id, username, password_hash, password_salt, role, full_name,
          active, created_by, created_at, updated_at
        )
        SELECT
          id, username, password_hash, password_salt, role, full_name,
          active, created_by, created_at, updated_at
        FROM users_legacy_role;

        DROP TABLE users_legacy_role;

        CREATE INDEX IF NOT EXISTS idx_users_role_active
          ON users(role, active);
        CREATE INDEX IF NOT EXISTS idx_users_updated
          ON users(updated_at DESC);
        """
    )


async def _migrate_legacy_submissions(conn: aiosqlite.Connection) -> None:
    """Rebuild submissions when an old schema still references removed tables."""
    conn.row_factory = aiosqlite.Row
    table = await conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'submissions'"
    )
    exists = await table.fetchone()
    if not exists:
        return

    foreign_keys = await conn.execute("PRAGMA foreign_key_list(submissions)")
    fk_rows = await foreign_keys.fetchall()
    references_removed_tables = any(
        row["table"] in {"students", "assignments"} for row in fk_rows
    )
    if not references_removed_tables:
        return

    await conn.executescript(
        """
        ALTER TABLE submissions RENAME TO submissions_legacy;

        CREATE TABLE submissions (
          id               TEXT PRIMARY KEY,
          owner_user_id    TEXT NOT NULL,
          content          TEXT NOT NULL,
          submitted_at     TEXT,
          status           TEXT NOT NULL DEFAULT 'pending'
                           CHECK (status IN ('pending', 'graded', 'review_required', 'reviewed')),
          total_score      INTEGER,
          confidence       REAL,
          feedback         TEXT NOT NULL DEFAULT '',
          rubric_json      TEXT NOT NULL DEFAULT '[]',
          suggestions_json TEXT NOT NULL DEFAULT '[]',
          thread_id        TEXT,
          created_at       TEXT NOT NULL,
          updated_at       TEXT NOT NULL
        );

        INSERT INTO submissions(
          id, owner_user_id, content, submitted_at, status, total_score,
          confidence, feedback, rubric_json, suggestions_json, thread_id,
          created_at, updated_at
        )
        SELECT
          id, owner_user_id, content, submitted_at, status, total_score,
          confidence, feedback, rubric_json, suggestions_json, thread_id,
          created_at, updated_at
        FROM submissions_legacy;

        DROP TABLE submissions_legacy;

        CREATE INDEX IF NOT EXISTS idx_submissions_owner_status
          ON submissions(owner_user_id, status, updated_at DESC);
        CREATE INDEX IF NOT EXISTS idx_submissions_thread
          ON submissions(thread_id);
        """
    )


async def _seed_default_admin() -> None:
    existing = await _fetch_all("SELECT id FROM users WHERE username = 'admin' LIMIT 1")
    if existing:
        return
    await create_user(
        username="admin",
        password="admin123",
        role="admin",
        full_name="超级管理员",
        active=True,
        created_by=None,
        force_id="00000000-0000-0000-0000-000000000001",
    )


async def create_user(
    *,
    username: str,
    password: str,
    role: str = "teacher",
    full_name: str = "",
    active: bool = True,
    created_by: str | None = None,
    force_id: str | None = None,
) -> str:
    conn = await get_connection()
    now = _now()
    user_id = force_id or str(uuid.uuid4())
    salt, password_hash = _hash_password(password)
    await conn.execute(
        """
        INSERT INTO users(
          id, username, password_hash, password_salt, role, full_name,
          active, created_by, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (
            user_id,
            username,
            password_hash,
            salt,
            role,
            full_name,
            1 if active else 0,
            created_by,
            now,
            now,
        ),
    )
    await conn.commit()
    return user_id


async def get_user_by_id(user_id: str) -> dict | None:
    rows = await _fetch_all("SELECT * FROM users WHERE id = ? LIMIT 1", (user_id,))
    return rows[0] if rows else None


async def get_user_by_username(username: str) -> dict | None:
    rows = await _fetch_all("SELECT * FROM users WHERE username = ? LIMIT 1", (username,))
    return rows[0] if rows else None


async def verify_user_credentials(username: str, password: str) -> dict | None:
    user = await get_user_by_username(username)
    if not user or not user.get("active"):
        return None
    if not _verify_password(password, user["password_salt"], user["password_hash"]):
        return None
    return user


async def list_users(*, role: str | None = None, active: int | None = None, limit: int = 100) -> list[dict]:
    where = []
    params: list = []
    if role:
        where.append("role = ?")
        params.append(role)
    if active is not None:
        where.append("active = ?")
        params.append(1 if active else 0)

    sql = """
        SELECT id, username, role, full_name, active, created_by, created_at, updated_at
        FROM users
    """
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY updated_at DESC LIMIT ?"
    params.append(limit)
    return await _fetch_all(sql, tuple(params))


async def update_user(
    user_id: str,
    *,
    username: str | None = None,
    password: str | None = None,
    role: str | None = None,
    full_name: str | None = None,
    active: bool | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    if username is not None:
        fields.append("username = ?")
        params.append(username)
    if password is not None:
        salt, password_hash = _hash_password(password)
        fields.append("password_salt = ?")
        params.append(salt)
        fields.append("password_hash = ?")
        params.append(password_hash)
    if role is not None:
        fields.append("role = ?")
        params.append(role)
    if full_name is not None:
        fields.append("full_name = ?")
        params.append(full_name)
    if active is not None:
        fields.append("active = ?")
        params.append(1 if active else 0)
    fields.append("updated_at = ?")
    params.append(now)
    params.append(user_id)
    await conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE id = ?", tuple(params))
    await conn.commit()
    return await get_user_by_id(user_id)


async def deactivate_user(user_id: str) -> None:
    conn = await get_connection()
    now = _now()
    await conn.execute(
        "UPDATE users SET active = 0, updated_at = ? WHERE id = ?",
        (now, user_id),
    )
    await conn.commit()


async def create_resource_course(
    *,
    owner_user_id: str,
    title: str,
    subject: str = "Python",
    description: str = "",
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("course")
    await conn.execute(
        """
        INSERT INTO resource_courses(
          id, owner_user_id, title, subject, description, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, title, subject, description, now, now),
    )
    await conn.commit()
    return item_id


async def list_resource_courses(
    owner_user_id: str,
    *,
    keyword: str | None = None,
    subject: str | None = None,
    favorite: int | None = None,
    limit: int = 100,
) -> list[dict]:
    where = ["owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(where, params, ["title", "subject", "description"], keyword)
    if subject:
        where.append("subject = ?")
        params.append(subject)
    if favorite is not None:
        where.append("favorite = ?")
        params.append(1 if favorite else 0)
    params.append(limit)
    return await _fetch_all(
        f"""
        SELECT * FROM resource_courses
        WHERE {' AND '.join(where)}
        ORDER BY updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )


async def get_resource_course(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        "SELECT * FROM resource_courses WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    return rows[0] if rows else None


async def update_resource_course(
    owner_user_id: str,
    item_id: str,
    *,
    title: str | None = None,
    subject: str | None = None,
    description: str | None = None,
    favorite: bool | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (("title", title), ("subject", subject), ("description", description)):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if favorite is not None:
        fields.append("favorite = ?")
        params.append(1 if favorite else 0)
    if not fields:
        return await get_resource_course(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE resource_courses SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_resource_course(owner_user_id, item_id)


async def delete_resource_course(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    await conn.execute(
        "DELETE FROM knowledge_documents WHERE owner_user_id = ? AND course_id = ?",
        (owner_user_id, item_id),
    )
    await conn.execute(
        "DELETE FROM knowledge_points WHERE owner_user_id = ? AND course_id = ?",
        (owner_user_id, item_id),
    )
    await conn.execute(
        "DELETE FROM resource_chapters WHERE owner_user_id = ? AND course_id = ?",
        (owner_user_id, item_id),
    )
    cur = await conn.execute(
        "DELETE FROM resource_courses WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def create_resource_chapter(
    *,
    owner_user_id: str,
    course_id: str,
    title: str,
    description: str = "",
    sort_order: int = 0,
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("chapter")
    await conn.execute(
        """
        INSERT INTO resource_chapters(
          id, owner_user_id, course_id, title, description, sort_order, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, course_id, title, description, sort_order, now, now),
    )
    await conn.commit()
    return item_id


async def list_resource_chapters(
    owner_user_id: str,
    *,
    course_id: str | None = None,
    keyword: str | None = None,
    limit: int = 200,
) -> list[dict]:
    where = ["owner_user_id = ?"]
    params: list = [owner_user_id]
    if course_id:
        where.append("course_id = ?")
        params.append(course_id)
    _append_like_filter(where, params, ["title", "description"], keyword)
    params.append(limit)
    return await _fetch_all(
        f"""
        SELECT * FROM resource_chapters
        WHERE {' AND '.join(where)}
        ORDER BY sort_order ASC, updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )


async def get_resource_chapter(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        "SELECT * FROM resource_chapters WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    return rows[0] if rows else None


async def update_resource_chapter(
    owner_user_id: str,
    item_id: str,
    *,
    course_id: str | None = None,
    title: str | None = None,
    description: str | None = None,
    sort_order: int | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("course_id", course_id),
        ("title", title),
        ("description", description),
        ("sort_order", sort_order),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if not fields:
        return await get_resource_chapter(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE resource_chapters SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_resource_chapter(owner_user_id, item_id)


async def delete_resource_chapter(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    await conn.execute(
        "UPDATE knowledge_points SET chapter_id = NULL WHERE owner_user_id = ? AND chapter_id = ?",
        (owner_user_id, item_id),
    )
    await conn.execute(
        "UPDATE knowledge_documents SET chapter_id = NULL WHERE owner_user_id = ? AND chapter_id = ?",
        (owner_user_id, item_id),
    )
    cur = await conn.execute(
        "DELETE FROM resource_chapters WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def create_knowledge_point(
    *,
    owner_user_id: str,
    course_id: str,
    chapter_id: str | None = None,
    title: str,
    description: str = "",
    tags: list[str] | None = None,
    sort_order: int = 0,
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("kp")
    await conn.execute(
        """
        INSERT INTO knowledge_points(
          id, owner_user_id, course_id, chapter_id, title, description,
          tags_json, sort_order, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, course_id, chapter_id, title, description, _to_json(tags or []), sort_order, now, now),
    )
    await conn.commit()
    return item_id


async def list_knowledge_points(
    owner_user_id: str,
    *,
    course_id: str | None = None,
    chapter_id: str | None = None,
    keyword: str | None = None,
    limit: int = 300,
) -> list[dict]:
    where = ["kp.owner_user_id = ?"]
    params: list = [owner_user_id]
    if course_id:
        where.append("kp.course_id = ?")
        params.append(course_id)
    if chapter_id:
        where.append("kp.chapter_id = ?")
        params.append(chapter_id)
    _append_like_filter(where, params, ["kp.title", "kp.description", "rc.title", "ch.title"], keyword)
    params.append(limit)
    rows = await _fetch_all(
        f"""
        SELECT kp.*, rc.title AS course_title, ch.title AS chapter_title
        FROM knowledge_points kp
        LEFT JOIN resource_courses rc ON rc.id = kp.course_id
        LEFT JOIN resource_chapters ch ON ch.id = kp.chapter_id
        WHERE {' AND '.join(where)}
        ORDER BY kp.sort_order ASC, kp.updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )
    for row in rows:
        row["tags"] = json.loads(row.pop("tags_json") or "[]")
    return rows


async def get_knowledge_point(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        """
        SELECT kp.*, rc.title AS course_title, ch.title AS chapter_title
        FROM knowledge_points kp
        LEFT JOIN resource_courses rc ON rc.id = kp.course_id
        LEFT JOIN resource_chapters ch ON ch.id = kp.chapter_id
        WHERE kp.owner_user_id = ? AND kp.id = ?
        """,
        (owner_user_id, item_id),
    )
    if not rows:
        return None
    row = rows[0]
    row["tags"] = json.loads(row.pop("tags_json") or "[]")
    return row


async def update_knowledge_point(
    owner_user_id: str,
    item_id: str,
    *,
    course_id: str | None = None,
    chapter_id: str | None = None,
    title: str | None = None,
    description: str | None = None,
    tags: list[str] | None = None,
    sort_order: int | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("course_id", course_id),
        ("chapter_id", chapter_id),
        ("title", title),
        ("description", description),
        ("sort_order", sort_order),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if tags is not None:
        fields.append("tags_json = ?")
        params.append(_to_json(tags))
    if not fields:
        return await get_knowledge_point(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE knowledge_points SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_knowledge_point(owner_user_id, item_id)


async def delete_knowledge_point(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    await conn.execute(
        "UPDATE question_sets SET knowledge_point_id = NULL WHERE owner_user_id = ? AND knowledge_point_id = ?",
        (owner_user_id, item_id),
    )
    await conn.execute(
        "UPDATE course_plans SET knowledge_point_id = NULL WHERE owner_user_id = ? AND knowledge_point_id = ?",
        (owner_user_id, item_id),
    )
    await conn.execute(
        "UPDATE knowledge_documents SET knowledge_point_id = NULL WHERE owner_user_id = ? AND knowledge_point_id = ?",
        (owner_user_id, item_id),
    )
    cur = await conn.execute(
        "DELETE FROM knowledge_points WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def save_knowledge_document(
    *,
    owner_user_id: str,
    title: str,
    subject: str = "Python",
    course_id: str | None = None,
    chapter_id: str | None = None,
    knowledge_point_id: str | None = None,
    filename: str = "",
    content: str = "",
    summary: str = "",
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("kdoc")
    await conn.execute(
        """
        INSERT INTO knowledge_documents(
          id, owner_user_id, title, subject, course_id, chapter_id, knowledge_point_id,
          filename, content, summary, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, title, subject, course_id, chapter_id, knowledge_point_id, filename, content, summary, now, now),
    )
    await conn.commit()
    return item_id


async def list_knowledge_documents(
    owner_user_id: str,
    *,
    keyword: str | None = None,
    subject: str | None = None,
    course_id: str | None = None,
    chapter_id: str | None = None,
    knowledge_point_id: str | None = None,
    favorite: int | None = None,
    limit: int = 100,
) -> list[dict]:
    where = ["kd.owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(where, params, ["kd.title", "kd.subject", "kd.filename", "kd.summary", "kd.content"], keyword)
    for field, value in (
        ("kd.subject", subject),
        ("kd.course_id", course_id),
        ("kd.chapter_id", chapter_id),
        ("kd.knowledge_point_id", knowledge_point_id),
    ):
        if value:
            where.append(f"{field} = ?")
            params.append(value)
    if favorite is not None:
        where.append("kd.favorite = ?")
        params.append(1 if favorite else 0)
    params.append(limit)
    return await _fetch_all(
        f"""
        SELECT kd.id, kd.title, kd.subject, kd.course_id, kd.chapter_id,
               kd.knowledge_point_id, kd.filename, kd.summary, kd.favorite,
               kd.created_at, kd.updated_at,
               rc.title AS course_title, ch.title AS chapter_title, kp.title AS knowledge_point_title
        FROM knowledge_documents kd
        LEFT JOIN resource_courses rc ON rc.id = kd.course_id
        LEFT JOIN resource_chapters ch ON ch.id = kd.chapter_id
        LEFT JOIN knowledge_points kp ON kp.id = kd.knowledge_point_id
        WHERE {' AND '.join(where)}
        ORDER BY kd.updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )


async def get_knowledge_document(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        "SELECT * FROM knowledge_documents WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    return rows[0] if rows else None


async def update_knowledge_document(
    owner_user_id: str,
    item_id: str,
    *,
    title: str | None = None,
    subject: str | None = None,
    course_id: str | None = None,
    chapter_id: str | None = None,
    knowledge_point_id: str | None = None,
    filename: str | None = None,
    content: str | None = None,
    summary: str | None = None,
    favorite: bool | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("title", title),
        ("subject", subject),
        ("course_id", course_id),
        ("chapter_id", chapter_id),
        ("knowledge_point_id", knowledge_point_id),
        ("filename", filename),
        ("content", content),
        ("summary", summary),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if favorite is not None:
        fields.append("favorite = ?")
        params.append(1 if favorite else 0)
    if not fields:
        return await get_knowledge_document(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE knowledge_documents SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_knowledge_document(owner_user_id, item_id)


async def delete_knowledge_document(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    cur = await conn.execute(
        "DELETE FROM knowledge_documents WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def get_knowledge_context(owner_user_id: str, knowledge_point_id: str | None = None, course_id: str | None = None) -> str:
    where = ["owner_user_id = ?"]
    params: list = [owner_user_id]
    if knowledge_point_id:
        where.append("knowledge_point_id = ?")
        params.append(knowledge_point_id)
    elif course_id:
        where.append("course_id = ?")
        params.append(course_id)
    rows = await _fetch_all(
        f"""
        SELECT title, summary, content FROM knowledge_documents
        WHERE {' AND '.join(where)}
        ORDER BY updated_at DESC
        LIMIT 5
        """,
        tuple(params),
    )
    parts = []
    for row in rows:
        text = row.get("summary") or row.get("content") or ""
        parts.append(f"【{row.get('title')}】\n{text[:2000]}")
    return "\n\n".join(parts)


async def create_teaching_assignment(
    *,
    owner_user_id: str,
    title: str,
    subject: str,
    question: str,
    standard_answer: str = "",
    knowledge_point_id: str | None = None,
    due_at: str = "",
    status: str = "draft",
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("assign")
    await conn.execute(
        """
        INSERT INTO teaching_assignments(
          id, owner_user_id, title, subject, question, standard_answer,
          knowledge_point_id, due_at, status, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, title, subject, question, standard_answer, knowledge_point_id, due_at, status, now, now),
    )
    await conn.commit()
    return item_id


async def list_teaching_assignments(
    owner_user_id: str,
    *,
    keyword: str | None = None,
    status: str | None = None,
    knowledge_point_id: str | None = None,
    limit: int = 100,
) -> list[dict]:
    where = ["ta.owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(where, params, ["ta.title", "ta.subject", "ta.question"], keyword)
    if status:
        where.append("ta.status = ?")
        params.append(status)
    if knowledge_point_id:
        where.append("ta.knowledge_point_id = ?")
        params.append(knowledge_point_id)
    params.append(limit)
    rows = await _fetch_all(
        f"""
        SELECT ta.*, kp.title AS knowledge_point_title,
               COUNT(s.id) AS submission_count,
               SUM(CASE WHEN s.status IN ('graded', 'review_required', 'reviewed') THEN 1 ELSE 0 END) AS graded_count,
               AVG(CASE WHEN s.total_score IS NOT NULL THEN s.total_score END) AS average_score
        FROM teaching_assignments ta
        LEFT JOIN knowledge_points kp ON kp.id = ta.knowledge_point_id
        LEFT JOIN assignment_submissions s ON s.assignment_id = ta.id AND s.owner_user_id = ta.owner_user_id
        WHERE {' AND '.join(where)}
        GROUP BY ta.id
        ORDER BY ta.updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )
    for row in rows:
        row["submission_count"] = row.get("submission_count") or 0
        row["graded_count"] = row.get("graded_count") or 0
        row["average_score"] = round(row["average_score"], 1) if row.get("average_score") is not None else None
    return rows


async def get_teaching_assignment(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        """
        SELECT ta.*, kp.title AS knowledge_point_title
        FROM teaching_assignments ta
        LEFT JOIN knowledge_points kp ON kp.id = ta.knowledge_point_id
        WHERE ta.owner_user_id = ? AND ta.id = ?
        """,
        (owner_user_id, item_id),
    )
    return rows[0] if rows else None


async def update_teaching_assignment(
    owner_user_id: str,
    item_id: str,
    *,
    title: str | None = None,
    subject: str | None = None,
    question: str | None = None,
    standard_answer: str | None = None,
    knowledge_point_id: str | None = None,
    due_at: str | None = None,
    status: str | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("title", title),
        ("subject", subject),
        ("question", question),
        ("standard_answer", standard_answer),
        ("knowledge_point_id", knowledge_point_id),
        ("due_at", due_at),
        ("status", status),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if not fields:
        return await get_teaching_assignment(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE teaching_assignments SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_teaching_assignment(owner_user_id, item_id)


async def delete_teaching_assignment(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    await conn.execute(
        "DELETE FROM assignment_submissions WHERE owner_user_id = ? AND assignment_id = ?",
        (owner_user_id, item_id),
    )
    cur = await conn.execute(
        "DELETE FROM teaching_assignments WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def import_assignment_submissions(
    *,
    owner_user_id: str,
    assignment_id: str,
    items: list[dict],
) -> list[dict]:
    conn = await get_connection()
    now = _now()
    saved = []
    for item in items:
        item_id = _new_id("asub")
        student_name = str(item.get("student_name") or item.get("name") or "").strip()
        answer = str(item.get("answer") or item.get("student_answer") or "").strip()
        if not student_name or not answer:
            continue
        student_identifier = str(item.get("student_identifier") or item.get("student_id") or "").strip()
        await conn.execute(
            """
            INSERT INTO assignment_submissions(
              id, owner_user_id, assignment_id, student_name, student_identifier,
              answer, status, created_at, updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (item_id, owner_user_id, assignment_id, student_name, student_identifier, answer, "pending", now, now),
        )
        saved.append({"id": item_id, "student_name": student_name, "student_identifier": student_identifier, "answer": answer, "status": "pending"})
    await conn.commit()
    return saved


async def list_assignment_submissions(
    owner_user_id: str,
    assignment_id: str,
    *,
    status: str | None = None,
    keyword: str | None = None,
    limit: int = 500,
) -> list[dict]:
    where = ["owner_user_id = ?", "assignment_id = ?"]
    params: list = [owner_user_id, assignment_id]
    if status:
        where.append("status = ?")
        params.append(status)
    _append_like_filter(where, params, ["student_name", "student_identifier", "answer", "feedback"], keyword)
    params.append(limit)
    rows = await _fetch_all(
        f"""
        SELECT * FROM assignment_submissions
        WHERE {' AND '.join(where)}
        ORDER BY updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )
    for row in rows:
        row["rubric_items"] = json.loads(row.pop("rubric_json") or "[]")
        row["suggestions"] = json.loads(row.pop("suggestions_json") or "[]")
    return rows


async def get_assignment_submission(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        "SELECT * FROM assignment_submissions WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    if not rows:
        return None
    row = rows[0]
    row["rubric_items"] = json.loads(row.pop("rubric_json") or "[]")
    row["suggestions"] = json.loads(row.pop("suggestions_json") or "[]")
    return row


async def update_assignment_submission_grade(
    owner_user_id: str,
    item_id: str,
    *,
    status: str | None = None,
    total_score: int | None = None,
    confidence: float | None = None,
    feedback: str | None = None,
    rubric_items: list[dict] | None = None,
    suggestions: list[str] | None = None,
    review_feedback: str | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("status", status),
        ("total_score", total_score),
        ("confidence", confidence),
        ("feedback", feedback),
        ("review_feedback", review_feedback),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if rubric_items is not None:
        fields.append("rubric_json = ?")
        params.append(_to_json(rubric_items))
    if suggestions is not None:
        fields.append("suggestions_json = ?")
        params.append(_to_json(suggestions))
    if status == "reviewed":
        fields.append("reviewed_at = ?")
        params.append(now)
    if not fields:
        return await get_assignment_submission(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE assignment_submissions SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_assignment_submission(owner_user_id, item_id)


async def get_assignment_statistics(owner_user_id: str, assignment_id: str) -> dict:
    rows = await _fetch_all(
        """
        SELECT status, total_score, confidence, feedback, suggestions_json
        FROM assignment_submissions
        WHERE owner_user_id = ? AND assignment_id = ?
        """,
        (owner_user_id, assignment_id),
    )
    total = len(rows)
    graded = [r for r in rows if r.get("total_score") is not None]
    scores = [float(r["total_score"]) for r in graded]
    review_required = len([r for r in rows if r.get("status") == "review_required"])
    passed = len([s for s in scores if s >= 60])
    buckets = {"0-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0}
    for score in scores:
        if score < 60:
            buckets["0-59"] += 1
        elif score < 70:
            buckets["60-69"] += 1
        elif score < 80:
            buckets["70-79"] += 1
        elif score < 90:
            buckets["80-89"] += 1
        else:
            buckets["90-100"] += 1
    suggestions: dict[str, int] = {}
    for row in graded:
        for item in json.loads(row.get("suggestions_json") or "[]"):
            key = str(item).strip()
            if key:
                suggestions[key] = suggestions.get(key, 0) + 1
    weak_points = sorted(suggestions.items(), key=lambda x: x[1], reverse=True)[:5]
    return {
        "total": total,
        "graded": len(graded),
        "pending": total - len(graded),
        "review_required": review_required,
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
        "max_score": max(scores) if scores else None,
        "min_score": min(scores) if scores else None,
        "pass_rate": round(passed / len(scores), 3) if scores else None,
        "score_buckets": buckets,
        "weak_points": [{"text": text, "count": count} for text, count in weak_points],
    }


async def create_class_group(
    *,
    owner_user_id: str,
    name: str,
    subject: str = "",
    grade: str = "",
    description: str = "",
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("class")
    invite_code = secrets.token_hex(3).upper()
    await conn.execute(
        """
        INSERT INTO class_groups(
          id, owner_user_id, name, subject, grade, description,
          invite_code, active, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, name, subject, grade, description, invite_code, 1, now, now),
    )
    await conn.commit()
    return item_id


async def list_class_groups(owner_user_id: str, *, keyword: str | None = None, active: int | None = None) -> list[dict]:
    where = ["cg.owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(where, params, ["cg.name", "cg.subject", "cg.grade", "cg.description"], keyword)
    if active is not None:
        where.append("cg.active = ?")
        params.append(1 if active else 0)
    rows = await _fetch_all(
        f"""
        SELECT cg.*,
               COUNT(DISTINCT cs.id) AS student_count,
               COUNT(DISTINCT cal.assignment_id) AS assignment_count
        FROM class_groups cg
        LEFT JOIN class_students cs ON cs.class_id = cg.id AND cs.owner_user_id = cg.owner_user_id AND cs.active = 1
        LEFT JOIN class_assignment_links cal ON cal.class_id = cg.id AND cal.owner_user_id = cg.owner_user_id
        WHERE {' AND '.join(where)}
        GROUP BY cg.id
        ORDER BY cg.updated_at DESC
        """,
        tuple(params),
    )
    for row in rows:
        row["active"] = bool(row.get("active", 1))
        row["student_count"] = row.get("student_count") or 0
        row["assignment_count"] = row.get("assignment_count") or 0
    return rows


async def get_class_group(owner_user_id: str, class_id: str) -> dict | None:
    rows = await _fetch_all(
        "SELECT * FROM class_groups WHERE owner_user_id = ? AND id = ? LIMIT 1",
        (owner_user_id, class_id),
    )
    if not rows:
        return None
    rows[0]["active"] = bool(rows[0].get("active", 1))
    return rows[0]


async def update_class_group(
    owner_user_id: str,
    class_id: str,
    *,
    name: str | None = None,
    subject: str | None = None,
    grade: str | None = None,
    description: str | None = None,
    active: bool | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("name", name),
        ("subject", subject),
        ("grade", grade),
        ("description", description),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if active is not None:
        fields.append("active = ?")
        params.append(1 if active else 0)
    if not fields:
        return await get_class_group(owner_user_id, class_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, class_id])
    await conn.execute(
        f"UPDATE class_groups SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_class_group(owner_user_id, class_id)


async def delete_class_group(owner_user_id: str, class_id: str) -> bool:
    conn = await get_connection()
    students = await list_class_students(owner_user_id, class_id)
    now = _now()
    for student in students:
        await conn.execute(
            "UPDATE users SET active = 0, updated_at = ? WHERE id = ?",
            (now, student["user_id"]),
        )
    await conn.execute("DELETE FROM class_assignment_links WHERE owner_user_id = ? AND class_id = ?", (owner_user_id, class_id))
    await conn.execute("DELETE FROM class_students WHERE owner_user_id = ? AND class_id = ?", (owner_user_id, class_id))
    cur = await conn.execute("DELETE FROM class_groups WHERE owner_user_id = ? AND id = ?", (owner_user_id, class_id))
    await conn.commit()
    return cur.rowcount > 0


async def add_class_student(
    *,
    owner_user_id: str,
    class_id: str,
    username: str,
    password: str,
    student_name: str,
    student_identifier: str = "",
) -> dict:
    user_id = await create_user(
        username=username,
        password=password,
        role="student",
        full_name=student_name,
        active=True,
        created_by=owner_user_id,
    )
    conn = await get_connection()
    now = _now()
    item_id = _new_id("cstu")
    await conn.execute(
        """
        INSERT INTO class_students(
          id, owner_user_id, class_id, user_id, student_name,
          student_identifier, username, active, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, class_id, user_id, student_name, student_identifier, username, 1, now, now),
    )
    await conn.commit()
    return await get_class_student(owner_user_id, item_id)


async def list_class_students(owner_user_id: str, class_id: str, *, keyword: str | None = None) -> list[dict]:
    where = ["cs.owner_user_id = ?", "cs.class_id = ?"]
    params: list = [owner_user_id, class_id]
    _append_like_filter(where, params, ["cs.student_name", "cs.student_identifier", "cs.username"], keyword)
    return await _fetch_all(
        f"""
        SELECT cs.*, u.active AS user_active
        FROM class_students cs
        LEFT JOIN users u ON u.id = cs.user_id
        WHERE {' AND '.join(where)}
        ORDER BY cs.updated_at DESC
        """,
        tuple(params),
    )


async def get_class_student(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        """
        SELECT cs.*, u.active AS user_active
        FROM class_students cs
        LEFT JOIN users u ON u.id = cs.user_id
        WHERE cs.owner_user_id = ? AND cs.id = ?
        LIMIT 1
        """,
        (owner_user_id, item_id),
    )
    return rows[0] if rows else None


async def get_student_profile(user_id: str) -> dict | None:
    rows = await _fetch_all(
        """
        SELECT cs.*, cg.name AS class_name, cg.subject AS class_subject,
               cg.grade AS class_grade, cg.owner_user_id AS teacher_user_id
        FROM class_students cs
        LEFT JOIN class_groups cg ON cg.id = cs.class_id AND cg.owner_user_id = cs.owner_user_id
        WHERE cs.user_id = ? AND cs.active = 1
        ORDER BY cs.updated_at DESC
        LIMIT 1
        """,
        (user_id,),
    )
    return rows[0] if rows else None


async def update_class_student(
    owner_user_id: str,
    item_id: str,
    *,
    student_name: str | None = None,
    student_identifier: str | None = None,
    password: str | None = None,
    active: bool | None = None,
) -> dict | None:
    current = await get_class_student(owner_user_id, item_id)
    if not current:
        return None
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    if student_name is not None:
        fields.append("student_name = ?")
        params.append(student_name)
        await update_user(current["user_id"], full_name=student_name)
    if student_identifier is not None:
        fields.append("student_identifier = ?")
        params.append(student_identifier)
    if active is not None:
        fields.append("active = ?")
        params.append(1 if active else 0)
        await update_user(current["user_id"], active=active)
    if password:
        await update_user(current["user_id"], password=password)
    if fields:
        fields.append("updated_at = ?")
        params.extend([now, owner_user_id, item_id])
        await conn.execute(
            f"UPDATE class_students SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
            tuple(params),
        )
        await conn.commit()
    return await get_class_student(owner_user_id, item_id)


async def link_assignment_to_class(owner_user_id: str, class_id: str, assignment_id: str) -> dict:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("alink")
    await conn.execute(
        """
        INSERT OR IGNORE INTO class_assignment_links(
          id, owner_user_id, class_id, assignment_id, created_at, updated_at
        ) VALUES(?,?,?,?,?,?)
        """,
        (item_id, owner_user_id, class_id, assignment_id, now, now),
    )
    await conn.execute(
        "UPDATE teaching_assignments SET status = 'published', updated_at = ? WHERE owner_user_id = ? AND id = ?",
        (now, owner_user_id, assignment_id),
    )
    await conn.commit()
    return {"class_id": class_id, "assignment_id": assignment_id}


async def list_class_assignments(owner_user_id: str, class_id: str) -> list[dict]:
    rows = await _fetch_all(
        """
        SELECT ta.*, kp.title AS knowledge_point_title,
               COUNT(s.id) AS submission_count,
               SUM(CASE WHEN s.total_score IS NOT NULL THEN 1 ELSE 0 END) AS graded_count,
               AVG(CASE WHEN s.total_score IS NOT NULL THEN s.total_score END) AS average_score
        FROM class_assignment_links cal
        JOIN teaching_assignments ta ON ta.id = cal.assignment_id AND ta.owner_user_id = cal.owner_user_id
        LEFT JOIN knowledge_points kp ON kp.id = ta.knowledge_point_id
        LEFT JOIN assignment_submissions s ON s.assignment_id = ta.id AND s.owner_user_id = ta.owner_user_id AND s.class_id = cal.class_id
        WHERE cal.owner_user_id = ? AND cal.class_id = ?
        GROUP BY ta.id
        ORDER BY cal.updated_at DESC
        """,
        (owner_user_id, class_id),
    )
    for row in rows:
        row["submission_count"] = row.get("submission_count") or 0
        row["graded_count"] = row.get("graded_count") or 0
        row["average_score"] = round(row["average_score"], 1) if row.get("average_score") is not None else None
    return rows


async def list_student_assignments(student_user_id: str) -> list[dict]:
    profile = await get_student_profile(student_user_id)
    if not profile:
        return []
    rows = await _fetch_all(
        """
        SELECT ta.*, cg.name AS class_name, cg.id AS class_id,
               s.id AS submission_id, s.status AS submission_status,
               s.total_score, s.feedback, s.review_feedback, s.updated_at AS submitted_updated_at
        FROM class_assignment_links cal
        JOIN class_groups cg ON cg.id = cal.class_id AND cg.owner_user_id = cal.owner_user_id
        JOIN teaching_assignments ta ON ta.id = cal.assignment_id AND ta.owner_user_id = cal.owner_user_id
        LEFT JOIN assignment_submissions s
          ON s.assignment_id = ta.id
         AND s.owner_user_id = ta.owner_user_id
         AND s.student_user_id = ?
        WHERE cal.owner_user_id = ? AND cal.class_id = ? AND ta.status IN ('published', 'grading', 'completed')
        ORDER BY ta.updated_at DESC
        """,
        (student_user_id, profile["owner_user_id"], profile["class_id"]),
    )
    return rows


async def upsert_student_assignment_submission(
    *,
    student_user_id: str,
    assignment_id: str,
    answer: str,
) -> dict | None:
    profile = await get_student_profile(student_user_id)
    if not profile:
        return None
    assignment = await get_teaching_assignment(profile["owner_user_id"], assignment_id)
    if not assignment:
        return None
    linked = await _fetch_all(
        """
        SELECT id FROM class_assignment_links
        WHERE owner_user_id = ? AND class_id = ? AND assignment_id = ?
        LIMIT 1
        """,
        (profile["owner_user_id"], profile["class_id"], assignment_id),
    )
    if not linked:
        return None
    rows = await _fetch_all(
        """
        SELECT id FROM assignment_submissions
        WHERE owner_user_id = ? AND assignment_id = ? AND student_user_id = ?
        LIMIT 1
        """,
        (profile["owner_user_id"], assignment_id, student_user_id),
    )
    conn = await get_connection()
    now = _now()
    if rows:
        item_id = rows[0]["id"]
        await conn.execute(
            """
            UPDATE assignment_submissions
            SET answer = ?, status = 'pending', total_score = NULL, confidence = NULL,
                feedback = '', rubric_json = '[]', suggestions_json = '[]',
                review_feedback = '', reviewed_at = NULL, updated_at = ?
            WHERE owner_user_id = ? AND id = ?
            """,
            (answer, now, profile["owner_user_id"], item_id),
        )
    else:
        item_id = _new_id("asub")
        await conn.execute(
            """
            INSERT INTO assignment_submissions(
              id, owner_user_id, assignment_id, student_user_id, class_id,
              student_name, student_identifier, answer, status, created_at, updated_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                item_id,
                profile["owner_user_id"],
                assignment_id,
                student_user_id,
                profile["class_id"],
                profile["student_name"],
                profile.get("student_identifier", ""),
                answer,
                "pending",
                now,
                now,
            ),
        )
    await conn.commit()
    return await get_assignment_submission(profile["owner_user_id"], item_id)


async def list_student_submissions(student_user_id: str) -> list[dict]:
    rows = await _fetch_all(
        """
        SELECT s.*, ta.title AS assignment_title, ta.subject, ta.question,
               ta.standard_answer, cg.name AS class_name
        FROM assignment_submissions s
        JOIN teaching_assignments ta ON ta.id = s.assignment_id AND ta.owner_user_id = s.owner_user_id
        LEFT JOIN class_groups cg ON cg.id = s.class_id AND cg.owner_user_id = s.owner_user_id
        WHERE s.student_user_id = ?
        ORDER BY s.updated_at DESC
        """,
        (student_user_id,),
    )
    for row in rows:
        row["rubric_items"] = json.loads(row.pop("rubric_json") or "[]")
        row["suggestions"] = json.loads(row.pop("suggestions_json") or "[]")
    return rows


async def get_student_recommendations(student_user_id: str) -> list[dict]:
    rows = await list_student_submissions(student_user_id)
    graded = [row for row in rows if row.get("total_score") is not None]
    weak = [row for row in graded if float(row.get("total_score") or 0) < 80]
    source = weak[:5] or graded[:3]
    recommendations = []
    for idx, row in enumerate(source):
        suggestions = row.get("suggestions") or []
        target = suggestions[0] if suggestions else row.get("assignment_title") or row.get("subject")
        recommendations.append(
            {
                "title": f"补救练习 {idx + 1}: {target}",
                "assignment_title": row.get("assignment_title"),
                "score": row.get("total_score"),
                "target": target,
                "prompt": f"围绕《{row.get('assignment_title')}》中的薄弱点「{target}」完成 3 道基础题和 1 道提升题。",
            }
        )
    if not recommendations:
        profile = await get_student_profile(student_user_id)
        recommendations.append(
            {
                "title": "今日基础巩固",
                "assignment_title": "",
                "score": None,
                "target": profile.get("class_subject", "课程基础") if profile else "课程基础",
                "prompt": "选择一份已发布作业完成提交，系统会根据批改结果生成更精准的练习建议。",
            }
        )
    return recommendations


async def save_question_set(
    *,
    owner_user_id: str,
    subject: str,
    topic: str,
    difficulty: str,
    question_type: str,
    questions: list[dict],
    thread_id: str | None = None,
    knowledge_point_id: str | None = None,
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("qset")
    title = f"{subject} - {topic or '综合练习'}"
    await conn.execute(
        """
        INSERT INTO question_sets(
          id, owner_user_id, title, subject, topic, difficulty, question_type,
          question_count, questions_json, favorite, knowledge_point_id,
          source_thread_id, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            item_id,
            owner_user_id,
            title,
            subject,
            topic,
            difficulty,
            question_type,
            len(questions),
            _to_json(questions),
            0,
            knowledge_point_id,
            thread_id,
            now,
            now,
        ),
    )
    await conn.commit()
    return item_id


def _append_like_filter(where: list[str], params: list, columns: list[str], keyword: str | None) -> None:
    if not keyword:
        return
    pattern = f"%{keyword.strip()}%"
    where.append("(" + " OR ".join([f"{column} LIKE ?" for column in columns]) + ")")
    params.extend([pattern] * len(columns))


async def list_question_sets(
    owner_user_id: str,
    *,
    keyword: str | None = None,
    subject: str | None = None,
    difficulty: str | None = None,
    question_type: str | None = None,
    favorite: int | None = None,
    limit: int = 50,
) -> list[dict]:
    where = ["qs.owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(where, params, ["qs.title", "qs.subject", "qs.topic"], keyword)
    if subject:
        where.append("qs.subject = ?")
        params.append(subject)
    if difficulty:
        where.append("qs.difficulty = ?")
        params.append(difficulty)
    if question_type:
        where.append("qs.question_type = ?")
        params.append(question_type)
    if favorite is not None:
        where.append("qs.favorite = ?")
        params.append(1 if favorite else 0)
    params.append(limit)
    return await _fetch_all(
        f"""
        SELECT qs.id, qs.title, qs.subject, qs.topic, qs.difficulty, qs.question_type,
               qs.question_count, qs.favorite, qs.knowledge_point_id,
               qs.source_thread_id, qs.created_at, qs.updated_at,
               kp.title AS knowledge_point_title
        FROM question_sets qs
        LEFT JOIN knowledge_points kp ON kp.id = qs.knowledge_point_id
        WHERE {' AND '.join(where)}
        ORDER BY qs.updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )


async def get_question_set(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        """
        SELECT qs.*, kp.title AS knowledge_point_title
        FROM question_sets qs
        LEFT JOIN knowledge_points kp ON kp.id = qs.knowledge_point_id
        WHERE qs.owner_user_id = ? AND qs.id = ?
        """,
        (owner_user_id, item_id),
    )
    if not rows:
        return None
    row = rows[0]
    row["questions"] = json.loads(row.pop("questions_json") or "[]")
    return row


async def update_question_set(
    owner_user_id: str,
    item_id: str,
    *,
    title: str | None = None,
    subject: str | None = None,
    topic: str | None = None,
    difficulty: str | None = None,
    question_type: str | None = None,
    questions: list[dict] | None = None,
    favorite: bool | None = None,
    knowledge_point_id: str | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("title", title),
        ("subject", subject),
        ("topic", topic),
        ("difficulty", difficulty),
        ("question_type", question_type),
        ("knowledge_point_id", knowledge_point_id),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if questions is not None:
        fields.append("questions_json = ?")
        params.append(_to_json(questions))
        fields.append("question_count = ?")
        params.append(len(questions))
    if favorite is not None:
        fields.append("favorite = ?")
        params.append(1 if favorite else 0)
    if not fields:
        return await get_question_set(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE question_sets SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_question_set(owner_user_id, item_id)


async def delete_question_set(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    cur = await conn.execute(
        "DELETE FROM question_sets WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def save_course_plan(
    *,
    owner_user_id: str,
    subject: str,
    topic: str,
    target_audience: str,
    duration: str,
    plan: dict,
    content: str,
    thread_id: str | None = None,
    document_filename: str = "",
    knowledge_point_id: str | None = None,
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("plan")
    await conn.execute(
        """
        INSERT INTO course_plans(
          id, owner_user_id, title, subject, topic, target_audience, duration,
          objectives_json, outline_json, materials_json, assessment, notes,
          content, favorite, knowledge_point_id, source_thread_id, document_filename,
          created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            item_id,
            owner_user_id,
            plan.get("title") or topic or "未命名课程",
            subject,
            topic,
            target_audience,
            duration,
            _to_json(plan.get("objectives", [])),
            _to_json(plan.get("outline", [])),
            _to_json(plan.get("materials", [])),
            plan.get("assessment", ""),
            plan.get("notes", ""),
            content,
            0,
            knowledge_point_id,
            thread_id,
            document_filename,
            now,
            now,
        ),
    )
    await conn.commit()
    return item_id


async def list_course_plans(
    owner_user_id: str,
    *,
    keyword: str | None = None,
    subject: str | None = None,
    favorite: int | None = None,
    knowledge_point_id: str | None = None,
    limit: int = 50,
) -> list[dict]:
    where = ["cp.owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(
        where,
        params,
        ["cp.title", "cp.subject", "cp.topic", "cp.target_audience", "cp.duration", "cp.content"],
        keyword,
    )
    if subject:
        where.append("cp.subject = ?")
        params.append(subject)
    if favorite is not None:
        where.append("cp.favorite = ?")
        params.append(1 if favorite else 0)
    if knowledge_point_id:
        where.append("cp.knowledge_point_id = ?")
        params.append(knowledge_point_id)
    params.append(limit)
    return await _fetch_all(
        f"""
        SELECT cp.id, cp.title, cp.subject, cp.topic, cp.target_audience, cp.duration,
               cp.favorite, cp.knowledge_point_id, cp.source_thread_id,
               cp.created_at, cp.updated_at, kp.title AS knowledge_point_title
        FROM course_plans cp
        LEFT JOIN knowledge_points kp ON kp.id = cp.knowledge_point_id
        WHERE {' AND '.join(where)}
        ORDER BY cp.updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )


async def get_course_plan(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        """
        SELECT cp.*, kp.title AS knowledge_point_title
        FROM course_plans cp
        LEFT JOIN knowledge_points kp ON kp.id = cp.knowledge_point_id
        WHERE cp.owner_user_id = ? AND cp.id = ?
        """,
        (owner_user_id, item_id),
    )
    if not rows:
        return None
    row = rows[0]
    row["objectives"] = json.loads(row.pop("objectives_json") or "[]")
    row["outline"] = json.loads(row.pop("outline_json") or "[]")
    row["materials"] = json.loads(row.pop("materials_json") or "[]")
    return row


async def update_course_plan(
    owner_user_id: str,
    item_id: str,
    *,
    title: str | None = None,
    subject: str | None = None,
    topic: str | None = None,
    target_audience: str | None = None,
    duration: str | None = None,
    objectives: list[str] | None = None,
    outline: list[str] | None = None,
    materials: list[str] | None = None,
    assessment: str | None = None,
    notes: str | None = None,
    content: str | None = None,
    favorite: bool | None = None,
    knowledge_point_id: str | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("title", title),
        ("subject", subject),
        ("topic", topic),
        ("target_audience", target_audience),
        ("duration", duration),
        ("assessment", assessment),
        ("notes", notes),
        ("content", content),
        ("knowledge_point_id", knowledge_point_id),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    for field, value in (
        ("objectives_json", objectives),
        ("outline_json", outline),
        ("materials_json", materials),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(_to_json(value))
    if favorite is not None:
        fields.append("favorite = ?")
        params.append(1 if favorite else 0)
    if not fields:
        return await get_course_plan(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE course_plans SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_course_plan(owner_user_id, item_id)


async def delete_course_plan(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    cur = await conn.execute(
        "DELETE FROM course_plans WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def save_submission(
    *,
    owner_user_id: str,
    content: str,
    total_score: int,
    confidence: float,
    feedback: str,
    rubric_items: list[dict],
    suggestions: list[str],
    subject: str = "Python",
    question: str = "",
    standard_answer: str = "",
    thread_id: str | None = None,
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("sub")
    status = "review_required" if confidence < 0.7 else "graded"
    title = question.strip().replace("\n", " ")[:48] or "作业批改记录"
    await conn.execute(
        """
        INSERT INTO submissions(
          id, owner_user_id, title, subject, question, content, standard_answer,
          submitted_at, status, total_score, confidence, feedback, rubric_json,
          suggestions_json, thread_id, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            item_id,
            owner_user_id,
            title,
            subject,
            question,
            content,
            standard_answer,
            now,
            status,
            total_score,
            confidence,
            feedback,
            _to_json(rubric_items),
            _to_json(suggestions),
            thread_id,
            now,
            now,
        ),
    )
    await conn.commit()
    return item_id


async def list_submissions(
    owner_user_id: str,
    *,
    keyword: str | None = None,
    subject: str | None = None,
    status: str | None = None,
    favorite: int | None = None,
    limit: int = 50,
) -> list[dict]:
    where = ["owner_user_id = ?"]
    params: list = [owner_user_id]
    _append_like_filter(where, params, ["title", "subject", "question", "content", "feedback"], keyword)
    if subject:
        where.append("subject = ?")
        params.append(subject)
    if status:
        where.append("status = ?")
        params.append(status)
    if favorite is not None:
        where.append("favorite = ?")
        params.append(1 if favorite else 0)
    params.append(limit)
    return await _fetch_all(
        f"""
        SELECT id, title, subject, question, status, total_score, confidence,
               feedback, favorite, thread_id, submitted_at, created_at, updated_at
        FROM submissions
        WHERE {' AND '.join(where)}
        ORDER BY updated_at DESC
        LIMIT ?
        """,
        tuple(params),
    )


async def get_submission(owner_user_id: str, item_id: str) -> dict | None:
    rows = await _fetch_all(
        "SELECT * FROM submissions WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    if not rows:
        return None
    row = rows[0]
    row["rubric_items"] = json.loads(row.pop("rubric_json") or "[]")
    row["suggestions"] = json.loads(row.pop("suggestions_json") or "[]")
    return row


async def update_submission(
    owner_user_id: str,
    item_id: str,
    *,
    title: str | None = None,
    subject: str | None = None,
    question: str | None = None,
    content: str | None = None,
    standard_answer: str | None = None,
    status: str | None = None,
    total_score: int | None = None,
    confidence: float | None = None,
    feedback: str | None = None,
    rubric_items: list[dict] | None = None,
    suggestions: list[str] | None = None,
    favorite: bool | None = None,
) -> dict | None:
    conn = await get_connection()
    now = _now()
    fields: list[str] = []
    params: list = []
    for field, value in (
        ("title", title),
        ("subject", subject),
        ("question", question),
        ("content", content),
        ("standard_answer", standard_answer),
        ("status", status),
        ("total_score", total_score),
        ("confidence", confidence),
        ("feedback", feedback),
    ):
        if value is not None:
            fields.append(f"{field} = ?")
            params.append(value)
    if rubric_items is not None:
        fields.append("rubric_json = ?")
        params.append(_to_json(rubric_items))
    if suggestions is not None:
        fields.append("suggestions_json = ?")
        params.append(_to_json(suggestions))
    if favorite is not None:
        fields.append("favorite = ?")
        params.append(1 if favorite else 0)
    if not fields:
        return await get_submission(owner_user_id, item_id)
    fields.append("updated_at = ?")
    params.extend([now, owner_user_id, item_id])
    await conn.execute(
        f"UPDATE submissions SET {', '.join(fields)} WHERE owner_user_id = ? AND id = ?",
        tuple(params),
    )
    await conn.commit()
    return await get_submission(owner_user_id, item_id)


async def delete_submission(owner_user_id: str, item_id: str) -> bool:
    conn = await get_connection()
    cur = await conn.execute(
        "DELETE FROM submissions WHERE owner_user_id = ? AND id = ?",
        (owner_user_id, item_id),
    )
    await conn.commit()
    return cur.rowcount > 0


async def create_review_task(
    *,
    owner_user_id: str,
    object_type: str,
    object_id: str,
    reason: str,
    thread_id: str | None = None,
    score_before: int | None = None,
) -> str:
    conn = await get_connection()
    now = _now()
    item_id = _new_id("review")
    await conn.execute(
        """
        INSERT INTO review_tasks(
          id, owner_user_id, object_type, object_id, thread_id, reason, status,
          score_before, created_at, updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?)
        """,
        (
            item_id,
            owner_user_id,
            object_type,
            object_id,
            thread_id,
            reason,
            "pending",
            score_before,
            now,
            now,
        ),
    )
    await conn.commit()
    return item_id


async def list_review_tasks(
    owner_user_id: str,
    status: str | None = None,
    limit: int = 50,
) -> list[dict]:
    if status:
        return await _fetch_all(
            """
            SELECT * FROM review_tasks
            WHERE owner_user_id = ? AND status = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (owner_user_id, status, limit),
        )
    return await _fetch_all(
        """
        SELECT * FROM review_tasks
        WHERE owner_user_id = ?
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (owner_user_id, limit),
    )


async def update_review_task_by_thread(
    *,
    owner_user_id: str,
    thread_id: str,
    status: str,
    score_after: int | None = None,
    feedback: str = "",
) -> None:
    conn = await get_connection()
    now = _now()
    await conn.execute(
        """
        UPDATE review_tasks
        SET status = ?, score_after = ?, feedback = ?, reviewed_at = ?, updated_at = ?
        WHERE owner_user_id = ? AND thread_id = ? AND status = 'pending'
        """,
        (status, score_after, feedback, now, now, owner_user_id, thread_id),
    )
    await conn.execute(
        """
        UPDATE submissions
        SET status = 'reviewed', total_score = COALESCE(?, total_score), updated_at = ?
        WHERE owner_user_id = ? AND thread_id = ?
        """,
        (score_after, now, owner_user_id, thread_id),
    )
    await conn.commit()
