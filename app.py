"""SmartFinance – Streamlit kullanıcı arayüzü.

Çalıştırmak için:  streamlit run app.py
"""

from __future__ import annotations

import os
import tempfile
import uuid
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st

from smartfinance import analysis, budget, savings, visualization as viz
from smartfinance.categories import (GELIR, GENEL_BUTCE, GIDER, GIDER_KATEGORILERI,
                                     kategoriler, para, yuzde)
from smartfinance.database import Database
from smartfinance.reporting import generate_pdf_report
from smartfinance.sample_data import load_sample_data
from smartfinance.transactions import (DogrulamaHatasi, add_transaction,
                                       delete_transaction, list_transactions,
                                       update_transaction)

st.set_page_config(page_title="SmartFinance", page_icon="💰", layout="wide")

AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
             "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def demo_modu() -> bool:
    """Herkese açık sunucuda (Streamlit Community Cloud) çalışılıyor mu?

    Bulut sürümünde tüm ziyaretçiler aynı sunucuyu paylaştığı için her
    ziyaretçiye kendi geçici veritabanı verilir; böylece kimse başkasının
    verisini göremez veya silemez. Yerel kurulumda veriler kalıcıdır.
    """
    return os.environ.get("SMARTFINANCE_DEMO") == "1" or Path.cwd().as_posix().startswith("/mount/src")


@st.cache_resource
def yerel_veritabani() -> Database:
    return Database()


def veritabani() -> Database:
    if not demo_modu():
        return yerel_veritabani()
    if "demo_db" not in st.session_state:
        yol = Path(tempfile.gettempdir()) / f"smartfinance_{uuid.uuid4().hex}.db"
        st.session_state.demo_db = Database(yol)
        load_sample_data(st.session_state.demo_db)
    return st.session_state.demo_db


db = veritabani()


def ay_etiketi(ay: str) -> str:
    y, m = ay.split("-")
    return f"{AY_ADLARI[int(m) - 1]} {y}"


def ay_secenekleri(geri: int = 12, ileri: int = 2) -> list[str]:
    bugun = pd.Period(date.today(), freq="M")
    return [(bugun + i).strftime("%Y-%m") for i in range(ileri, -geri - 1, -1)]


def ay_araligi(ay: str) -> tuple[date, date]:
    p = pd.Period(ay, freq="M")
    return p.start_time.date(), p.end_time.date()


# ----------------------------------------------------------------- Kenar çubuğu
with st.sidebar:
    st.title("💰 SmartFinance")
    st.caption("Kişisel Finans ve Bütçe Yönetim Sistemi")
    sayfa = st.radio(
        "Menü",
        ["📊 Gösterge Paneli", "💸 Gelir-Gider", "🎯 Bütçe", "🏦 Birikim",
         "🔍 Finansal Analiz", "📄 Raporlar"],
        label_visibility="collapsed",
    )
    st.divider()
    if demo_modu():
        st.info("🌐 **Çevrimiçi demo.** Örnek verilerle başladınız. Eklediğiniz kayıtlar "
                "yalnızca bu oturumda tutulur ve başkaları tarafından görülmez. "
                "Kalıcı kullanım için uygulamayı bilgisayarınıza kurun (GitHub'daki README).")
    with st.expander("⚙️ Demo verisi"):
        st.caption("Son 6 aya ait örnek kayıtları yükler. **Mevcut tüm veriler silinir.**")
        if st.button("Demo verisini yükle", width="stretch"):
            n = load_sample_data(db)
            st.success(f"{n} örnek işlem yüklendi.")
            st.rerun()


# ------------------------------------------------------------ Gösterge Paneli
def gosterge_paneli() -> None:
    st.header("📊 Gösterge Paneli")
    secenekler = ay_secenekleri()
    ay = st.selectbox("Ay", secenekler, index=secenekler.index(date.today().strftime("%Y-%m")),
                      format_func=ay_etiketi)
    bas, son = ay_araligi(ay)
    df_ay = list_transactions(db, bas, son)
    oz = analysis.summary(df_ay)

    onceki_ay = (pd.Period(ay, freq="M") - 1).strftime("%Y-%m")
    oz_once = analysis.summary(list_transactions(db, *ay_araligi(onceki_ay)))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Toplam Gelir", para(oz.total_income),
              delta=para(oz.total_income - oz_once.total_income) if oz_once.transaction_count else None)
    c2.metric("Toplam Gider", para(oz.total_expense),
              delta=para(oz.total_expense - oz_once.total_expense) if oz_once.transaction_count else None,
              delta_color="inverse")
    c3.metric("Net Durum", para(oz.net))
    c4.metric("Birikim Oranı", yuzde(oz.savings_rate))

    uyarilar = budget.budget_alerts(db, ay)
    for u in uyarilar:
        st.warning(u, icon="⚠️")

    sol, sag = st.columns(2)
    sol.plotly_chart(viz.category_pie(df_ay), width="stretch")
    sag.plotly_chart(viz.budget_progress(budget.check_budget_status(db, ay)),
                     width="stretch")

    df_tum = list_transactions(db)
    st.plotly_chart(viz.monthly_income_expense_bar(df_tum), width="stretch")

    st.subheader("Son işlemler")
    tablo_goster(df_ay.head(10))


def tablo_goster(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Kayıt bulunamadı.")
        return
    gosterim = df.copy()
    gosterim["type"] = gosterim["type"].map({GELIR: "🟢 Gelir", GIDER: "🔴 Gider"})
    gosterim["date"] = gosterim["date"].dt.strftime("%d.%m.%Y")
    gosterim["amount"] = gosterim["amount"].map(para)
    st.dataframe(
        gosterim.rename(columns={"id": "No", "type": "Tür", "amount": "Tutar",
                                 "category": "Kategori", "description": "Açıklama",
                                 "date": "Tarih"}),
        hide_index=True, width="stretch",
        column_config={"Tutar": st.column_config.TextColumn(alignment="right")},
    )


# -------------------------------------------------------------- Gelir-Gider
def gelir_gider() -> None:
    st.header("💸 Gelir-Gider Yönetimi")
    sekme_ekle, sekme_liste, sekme_duzenle = st.tabs(["➕ Yeni İşlem", "📋 İşlemler", "✏️ Düzenle / Sil"])

    with sekme_ekle:
        tur = st.radio("İşlem türü", [GIDER, GELIR], horizontal=True,
                       format_func=lambda t: "Gider" if t == GIDER else "Gelir")
        with st.form("islem_ekle", clear_on_submit=True):
            c1, c2 = st.columns(2)
            tutar = c1.number_input("Tutar (₺)", min_value=0.0, step=50.0, format="%.2f")
            kategori = c2.selectbox("Kategori", kategoriler(tur))
            c3, c4 = st.columns(2)
            tarih = c3.date_input("Tarih", value=date.today(), format="DD.MM.YYYY")
            aciklama = c4.text_input("Açıklama (isteğe bağlı)")
            if st.form_submit_button("Kaydet", type="primary"):
                try:
                    add_transaction(db, tur, tutar, kategori, tarih, aciklama)
                    st.success("İşlem kaydedildi.")
                    for u in budget.budget_alerts(db, tarih.strftime("%Y-%m")):
                        st.warning(u, icon="⚠️")
                except DogrulamaHatasi as e:
                    st.error(str(e))

    with sekme_liste:
        c1, c2, c3, c4 = st.columns(4)
        bas = c1.date_input("Başlangıç", value=date.today().replace(day=1) - timedelta(days=60),
                            format="DD.MM.YYYY")
        son = c2.date_input("Bitiş", value=date.today(), format="DD.MM.YYYY")
        tur_f = c3.selectbox("Tür", ["Tümü", "Gelir", "Gider"])
        tur_kod = {"Tümü": None, "Gelir": GELIR, "Gider": GIDER}[tur_f]
        kat_listesi = kategoriler(tur_kod) if tur_kod else kategoriler(GELIR) + kategoriler(GIDER)
        kat_f = c4.selectbox("Kategori", ["Tümü"] + kat_listesi)
        df = list_transactions(db, bas, son, tur_kod, None if kat_f == "Tümü" else kat_f)
        oz = analysis.summary(df)
        st.caption(f"{oz.transaction_count} işlem • Gelir: {para(oz.total_income)} • "
                   f"Gider: {para(oz.total_expense)} • Net: {para(oz.net)}")
        tablo_goster(df)
        if not df.empty:
            csv = df.assign(date=df["date"].dt.strftime("%Y-%m-%d")).to_csv(index=False).encode("utf-8-sig")
            st.download_button("CSV olarak indir", csv, "islemler.csv", "text/csv")

    with sekme_duzenle:
        df = list_transactions(db)
        if df.empty:
            st.info("Düzenlenecek işlem yok.")
            return
        secim = st.selectbox(
            "İşlem seç", df["id"].tolist(),
            format_func=lambda i: (lambda r: f"#{i} • {r['date']:%d.%m.%Y} • {r['category']} • "
                                             f"{para(r['amount'])}")(df.set_index("id").loc[i]),
        )
        r = df.set_index("id").loc[secim]
        with st.form("islem_duzenle"):
            c1, c2 = st.columns(2)
            yeni_tur = c1.selectbox("Tür", [GELIR, GIDER], index=[GELIR, GIDER].index(r["type"]),
                                    format_func=lambda t: t.capitalize())
            katlar = kategoriler(yeni_tur)
            yeni_kat = c2.selectbox("Kategori", katlar,
                                    index=katlar.index(r["category"]) if r["category"] in katlar else 0)
            c3, c4, c5 = st.columns(3)
            yeni_tutar = c3.number_input("Tutar (₺)", value=float(r["amount"]), min_value=0.0,
                                         format="%.2f")
            yeni_tarih = c4.date_input("Tarih", value=r["date"].date(), format="DD.MM.YYYY")
            yeni_acik = c5.text_input("Açıklama", value=r["description"] or "")
            b1, b2 = st.columns(2)
            guncelle = b1.form_submit_button("Güncelle", type="primary")
            sil = b2.form_submit_button("🗑️ Sil")
        if guncelle:
            try:
                update_transaction(db, secim, yeni_tur, yeni_tutar, yeni_kat, yeni_tarih, yeni_acik)
                st.success("İşlem güncellendi.")
                st.rerun()
            except DogrulamaHatasi as e:
                st.error(str(e))
        if sil:
            delete_transaction(db, secim)
            st.success("İşlem silindi.")
            st.rerun()


# ------------------------------------------------------------------- Bütçe
def butce() -> None:
    st.header("🎯 Bütçe Yönetimi")
    secenekler = ay_secenekleri()
    ay = st.selectbox("Ay", secenekler, index=secenekler.index(date.today().strftime("%Y-%m")),
                      format_func=ay_etiketi)

    sol, sag = st.columns([1, 2])
    with sol:
        st.subheader("Limit tanımla")
        with st.form("butce_form"):
            kat = st.selectbox("Kategori", [GENEL_BUTCE] + GIDER_KATEGORILERI,
                               help="'Genel' tüm giderleri kapsayan toplam aylık bütçedir.")
            limit = st.number_input("Aylık limit (₺)", min_value=0.0, step=100.0, format="%.2f")
            if st.form_submit_button("Kaydet", type="primary"):
                try:
                    budget.set_budget(db, ay, kat, limit)
                    st.success(f"{kat} bütçesi kaydedildi.")
                except DogrulamaHatasi as e:
                    st.error(str(e))

        onceki = (pd.Period(ay, freq="M") - 1).strftime("%Y-%m")
        if st.button(f"{ay_etiketi(onceki)} bütçesini bu aya kopyala"):
            n = budget.copy_budgets(db, onceki, ay)
            st.success(f"{n} bütçe kopyalandı.") if n else st.info("Önceki ayda bütçe yok.")

    with sag:
        durumlar = budget.check_budget_status(db, ay)
        st.plotly_chart(viz.budget_progress(durumlar), width="stretch")

    if durumlar:
        tablo = pd.DataFrame([{
            "Kategori": d.category, "Limit": para(d.limit), "Harcanan": para(d.spent),
            "Kalan": para(d.remaining), "Kullanım": round(d.ratio * 100),
            "Durum": {"Normal": "🟢 Normal", "Uyarı": "🟡 Uyarı", "Aşıldı": "🔴 Aşıldı"}[d.status],
        } for d in durumlar])
        sag_hizali = st.column_config.TextColumn(alignment="right")
        st.dataframe(tablo, hide_index=True, width="stretch", column_config={
            "Limit": sag_hizali, "Harcanan": sag_hizali, "Kalan": sag_hizali,
            "Kullanım": st.column_config.ProgressColumn(format="%%%d", min_value=0, max_value=100),
        })
        silinecek = st.selectbox("Bütçe sil", ["—"] + [d.category for d in durumlar])
        if silinecek != "—" and st.button("Seçili bütçeyi sil"):
            budget.delete_budget(db, ay, silinecek)
            st.rerun()
    else:
        st.info("Bu ay için bütçe tanımlanmamış.")


# ----------------------------------------------------------------- Birikim
def birikim() -> None:
    st.header("🏦 Birikim Yönetimi")
    ort = analysis.average_monthly_savings(list_transactions(db))
    st.caption(f"Son 3 ayın ortalama net birikimi: **{para(ort)}** "
               "(planlarda hedefe yetişip yetişemeyeceğinizi hesaplamak için kullanılır)")

    with st.expander("➕ Yeni birikim hedefi", expanded=not savings.list_goals(db)):
        with st.form("hedef_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            ad = c1.text_input("Hedef adı", placeholder="ör. Yaz tatili")
            hedef = c2.number_input("Hedef tutar (₺)", min_value=0.0, step=1000.0, format="%.2f")
            c3, c4, c5 = st.columns(3)
            baslangic = c3.number_input("Şu anki birikim (₺)", min_value=0.0, step=500.0, format="%.2f")
            tarihli = c4.checkbox("Hedef tarihi var", value=True)
            tarih = c5.date_input("Hedef tarihi", value=date.today() + timedelta(days=180),
                                  format="DD.MM.YYYY")
            if st.form_submit_button("Oluştur", type="primary"):
                try:
                    savings.create_goal(db, ad, hedef, tarih if tarihli else None, baslangic)
                    st.success("Hedef oluşturuldu.")
                    st.rerun()
                except DogrulamaHatasi as e:
                    st.error(str(e))

    for h in savings.list_goals(db):
        plan = savings.calculate_plan(h, aylik_ortalama_birikim=ort)
        with st.container(border=True):
            sol, sag = st.columns([1, 2])
            sol.plotly_chart(viz.savings_gauge(h.name, h.current_amount, h.target_amount),
                             width="stretch", key=f"gauge_{h.id}")
            with sag:
                st.subheader(("✅ " if h.completed else "") + h.name)
                st.progress(h.progress, text=f"{yuzde(h.progress, 0)} • "
                            f"{para(h.current_amount)} / {para(h.target_amount)}")
                m1, m2, m3 = st.columns(3)
                m1.metric("Kalan", para(plan.remaining))
                m2.metric("Aylık gereken", para(plan.monthly_required) if plan.monthly_required is not None else "–")
                m3.metric("Hedef tarihi", date.fromisoformat(h.target_date).strftime("%d.%m.%Y")
                          if h.target_date else "–")
                (st.success if plan.on_track else st.warning if plan.on_track is False else st.info)(plan.message)

                c1, c2, c3 = st.columns([2, 1, 1])
                tutar = c1.number_input("Tutar", min_value=0.0, step=500.0, key=f"t_{h.id}",
                                        label_visibility="collapsed")
                if c2.button("Para ekle", key=f"e_{h.id}"):
                    try:
                        savings.add_contribution(db, h.id, tutar)
                        st.rerun()
                    except DogrulamaHatasi as e:
                        st.error(str(e))
                if c3.button("Para çek", key=f"c_{h.id}"):
                    try:
                        savings.add_contribution(db, h.id, -tutar)
                        st.rerun()
                    except DogrulamaHatasi as e:
                        st.error(str(e))
                if st.button("🗑️ Hedefi sil", key=f"s_{h.id}"):
                    savings.delete_goal(db, h.id)
                    st.rerun()


# --------------------------------------------------------- Finansal Analiz
def finansal_analiz() -> None:
    st.header("🔍 Finansal Analiz")
    c1, c2 = st.columns(2)
    bas = c1.date_input("Başlangıç", value=(pd.Period(date.today(), freq="M") - 5).start_time.date(),
                        format="DD.MM.YYYY")
    son = c2.date_input("Bitiş", value=date.today(), format="DD.MM.YYYY")
    df = list_transactions(db, bas, son)
    oz = analysis.summary(df)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Toplam Gelir", para(oz.total_income))
    m2.metric("Toplam Gider", para(oz.total_expense))
    m3.metric("Ortalama Günlük Gider", para(oz.avg_daily_expense))
    m4.metric("Birikim Oranı", yuzde(oz.savings_rate))

    st.subheader("💡 Öneriler")
    for o in analysis.generate_insights(df, son.strftime("%Y-%m")):
        st.markdown(f"- {o}")

    st.plotly_chart(viz.category_trend(df), width="stretch")
    sol, sag = st.columns(2)
    sol.plotly_chart(viz.cumulative_balance_line(df), width="stretch")
    sag.plotly_chart(viz.category_pie(df, GELIR), width="stretch")

    st.subheader("İsteğe bağlı (gereksiz olabilecek) harcamalar")
    ist = analysis.discretionary_spending(df)
    st.write(f"Toplam **{para(ist['total'])}** — giderlerin **{yuzde(ist['share'])}**'i")
    if ist["by_category"]:
        st.bar_chart(pd.Series(ist["by_category"], name="Tutar (₺)"))

    st.subheader("Geçen aya göre değişim")
    ay = son.strftime("%Y-%m")
    degisim = analysis.month_over_month(list_transactions(db), ay)
    if degisim.empty:
        st.info("Karşılaştırma için yeterli veri yok.")
    else:
        gosterim = pd.DataFrame({
            "Kategori": degisim["category"],
            "Önceki Ay": degisim["previous"].map(para),
            "Bu Ay": degisim["current"].map(para),
            "Fark": degisim["change"].map(lambda x: ("+" if x > 0 else "") + para(x)),
            "Değişim": degisim["change_pct"].map(lambda x: "yeni" if pd.isna(x) else yuzde(x, 0)),
        })
        sag_hizali = st.column_config.TextColumn(alignment="right")
        st.dataframe(gosterim, hide_index=True, width="stretch",
                     column_config={c: sag_hizali for c in ["Önceki Ay", "Bu Ay", "Fark", "Değişim"]})

    st.subheader("En büyük 5 harcama")
    enb = analysis.top_expenses(df)
    if not enb.empty:
        enb["date"] = enb["date"].dt.strftime("%d.%m.%Y")
        enb["amount"] = enb["amount"].map(para)
    st.dataframe(enb.rename(columns={"date": "Tarih", "category": "Kategori",
                                     "description": "Açıklama", "amount": "Tutar"}),
                 hide_index=True, width="stretch")


# ----------------------------------------------------------------- Raporlar
def raporlar() -> None:
    st.header("📄 Raporlama")
    st.write("Seçtiğiniz dönem için özet, grafikler, bütçe durumu, birikim hedefleri ve "
             "öneriler içeren bir PDF raporu oluşturun.")
    c1, c2, c3 = st.columns(3)
    bas = c1.date_input("Başlangıç", value=(pd.Period(date.today(), freq="M") - 2).start_time.date(),
                        format="DD.MM.YYYY")
    son = c2.date_input("Bitiş", value=date.today(), format="DD.MM.YYYY")
    ad = c3.text_input("Rapordaki ad (isteğe bağlı)")
    if bas > son:
        st.error("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
        return
    if st.button("Raporu oluştur", type="primary"):
        pdf = generate_pdf_report(db, bas, son, kullanici_adi=ad)
        st.success("Rapor hazır.")
        st.download_button("📥 PDF'i indir", pdf,
                           file_name=f"SmartFinance_Rapor_{bas:%Y%m%d}_{son:%Y%m%d}.pdf",
                           mime="application/pdf")


{
    "📊 Gösterge Paneli": gosterge_paneli,
    "💸 Gelir-Gider": gelir_gider,
    "🎯 Bütçe": butce,
    "🏦 Birikim": birikim,
    "🔍 Finansal Analiz": finansal_analiz,
    "📄 Raporlar": raporlar,
}[sayfa]()
