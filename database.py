"""Veritabanı katmanı: SQLite bağlantısı ve tablo şeması.

Tüm modüller veritabanına bu sınıf üzerinden erişir. Böylece testlerde
geçici bir veritabanı dosyası kolayca kullanılabilir.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

VARSAYILAN_DB = Path(__file__).resolve().parent.parent / "data" / "smartfinance.db"

SEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT    NOT NULL CHECK (type IN ('gelir', 'gider')),
    amount      REAL    NOT NULL CHECK (amount > 0),
    category    TEXT    NOT NULL,
    description TEXT    DEFAULT '',
    date        TEXT    NOT NULL,              -- YYYY-AA-GG
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type);

CREATE TABLE IF NOT EXISTS budgets (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    month        TEXT    NOT NULL,             -- YYYY-AA
    category     TEXT    NOT NULL,             -- 'Genel' = toplam aylık bütçe
    limit_amount REAL    NOT NULL CHECK (limit_amount > 0),
    UNIQUE (month, category)
);

CREATE TABLE IF NOT EXISTS savings_goals (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL,
    target_amount  REAL    NOT NULL CHECK (target_amount > 0),
    current_amount REAL    NOT NULL DEFAULT 0 CHECK (current_amount >= 0),
    target_date    TEXT,                       -- YYYY-AA-GG (isteğe bağlı)
    created_at     TEXT    NOT NULL DEFAULT (date('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS savings_contributions (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id  INTEGER NOT NULL REFERENCES savings_goals(id) ON DELETE CASCADE,
    amount   REAL    NOT NULL,
    date     TEXT    NOT NULL,
    note     TEXT    DEFAULT ''
);
"""


class Database:
    """SQLite veritabanına erişimi yöneten basit sarmalayıcı sınıf."""

    def __init__(self, path: str | Path = VARSAYILAN_DB) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """İşlem (transaction) bloğu açar; hata olursa geri alır."""
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SEMA)

    def reset(self) -> None:
        """Tüm verileri siler (demo verisi yüklemeden önce kullanılır)."""
        with self.connect() as conn:
            conn.executescript(
                """
                DELETE FROM savings_contributions;
                DELETE FROM savings_goals;
                DELETE FROM budgets;
                DELETE FROM transactions;
                DELETE FROM sqlite_sequence;
                """
            )
