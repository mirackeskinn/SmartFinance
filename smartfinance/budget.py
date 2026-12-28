"""Bütçe Yönetimi modülü.

Aylık genel bütçe ve kategori bazlı harcama limitlerinin belirlenmesi,
gerçekleşen harcamalarla karşılaştırılması.
"""

from __future__ import annotations

from dataclasses import dataclass

from .categories import BUTCE_UYARI_ESIGI, GENEL_BUTCE, GIDER, para, yuzde
from .database import Database
from .transactions import DogrulamaHatasi

NORMAL = "Normal"
UYARI = "Uyarı"
ASILDI = "Aşıldı"


@dataclass
class ButceDurumu:
    category: str
    limit: float
    spent: float

    @property
    def remaining(self) -> float:
        return round(self.limit - self.spent, 2)

    @property
    def ratio(self) -> float:
        return self.spent / self.limit if self.limit else 0.0

    @property
    def status(self) -> str:
        return butce_durumu(self.spent, self.limit)


def butce_durumu(harcanan: float, limit: float, esik: float = BUTCE_UYARI_ESIGI) -> str:
    """Harcama/limit oranına göre durum metni döndürür."""
    if limit <= 0:
        raise DogrulamaHatasi("Limit sıfırdan büyük olmalı.")
    oran = harcanan / limit
    if oran > 1:
        return ASILDI
    if oran >= esik:
        return UYARI
    return NORMAL


def _ay_dogrula(ay: str) -> str:
    parcalar = str(ay).split("-")
    if len(parcalar) != 2 or not all(p.isdigit() for p in parcalar) or not 1 <= int(parcalar[1]) <= 12:
        raise DogrulamaHatasi(f"Ay 'YYYY-AA' biçiminde olmalı, {ay!r} verildi.")
    return f"{int(parcalar[0]):04d}-{int(parcalar[1]):02d}"


def set_budget(db: Database, ay: str, kategori: str, limit: float) -> None:
    """Belirtilen ay ve kategori için limit tanımlar (varsa günceller).

    kategori = 'Genel' ise toplam aylık harcama limiti anlamına gelir.
    """
    ay = _ay_dogrula(ay)
    if float(limit) <= 0:
        raise DogrulamaHatasi("Limit sıfırdan büyük olmalı.")
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO budgets (month, category, limit_amount) VALUES (?, ?, ?) "
            "ON CONFLICT(month, category) DO UPDATE SET limit_amount = excluded.limit_amount",
            (ay, kategori, round(float(limit), 2)),
        )


def delete_budget(db: Database, ay: str, kategori: str) -> bool:
    with db.connect() as conn:
        cur = conn.execute(
            "DELETE FROM budgets WHERE month=? AND category=?", (_ay_dogrula(ay), kategori)
        )
        return cur.rowcount > 0


def get_budgets(db: Database, ay: str) -> dict[str, float]:
    """{kategori: limit} sözlüğü döndürür."""
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT category, limit_amount FROM budgets WHERE month=? ORDER BY category",
            (_ay_dogrula(ay),),
        ).fetchall()
    return {r["category"]: float(r["limit_amount"]) for r in rows}


def copy_budgets(db: Database, kaynak_ay: str, hedef_ay: str) -> int:
    """Bir ayın bütçesini başka bir aya kopyalar; kopyalanan kayıt sayısını döndürür."""
    butceler = get_budgets(db, kaynak_ay)
    for kategori, limit in butceler.items():
        set_budget(db, hedef_ay, kategori, limit)
    return len(butceler)


def _harcamalar(db: Database, ay: str) -> dict[str, float]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT category, SUM(amount) AS toplam FROM transactions "
            "WHERE type=? AND substr(date, 1, 7)=? GROUP BY category",
            (GIDER, ay),
        ).fetchall()
    return {r["category"]: float(r["toplam"]) for r in rows}


def check_budget_status(db: Database, ay: str) -> list[ButceDurumu]:
    """Ayın tanımlı her bütçesi için harcanan/kalan/durum bilgisini döndürür."""
    ay = _ay_dogrula(ay)
    butceler = get_budgets(db, ay)
    harcamalar = _harcamalar(db, ay)
    toplam_harcama = sum(harcamalar.values())

    sonuc = []
    for kategori, limit in butceler.items():
        harcanan = toplam_harcama if kategori == GENEL_BUTCE else harcamalar.get(kategori, 0.0)
        sonuc.append(ButceDurumu(kategori, limit, round(harcanan, 2)))
    # Genel bütçe en üstte, ardından en riskli kategoriler
    sonuc.sort(key=lambda d: (d.category != GENEL_BUTCE, -d.ratio))
    return sonuc


def budget_alerts(db: Database, ay: str) -> list[str]:
    """Uyarı ya da aşım durumundaki bütçeler için okunabilir mesajlar üretir."""
    mesajlar = []
    for d in check_budget_status(db, ay):
        if d.status == ASILDI:
            mesajlar.append(
                f"'{d.category}' bütçesi {para(abs(d.remaining))} aşıldı "
                f"({yuzde(d.ratio, 0)})."
            )
        elif d.status == UYARI:
            mesajlar.append(
                f"'{d.category}' bütçesinin {yuzde(d.ratio, 0)}'i kullanıldı; "
                f"kalan {para(d.remaining)}."
            )
    return mesajlar
