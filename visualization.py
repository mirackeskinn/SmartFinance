"""Görselleştirme modülü (Plotly).

Arayüzde gösterilen etkileşimli grafikleri üretir. Her fonksiyon bir
plotly.graph_objects.Figure döndürür; veri yoksa boş durum mesajı içeren
bir grafik verir.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from . import analysis
from .budget import ASILDI, UYARI, ButceDurumu
from .categories import GELIR, GIDER, para, yuzde

RENK_GELIR = "#2E9E6B"
RENK_GIDER = "#D9534F"
RENK_NET = "#3B6FB6"
RENK_DURUM = {"Normal": "#2E9E6B", UYARI: "#E0A800", ASILDI: "#D9534F"}
KATEGORI_PALETI = px.colors.qualitative.Set2 + px.colors.qualitative.Pastel1


def _duzen(fig: go.Figure, baslik: str, yukseklik: int = 380) -> go.Figure:
    fig.update_layout(
        title=baslik,
        height=yukseklik,
        margin=dict(l=10, r=10, t=50, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        separators=",.",
    )
    return fig


def _bos(baslik: str) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text="Gösterilecek veri yok", showarrow=False, font=dict(size=16),
                       xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _duzen(fig, baslik)


def category_pie(df: pd.DataFrame, tur: str = GIDER) -> go.Figure:
    baslik = "Kategorilere Göre Giderler" if tur == GIDER else "Kategorilere Göre Gelirler"
    kat = analysis.category_breakdown(df, tur)
    if kat.empty:
        return _bos(baslik)
    fig = px.pie(kat, names="category", values="total", hole=0.45,
                 color_discrete_sequence=KATEGORI_PALETI)
    fig.update_traces(textposition="inside", textinfo="percent+label",
                      hovertemplate="%{label}<br>%{value:,.2f} ₺<br>%{percent}<extra></extra>")
    _duzen(fig, baslik, 420)
    fig.update_layout(legend=dict(orientation="v", yanchor="middle", y=0.5, xanchor="left", x=1.02))
    return fig


def monthly_income_expense_bar(df: pd.DataFrame) -> go.Figure:
    baslik = "Aylık Gelir – Gider Karşılaştırması"
    aylik = analysis.monthly_summary(df)
    if aylik.empty:
        return _bos(baslik)
    fig = go.Figure()
    fig.add_bar(x=aylik["month"], y=aylik[GELIR], name="Gelir", marker_color=RENK_GELIR)
    fig.add_bar(x=aylik["month"], y=aylik[GIDER], name="Gider", marker_color=RENK_GIDER)
    fig.add_scatter(x=aylik["month"], y=aylik["net"], name="Net", mode="lines+markers",
                    line=dict(color=RENK_NET, width=3))
    fig.update_layout(barmode="group", yaxis_title="₺", xaxis_title="Ay")
    fig.update_xaxes(type="category")
    return _duzen(fig, baslik)


def cumulative_balance_line(df: pd.DataFrame) -> go.Figure:
    baslik = "Kümülatif Bakiye"
    if df is None or df.empty:
        return _bos(baslik)
    d = df.sort_values("date").copy()
    d["signed"] = d.apply(lambda r: r["amount"] if r["type"] == GELIR else -r["amount"], axis=1)
    gunluk = d.groupby("date")["signed"].sum().cumsum().reset_index(name="bakiye")
    fig = px.area(gunluk, x="date", y="bakiye", color_discrete_sequence=[RENK_NET])
    fig.update_layout(yaxis_title="₺", xaxis_title="Tarih")
    fig.update_xaxes(tickformat="%d.%m.%Y")
    return _duzen(fig, baslik)


def category_trend(df: pd.DataFrame) -> go.Figure:
    baslik = "Kategori Bazlı Aylık Gider Trendi"
    matris = analysis.monthly_category_matrix(df)
    if matris.empty:
        return _bos(baslik)
    uzun = matris.reset_index().melt(id_vars="category", var_name="Ay", value_name="Tutar")
    fig = px.bar(uzun, x="Ay", y="Tutar", color="category",
                 color_discrete_sequence=KATEGORI_PALETI, labels={"category": "Kategori"})
    fig.update_layout(barmode="stack", yaxis_title="₺", legend_title_text="")
    fig.update_xaxes(type="category")
    return _duzen(fig, baslik, 420)


def budget_progress(durumlar: list[ButceDurumu]) -> go.Figure:
    baslik = "Bütçe Kullanımı"
    if not durumlar:
        return _bos(baslik)
    kategoriler = [d.category for d in durumlar][::-1]
    oranlar = [min(d.ratio * 100, 150) for d in durumlar][::-1]
    renkler = [RENK_DURUM[d.status] for d in durumlar][::-1]
    metin = [f"{yuzde(d.ratio, 0)}  ({para(d.spent)} / {para(d.limit)})" for d in durumlar][::-1]
    fig = go.Figure(go.Bar(x=oranlar, y=kategoriler, orientation="h", marker_color=renkler,
                           text=metin, textposition="auto", hoverinfo="text"))
    fig.add_vline(x=100, line_dash="dash", line_color="#555")
    fig.update_layout(xaxis_title="Limit kullanımı (%)", xaxis_range=[0, 150])
    return _duzen(fig, baslik, max(260, 48 * len(durumlar) + 100))


def savings_gauge(ad: str, mevcut: float, hedef: float) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=mevcut,
        number=dict(suffix=" ₺", valueformat=",.0f"),
        gauge=dict(axis=dict(range=[0, hedef]), bar=dict(color=RENK_GELIR),
                   threshold=dict(line=dict(color=RENK_NET, width=3), value=hedef)),
        title=dict(text=ad),
    ))
    fig.update_layout(height=230, margin=dict(l=20, r=20, t=50, b=10), separators=",.")
    return fig
