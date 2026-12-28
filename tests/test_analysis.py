import pandas as pd
import pytest

from smartfinance import analysis
from smartfinance.transactions import add_transaction, list_transactions


@pytest.fixture
def ornek(db):
    add_transaction(db, "gelir", 10000, "Maaş", "2026-01-01")
    add_transaction(db, "gider", 4000, "Kira", "2026-01-02")
    add_transaction(db, "gider", 1000, "Market", "2026-01-10")
    add_transaction(db, "gider", 500, "Eğlence", "2026-01-20")
    add_transaction(db, "gelir", 10000, "Maaş", "2026-02-01")
    add_transaction(db, "gider", 4000, "Kira", "2026-02-02")
    add_transaction(db, "gider", 1000, "Market", "2026-02-10")
    add_transaction(db, "gider", 3000, "Eğlence", "2026-02-15")
    add_transaction(db, "gider", 1500, "Dışarıda Yemek", "2026-02-20")
    return list_transactions(db)


def test_ozet(ornek):
    oz = analysis.summary(ornek)
    assert oz.total_income == 20000
    assert oz.total_expense == 15000
    assert oz.net == 5000
    assert oz.savings_rate == 0.25
    assert oz.transaction_count == 9


def test_bos_veri(db):
    bos = list_transactions(db)
    assert analysis.summary(bos).net == 0
    assert analysis.category_breakdown(bos).empty
    assert analysis.monthly_summary(bos).empty
    assert analysis.month_over_month(bos, "2026-02").empty
    assert analysis.generate_insights(bos)  # yönlendirici mesaj döner


def test_kategori_dagilimi(ornek):
    kat = analysis.category_breakdown(ornek)
    assert kat.iloc[0]["category"] == "Kira"
    assert kat.iloc[0]["total"] == 8000
    assert kat["share"].sum() == pytest.approx(1.0)


def test_aylik_ozet(ornek):
    aylik = analysis.monthly_summary(ornek)
    assert list(aylik["month"]) == ["2026-01", "2026-02"]
    assert list(aylik["net"]) == [4500, 500]
    assert aylik.iloc[0]["savings_rate"] == pytest.approx(0.45)


def test_aydan_aya_degisim(ornek):
    d = analysis.month_over_month(ornek, "2026-02").set_index("category")
    assert d.loc["Eğlence", "change"] == 2500
    assert d.loc["Eğlence", "change_pct"] == pytest.approx(5.0)
    assert d.loc["Kira", "change"] == 0
    assert pd.isna(d.loc["Dışarıda Yemek", "change_pct"])   # önceki ay yok -> yüzde hesaplanmaz


def test_istege_bagli_harcamalar(ornek):
    ist = analysis.discretionary_spending(ornek)
    assert ist["total"] == 5000             # Eğlence 3500 + Dışarıda Yemek 1500
    assert ist["share"] == pytest.approx(5000 / 15000, abs=1e-4)
    assert list(ist["by_category"])[0] == "Eğlence"


def test_ortalama_birikim_ve_en_buyuk_harcamalar(ornek):
    assert analysis.average_monthly_savings(ornek) == 2500
    enb = analysis.top_expenses(ornek, 2)
    assert list(enb["amount"]) == [4000, 4000]


def test_oneriler(ornek):
    oneriler = analysis.generate_insights(ornek, "2026-02")
    metin = " ".join(oneriler)
    assert "Kira" in metin                  # en büyük kategori
    assert "İsteğe bağlı" in metin          # %33 > %30 eşiği
    assert "Eğlence" in metin               # geçen aya göre artış


def test_gider_gelirden_fazla_uyarisi(db):
    add_transaction(db, "gelir", 1000, "Harçlık", "2026-01-01")
    add_transaction(db, "gider", 1500, "Market", "2026-01-02")
    assert "aşıyor" in analysis.generate_insights(list_transactions(db))[0]
