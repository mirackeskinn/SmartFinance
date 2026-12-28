"""Birikim Yönetimi modülü.

Birikim hedeflerinin oluşturulması, katkı eklenmesi ve hedefe ulaşmak için
gereken aylık/haftalık birikim miktarının hesaplanması.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from .categories import para
from .database import Database
from .transactions import DogrulamaHatasi, _tarih_metni


@dataclass
class BirikimHedefi:
    id: int
    name: str
    target_amount: float
    current_amount: float
    target_date: str | None
    created_at: str

    @property
    def remaining(self) -> float:
        return round(max(self.target_amount - self.current_amount, 0.0), 2)

    @property
    def progress(self) -> float:
        """0–1 arası ilerleme oranı."""
        return min(self.current_amount / self.target_amount, 1.0)

    @property
    def completed(self) -> bool:
        return self.current_amount >= self.target_amount


@dataclass
class BirikimPlani:
    remaining: float
    months_left: int | None
    monthly_required: float | None
    weekly_required: float | None
    on_track: bool | None
    message: str


def ay_farki(baslangic: date, bitis: date) -> int:
    """İki tarih arasındaki (yukarı yuvarlanmış) ay sayısı."""
    aylar = (bitis.year - baslangic.year) * 12 + (bitis.month - baslangic.month)
    if bitis.day > baslangic.day:
        aylar += 1
    return max(aylar, 0)


def create_goal(
    db: Database,
    ad: str,
    hedef_tutar: float,
    hedef_tarih: date | str | None = None,
    baslangic_tutari: float = 0.0,
) -> int:
    if not ad or not ad.strip():
        raise DogrulamaHatasi("Hedef adı boş olamaz.")
    if float(hedef_tutar) <= 0:
        raise DogrulamaHatasi("Hedef tutar sıfırdan büyük olmalı.")
    if float(baslangic_tutari) < 0:
        raise DogrulamaHatasi("Başlangıç tutarı negatif olamaz.")
    tarih = _tarih_metni(hedef_tarih) if hedef_tarih else None
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO savings_goals (name, target_amount, current_amount, target_date) "
            "VALUES (?, ?, ?, ?)",
            (ad.strip(), round(float(hedef_tutar), 2), round(float(baslangic_tutari), 2), tarih),
        )
        return int(cur.lastrowid)


def add_contribution(
    db: Database, hedef_id: int, tutar: float, tarih: date | str | None = None, not_: str = ""
) -> float:
    """Hedefe katkı ekler (negatif tutar = para çekme). Yeni bakiyeyi döndürür."""
    tutar = round(float(tutar), 2)
    if tutar == 0:
        raise DogrulamaHatasi("Katkı tutarı sıfır olamaz.")
    hedef = get_goal(db, hedef_id)
    if hedef is None:
        raise DogrulamaHatasi(f"{hedef_id} numaralı birikim hedefi bulunamadı.")
    yeni_bakiye = round(hedef.current_amount + tutar, 2)
    if yeni_bakiye < 0:
        raise DogrulamaHatasi("Çekilen tutar mevcut birikimden fazla olamaz.")
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO savings_contributions (goal_id, amount, date, note) VALUES (?, ?, ?, ?)",
            (hedef_id, tutar, _tarih_metni(tarih or date.today()), not_),
        )
        conn.execute(
            "UPDATE savings_goals SET current_amount=? WHERE id=?", (yeni_bakiye, hedef_id)
        )
    return yeni_bakiye


def get_goal(db: Database, hedef_id: int) -> BirikimHedefi | None:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM savings_goals WHERE id=?", (int(hedef_id),)).fetchone()
    return BirikimHedefi(**dict(row)) if row else None


def list_goals(db: Database) -> list[BirikimHedefi]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM savings_goals ORDER BY (current_amount >= target_amount), "
            "COALESCE(target_date, '9999-12-31')"
        ).fetchall()
    return [BirikimHedefi(**dict(r)) for r in rows]


def list_contributions(db: Database, hedef_id: int) -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT amount, date, note FROM savings_contributions WHERE goal_id=? "
            "ORDER BY date DESC, id DESC",
            (hedef_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_goal(db: Database, hedef_id: int) -> bool:
    with db.connect() as conn:
        cur = conn.execute("DELETE FROM savings_goals WHERE id=?", (int(hedef_id),))
        return cur.rowcount > 0


def calculate_plan(
    hedef: BirikimHedefi,
    bugun: date | None = None,
    aylik_ortalama_birikim: float | None = None,
) -> BirikimPlani:
    """Hedefe ulaşmak için gereken aylık/haftalık tutarı hesaplar.

    aylik_ortalama_birikim verilirse (son aylardaki net gelir ortalaması),
    kullanıcının mevcut temposuyla hedefe yetişip yetişemeyeceği de belirlenir.
    """
    bugun = bugun or date.today()
    kalan = hedef.remaining

    if hedef.completed:
        return BirikimPlani(0.0, 0, 0.0, 0.0, True, "Tebrikler, hedefe ulaşıldı! 🎉")

    if not hedef.target_date:
        if aylik_ortalama_birikim and aylik_ortalama_birikim > 0:
            ay = math.ceil(kalan / aylik_ortalama_birikim)
            mesaj = (f"Hedef tarihi yok. Mevcut birikim temponuzla yaklaşık "
                     f"{ay} ayda hedefe ulaşabilirsiniz.")
            return BirikimPlani(kalan, ay, None, None, None, mesaj)
        return BirikimPlani(kalan, None, None, None, None,
                            "Hedef tarihi belirlenmedi; plan için bir tarih ekleyin.")

    hedef_tarih = date.fromisoformat(hedef.target_date)
    gun = (hedef_tarih - bugun).days
    if gun <= 0:
        return BirikimPlani(kalan, 0, kalan, kalan, False,
                            f"Hedef tarihi geçti; {para(kalan)} eksik kaldı.")

    ay = max(ay_farki(bugun, hedef_tarih), 1)
    hafta = max(math.ceil(gun / 7), 1)
    aylik = round(kalan / ay, 2)
    haftalik = round(kalan / hafta, 2)

    yolunda = None
    if aylik_ortalama_birikim is not None:
        yolunda = aylik_ortalama_birikim >= aylik

    mesaj = f"Hedefe ulaşmak için {ay} ay boyunca ayda {para(aylik)} biriktirmelisiniz."
    if yolunda is False:
        mesaj += (f" Son aylardaki ortalama birikiminiz ({para(aylik_ortalama_birikim)}) "
                  "bunun altında.")
    elif yolunda:
        mesaj += " Mevcut birikim temponuz bu hedef için yeterli."
    return BirikimPlani(kalan, ay, aylik, haftalik, yolunda, mesaj)
