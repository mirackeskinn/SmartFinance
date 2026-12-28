"""Gelir-Gider Yönetimi modülü.

Finansal işlemlerin eklenmesi, düzenlenmesi, silinmesi ve listelenmesi.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

import pandas as pd

from .categories import ISLEM_TURLERI
from .database import Database

SUTUNLAR = ["id", "type", "amount", "category", "description", "date"]


class DogrulamaHatasi(ValueError):
    """Kullanıcı girdisi geçersiz olduğunda fırlatılır."""


@dataclass
class Islem:
    type: str
    amount: float
    category: str
    date: str
    description: str = ""
    id: int | None = None


def _tarih_metni(deger: date | datetime | str) -> str:
    if isinstance(deger, datetime):
        return deger.date().isoformat()
    if isinstance(deger, date):
        return deger.isoformat()
    try:
        return date.fromisoformat(str(deger)).isoformat()
    except ValueError as exc:
        raise DogrulamaHatasi(f"Geçersiz tarih: {deger!r} (YYYY-AA-GG bekleniyor)") from exc


def _dogrula(tur: str, tutar: float, kategori: str) -> None:
    if tur not in ISLEM_TURLERI:
        raise DogrulamaHatasi(f"İşlem türü 'gelir' veya 'gider' olmalı, {tur!r} verildi.")
    try:
        tutar = float(tutar)
    except (TypeError, ValueError) as exc:
        raise DogrulamaHatasi("Tutar sayısal olmalı.") from exc
    if tutar <= 0:
        raise DogrulamaHatasi("Tutar sıfırdan büyük olmalı.")
    if not kategori or not str(kategori).strip():
        raise DogrulamaHatasi("Kategori boş olamaz.")


def add_transaction(
    db: Database,
    tur: str,
    tutar: float,
    kategori: str,
    tarih: date | str,
    aciklama: str = "",
) -> int:
    """Yeni gelir/gider kaydı ekler ve kaydın id'sini döndürür."""
    _dogrula(tur, tutar, kategori)
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO transactions (type, amount, category, description, date) "
            "VALUES (?, ?, ?, ?, ?)",
            (tur, round(float(tutar), 2), kategori.strip(), aciklama.strip(), _tarih_metni(tarih)),
        )
        return int(cur.lastrowid)


def update_transaction(
    db: Database,
    islem_id: int,
    tur: str,
    tutar: float,
    kategori: str,
    tarih: date | str,
    aciklama: str = "",
) -> bool:
    """Var olan bir kaydı günceller. Kayıt bulunamazsa False döner."""
    _dogrula(tur, tutar, kategori)
    with db.connect() as conn:
        cur = conn.execute(
            "UPDATE transactions SET type=?, amount=?, category=?, description=?, date=? "
            "WHERE id=?",
            (tur, round(float(tutar), 2), kategori.strip(), aciklama.strip(),
             _tarih_metni(tarih), int(islem_id)),
        )
        return cur.rowcount > 0


def delete_transaction(db: Database, islem_id: int) -> bool:
    """Kaydı siler. Kayıt bulunamazsa False döner."""
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM transactions WHERE id=?", (int(islem_id),))
        return cur.rowcount > 0


def get_transaction(db: Database, islem_id: int) -> Islem | None:
    with db.connect() as conn:
        row = conn.execute(
            f"SELECT {', '.join(SUTUNLAR)} FROM transactions WHERE id=?", (int(islem_id),)
        ).fetchone()
    return Islem(**dict(row)) if row else None


def list_transactions(
    db: Database,
    baslangic: date | str | None = None,
    bitis: date | str | None = None,
    tur: str | None = None,
    kategori: str | None = None,
) -> pd.DataFrame:
    """Filtrelere uyan işlemleri tarihe göre sıralı bir DataFrame olarak döndürür."""
    kosullar, parametreler = [], []
    if baslangic:
        kosullar.append("date >= ?")
        parametreler.append(_tarih_metni(baslangic))
    if bitis:
        kosullar.append("date <= ?")
        parametreler.append(_tarih_metni(bitis))
    if tur:
        kosullar.append("type = ?")
        parametreler.append(tur)
    if kategori:
        kosullar.append("category = ?")
        parametreler.append(kategori)

    sql = f"SELECT {', '.join(SUTUNLAR)} FROM transactions"
    if kosullar:
        sql += " WHERE " + " AND ".join(kosullar)
    sql += " ORDER BY date DESC, id DESC"

    with db.connect() as conn:
        rows = conn.execute(sql, parametreler).fetchall()

    df = pd.DataFrame([dict(r) for r in rows], columns=SUTUNLAR)
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
        df["amount"] = df["amount"].astype(float)
    return df
