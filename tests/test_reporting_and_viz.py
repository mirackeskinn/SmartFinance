from datetime import date

from smartfinance import budget, visualization as viz
from smartfinance.reporting import generate_pdf_report, para
from smartfinance.sample_data import load_sample_data
from smartfinance.transactions import list_transactions

BUGUN = date(2026, 6, 20)


def test_para_bicimi():
    assert para(1234.5) == "1.234,50 ₺"
    assert para(-50) == "-50,00 ₺"


def test_demo_verisi(db):
    n = load_sample_data(db, BUGUN)
    assert n > 100
    assert budget.get_budgets(db, "2026-06")
    # Aynı tohumla tekrar yüklenince aynı sayıda kayıt oluşur
    assert load_sample_data(db, BUGUN) == n


def test_pdf_raporu(db, tmp_path):
    load_sample_data(db, BUGUN)
    hedef = tmp_path / "rapor.pdf"
    pdf = generate_pdf_report(db, "2026-01-01", "2026-06-30", hedef, "Test Kullanıcı")
    assert pdf.startswith(b"%PDF")
    assert hedef.exists() and hedef.stat().st_size > 5000


def test_bos_veritabaninda_pdf(db):
    assert generate_pdf_report(db, "2026-01-01", "2026-01-31").startswith(b"%PDF")


def test_grafikler_olusur(db):
    bos = list_transactions(db)
    for fig in (viz.category_pie(bos), viz.monthly_income_expense_bar(bos),
                viz.cumulative_balance_line(bos), viz.category_trend(bos), viz.budget_progress([])):
        assert fig.layout.title.text
    load_sample_data(db, BUGUN)
    df = list_transactions(db)
    assert len(viz.monthly_income_expense_bar(df).data) == 3
    assert viz.budget_progress(budget.check_budget_status(db, "2026-06")).data
