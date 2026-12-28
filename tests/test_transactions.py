from datetime import date

import pytest

from smartfinance.transactions import (DogrulamaHatasi, add_transaction,
                                       delete_transaction, get_transaction,
                                       list_transactions, update_transaction)


def test_islem_ekleme_ve_okuma(db):
    i = add_transaction(db, "gider", 150.456, "Market", date(2026, 3, 5), " süt ")
    islem = get_transaction(db, i)
    assert islem.amount == 150.46          # 2 basamağa yuvarlanır
    assert islem.category == "Market"
    assert islem.description == "süt"      # boşluklar temizlenir
    assert islem.date == "2026-03-05"


@pytest.mark.parametrize("tur,tutar,kat", [
    ("harcama", 100, "Market"),   # geçersiz tür
    ("gider", 0, "Market"),       # sıfır tutar
    ("gider", -50, "Market"),     # negatif tutar
    ("gider", "abc", "Market"),   # sayısal değil
    ("gider", 100, "  "),         # boş kategori
])
def test_gecersiz_girdiler_reddedilir(db, tur, tutar, kat):
    with pytest.raises(DogrulamaHatasi):
        add_transaction(db, tur, tutar, kat, "2026-03-05")


def test_gecersiz_tarih(db):
    with pytest.raises(DogrulamaHatasi):
        add_transaction(db, "gider", 10, "Market", "05/03/2026")


def test_guncelleme_ve_silme(db):
    i = add_transaction(db, "gider", 100, "Market", "2026-03-05")
    assert update_transaction(db, i, "gelir", 500, "Maaş", "2026-03-06", "düzeltme")
    islem = get_transaction(db, i)
    assert (islem.type, islem.amount, islem.category) == ("gelir", 500, "Maaş")
    assert delete_transaction(db, i)
    assert get_transaction(db, i) is None
    assert not delete_transaction(db, i)        # ikinci silme başarısız
    assert not update_transaction(db, 999, "gider", 1, "Market", "2026-01-01")


def test_filtreleme(db):
    add_transaction(db, "gelir", 1000, "Maaş", "2026-01-01")
    add_transaction(db, "gider", 200, "Market", "2026-01-10")
    add_transaction(db, "gider", 300, "Kira", "2026-02-03")
    assert len(list_transactions(db)) == 3
    assert len(list_transactions(db, tur="gider")) == 2
    assert len(list_transactions(db, kategori="Kira")) == 1
    ocak = list_transactions(db, "2026-01-01", "2026-01-31")
    assert set(ocak["category"]) == {"Maaş", "Market"}
    # En yeni kayıt en üstte
    assert list_transactions(db).iloc[0]["category"] == "Kira"


def test_bos_liste(db):
    df = list_transactions(db)
    assert df.empty and "amount" in df.columns
