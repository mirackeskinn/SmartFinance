# 💰 SmartFinance – Kişisel Finans ve Bütçe Yönetim Sistemi

SmartFinance, bireylerin gelir ve giderlerini kaydetmesini, harcamalarını
kategorilere ayırmasını, aylık bütçe limitleri belirlemesini, birikim hedefleri
oluşturmasını ve finansal durumunu grafikler ve PDF raporlarla incelemesini
sağlayan **Python tabanlı modüler** bir uygulamadır.

![Testler](https://github.com/KULLANICI_ADI/SmartFinance/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Lisans](https://img.shields.io/badge/lisans-MIT-green)

## 🌐 Hemen deneyin (kurulum gerekmez)

**Çevrimiçi demo:** https://KULLANICI_ADI-smartfinance.streamlit.app

Bilgisayardan veya telefondan tarayıcıyla açılır. Her ziyaretçi örnek verilerle
dolu, **kendine ait geçici** bir oturumla başlar; eklenen kayıtlar başkaları
tarafından görülmez ve sekme kapanınca silinir. Kalıcı kullanım için
uygulamayı aşağıdaki adımlarla bilgisayarınıza kurun (verileriniz yalnızca
sizin bilgisayarınızda, `data/smartfinance.db` dosyasında saklanır).

| Gösterge Paneli | Bütçe Yönetimi |
|---|---|
| ![Gösterge paneli](docs/img/panel.jpg) | ![Bütçe](docs/img/butce.jpg) |
| **Birikim Hedefleri** | **PDF Rapor** |
| ![Birikim](docs/img/birikim.jpg) | ![PDF rapor](docs/img/pdf-rapor.jpg) |

---

## 🚀 Kurulum ve Çalıştırma

**Gereksinim:** Python 3.10 veya üzeri.

### Kolay yol
- **Windows:** `calistir_windows.bat` dosyasına çift tıklayın.
- **macOS / Linux:** `bash calistir_mac_linux.sh`

İlk çalıştırmada sanal ortam oluşturulur ve paketler yüklenir. Uygulama
tarayıcıda `http://localhost:8501` adresinde açılır.

### Elle kurulum
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

### Demo verisi
Sunum için uygulamayı dolu göstermek isterseniz sol menüdeki
**⚙️ Demo verisi → Demo verisini yükle** butonunu kullanın. Son 6 aya ait
~130 gerçekçi işlem, bütçe limitleri ve 3 birikim hedefi oluşturulur.
(Mevcut veriler silinir.)

### Sık karşılaşılan durumlar
| Durum | Çözüm |
|---|---|
| İlk açılışta Streamlit e-posta soruyor | Boş bırakıp **Enter**'a basın. |
| Kurulum "Installing collected packages" satırında bekliyor | Normaldir, birkaç dakika sürebilir; pencereyi kapatmayın. |
| Tarayıcıda "localhost bağlanmayı reddetti" | Uygulama kapalıdır; `calistir_windows.bat` ile yeniden başlatın ve siyah pencereyi açık tutun. |
| PowerShell'de `pytest` tanınmıyor | Proje klasöründe `.venv\Scripts\python -m pytest -v` komutunu kullanın. |

### Testleri çalıştırma
```bash
pytest -v                              # sanal ortam etkinse
.venv\Scripts\python -m pytest -v      # Windows, etkinleştirmeden
```
47 birim testi; gelir-gider işlemleri, bütçe kontrolü, birikim planı
hesaplamaları, finansal analiz, grafikler ve PDF raporlamayı kapsar.

---

## 🗂️ Proje Yapısı

```
SmartFinance/
├── app.py                      # Streamlit kullanıcı arayüzü (6 sayfa)
├── requirements.txt
├── calistir_windows.bat        # Windows için tek tıkla kurulum + başlatma
├── calistir_mac_linux.sh
├── .github/workflows/tests.yml # Her push'ta Windows + Ubuntu'da otomatik test
├── .streamlit/config.toml      # Tema ve arayüz ayarları
├── docs/img/                   # README ekran görüntüleri
├── smartfinance/               # Uygulama mantığı (arayüzden bağımsız)
│   ├── database.py             # SQLite bağlantısı ve tablo şeması
│   ├── categories.py           # Kategoriler, sabitler, sayı biçimlendirme
│   ├── transactions.py         # 1. Gelir-Gider Yönetimi modülü
│   ├── budget.py               # 2. Bütçe Yönetimi modülü
│   ├── savings.py              # 3. Birikim Yönetimi modülü
│   ├── analysis.py             # 4. Finansal Analiz modülü (Pandas)
│   ├── visualization.py        # 5. Görselleştirme modülü (Plotly)
│   ├── reporting.py            # 6. Raporlama modülü (ReportLab PDF)
│   ├── sample_data.py          # Demo verisi üretici
│   └── fonts/                  # PDF'te Türkçe karakter için DejaVu Sans
├── tests/                      # Pytest birim testleri
└── data/                       # smartfinance.db burada oluşturulur
```

### Mimari
Uygulama **katmanlı** bir yapıya sahiptir:

```
 Streamlit Arayüzü (app.py)
          │
          ▼
 İş Mantığı Modülleri (transactions, budget, savings, analysis, visualization, reporting)
          │
          ▼
 Veri Katmanı (database.py) ──► SQLite (data/smartfinance.db)
```

İş mantığı modülleri Streamlit'e bağımlı değildir; bu sayede tamamı Pytest ile
test edilebilir ve ileride farklı bir arayüze (masaüstü, mobil, REST API)
taşınabilir.

---

## 🧩 Modüller

| Modül | Dosya | Görevi |
|---|---|---|
| Gelir-Gider Yönetimi | `transactions.py` | İşlem ekleme, düzenleme, silme, tarih/tür/kategori filtreleme, girdi doğrulama |
| Bütçe Yönetimi | `budget.py` | Aylık genel ve kategori limitleri, %80'de uyarı / %100'ü aşınca alarm, önceki aydan bütçe kopyalama |
| Birikim Yönetimi | `savings.py` | Hedef oluşturma, para ekleme/çekme, hedefe göre gereken aylık/haftalık tutar, mevcut tempoyla yetişme kontrolü |
| Finansal Analiz | `analysis.py` | Özet, kategori dağılımı, aylık özet, aydan aya değişim, isteğe bağlı (gereksiz) harcama tespiti, otomatik öneriler |
| Görselleştirme | `visualization.py` | Pasta, gruplu çubuk, kümülatif bakiye, yığılmış kategori trendi, bütçe ilerleme ve birikim göstergesi |
| Raporlama | `reporting.py` | Grafik ve tablolar içeren Türkçe PDF raporu |

### Veritabanı şeması (SQLite)

| Tablo | Alanlar |
|---|---|
| `transactions` | id, type (gelir/gider), amount, category, description, date, created_at |
| `budgets` | id, month (YYYY-AA), category ('Genel' = toplam), limit_amount — *(month, category) benzersiz* |
| `savings_goals` | id, name, target_amount, current_amount, target_date, created_at |
| `savings_contributions` | id, goal_id → savings_goals, amount, date, note |

Tutarlar için `CHECK (amount > 0)` gibi veritabanı seviyesinde kısıtlar da
tanımlıdır; birikim hedefi silindiğinde katkıları da otomatik silinir
(`ON DELETE CASCADE`).

---

## 🖥️ Arayüz Sayfaları

1. **📊 Gösterge Paneli** – Seçilen ayın gelir, gider, net ve birikim oranı
   (geçen aya göre değişimle), bütçe uyarıları, kategori pastası, bütçe
   kullanımı, aylık gelir-gider grafiği, son işlemler.
2. **💸 Gelir-Gider** – Yeni işlem formu (kayıttan sonra bütçe uyarısı verir),
   filtrelenebilir işlem listesi + CSV dışa aktarma, düzenleme/silme.
3. **🎯 Bütçe** – Genel ve kategori bazlı limit tanımlama, renkli kullanım
   grafiği (yeşil/sarı/kırmızı), ilerleme çubuklu tablo.
4. **🏦 Birikim** – Hedef kartları, gösterge grafiği, ayda gereken tutar ve
   "bu tempoyla yetişir misiniz?" değerlendirmesi, para ekle/çek.
5. **🔍 Finansal Analiz** – Dönem seçimi, otomatik öneriler, kategori
   trendi, kümülatif bakiye, gereksiz harcama analizi, geçen aya göre
   değişim tablosu, en büyük harcamalar.
6. **📄 Raporlar** – Tarih aralığı seçip PDF raporu indirme.

---

## 🧮 Önemli Hesaplamalar

- **Birikim oranı** = (Gelir − Gider) / Gelir
- **Bütçe durumu:** harcanan/limit < %80 → *Normal*, %80–%100 → *Uyarı*, > %100 → *Aşıldı*
- **Birikim planı:** Gereken aylık tutar = Kalan tutar / Hedef tarihine kalan ay sayısı.
  Son 3 ayın ortalama net birikimi bu tutarla karşılaştırılarak kullanıcının
  hedefe yetişip yetişemeyeceği belirlenir. Hedef tarihi yoksa, ortalama
  birikimle tahmini süre hesaplanır.
- **İsteğe bağlı harcamalar:** Dışarıda Yemek, Eğlence, Giyim, Alışveriş,
  Abonelikler. Toplam giderin %30'unu geçerse kullanıcı uyarılır.
- **Aydan aya değişim:** Bir kategori geçen aya göre en az %25 ve 250 ₺ artmışsa öneri üretilir.

---

## 🛠️ Kullanılan Teknolojiler

| Teknoloji | Kullanım amacı |
|---|---|
| Python | Ana programlama dili |
| Streamlit | Web tabanlı etkileşimli arayüz |
| SQLite | Kalıcı veri saklama (dosya tabanlı) |
| Pandas | Filtreleme, gruplama, pivot tablolar, dönemsel analiz |
| Plotly | Arayüzdeki etkileşimli grafikler |
| ReportLab | PDF rapor ve rapor içi grafikler |
| Pytest | Birim testleri |

> Not: Proje tanımında "Matplotlib / Plotly" yazıyor. Arayüzde etkileşimli
> olduğu (üzerine gelince değer göstermesi, yakınlaştırma) için Plotly
> tercih edildi; PDF'teki grafikler ise ek bağımlılık gerektirmemesi için
> ReportLab'in kendi grafik modülüyle çiziliyor. Matplotlib istenirse
> `requirements.txt` içinde hazır durumdadır.

---

## 🔮 Geliştirme Fikirleri
- Çoklu kullanıcı ve giriş sistemi
- Banka ekstresi (CSV/Excel) içe aktarma ve otomatik kategorilendirme
- Tekrarlayan işlemler (her ay otomatik kira/fatura kaydı)
- Makine öğrenmesiyle gelecek ay harcama tahmini
- Döviz/altın gibi çoklu para birimi desteği

---

## 🤝 Katkı ve geri bildirim
Hata bildirmek veya öneri yapmak için GitHub'da **Issues** sekmesini kullanabilirsiniz.

## 📄 Lisans
Bu proje [MIT lisansı](LICENSE) ile yayımlanmıştır. PDF raporlarda kullanılan
DejaVu Sans fontu kendi serbest lisansıyla birlikte dağıtılır
(`smartfinance/fonts/LICENSE-DejaVu.txt`).
