from datetime import date

import pytest

from smartfinance import savings
from smartfinance.transactions import DogrulamaHatasi

BUGUN = date(2026, 1, 15)


def test_hedef_olusturma_ve_katki(db):
    h = savings.create_goal(db, "Tatil", 10000, "2026-07-15", 1000)
    assert savings.add_contribution(db, h, 2500, BUGUN) == 3500
    assert savings.add_contribution(db, h, -500, BUGUN) == 3000
    hedef = savings.get_goal(db, h)
    assert hedef.remaining == 7000
    assert hedef.progress == pytest.approx(0.3)
    assert len(savings.list_contributions(db, h)) == 2


def test_fazla_para_cekilemez(db):
    h = savings.create_goal(db, "Tatil", 10000, None, 1000)
    with pytest.raises(DogrulamaHatasi):
        savings.add_contribution(db, h, -1500)


@pytest.mark.parametrize("ad,tutar,baslangic", [("", 100, 0), ("X", 0, 0), ("X", 100, -1)])
def test_gecersiz_hedef(db, ad, tutar, baslangic):
    with pytest.raises(DogrulamaHatasi):
        savings.create_goal(db, ad, tutar, None, baslangic)


def test_ay_farki():
    assert savings.ay_farki(date(2026, 1, 15), date(2026, 7, 15)) == 6
    assert savings.ay_farki(date(2026, 1, 15), date(2026, 7, 16)) == 7
    assert savings.ay_farki(date(2026, 1, 15), date(2026, 1, 20)) == 1


def test_birikim_plani_hesaplama(db):
    h = savings.get_goal(db, savings.create_goal(db, "Tatil", 13000, "2026-07-15", 1000))
    plan = savings.calculate_plan(h, BUGUN)
    assert plan.remaining == 12000
    assert plan.months_left == 6
    assert plan.monthly_required == 2000
    assert plan.on_track is None

    assert savings.calculate_plan(h, BUGUN, aylik_ortalama_birikim=2500).on_track is True
    assert savings.calculate_plan(h, BUGUN, aylik_ortalama_birikim=1500).on_track is False


def test_tarihsiz_hedef_tahmini_sure(db):
    h = savings.get_goal(db, savings.create_goal(db, "Laptop", 10000, None, 1000))
    plan = savings.calculate_plan(h, BUGUN, aylik_ortalama_birikim=2000)
    assert plan.months_left == 5          # 9000 / 2000 = 4.5 -> 5 ay
    assert plan.monthly_required is None


def test_tamamlanan_ve_suresi_gecen_hedef(db):
    tamam = savings.get_goal(db, savings.create_goal(db, "A", 1000, "2026-03-01", 1000))
    assert tamam.completed and savings.calculate_plan(tamam, BUGUN).on_track is True
    gecmis = savings.get_goal(db, savings.create_goal(db, "B", 1000, "2026-01-01", 200))
    plan = savings.calculate_plan(gecmis, BUGUN)
    assert plan.on_track is False and plan.remaining == 800


def test_hedef_silme_katkilari_da_siler(db):
    h = savings.create_goal(db, "Tatil", 1000)
    savings.add_contribution(db, h, 100)
    assert savings.delete_goal(db, h)
    assert savings.list_contributions(db, h) == []
