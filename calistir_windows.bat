@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    echo Sanal ortam olusturuluyor...
    python -m venv .venv
)
call .venv\Scripts\activate
python -c "import streamlit, pandas, plotly, reportlab" 2>nul
if errorlevel 1 (
    echo Paketler yukleniyor, bu islem birkac dakika surebilir...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo Paket kurulumu basarisiz oldu. Yukaridaki hata mesajini kontrol edin.
        pause
        exit /b 1
    )
)
echo Uygulama baslatiliyor, tarayicida acilacak...
streamlit run app.py
pause
