"""Raporlama modülü (ReportLab).

Seçilen dönem için finansal özet, kategori dağılımı (pasta grafik), aylık
karşılaştırma (çubuk grafik), bütçe durumu, birikim hedefleri ve önerileri
içeren bir PDF raporu üretir. Türkçe karakterler için proje içindeki
DejaVu Sans fontu kullanılır.
"""

from __future__ import annotations

import io
from datetime import date, datetime
from pathlib import Path

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from . import analysis, budget, savings
from .categories import GELIR, GIDER, para, yuzde
from .database import Database
from .transactions import list_transactions

FONT_DIZINI = Path(__file__).resolve().parent / "fonts"
FONT, FONT_KALIN = "Helvetica", "Helvetica-Bold"

ANA_RENK = colors.HexColor("#3B6FB6")
GRAFIK_RENKLERI = [colors.HexColor(c) for c in (
    "#3B6FB6", "#D9534F", "#2E9E6B", "#E0A800", "#8E6CC2", "#17A2B8",
    "#F28E2B", "#6C757D", "#B07AA1", "#59A14F", "#EDC948", "#9C755F")]


def _fontlari_kaydet() -> None:
    global FONT, FONT_KALIN
    if FONT == "DejaVu":
        return
    try:
        pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIZINI / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIZINI / "DejaVuSans-Bold.ttf")))
        FONT, FONT_KALIN = "DejaVu", "DejaVu-Bold"
    except Exception:  # Font bulunamazsa Helvetica ile devam edilir
        pass


def _stiller():
    s = getSampleStyleSheet()
    return {
        "baslik": ParagraphStyle("baslik", parent=s["Title"], fontName=FONT_KALIN,
                                 fontSize=20, textColor=ANA_RENK, spaceAfter=4),
        "alt": ParagraphStyle("alt", parent=s["Normal"], fontName=FONT, fontSize=10,
                              alignment=TA_CENTER, textColor=colors.grey),
        "h2": ParagraphStyle("h2", parent=s["Heading2"], fontName=FONT_KALIN, fontSize=13,
                             textColor=ANA_RENK, spaceBefore=12, spaceAfter=6),
        "metin": ParagraphStyle("metin", parent=s["Normal"], fontName=FONT, fontSize=10,
                                leading=14),
    }


def _tablo(veri: list[list], sutun_genislik: list[float], sag_hizali: tuple[int, ...] = ()) -> Table:
    t = Table(veri, colWidths=sutun_genislik, repeatRows=1)
    stil = [
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTNAME", (0, 0), (-1, 0), FONT_KALIN),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), ANA_RENK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F5FA")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D0DC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for i in sag_hizali:
        stil.append(("ALIGN", (i, 0), (i, -1), "RIGHT"))
    t.setStyle(TableStyle(stil))
    return t


def _pasta_grafik(kat) -> Drawing:
    d = Drawing(16 * cm, 6.5 * cm)
    pie = Pie()
    pie.x, pie.y, pie.width, pie.height = 0.5 * cm, 0.5 * cm, 5.5 * cm, 5.5 * cm
    ilk = kat.head(8)
    pie.data = [float(v) for v in ilk["total"]]
    pie.labels = None
    pie.slices.strokeColor = colors.white
    pie.slices.strokeWidth = 1
    for i in range(len(pie.data)):
        pie.slices[i].fillColor = GRAFIK_RENKLERI[i % len(GRAFIK_RENKLERI)]
    d.add(pie)
    lej = Legend()
    lej.x, lej.y = 7.5 * cm, 6 * cm
    lej.fontName, lej.fontSize = FONT, 9
    lej.dy, lej.deltay = 8, 14
    lej.alignment = "right"
    lej.columnMaximum = 10
    lej.colorNamePairs = [
        (GRAFIK_RENKLERI[i % len(GRAFIK_RENKLERI)],
         f"{r['category']}  –  {para(r['total'])}  ({yuzde(r['share'])})")
        for i, (_, r) in enumerate(ilk.iterrows())
    ]
    d.add(lej)
    return d


def _cubuk_grafik(aylik) -> Drawing:
    d = Drawing(16 * cm, 6.5 * cm)
    bc = VerticalBarChart()
    bc.x, bc.y, bc.width, bc.height = 1.8 * cm, 1 * cm, 13.5 * cm, 4.8 * cm
    bc.data = [list(aylik[GELIR].astype(float)), list(aylik[GIDER].astype(float))]
    bc.categoryAxis.categoryNames = list(aylik["month"])
    bc.categoryAxis.labels.fontName = FONT
    bc.categoryAxis.labels.fontSize = 8
    bc.valueAxis.labels.fontName = FONT
    bc.valueAxis.labels.fontSize = 8
    bc.valueAxis.valueMin = 0
    bc.bars[0].fillColor = colors.HexColor("#2E9E6B")
    bc.bars[1].fillColor = colors.HexColor("#D9534F")
    bc.groupSpacing = 8
    d.add(bc)
    lej = Legend()
    lej.x, lej.y = 12 * cm, 6.4 * cm
    lej.fontName, lej.fontSize = FONT, 9
    lej.columnMaximum = 1
    lej.colorNamePairs = [(colors.HexColor("#2E9E6B"), "Gelir"),
                          (colors.HexColor("#D9534F"), "Gider")]
    d.add(lej)
    return d


def generate_pdf_report(
    db: Database,
    baslangic: date | str,
    bitis: date | str,
    cikti: str | Path | None = None,
    kullanici_adi: str = "",
) -> bytes:
    """PDF raporu üretir. `cikti` verilirse dosyaya da yazar; PDF baytlarını döndürür."""
    _fontlari_kaydet()
    st = _stiller()
    df = list_transactions(db, baslangic, bitis)
    oz = analysis.summary(df)

    tampon = io.BytesIO()
    doc = SimpleDocTemplate(tampon, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="SmartFinance Finansal Rapor", author="SmartFinance")
    genislik = A4[0] - 4 * cm
    ogeler = [
        Paragraph("SmartFinance Finansal Rapor", st["baslik"]),
        Paragraph(
            f"Dönem: {baslangic} – {bitis}"
            + (f"  •  Kullanıcı: {kullanici_adi}" if kullanici_adi else "")
            + f"  •  Oluşturulma: {datetime.now():%d.%m.%Y %H:%M}",
            st["alt"],
        ),
        Spacer(1, 0.5 * cm),
        Paragraph("1. Genel Özet", st["h2"]),
    ]

    ozet_veri = [
        ["Gösterge", "Değer"],
        ["Toplam Gelir", para(oz.total_income)],
        ["Toplam Gider", para(oz.total_expense)],
        ["Net Durum", para(oz.net)],
        ["Birikim Oranı", yuzde(oz.savings_rate, 1)],
        ["Ortalama Günlük Gider", para(oz.avg_daily_expense)],
        ["İşlem Sayısı", str(oz.transaction_count)],
    ]
    ogeler.append(_tablo(ozet_veri, [genislik * 0.6, genislik * 0.4], sag_hizali=(1,)))

    # Kategori dağılımı
    kat = analysis.category_breakdown(df)
    ogeler.append(Paragraph("2. Kategorilere Göre Giderler", st["h2"]))
    if kat.empty:
        ogeler.append(Paragraph("Bu dönemde gider kaydı bulunmuyor.", st["metin"]))
    else:
        ogeler[-1] = KeepTogether([ogeler[-1], _pasta_grafik(kat)])
        veri = [["Kategori", "İşlem", "Tutar", "Pay"]] + [
            [r["category"], str(int(r["count"])), para(r["total"]), yuzde(r['share'], 1)]
            for _, r in kat.iterrows()
        ]
        ogeler.append(_tablo(veri, [genislik * 0.4, genislik * 0.15, genislik * 0.27,
                                    genislik * 0.18], sag_hizali=(1, 2, 3)))

    # Aylık karşılaştırma
    aylik = analysis.monthly_summary(df)
    ogeler.append(Paragraph("3. Aylık Gelir – Gider Karşılaştırması", st["h2"]))
    if aylik.empty:
        ogeler.append(Paragraph("Veri yok.", st["metin"]))
    else:
        ogeler[-1] = KeepTogether([ogeler[-1], _cubuk_grafik(aylik)])
        veri = [["Ay", "Gelir", "Gider", "Net", "Birikim Oranı"]] + [
            [r["month"], para(r[GELIR]), para(r[GIDER]), para(r["net"]),
             yuzde(r['savings_rate'], 1)]
            for _, r in aylik.iterrows()
        ]
        ogeler.append(_tablo(veri, [genislik * 0.16] + [genislik * 0.21] * 4,
                             sag_hizali=(1, 2, 3, 4)))

    # Bütçe durumu (dönemin son ayı)
    son_ay = str(bitis)[:7]
    durumlar = budget.check_budget_status(db, son_ay)
    ogeler.append(Paragraph(f"4. Bütçe Durumu ({son_ay})", st["h2"]))
    if not durumlar:
        ogeler.append(Paragraph("Bu ay için tanımlı bütçe bulunmuyor.", st["metin"]))
    else:
        veri = [["Kategori", "Limit", "Harcanan", "Kalan", "Durum"]] + [
            [d.category, para(d.limit), para(d.spent), para(d.remaining), d.status]
            for d in durumlar
        ]
        t = _tablo(veri, [genislik * 0.26, genislik * 0.19, genislik * 0.19, genislik * 0.19,
                          genislik * 0.17], sag_hizali=(1, 2, 3))
        for i, d in enumerate(durumlar, start=1):
            renk = {"Aşıldı": "#D9534F", "Uyarı": "#E0A800"}.get(d.status)
            if renk:
                t.setStyle(TableStyle([("TEXTCOLOR", (4, i), (4, i), colors.HexColor(renk)),
                                       ("FONTNAME", (4, i), (4, i), FONT_KALIN)]))
        ogeler.append(t)

    # Birikim hedefleri
    hedefler = savings.list_goals(db)
    ogeler.append(Paragraph("5. Birikim Hedefleri", st["h2"]))
    if not hedefler:
        ogeler.append(Paragraph("Tanımlı birikim hedefi bulunmuyor.", st["metin"]))
    else:
        ort = analysis.average_monthly_savings(df)
        veri = [["Hedef", "Hedef Tutar", "Biriken", "İlerleme", "Aylık Gereken"]]
        for h in hedefler:
            plan = savings.calculate_plan(h, aylik_ortalama_birikim=ort)
            veri.append([h.name, para(h.target_amount), para(h.current_amount),
                         yuzde(h.progress, 0),
                         para(plan.monthly_required) if plan.monthly_required is not None else "–"])
        ogeler.append(_tablo(veri, [genislik * 0.28, genislik * 0.19, genislik * 0.19,
                                    genislik * 0.14, genislik * 0.20], sag_hizali=(1, 2, 3, 4)))

    # En büyük harcamalar
    enb = analysis.top_expenses(df, 5)
    if not enb.empty:
        ogeler.append(Paragraph("6. En Büyük 5 Harcama", st["h2"]))
        veri = [["Tarih", "Kategori", "Açıklama", "Tutar"]] + [
            [r["date"].strftime("%d.%m.%Y"), r["category"], (r["description"] or "")[:40],
             para(r["amount"])]
            for _, r in enb.iterrows()
        ]
        ogeler.append(_tablo(veri, [genislik * 0.16, genislik * 0.24, genislik * 0.38,
                                    genislik * 0.22], sag_hizali=(3,)))

    # Öneriler
    ogeler.append(Paragraph("7. Değerlendirme ve Öneriler", st["h2"]))
    for oneri in analysis.generate_insights(df, son_ay):
        ogeler.append(Paragraph(f"• {oneri}", st["metin"]))

    def _altbilgi(canvas, doc_):
        canvas.saveState()
        canvas.setFont(FONT, 8)
        canvas.setFillColor(colors.grey)
        canvas.drawString(2 * cm, 1 * cm, "SmartFinance – Kişisel Finans ve Bütçe Yönetim Sistemi")
        canvas.drawRightString(A4[0] - 2 * cm, 1 * cm, f"Sayfa {doc_.page}")
        canvas.restoreState()

    doc.build(ogeler, onFirstPage=_altbilgi, onLaterPages=_altbilgi)
    pdf = tampon.getvalue()
    if cikti:
        Path(cikti).write_bytes(pdf)
    return pdf
