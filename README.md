# LOGO 360

[Tanıtım ve interaktif demo](https://omercarnacar.github.io/logo-360/) · [Ücretsiz indir](https://github.com/OmerCarnacar/logo-360/releases/latest)

Logo Tiger kullanan ekipler için ücretsiz, bağımsız dönem sonu kontrol aracı. Tarayıcıda çalışır. Kayıtları karşılaştırır ve inceleme listesi üretir. Devir fişi oluşturmaz, ERP verisini değiştirmez.

## İlk kullanım

1. GitHub Releases bölümünden LOGO-360-v1.0.1.zip dosyasını indirin ve bir klasöre çıkarın.
2. **index.html** dosyasını güncel Chrome veya Edge ile açın. JavaScript dosyalarını aynı klasörde tutun. Dosyayla çalışırken internet, sunucu veya Python gerekmez.
3. Firma, kapanış dönemi ve açılış dönemini yazıp **Tanım ekle** düğmesine basın. DEMO metinleri alan ipucudur. İlk açılışta kayıt veya hazır aşama yoktur.
4. Kendi aşamalarınızı ekleyin, sıralayın ve tamamladıklarınızı işaretleyin. **Planları kaydet** ile tanımları ve aşamaları JSON olarak saklayın. Sonraki açılışta **Plan ekle** ile dosyayı yükleyin.
5. Önce planı seçin, sonra rapor dosyalarını yükleyin. Plan değiştiğinde raporlar temizlenir. Dosyaların doğru şirkete ve döneme ait olduğunu kendiniz kontrol edin. Plan dosyası raporları içermez.

## Belgeler ve açık miktarlar

**Belge dosyası yükle** bölümünde aşağıdaki başlıkla bir UTF-8 dosyası seçin. Her satır bir kalemdir. Aynı tür ve referans tek fiş olarak gruplanır. İlk sekiz alan aynı fiş için birebir aynı olmalıdır. Tek dosyada tek firma ve dönem kullanın. İrsaliyeleri iki kez saymamak için tüm irsaliyeler ile faturalanmamış alt kümesini ayrı yükleyin.

    tur;ref;no;tarih;tip;cari;durum;toplam;kod;birim;miktar;karsilanan;iptal;kalan;net;termin;bagli

| tur | SQL okuyucusunun getirdiği kayıt |
| --- | --- |
| talep | Talep fişleri. Açık miktar için uygun durumdaki satırlarda karşılanan ve iptal edilen miktar düşülür. Tür kodunda başlığın durum kodu görünür. |
| alis | Satınalma siparişleri |
| satis | Satış siparişleri |
| acik | Faturalanmamış irsaliyeler. Fatura işareti ve fatura referansı sıfırdır. |
| irsaliye | Faturalı, faturalanmamış veya bağlantısı kontrol edilecek irsaliyeler |
| fatura | Faturalar ve varsa bağlı irsaliye numaraları |
| fis | İrsaliye kapsamı dışındaki stok fişleri |

Siparişlerde açık satırın miktarından sevk edilen miktar düşülür. Kapalı satırın kalanı sıfırdır. **Açık** filtresi en az bir kaleminde kalan miktar bulunan fişleri getirir. Satırlar düğmesiyle kalemleri inceleyin. Aramada bir kalem eşleştiğinde fişin tamamı gösterilir. **Excel’e aktar** bütün filtrelenmiş fişleri ve kalemlerini iki çalışma sayfasına yazar. Fiş tutarlarını yalnız Belgeler sayfasından toplayın. Tek fiş için ayrıntıdaki Excel düğmesini kullanın.

Dosyada referans, numara, tarih ve durum zorunludur. Tarih ve termin için YYYY-AA-GG kullanın. Toplam fiş neti, net ise kalem netidir. Bağlı alana ilgili belgenin numarasını yazın. Uygulanmayan alanları boş bırakın. Dosyadan yüklemede durum ve kalan miktar doğrudan dosyadan okunur.

## Kapanış ve açılış

İki dosyada da aynı başlığı kullanın.

    tur;kod;ambar;lot;birim;deger

Tür alanı STOK, LOT, CARI, BANKA, KASA, KULLANICI veya GRUP olabilir. Kod ve lotları metin olarak koruyun. Stok ve LOT için ambar, LOT için parti kodu, sayısal değerler için birim veya para birimi gerekir. Aynı anahtardaki miktarlar toplanır. Fark açılış eksi kapanıştır. Arama ve filtreleme sonrası Excel çıktısı bütün sonuç sayfalarını kapsar.

Yetkide hesap ve ambar başına tek satır kullanın. Değer alanında sırasıyla firma, genel ambar, giriş ve çıkış için dört karakter kullanılır. + açık, - kapalı, o tanımsız, g grup veya varsayılan, ? kayıt yok anlamına gelir. Bunlar doğrudan kayıt işaretleridir. Nihai erişim için grup üyeliklerini, özel yetkileri ve uygulama sürümünü kontrol edin. Aynı firma içindeki dönemler aynı güncel yetki tanımını paylaşabilir.

Her iki dosya biçiminde noktalı virgül veya sekme kullanın. Alanlarda çift tırnak, ayraç ve satır sonu kullanmayın. Ondalık virgül veya nokta kabul edilir. Binlik ayırıcı kullanmayın.

## İsteğe bağlı SQL Server bağlantısı

Python 3.10+, Microsoft SQL Server ODBC sürücüsü, Windows kimlik doğrulaması kullanan bir DSN ve yalnız gerekli tablolarda okuma yetkisi olan bir hesap gerekir. Komutları dosyaların bulunduğu klasörde çalıştırın.

    python -m pip install pyodbc
    python devir.py
    python devir.py --belge talep
    python devir.py --belge alis
    python devir.py --belge satis

    python devir.py --belge satis --acik --sayfa 1
    python devir.py --belge fatura --alan no --ara 0001

Büyük listelerde **--sayfa 1** ilk 60 fişi getirir. Sonraki sayfa için sayıyı artırın. Sayfa seçilmişse HTML ve Excel yalnız seçilen sayfayı içerir. Tam liste için bu seçeneği kaldırın. **--acik** taleplerde ve siparişlerde yalnız açık miktarı olan fişleri getirir. **--ara** ile fiş numarası veya referans arayın. Cari için **--alan customer**, malzeme için **--alan item** ekleyin. Bu süzme SQL üzerinde yapılır.

Parametresiz komut iki farklı firma/dönem çiftini sorar. Kapanış miktarlarını açılış fişleriyle karşılaştırır. SQL karşılaştırmasında kodlar her çalıştırmada ortak DEMO takma adlarına çevrilir. Belge komutunda tablodaki yedi türden birini, bir dönem ve iki tarih seçin. İki tarih dahildir. En çok 366 gün ve 50.000 sorgu satırı alınır. Büyük sonuçlarda aralığı daraltın.

Raporu kullanıcı klasörünüzdeki **LOGO360Rapor** dizininden açın. Aynı türün önceki raporu yenisiyle değiştirilir. Komuta **--izle** eklenirse süreç açık kaldığı sürece her 30 dakikada yeniden okur. Raporu görmek için tarayıcıyı yenileyin. Ctrl+C ile durdurun. Hata halinde önceki rapor kalabileceğinden dosya zamanını kontrol edin.

**Gizlilik** — Belge raporları gerçek fiş, cari ve malzeme kodlarını, miktarları ve tutarları içerir. Karşılaştırma raporu da miktarları korur. Ürettiğiniz HTML, Excel, plan ve veri dosyalarını herkese açık depolara yüklemeyin. Paylaşmadan önce içerikleri kontrol edin.

SQL sorguları belirli Tiger tablo yapıları ve işlem kodlarına dayanır. Faturalar ve stok fişleri için malzeme, promosyon ve hizmet satırları, siparişlerde malzeme ve hizmet satırları alınır. İndirim, masraf ve vergi nedeniyle satır toplamı fiş netinden farklı olabilir. Bakiye karşılaştırmasında yerel para biriminin TL olduğu varsayılır. Birim dönüşümlerini, devir kodlarını, dönem sınırlarını ve sonuçları kendi kurulumunuzdaki Logo raporlarıyla doğrulayın.

## Kullanım

Bu sürümü ücretsiz kullanabilir ve değişiklik yapmadan ücretsiz paylaşabilirsiniz. Resmî Logo ürünü değildir. Bulgular kontrol amaçlıdır. İşlem öncesi yedek ve mutabakat sürecinizi uygulayın.
