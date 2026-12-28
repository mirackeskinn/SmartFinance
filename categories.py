"""Gelir ve gider kategorileri ile uygulama genelindeki sabitler."""

GELIR = "gelir"
GIDER = "gider"
ISLEM_TURLERI = (GELIR, GIDER)

GELIR_KATEGORILERI = [
    "Maaş",
    "Burs",
    "Harçlık",
    "Ek İş / Serbest Çalışma",
    "Yatırım Getirisi",
    "Kira Geliri",
    "Diğer Gelir",
]

GIDER_KATEGORILERI = [
    "Kira",
    "Faturalar",
    "Market",
    "Ulaşım",
    "Sağlık",
    "Eğitim",
    "Dışarıda Yemek",
    "Eğlence",
    "Giyim",
    "Alışveriş",
    "Abonelikler",
    "Diğer Gider",
]

# "Gereksiz / isteğe bağlı" harcama olarak değerlendirilen kategoriler.
# Finansal analiz modülü bu kategorilerdeki payı izleyerek kullanıcıyı uyarır.
ISTEGE_BAGLI_KATEGORILER = {
    "Dışarıda Yemek",
    "Eğlence",
    "Giyim",
    "Alışveriş",
    "Abonelikler",
}

# Bütçe uyarı eşiği: harcama limitin bu oranına ulaşınca "Uyarı" durumu verilir.
BUTCE_UYARI_ESIGI = 0.80

# Bütçe tablosunda tüm harcamaları kapsayan genel limit için kullanılan anahtar.
GENEL_BUTCE = "Genel"


def kategoriler(tur: str) -> list[str]:
    """İşlem türüne göre kategori listesini döndürür."""
    if tur == GELIR:
        return list(GELIR_KATEGORILERI)
    if tur == GIDER:
        return list(GIDER_KATEGORILERI)
    raise ValueError(f"Geçersiz işlem türü: {tur!r}")


def para(x: float) -> str:
    """1234.5 -> '1.234,50 ₺' (Türkçe sayı biçimi)."""
    metin = f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{metin} ₺"


def yuzde(oran: float, basamak: int = 1) -> str:
    """0.473 -> '%47,3' (Türkçe yüzde biçimi)."""
    return "%" + f"{oran * 100:.{basamak}f}".replace(".", ",")
