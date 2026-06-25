# Kripto Portföy Takip Sistemi

Kullanıcıların kripto para varlıklarını portföy bazında takip edebildiği, gerçek zamanlı fiyat ve kar/zarar hesabı yapabilen bir web uygulaması.

## Özellikler

- Kullanıcı kayıt ve giriş sistemi
- Birden fazla portföy oluşturma ve yönetme
- CoinGecko API üzerinden anlık kripto fiyatları
- Her varlık için kar/zarar hesaplama (ortalama maliyet vs. güncel fiyat)
- Portföye varlık ekleme ve silme

## Teknolojiler

| Katman | Teknoloji |
|---|---|
| Backend | Python / Flask |
| Veritabanı | Microsoft SQL Server (MSSQL) |
| Fiyat Verisi | [CoinGecko API](https://www.coingecko.com/en/api) |
| DB Sürücüsü | pyodbc (ODBC Driver 17) |

## Kurulum

### Gereksinimler

- Python 3.8+
- Microsoft SQL Server
- ODBC Driver 17 for SQL Server ([indirme linki](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server))

### Adımlar

**1. Repoyu klonla**
```bash
git clone https://github.com/KULLANICI_ADI/kripto-portfoy-takip.git
cd kripto-portfoy-takip
```

**2. Sanal ortam oluştur ve bağımlılıkları kur**
```bash
python -m venv venv
venv\Scripts\activate      # Windows
# kaynak venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

**3. Ortam değişkenlerini ayarla**

`.env.example` dosyasını kopyalayarak `.env` oluştur ve kendi bilgilerini gir:
```bash
copy .env.example .env
```

```env
DB_SERVER=127.0.0.1
DB_NAME=Portfoy_Takip_Sistemi
DB_USER=kullanici_adiniz
DB_PASSWORD=sifreniz
SECRET_KEY=rastgele_gizli_anahtar
```

**4. Veritabanını hazırla**

SQL Server'da `Portfoy_Takip_Sistemi` adında bir veritabanı oluştur ve aşağıdaki tabloları ekle:

```sql
CREATE TABLE Kullanicilar (
    Id INT IDENTITY PRIMARY KEY,
    Email NVARCHAR(255) UNIQUE NOT NULL,
    Sifre NVARCHAR(255) NOT NULL,
    kullanici_adi NVARCHAR(100) NOT NULL
);

CREATE TABLE Portfoyler (
    Id INT IDENTITY PRIMARY KEY,
    KullaniciId INT REFERENCES Kullanicilar(Id),
    PortfoyAdi NVARCHAR(100) NOT NULL,
    OlusturmaTarihi DATETIME DEFAULT GETDATE()
);

CREATE TABLE PortfoyVarliklari (
    Id INT IDENTITY PRIMARY KEY,
    PortfoyId INT REFERENCES Portfoyler(Id),
    VarlikAdi NVARCHAR(100) NOT NULL
);

CREATE TABLE VarlikGuncelDurum (
    Id INT IDENTITY PRIMARY KEY,
    PortfoyVarlikId INT REFERENCES PortfoyVarliklari(Id),
    ToplamMiktar FLOAT DEFAULT 0,
    OrtalamaMaliyet FLOAT DEFAULT 0,
    GuncelFiyat FLOAT DEFAULT 0
);

CREATE TABLE PortfoyDetaylari (
    Id INT IDENTITY PRIMARY KEY,
    PortfoyId INT REFERENCES Portfoyler(Id),
    VarliginAdi NVARCHAR(100),
    OrtMaliyet FLOAT,
    Lot FLOAT,
    ToplamDeger FLOAT,
    KarZararDurumu FLOAT,
    CanliFiyat FLOAT
);
```

**5. Uygulamayı başlat**
```bash
python app.py
```

Uygulama `http://localhost:5000` adresinde çalışmaya başlar.

## Proje Yapısı

```
├── app.py              # Ana uygulama dosyası (Flask rotaları)
├── requirements.txt    # Python bağımlılıkları
├── .env.example        # Ortam değişkenleri şablonu
├── templates/          # HTML şablonları
│   ├── login.html
│   ├── signup.html
│   ├── view_portfolio.html
│   ├── add_portfolio.html
│   ├── add_asset.html
│   ├── portfolio_details.html
│   └── delete_asset.html
└── static/             # CSS ve görseller
    ├── style.css
    └── images/
```

## Ekran Görüntüleri

> Yakında eklenecek

## Lisans

MIT
