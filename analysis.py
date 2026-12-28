"""Finansal Analiz modülü.

Pandas ile işlem verilerini özetler: toplamlar, kategori dağılımı, aylık
karşılaştırmalar, isteğe bağlı (gereksiz) harcama tespiti ve öneriler.
Tüm fonksiyonlar transactions.list_transactions() çıktısıyla çalışır.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .categories import GELIR, GIDER, ISTEGE_BAGLI_KATEGORILER, para, yuzde


@dataclass
class FinansalOzet:
    total_income: float
    total_expense: float
    net: float
    savings_rate: float          # net / gelir (0–1), gelir yoksa 0
    transaction_count: int
    avg_daily_expense: float


def _bos_mu(df: pd.DataFrame) -> bool:
    return df is None or df.empty


def summary(df: pd.DataFrame) -> FinansalOzet:
    if _bos_mu(df):
        return FinansalOzet(0.0, 0.0, 0.0, 0.0, 0, 0.0)
    gelir = float(df.loc[df["type"] == GELIR, "amount"].sum())
    gider = float(df.loc[df["type"] == GIDER, "amount"].sum())
    net = gelir - gider
    gun_sayisi = max((df["date"].max() - df["date"].min()).days + 1, 1)
    return FinansalOzet(
        total_income=round(gelir, 2),
        total_expense=round(gider, 2),
        net=round(net, 2),
        savings_rate=round(net / gelir, 4) if gelir > 0 else 0.0,
        transaction_count=int(len(df)),
        avg_daily_expense=round(gider / gun_sayisi, 2),
    )


def category_breakdown(df: pd.DataFrame, tur: str = GIDER) -> pd.DataFrame:
    """Kategori bazında toplam, işlem sayısı ve yüzde payı."""
    sutunlar = ["category", "total", "count", "share"]
    if _bos_mu(df):
        return pd.DataFrame(columns=sutunlar)
    alt = df[df["type"] == tur]
    if alt.empty:
        return pd.DataFrame(columns=sutunlar)
    grup = (
        alt.groupby("category")["amount"]
        .agg(total="sum", count="count")
        .reset_index()
        .sort_values("total", ascending=False)
    )
    grup["share"] = grup["total"] / grup["total"].sum()
    grup["total"] = grup["total"].round(2)
    return grup.reset_index(drop=True)[sutunlar]


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Her ay için gelir, gider, net ve birikim oranı."""
    sutunlar = ["month", "gelir", "gider", "net", "savings_rate"]
    if _bos_mu(df):
        return pd.DataFrame(columns=sutunlar)
    tablo = (
        df.assign(month=df["date"].dt.strftime("%Y-%m"))
        .pivot_table(index="month", columns="type", values="amount", aggfunc="sum", fill_value=0)
        .reindex(columns=[GELIR, GIDER], fill_value=0)
        .reset_index()
        .sort_values("month")
    )
    tablo["net"] = tablo[GELIR] - tablo[GIDER]
    tablo["savings_rate"] = tablo.apply(
        lambda r: r["net"] / r[GELIR] if r[GELIR] > 0 else 0.0, axis=1
    )
    tablo.columns.name = None
    return tablo.reset_index(drop=True)[sutunlar].round(4)


def monthly_category_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Satırlar kategori, sütunlar ay olacak şekilde gider matrisi."""
    if _bos_mu(df):
        return pd.DataFrame()
    gider = df[df["type"] == GIDER]
    if gider.empty:
        return pd.DataFrame()
    m = gider.assign(month=gider["date"].dt.strftime("%Y-%m")).pivot_table(
        index="category", columns="month", values="amount", aggfunc="sum", fill_value=0
    )
    m.columns.name = None
    return m.round(2)


def month_over_month(df: pd.DataFrame, ay: str) -> pd.DataFrame:
    """Belirtilen ayın kategori giderlerini bir önceki ayla karşılaştırır."""
    sutunlar = ["category", "previous", "current", "change", "change_pct"]
    matris = monthly_category_matrix(df)
    onceki = (pd.Period(ay, freq="M") - 1).strftime("%Y-%m")
    if matris.empty:
        return pd.DataFrame(columns=sutunlar)
    simdi = matris[ay] if ay in matris.columns else pd.Series(0.0, index=matris.index)
    once = matris[onceki] if onceki in matris.columns else pd.Series(0.0, index=matris.index)
    sonuc = pd.DataFrame({"previous": once, "current": simdi})
    sonuc = sonuc[(sonuc["previous"] > 0) | (sonuc["current"] > 0)]
    sonuc["change"] = sonuc["current"] - sonuc["previous"]
    sonuc["change_pct"] = sonuc.apply(
        lambda r: r["change"] / r["previous"] if r["previous"] > 0 else None, axis=1
    )
    sonuc = sonuc.reset_index().rename(columns={"index": "category"})
    return sonuc.sort_values("change", ascending=False).reset_index(drop=True)[sutunlar]


def discretionary_spending(df: pd.DataFrame) -> dict:
    """İsteğe bağlı (gereksiz olabilecek) harcamaların toplamı ve toplam giderdeki payı."""
    if _bos_mu(df):
        return {"total": 0.0, "share": 0.0, "by_category": {}}
    gider = df[df["type"] == GIDER]
    toplam_gider = float(gider["amount"].sum())
    istege = gider[gider["category"].isin(ISTEGE_BAGLI_KATEGORILER)]
    toplam = float(istege["amount"].sum())
    return {
        "total": round(toplam, 2),
        "share": round(toplam / toplam_gider, 4) if toplam_gider else 0.0,
        "by_category": istege.groupby("category")["amount"].sum().round(2)
                             .sort_values(ascending=False).to_dict(),
    }


def top_expenses(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    if _bos_mu(df):
        return pd.DataFrame(columns=["date", "category", "description", "amount"])
    return (
        df[df["type"] == GIDER]
        .nlargest(n, "amount")[["date", "category", "description", "amount"]]
        .reset_index(drop=True)
    )


def average_monthly_savings(df: pd.DataFrame, son_ay: int = 3) -> float:
    """Son N ayın ortalama net birikimi (birikim planı için kullanılır)."""
    aylik = monthly_summary(df)
    if aylik.empty:
        return 0.0
    return round(float(aylik.tail(son_ay)["net"].mean()), 2)


def generate_insights(df: pd.DataFrame, ay: str | None = None) -> list[str]:
    """Verilerden kullanıcıya yönelik kısa, anlaşılır öneriler üretir."""
    oneriler: list[str] = []
    if _bos_mu(df):
        return ["Henüz kayıt yok. Gelir ve giderlerinizi ekleyerek başlayın."]

    oz = summary(df)
    if oz.total_income > 0:
        oran = oz.savings_rate * 100
        if oz.net < 0:
            oneriler.append(
                f"Giderleriniz gelirinizi {para(abs(oz.net))} aşıyor. "
                "Harcamalarınızı gözden geçirmeniz önerilir."
            )
        elif oran < 10:
            oneriler.append(
                f"Birikim oranınız {yuzde(oz.savings_rate)}. Uzmanlar gelirin en az %10-20'sinin "
                "biriktirilmesini önerir."
            )
        else:
            oneriler.append(f"Birikim oranınız {yuzde(oz.savings_rate)}, iyi gidiyorsunuz.")

    kat = category_breakdown(df)
    if not kat.empty:
        ilk = kat.iloc[0]
        oneriler.append(
            f"En çok harcama yaptığınız kategori '{ilk['category']}' "
            f"(toplam giderin {yuzde(ilk['share'])}'i)."
        )

    ist = discretionary_spending(df)
    if ist["share"] >= 0.30:
        en_buyuk = next(iter(ist["by_category"]), None)
        oneriler.append(
            f"İsteğe bağlı harcamalar giderlerinizin {yuzde(ist['share'])}'ini oluşturuyor"
            + (f"; özellikle '{en_buyuk}' kategorisine dikkat edin." if en_buyuk else ".")
        )

    if ay:
        degisim = month_over_month(df, ay)
        artan = degisim[(degisim["change_pct"].notna()) & (degisim["change_pct"] >= 0.25)
                        & (degisim["change"] >= 250)]
        for _, r in artan.head(2).iterrows():
            oneriler.append(
                f"'{r['category']}' harcamanız geçen aya göre {yuzde(r['change_pct'], 0)} "
                f"arttı (+{para(r['change'])})."
            )
    return oneriler
