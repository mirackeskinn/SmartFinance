"""Demo verisi üretici.

Vize/sunum sırasında uygulamayı dolu göstermek için son 6 aya ait gerçekçi
gelir-gider kayıtları, bütçe limitleri ve birikim hedefleri oluşturur.
Rastgelelik sabit tohumla (seed) üretildiği için her çalıştırmada aynı
veri oluşur.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

from . import budget, savings
from .categories import GELIR, GENEL_BUTCE, GIDER
from .database import Database
from .transactions import add_transaction


def _ay_basi(gun: date, geri: int) -> date:
    y, m = gun.year, gun.month - geri
    while m <= 0:
        m += 12
        y -= 1
    return date(y, m, 1)


def _ay_son_gunu(ay_basi: date) -> int:
    sonraki = date(ay_basi.year + (ay_basi.month == 12), ay_basi.month % 12 + 1, 1)
    return (sonraki - timedelta(days=1)).day


def load_sample_data(db: Database, bugun: date | None = None, ay_sayisi: int = 6,
                     tohum: int = 42) -> int:
    """Veritabanını temizleyip demo verisi yükler. Eklenen işlem sayısını döndürür."""
    rnd = random.Random(tohum)
    bugun = bugun or date.today()
    db.reset()
    sayac = 0

    def ekle(tur, tutar, kat, gun, acik=""):
        nonlocal sayac
        if gun <= bugun:
            add_transaction(db, tur, round(tutar, 2), kat, gun, acik)
            sayac += 1

    for geri in range(ay_sayisi - 1, -1, -1):
        bas = _ay_basi(bugun, geri)
        son = _ay_son_gunu(bas)
        g = lambda d: bas.replace(day=min(d, son))  # noqa: E731

        # Gelirler
        ekle(GELIR, 32000, "Maaş", g(1), "Aylık maaş")
        if rnd.random() < 0.5:
            ekle(GELIR, rnd.choice([2500, 3500, 4000]), "Ek İş / Serbest Çalışma", g(rnd.randint(10, 25)),
                 "Freelance proje")
        if geri % 3 == 0:
            ekle(GELIR, rnd.uniform(600, 1200), "Yatırım Getirisi", g(15), "Mevduat faizi")

        # Sabit giderler
        ekle(GIDER, 12000, "Kira", g(3), "Ev kirası")
        ekle(GIDER, rnd.uniform(1400, 2300), "Faturalar", g(8), "Elektrik + doğalgaz + su")
        ekle(GIDER, 450, "Faturalar", g(12), "İnternet")
        ekle(GIDER, 229.99, "Abonelikler", g(5), "Müzik + dizi aboneliği")

        # Değişken giderler
        for _ in range(rnd.randint(5, 7)):
            ekle(GIDER, rnd.uniform(350, 1300), "Market", g(rnd.randint(1, son)), "Market alışverişi")
        for _ in range(rnd.randint(3, 4)):
            ekle(GIDER, rnd.uniform(250, 700), "Ulaşım", g(rnd.randint(1, son)), "Ulaşım kartı / yakıt")
        # Son ay dışarıda yemek belirgin şekilde artsın (analiz modülünü göstermek için)
        yemek_adedi = rnd.randint(3, 5) + (4 if geri == 0 else 0)
        for _ in range(yemek_adedi):
            ekle(GIDER, rnd.uniform(250, 900), "Dışarıda Yemek", g(rnd.randint(1, son)), "Restoran / kafe")
        for _ in range(rnd.randint(1, 3)):
            ekle(GIDER, rnd.uniform(200, 800), "Eğlence", g(rnd.randint(1, son)), "Sinema / konser")
        if rnd.random() < 0.6:
            ekle(GIDER, rnd.uniform(800, 2500), "Giyim", g(rnd.randint(1, son)), "Kıyafet")
        if rnd.random() < 0.3:
            ekle(GIDER, rnd.uniform(300, 1500), "Sağlık", g(rnd.randint(1, son)), "Eczane / muayene")
        if rnd.random() < 0.4:
            ekle(GIDER, rnd.uniform(300, 1200), "Eğitim", g(rnd.randint(1, son)), "Kitap / kurs")

    # Bu ayın ve geçen ayın bütçeleri
    for geri in (1, 0):
        ay = _ay_basi(bugun, geri).strftime("%Y-%m")
        budget.set_budget(db, ay, GENEL_BUTCE, 26000)
        budget.set_budget(db, ay, "Market", 5000)
        budget.set_budget(db, ay, "Dışarıda Yemek", 2500)
        budget.set_budget(db, ay, "Eğlence", 1200)
        budget.set_budget(db, ay, "Giyim", 2000)
        budget.set_budget(db, ay, "Ulaşım", 2000)

    # Birikim hedefleri
    h1 = savings.create_goal(db, "Acil Durum Fonu", 60000, bugun + timedelta(days=365), 15000)
    savings.add_contribution(db, h1, 3000, bugun - timedelta(days=30), "Aylık birikim")
    h2 = savings.create_goal(db, "Yaz Tatili", 25000, bugun + timedelta(days=180), 4000)
    savings.add_contribution(db, h2, 2000, bugun - timedelta(days=10))
    savings.create_goal(db, "Yeni Dizüstü Bilgisayar", 45000, None, 8000)
    return sayac
