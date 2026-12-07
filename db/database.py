"""
Слой работы с базой данных для хранения истории вычислений.

Основной режим: PostgreSQL из Docker (и веб, и десктоп — одна БД).
SQLite — только для изолированных тестов (явный sqlite:///...).

Используется psycopg 3 (не psycopg2) — стабильнее на Windows с не-UTF8 локалью.
"""

from __future__ import annotations
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import List, Optional, Generator, Any, Dict
from pathlib import Path
from urllib.parse import urlparse, unquote

try:
    import psycopg
    from psycopg.rows import dict_row
    HAS_PSYCOPG = True
except ImportError:
    HAS_PSYCOPG = False

from core.calculator import CalculationRecord

# Единая БД для десктопа и веба — PostgreSQL в Docker
DEFAULT_DATABASE_URL = "postgresql://church:church_secret@127.0.0.1:5432/church_calculator"


def _parse_pg_url(url: str) -> Dict[str, Any]:
    """Разбирает DATABASE_URL в kwargs для psycopg."""
    parsed = urlparse(url)
    if parsed.scheme not in ("postgresql", "postgres"):
        raise ValueError(f"Ожидался postgresql:// URL, получено: {url!r}")

    host = parsed.hostname or "127.0.0.1"
    # Windows: localhost → IPv6, Docker обычно на IPv4
    if host == "localhost":
        host = "127.0.0.1"

    return {
        "host": host,
        "port": parsed.port or 5432,
        "dbname": (parsed.path or "/church_calculator").lstrip("/") or "church_calculator",
        "user": unquote(parsed.username or "church"),
        "password": unquote(parsed.password or "church_secret"),
        "connect_timeout": 5,
        "client_encoding": "UTF8",
    }


class Database:
    """PostgreSQL (основной режим) или SQLite (только для тестов)."""

    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
        self.is_postgres = self.db_url.startswith("postgresql") or self.db_url.startswith("postgres")
        self._sqlite_path: Optional[Path] = None
        self._pg_params: Optional[Dict[str, Any]] = None

        if self.is_postgres:
            if not HAS_PSYCOPG:
                raise RuntimeError(
                    "Пакет psycopg не установлен.\n"
                    "  pip install \"psycopg[binary]\"\n"
                    "И запустите БД: docker compose up -d"
                )
            self._pg_params = _parse_pg_url(self.db_url)
        else:
            if self.db_url.startswith("sqlite:///"):
                path_str = self.db_url[10:]
            else:
                path_str = "church_calc.db"
            self._sqlite_path = Path(path_str)
            self._sqlite_path.parent.mkdir(parents=True, exist_ok=True)

        self._init_schema()

    def _init_schema(self) -> None:
        with self._connection() as conn:
            if self.is_postgres:
                with conn.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS history (
                            id SERIAL PRIMARY KEY,
                            expression TEXT NOT NULL,
                            operand1 INTEGER NOT NULL,
                            operator VARCHAR(16) NOT NULL,
                            operand2 INTEGER,
                            result INTEGER NOT NULL,
                            church_repr TEXT,
                            duration_ms REAL,
                            source VARCHAR(32) DEFAULT 'desktop',
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                    """)
                conn.commit()
            else:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        expression TEXT NOT NULL,
                        operand1 INTEGER NOT NULL,
                        operator TEXT NOT NULL,
                        operand2 INTEGER,
                        result INTEGER NOT NULL,
                        church_repr TEXT,
                        duration_ms REAL,
                        source TEXT DEFAULT 'desktop',
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.commit()

    def _connect_postgres(self):
        assert self._pg_params is not None
        try:
            # psycopg 3: connect(**kwargs)
            conn = psycopg.connect(**self._pg_params)
            return conn
        except Exception as e:
            # Показываем текст ошибки безопасно (Windows CP1251 и т.п.)
            try:
                detail = str(e)
            except Exception:
                detail = repr(e)
            raise ConnectionError(
                "Не удалось подключиться к PostgreSQL.\n"
                "  docker compose up -d\n"
                "  docker exec -it church_calc_db psql -U church -d church_calculator -c \"SELECT 1\"\n"
                f"host={self._pg_params.get('host')} port={self._pg_params.get('port')} "
                f"db={self._pg_params.get('dbname')} user={self._pg_params.get('user')}\n"
                f"Детали: {detail}"
            ) from e

    @contextmanager
    def _connection(self) -> Generator[Any, None, None]:
        if self.is_postgres:
            conn = self._connect_postgres()
            try:
                yield conn
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(str(self._sqlite_path))
            conn.row_factory = sqlite3.Row
            try:
                yield conn
            finally:
                conn.close()

    def save_record(self, record: CalculationRecord) -> int:
        with self._connection() as conn:
            if self.is_postgres:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO history
                            (expression, operand1, operator, operand2, result,
                             church_repr, duration_ms, source, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id
                        """,
                        (
                            record.expression,
                            record.operand1,
                            record.operator,
                            record.operand2,
                            record.result,
                            record.church_repr_result,
                            record.duration_ms,
                            record.source,
                            record.timestamp,
                        ),
                    )
                    new_id = cur.fetchone()[0]
                conn.commit()
                return new_id
            else:
                cur = conn.execute(
                    """
                    INSERT INTO history
                        (expression, operand1, operator, operand2, result,
                         church_repr, duration_ms, source, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.expression,
                        record.operand1,
                        record.operator,
                        record.operand2,
                        record.result,
                        record.church_repr_result,
                        record.duration_ms,
                        record.source,
                        record.timestamp.isoformat(),
                    ),
                )
                conn.commit()
                return cur.lastrowid

    def get_history(self, limit: int = 50, source: Optional[str] = None) -> List[CalculationRecord]:
        with self._connection() as conn:
            if self.is_postgres:
                with conn.cursor(row_factory=dict_row) as cur:
                    if source:
                        cur.execute(
                            "SELECT * FROM history WHERE source = %s ORDER BY id DESC LIMIT %s",
                            (source, limit),
                        )
                    else:
                        cur.execute(
                            "SELECT * FROM history ORDER BY id DESC LIMIT %s",
                            (limit,),
                        )
                    rows = cur.fetchall()
            else:
                if source:
                    cur = conn.execute(
                        "SELECT * FROM history WHERE source = ? ORDER BY id DESC LIMIT ?",
                        (source, limit),
                    )
                else:
                    cur = conn.execute(
                        "SELECT * FROM history ORDER BY id DESC LIMIT ?",
                        (limit,),
                    )
                rows = cur.fetchall()

        result = []
        for row in rows:
            r = dict(row)
            ts = r.get("created_at")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts)
                except ValueError:
                    ts = datetime.now()
            result.append(
                CalculationRecord(
                    id=r["id"],
                    expression=r["expression"],
                    operand1=r["operand1"],
                    operator=r["operator"],
                    operand2=r.get("operand2"),
                    result=r["result"],
                    church_repr_result=r.get("church_repr") or "",
                    duration_ms=r.get("duration_ms") or 0.0,
                    timestamp=ts or datetime.now(),
                    source=r.get("source") or "desktop",
                )
            )
        return result

    def clear_history(self) -> None:
        with self._connection() as conn:
            if self.is_postgres:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM history")
                conn.commit()
            else:
                conn.execute("DELETE FROM history")
                conn.commit()

    def count(self) -> int:
        with self._connection() as conn:
            if self.is_postgres:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) FROM history")
                    return cur.fetchone()[0]
            else:
                cur = conn.execute("SELECT COUNT(*) FROM history")
                return cur.fetchone()[0]


_db_instance: Optional[Database] = None


def get_db(db_url: Optional[str] = None) -> Database:
    global _db_instance
    url = db_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    if _db_instance is None or _db_instance.db_url != url:
        _db_instance = Database(url)
    return _db_instance


def reset_db() -> None:
    global _db_instance
    _db_instance = None
