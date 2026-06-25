import os
from flask import Flask, render_template, request, redirect, url_for, session
from dotenv import load_dotenv
import pyodbc
import requests

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'change-me')

def connect_db():
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 17 for SQL Server};'
        f'SERVER={os.getenv("DB_SERVER", "127.0.0.1")};'
        f'DATABASE={os.getenv("DB_NAME", "Portfoy_Takip_Sistemi")};'
        f'UID={os.getenv("DB_USER")};'
        f'PWD={os.getenv("DB_PASSWORD")}'
    )
    return conn


# Kullanıcı Giriş Kontrolü
def check_login():
    if 'user_email' not in session:
        return False
    return True


# Ana Sayfa (Giriş Yapılmamışsa Login Sayfasına Yönlendir)
@app.route('/')
def index():
    if check_login():
        return redirect(url_for('view_portfolio'))  # Giriş yapılmışsa portföyler sayfasına yönlendir
    return redirect(url_for('login'))  # Giriş yapılmamışsa login sayfasına yönlendir


# Giriş Sayfası
@app.route('/login', methods=['GET', 'POST'])
def login():
    success = request.args.get('success')  # Kayıt sonrası başarı mesajı için

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = connect_db()
        cursor = conn.cursor()

        # Kullanıcıyı kontrol et
        cursor.execute('''
            SELECT Id, kullanici_adi
            FROM Kullanicilar
            WHERE Email = ? AND Sifre = ?
        ''', (email, password))
        user = cursor.fetchone()

        if user:
            session['user_id'] = user[0]
            session['user_email'] = email
            session['user_name'] = user[1]  # Kullanıcı adını oturuma ekle
            conn.close()
            return redirect(url_for('view_portfolio'))
        else:
            conn.close()
            return render_template('login.html', error="Hatalı e-posta veya şifre.", success=success)

    return render_template('login.html', success=success)


# Kayıt Sayfası
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        username = request.form['username']

        conn = connect_db()
        cursor = conn.cursor()

        # Kullanıcı var mı kontrol et
        cursor.execute('SELECT * FROM Kullanicilar WHERE Email = ?', (email,))
        existing_user = cursor.fetchone()

        if existing_user:
            conn.close()
            return render_template('signup.html', error="E-Posta zaten kullanılıyor")  # Zaten var olan kullanıcı

        # Yeni kullanıcı ekle
        cursor.execute('INSERT INTO Kullanicilar (Email, Sifre, kullanici_adi) VALUES (?, ?, ?)', (email, password, username))
        conn.commit()
        conn.close()

        # Başarıyla kayıt oldu, login sayfasına yönlendir ve mesaj göster
        return redirect(url_for('login', success=1))

    return render_template('signup.html')


# Portföy Ekleme Sayfası
@app.route('/add_portfolio', methods=['GET', 'POST'])
def add_portfolio():
    if not check_login():
        return redirect(url_for('login'))  # Eğer giriş yapılmadıysa login sayfasına yönlendir

    if request.method == 'POST':
        portfolio_name = request.form['portfolio_name']
        user_email = session['user_email']  # Giriş yapan kullanıcının email'ini alıyoruz

        conn = connect_db()
        cursor = conn.cursor()

        # Kullanıcıya ait ID'yi almak için
        cursor.execute('SELECT Id FROM Kullanicilar WHERE Email = ?', (user_email,))
        user = cursor.fetchone()
        user_id = user[0]

        cursor.execute('''INSERT INTO Portfoyler (KullaniciId, PortfoyAdi)
                          VALUES (?, ?)''', (user_id, portfolio_name))

        conn.commit()
        conn.close()

        return redirect(url_for('view_portfolio'))  # Portföyler sayfasına yönlendir

    return render_template('add_portfolio.html')


# Portföy Silme Sayfası
@app.route('/delete_portfolio/<int:portfolio_id>', methods=['POST'])
def delete_portfolio(portfolio_id):
    if not check_login():
        return redirect(url_for('login'))  # Eğer giriş yapılmadıysa login sayfasına yönlendir

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM PortfoyVarliklari WHERE PortfoyId = ?", (portfolio_id,))
    varlik_sayisi = cursor.fetchone()[0]

    if varlik_sayisi > 0:
        conn.close()
        return redirect(url_for('view_portfolio', error="Bu portföyün içinde varlık bulunduğu için silinememektedir."))

    # Kullanıcıya ait ID'yi almak için
    user_email = session['user_email']
    cursor.execute('SELECT Id FROM Kullanicilar WHERE Email = ?', (user_email,))
    user = cursor.fetchone()
    user_id = user[0]

    # Kullanıcıya ait portföyü silme
    cursor.execute('''DELETE FROM Portfoyler WHERE Id = ? AND KullaniciId = ?''', (portfolio_id, user_id))

    conn.commit()
    conn.close()

    return redirect(url_for('view_portfolio'))  # Portföyler sayfasına yönlendir

# Kullanıcının Portföylerini Görüntüleme
@app.route('/view_portfolio')
def view_portfolio():
    if not check_login():
        return redirect(url_for('login'))

    conn = connect_db()
    cursor = conn.cursor()

    user_email = session['user_email']
    user_name = session['user_name']  # Kullanıcı adını session'dan alıyoruz

    # Kullanıcının portföylerini alıyoruz
    cursor.execute('''
        SELECT p.Id, p.PortfoyAdi, p.OlusturmaTarihi
        FROM Portfoyler p
        JOIN Kullanicilar k ON p.KullaniciId = k.Id
        WHERE k.Email = ?
    ''', (user_email,))
    portfolios = cursor.fetchall()

    conn.close()

    return render_template('view_portfolio.html', portfolios=portfolios, user_name=user_name)


@app.route('/add_asset/<int:portfoy_id>', methods=['GET', 'POST'])
def add_asset(portfoy_id):
    if request.method == 'POST':
        conn = connect_db()
        cursor = conn.cursor()

        # Formdan gelen verileri al
        varlik_adi = request.form.get('varlik')
        ortalama_maliyet = float(request.form.get('ortalama_maliyet'))
        miktar = float(request.form.get('miktar'))

        # 1. Adım: Portföy Varlıkları tablosuna kayıt ekle
        cursor.execute(
            "INSERT INTO PortfoyVarliklari (PortfoyId, VarlikAdi) OUTPUT INSERTED.Id VALUES (?, ?)",
            (portfoy_id, varlik_adi)
        )
        portfoy_varlik_id = cursor.fetchone()[0]

        # 2. Adım: CoinGecko'dan güncel fiyatı al
        coingecko_url = f"https://api.coingecko.com/api/v3/simple/price?ids={varlik_adi}&vs_currencies=usd"
        response = requests.get(coingecko_url)
        if response.status_code == 200:
            guncel_fiyat = response.json().get(varlik_adi, {}).get('usd', 0.0)
        else:
            guncel_fiyat = 0.0  # API yanıtı hatalıysa 0.0 dönecek

        # 3. Adım: Varlık Güncel Durum tablosuna kayıt ekle
        cursor.execute(
            "INSERT INTO VarlikGuncelDurum (PortfoyVarlikId, ToplamMiktar, OrtalamaMaliyet, GuncelFiyat) "
            "VALUES (?, ?, ?, ?)",
            (portfoy_varlik_id, miktar, ortalama_maliyet, guncel_fiyat)
        )

        # Değişiklikleri kaydet
        conn.commit()

        # Başarıyla eklendiğinde yönlendirme
        return redirect(url_for('add_asset', portfoy_id=portfoy_id, success="Varlık başarıyla eklendi!"))

    # CoinGecko API'den veri çek (Coin listesi)
    coingecko_url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 100,
        "page": 1,
        "sparkline": False
    }
    response = requests.get(coingecko_url, params=params)
    if response.status_code == 200:
        coins = response.json()
    else:
        coins = []  # API'den veri alamazsak, boş bir liste döndürüyoruz

    return render_template('add_asset.html', coins=coins, portfoy_id=portfoy_id)


@app.route('/portfolio_details/<int:portfoy_id>', methods=['GET', 'POST'])
def portfolio_details(portfoy_id):
    conn = connect_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        # Portföydeki varlıkları al
        cursor.execute("""
            SELECT pv.VarlikAdi 
            FROM PortfoyVarliklari pv
            WHERE pv.PortfoyId = ?
        """, (portfoy_id,))

        varlig_adi = cursor.fetchall()

        # Eğer hiç varlık yoksa hata mesajı göster
        if not varlig_adi:
            return render_template('portfolio_details.html', portfoy_id=portfoy_id, error="Portföyde hiç varlık bulunmamaktadır!")

        # Varlık adlarını döngü ile ekleyerek işleme alalım
        varlik_adi_listesi = [v[0] for v in varlig_adi]

        try:
            # Her varlık için verileri al ve veritabanına kaydet
            for varlik_adi in varlik_adi_listesi:
                # Formdan gelen verileri al
                ortalama_maliyet = request.form.get(f'ortalama_maliyet_{varlik_adi}')
                miktar = request.form.get(f'miktar_{varlik_adi}')
                canli_fiyat = request.form.get(f'canli_fiyat_{varlik_adi}')  # Canlı fiyat

                if ortalama_maliyet:
                    ortalama_maliyet = float(ortalama_maliyet)
                else:
                    ortalama_maliyet = 0.0

                if miktar:
                    miktar = float(miktar)
                else:
                    miktar = 0.0

                if canli_fiyat:
                    canli_fiyat = float(canli_fiyat)
                else:
                    canli_fiyat = 0.0

                # Hesaplamalar
                toplam_deger = miktar * ortalama_maliyet
                # Kar/Zarar durumu: Canlı Fiyat ile hesaplama yapıyoruz
                kar_zarar_durumu = (miktar * canli_fiyat) - (ortalama_maliyet * miktar)

                # Portföy Detaylarını MSSQL'e ekle
                cursor.execute("""
                    INSERT INTO PortfoyDetaylari (PortfoyId, VarliginAdi, OrtMaliyet, Lot, ToplamDeğer, KarZararDurumu, CanliFiyat)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (portfoy_id, varlik_adi, ortalama_maliyet, miktar, toplam_deger, kar_zarar_durumu, canli_fiyat))
                conn.commit()

            # Yönlendirme ile başarı mesajı göster
            return redirect(url_for('portfolio_details', portfoy_id=portfoy_id, success="Portföy Detayları başarıyla kaydedildi!"))

        except ValueError as e:
            return f"Geçersiz giriş: {e}"

    # Portföy verisini al
    cursor.execute("SELECT * FROM Portfoyler WHERE Id = ?", (portfoy_id,))
    portfoy = cursor.fetchone()

    if portfoy:
        # Portföy adı, tuple'dan indeks ile alınıyor (indeks 1, çünkü 0 index PortfoyId'dir)
        portfoy_adi = portfoy[1]

        # Portföydeki varlıkları al
        cursor.execute("""
            SELECT pv.VarlikAdi, vgd.ToplamMiktar, vgd.OrtalamaMaliyet, vgd.GuncelFiyat,
                   (vgd.ToplamMiktar * vgd.OrtalamaMaliyet) AS ToplamDeger,
                   (vgd.ToplamMiktar * vgd.GuncelFiyat) - (vgd.ToplamMiktar * vgd.OrtalamaMaliyet) AS KarZararDurumu
            FROM PortfoyVarliklari pv
            JOIN VarlikGuncelDurum vgd ON pv.Id = vgd.PortfoyVarlikId
            WHERE pv.PortfoyId = ?
        """, (portfoy_id,))

        portfoy_varliklari = cursor.fetchall()

        if not portfoy_varliklari:
            # Portföyde hiç varlık yoksa, hata mesajıyla view_portfolio sayfasına yönlendir
            return redirect(url_for('view_portfolio', error="Portföye en az 1 varlık ekleyiniz!"))

        # Tuple'dan doğru veriyi almak için sırasını bilerek erişim yapıyoruz
        portfoy_varliklari_donusturulmus = []
        for varlik in portfoy_varliklari:
            varlik_dict = {
                'VarlikAdi': varlik[0],
                'ToplamMiktar': float(varlik[1]),
                'OrtalamaMaliyet': float(varlik[2]),
                'GuncelFiyat': float(varlik[3]),
                'ToplamDeger': float(varlik[1]) * float(varlik[2]),
                'KarZararDurumu': (float(varlik[1]) * float(varlik[3])) - (float(varlik[1]) * float(varlik[2])),
                'CanliFiyat': float(varlik[3])  # Canlı fiyatı aynı GuncelFiyat'tan alıyoruz
            }
            portfoy_varliklari_donusturulmus.append(varlik_dict)

        conn.close()

        return render_template('portfolio_details.html', portfoy_adi=portfoy_adi,
                               portfoy_varliklari=portfoy_varliklari_donusturulmus, portfoy_id=portfoy_id)
    else:
        return "Portföy bulunamadı", 404


@app.route('/delete_asset/<int:portfoy_id>', methods=['GET'])
def delete_asset(portfoy_id):
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute('''
                    SELECT COUNT(*)
                    FROM PortfoyVarliklari
                    WHERE PortfoyId = ?
                ''', (portfoy_id,))
        asset_count = cursor.fetchone()[0]

        # Eğer portföyde hiç varlık yoksa hata mesajı döndür
        if asset_count == 0:
            return redirect(url_for('view_portfolio', error="Varlık silebilmek için portföye en az 1 varlık ekleyin"))
        
        # Portföydeki tüm varlıkları listeleme
        cursor.execute("SELECT * FROM PortfoyVarliklari WHERE PortfoyId = ?", (portfoy_id,))
        varliklar = cursor.fetchall()

        cursor.close()
        conn.close()

        # Varlıklar sayfasını döndürme
        return render_template('delete_asset.html', varliklar=varliklar, portfoy_id=portfoy_id)

    except Exception as e:
        return redirect(url_for('view_portfolio', error=f'Bir hata oluştu: {str(e)}'))


@app.route('/confirm_delete_asset/<int:portfoy_id>/<int:varlik_id>', methods=['POST'])
def confirm_delete_asset(portfoy_id, varlik_id):
    conn = connect_db()
    cursor = conn.cursor()

    try:
        # Foreign Key kısıtlamalarını geçici olarak devre dışı bırak
        cursor.execute("ALTER TABLE VarlikGuncelDurum NOCHECK CONSTRAINT FK__VarlikGun__Portf__6C190EBB")
        cursor.execute("ALTER TABLE PortfoyDetaylari NOCHECK CONSTRAINT FK__PortfoyDe__Portf__14270015")

        # PortfoyVarliklari tablosundan VarliginAdi'ni al
        cursor.execute("SELECT VarlikAdi FROM PortfoyVarliklari WHERE Id = ?", (varlik_id,))
        varlik_adi = cursor.fetchone()

        if not varlik_adi:
            raise ValueError("Varlık bulunamadı.")

        varlik_adi = varlik_adi[0]  # `fetchone()` bir tuple döner, bu yüzden ilk eleman alınır.

        # VarlikGuncelDurum tablosundaki varlıkla ilgili veriyi sil
        cursor.execute("DELETE FROM VarlikGuncelDurum WHERE PortfoyVarlikId = ?", (varlik_id,))

        # PortfoyVarliklari tablosundaki varlık kaydını sil
        cursor.execute("DELETE FROM PortfoyVarliklari WHERE Id = ?", (varlik_id,))

        # PortfoyDetaylari tablosundaki ilgili kaydı sil
        cursor.execute("""
            DELETE FROM PortfoyDetaylari
            WHERE PortfoyId = ? AND VarliginAdi = ?
        """, (portfoy_id, varlik_adi))

        conn.commit()  # Değişiklikleri kaydet
    except Exception as e:
        conn.rollback()  # Hata durumunda değişiklikleri geri al
        return redirect(url_for('view_portfolio', error=f'Bir hata oluştu: {str(e)}'))
    finally:
        # Kısıtlamaları yeniden etkinleştir
        cursor.execute("ALTER TABLE VarlikGuncelDurum CHECK CONSTRAINT FK__VarlikGun__Portf__6C190EBB")
        cursor.execute("ALTER TABLE PortfoyDetaylari CHECK CONSTRAINT FK__PortfoyDe__Portf__14270015")
        cursor.close()
        conn.close()

    return redirect(url_for('view_portfolio', success='Varlık başarıyla silindi'))


@app.route('/add_asset_to_portfolio', methods=['POST'])
def add_asset_to_portfolio():
    conn = connect_db()  # Bağlantı
    cursor = conn.cursor()  # Cursor oluşturma
    try:
        # Formdan gelen verileri alın
        portfoy_id = request.form['portfoy_id']
        varligin_adi = request.form['varligin_adi']  # Varlık adı (VarlikId yerine)
        ortalama_maliyet = request.form['ortalama_maliyet']
        miktar = request.form['miktar']
        canli_fiyat = request.form['canli_fiyat']
        toplam_deger = float(miktar) * float(canli_fiyat)  # Toplam değer hesaplama
        kar_zarar = toplam_deger - (float(ortalama_maliyet) * float(miktar))  # Kar/Zarar hesaplama

        # PortfoyDetaylari tablosuna veri ekleme
        cursor.execute("""
            INSERT INTO PortfoyDetaylari (PortfoyId, VarliginAdi, OrtMaliyet, Lot, CanliFiyat, ToplamDeğer, KarZararDurumu)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (portfoy_id, varligin_adi, ortalama_maliyet, miktar, canli_fiyat, toplam_deger, kar_zarar))

        # PortfoyVarliklari tablosuna ekleme
        cursor.execute("""
            INSERT INTO PortfoyVarliklari (PortfoyId, VarlikAdi)
            VALUES (?, ?)
        """, (portfoy_id, varligin_adi))

        # VarlikGuncelDurum tablosuna ekleme
        cursor.execute("""
            INSERT INTO VarlikGuncelDurum (VarlikAdi, PortfoyVarlikId)
            VALUES (?, ?)
        """, (varligin_adi, portfoy_id))

        conn.commit()  # Değişiklikleri kaydedin

        return redirect(url_for('view_portfolio', portfoy_id=portfoy_id, success="Varlık başarıyla eklendi"))
    except Exception as e:
        conn.rollback()  # Hata durumunda işlemi geri al
        print(f"Hata: {str(e)}")
        return redirect(url_for('view_portfolio', portfoy_id=portfoy_id, error=f"Bir hata oluştu: {str(e)}"))
    finally:
        cursor.close()  # Cursor'ı kapatın
        conn.close()  # Bağlantıyı kapatın


# Çıkış Yapma
@app.route('/logout')
def logout():
    session.pop('user_email', None)  # Oturumu sonlandır
    return redirect(url_for('login'))  # Login sayfasına yönlendir


if __name__ == '__main__':
    app.run(debug=True)
