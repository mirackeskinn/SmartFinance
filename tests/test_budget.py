import pytest

from smartfinance import budget
from smartfinance.transactions import DogrulamaHatasi, add_transaction


@pytest.mark.parametrize("harcanan,limit,beklenen", [
    (0, 1000, "Normal"),
    (799, 1000, "Normal"),
    (800, 1000, "Uyarı"),      # %80 eşiği
    (1000, 1000, "Uyarı"),     # tam limit henüz aşım değil
    (1000.01, 1000, "Aşıldı"),
])
def test_butce_durumu(harcanan, limit, beklenen):
    assert budget.butce_durumu(harcanan, limit) == beklenen


def test_limit_tanimlama_ve_guncelleme(db):
    budget.set_budget(db, "2026-03", "Market", 3000)
    budget.set_budget(db, "2026-03", "Market", 3500)   # üzerine yazar
    assert budget.get_budgets(db, "2026-03") == {"Market": 3500}


@pytest.mark.parametrize("ay", ["2026-13", "2026/03", "Mart", "2026"])
def test_gecersiz_ay(db, ay):
    with pytest.raises(DogrulamaHatasi):
        budget.set_budget(db, ay, "Market", 100)


def test_negatif_limit(db):
    with pytest.raises(DogrulamaHatasi):
        budget.set_budget(db, "2026-03", "Market", 0)


def test_butce_kontrolu(db):
    budget.set_budget(db, "2026-03", "Genel", 5000)
    budget.set_budget(db, "2026-03", "Market", 1000)
    budget.set_budget(db, "2026-03", "Eğlence", 500)
    add_transaction(db, "gider", 1200, "Market", "2026-03-04")
    add_transaction(db, "gider", 420, "Eğlence", "2026-03-10")
    add_transaction(db, "gider", 2000, "Kira", "2026-03-01")
    add_transaction(db, "gider", 9999, "Market", "2026-04-01")   # başka ay, sayılmamalı
    add_transaction(db, "gelir", 9999, "Maaş", "2026-03-01")     # gelir, sayılmamalı

    durum = {d.category: d for d in budget.check_budget_status(db, "2026-03")}
    assert durum["Genel"].spent == 3620
    assert durum["Genel"].status == "Normal"
    assert durum["Market"].status == "Aşıldı"
    assert durum["Market"].remaining == -200
    assert durum["Eğlence"].status == "Uyarı"
    # Genel bütçe listenin başında
    assert budget.check_budget_status(db, "2026-03")[0].category == "Genel"

    uyarilar = budget.budget_alerts(db, "2026-03")
    assert len(uyarilar) == 2
    assert any("Market" in u and "aşıldı" in u for u in uyarilar)


def test_butce_kopyalama_ve_silme(db):
    budget.set_budget(db, "2026-03", "Market", 1000)
    budget.set_budget(db, "2026-03", "Genel", 5000)
    assert budget.copy_budgets(db, "2026-03", "2026-04") == 2
    assert budget.get_budgets(db, "2026-04") == {"Genel": 5000, "Market": 1000}
    assert budget.delete_budget(db, "2026-04", "Market")
    assert budget.get_budgets(db, "2026-04") == {"Genel": 5000}
