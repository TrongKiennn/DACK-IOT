"""Kết nối PostgreSQL (psycopg 3) và khởi tạo schema."""
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, List, Optional, Sequence

import psycopg
from psycopg.rows import dict_row

from .config import settings

log = logging.getLogger("db")

SCHEMA_FILE = Path(__file__).resolve().parent.parent / "schema.sql"


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    """Mở 1 kết nối, tự commit khi thành công / rollback khi lỗi."""
    with psycopg.connect(settings.DATABASE_URL, row_factory=dict_row, connect_timeout=5) as conn:
        yield conn


def init_db() -> None:
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    with get_conn() as conn:
        conn.execute(sql)
    log.info("Đã khởi tạo schema PostgreSQL")


def fetch_one(sql: str, params: Sequence[Any] = ()) -> Optional[dict]:
    with get_conn() as conn:
        return conn.execute(sql, params).fetchone()


def fetch_all(sql: str, params: Sequence[Any] = ()) -> List[dict]:
    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()


def execute(sql: str, params: Sequence[Any] = ()) -> Optional[dict]:
    """Chạy INSERT/UPDATE; trả về dòng đầu tiên nếu có RETURNING."""
    with get_conn() as conn:
        cur = conn.execute(sql, params)
        return cur.fetchone() if cur.description else None
