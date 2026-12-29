# LOGO 360

[Tanıtım ve interaktif demo](https://omercarnacar.github.io/logo-360/) · [Ücretsiz indir](https://github.com/OmerCarnacar/logo-360/releases/latest)

Logo Tiger kullanan ekipler için ücretsiz, bağımsız dönem sonu kontrol aracı. Tarayıcıda çalışır. Kayıtları karşılaştırır ve inceleme listesi üretir. Devir fişi oluşturmaz, ERP verisini değiştirmez.

## İlk kullanım

1. GitHub Releases bölümünden LOGO-360-v1.7.0.zip dosyasını indirin ve bir klasöre çıkarın.
2. **index.html** dosyasını güncel Chrome veya Edge ile açın. JavaScript dosyalarını aynı klasörde tutun. Dosyayla çalışırken internet, sunucu veya Python gerekmez.
3. Firma, kapanış dönemi ve açılış dönemini yazıp **Tanım ekle** düğmesine basın. DEMO metinleri alan ipucudur. İlk açılışta kayıt veya hazır aşama yoktur.
4. Kendi aşamalarınızı ekleyin, sıralayın ve tamamladıklarınızı işaretleyin. **Planları kaydet** ile tanımları ve aşamaları JSON olarak saklayın. Sonraki açılışta **Plan ekle** ile dosyayı yükleyin.
5. Önce planı seçin, sonra rapor dosyalarını yükleyin. Plan değiştiğinde raporlar temizlenir. Dosyaların doğru şirkete ve döneme ait olduğunu kendiniz kontrol edin. Plan dosyası raporları içermez.

## Gerçek Logo verileriyle yerel panel

**Fiş ayrıntıları ve bağlı belgeler için** Windows üzerinde Python 3.10+, Microsoft SQL Server ODBC sürücüsü, Windows kimlik doğrulamalı bir DSN ve sadece okuma yetkili bir hesap hazırlayın. ZIP paketini bir klasöre çıkarıp o klasörde çalıştırın.

    python -m pip install pyodbc
    python panel.py

DSN, başlangıç firması ve dönem numarasını girin. Ek firma ve dönemleri aşağıdaki biçimde seçin. Tarayıcı otomatik açılır. Gerekirse komut penceresindeki yerel adresi aynı bilgisayarda açın. Bu adresi paylaşmayın. Sunucu sadece bu bilgisayardan ve oturumda seçtiğiniz firma ve dönemler için yanıt verir. Pencereyi kapattıktan sonra Ctrl+C ile sunucuyu durdurun. Kaynak sistemin güncel verileri yeni sorguda tekrar okunur.

1. Firma ve dönemi seçin. Tarihler dönemden gelir. Listeyi seçip **Listele** düğmesine basın.
2. Fişe tıklayın. Açıklama, ambar, miktar, fiyat, varsa LOT veya seri hareketleri ve bağlı belgeleri inceleyin. **Kaynağa dön** ile geldiğiniz fişe geri dönün. Önceki ve sonraki düğmeleri geçerli sayfa veya bağlantı listesi içinde çalışır.
3. Bağlantılar aynı firma ve dönem içindeki Logo referanslarından okunur. Bağlı fiş, listenin tarih aralığının dışında olabilir. Aynı numara tek başına bağlantı sayılmaz. İptal edilen veya kaynak referansı olmayan belgeler gösterilmeyebilir.
4. Cari ve hesap planı bakiyesi dönem başından bitiş günü sonuna kadar borç eksi alacaktır. Açılış kayıtları dahildir. Seçilen iki tarih ayrıntıdaki hareketleri sınırlar. Her hesap yalnız kendisine doğrudan kaydedilmiş tutarları gösterir. Üst hesaplarda alt hesap toplamı hesaplanmaz. Hareketsiz ve pasif kartlar listelenir.
5. Çek ve senetlerde tarih filtresi vadeye uygulanır. Durum kartın güncel durumudur. Bordro hareketleri dönem kapsamındadır. Tanımlanmayan durumlar kaynak koduyla gösterilir.
6. Hizmet kartlarında kod, açıklama, kart türü, ana birim ve KDV gösterilir. Tarih aralığı hizmet hareketlerine uygulanır. Cari ve hizmet hareketlerinden bağlı faturalara geçebilirsiniz.
7. **Excel’e aktar** filtrelenmiş listeyi indirir. Tek fiş çıktısı zenginleştirilmiş satır bilgilerini içerir. Kasa, banka, cari, muhasebe ve hizmet hareketleri 200’lük sayfalar halinde gelir. Kart ayrıntısındaki Excel düğmesi sadece görüntülenen hareket sayfasını içerir. Tutarlar için yerel para biriminin TL olduğu varsayılır.

### Otomatik LOT devir denetimi

[DEMO verileriyle taramayı açın](https://omercarnacar.github.io/logo-360/?liste=denetim#demo)

- **Yerel panel** seçtiğiniz dönemleri açılışta ve her taramanın bitiminden 30 dakika sonra denetler. Sonuçlar bellekte tutulur. Panel kapandığında tarama durur. Tek dönem seçtiğinizde önceki dönemi içermediği için karşılaştırma yapılamaz.
- **Dönem eşlemesi** için önce açıkça belirttiğiniz çifte, sonra aynı firmaya, ardından erişilebiliyorsa Logo kaynak firmasına bakılır. Önceki dönem yeni dönemden bir gün önce bitmelidir. Birden fazla olası kaynak varsa dönem belirsiz gösterilir. Devir fişi olmayan dönemler ve sorgu hataları kapsam tablosunda ayrıca gösterilir.
- **Malzeme eşlemesi** tekil kart kimliği veya koduyla yapılır. Aynı ana birimdeki stok kapanışı, tüm ambarların devir girişleriyle karşılaştırılır. Bölünmüş LOT satırlarında fiş miktarı bir kez sayılır. Aynı LOT’un miktarı değiştiğinde, stok toplamı eşit olsa bile inceleme gerekir.
- **Dosya modunda** LOT satırı içeren dosyaları karşılaştırdığınızda malzeme kodu ve birime göre denetim yapılır. STOK satırı yoksa miktar LOT toplamından hesaplanır. Dosyadaki etiketleri koruyun. Kimlikleri gizlenmiş raporlarda ortak kodlar tanınamayabilir. Dosya modu arka planda SQL bağlantısı kurmaz.
- **İnceleme** için bulgu sayısını veya türünü seçin. Malzeme, LOT ya da fiş numarasıyla arayıp malzeme kodunu açın. Excel çıktısında seçimle eşleşen tüm satırlar ve tarama kapsamı bulunur. Bir malzeme birden fazla kurala girebilir. Kontrol sonucunu sayım tutanakları ve fişlerle doğrulayın. Yerel raporlarınızı paylaşmadan önce içeriklerini gözden geçirin.

### Firma ve dönemler arasında devir takibi

[Devir LOT’ları demosunu açın](https://omercarnacar.github.io/logo-360/?liste=devirlot#demo)

**Oturum kapsamı** için `python panel.py` başlatılırken ek firma ve dönemleri seçin. Seçimler yalnız bu oturumda geçerlidir. Aynı DSN ile erişilebilen Logo dönemleri kullanılır.

| Ek seçim | Kapsam |
|---|---|
| Enter | Yalnızca başlangıç firması ve dönemi |
| `1/2,2/1` | Ek firma ve dönemler |
| `1/1>2/1` | Aynı işletmenin eski ve yeni firma kayıtlarını devir çifti olarak belirtir |
| `1/1>1/2,2/1` | Devir çifti ve ek firma |
| `*` | Bağlantıda tanımlı bütün dönemler |

1. **Devir LOT’ları** listesini açın. Yeni dönemde devir fişinin tarihini kapsayan aralığı seçip **Listele** düğmesine basın. Malzeme, LOT ve ambar filtrelerini kullanabilirsiniz. Başka bir başlangıç yolu olarak **LOT izlenebilirliği** ayrıntısında **Firmalar ve dönemler arasında izle** düğmesini kullanın.
2. **Devir izini aç** ile aynı malzeme ve LOT kodunu diğer dönemlerde arayın. Her satır kendi firma ve döneminin referanslarıyla açılır. LOT numarasına basarak o dönemin üretim, sarf ve satış hareketlerine geçin. **Kaynağa dön** önceki seçimi açar.
3. **Devir uyumlu** ve **Devir farkı** için ardışık dönem, firma devamlılığı, aynı malzeme, LOT, birim ve ambar aranır. Aynı firma, uygun vergi numarası eşleşmesi veya tanımladığınız çift devamlılığı destekler. Fark, yeni açılıştan eski kapanış çıkarılarak bulunur. Açılış fiş türü 14’tür. Kapanış, iptal ve plan kayıtları hariç fişe bağlanabilen LOT hareketlerinin netidir. Devam eden dönemde bu değer güncel hareket bakiyesidir.
4. **Transfer adayı** farklı kayıtlardaki alış ve sevkin aynı malzeme, LOT, birim, tarih ve miktarı taşıdığını gösterir. Belge ve cari hesapları karşılaştırarak bağlantıyı doğrulayın. **LOT adayı** ortak koda dayalıdır. Adayların miktarları birleştirilmez. Varyantlar veya birim uyumsuzlukları ayrıca işaretlenir.
5. Eski LOT kodu kaybolduğunda ilişkili bitişik dönemin aynı malzeme ve ambardaki pozitif kapanışları veya devir girişleri **Devir adayı** olarak listelenebilir. **Malzeme toplamı** satırı stok fişlerindeki toplamları karşılaştırır. Miktara tıklayarak ambar ekstresini açın. Toplamın tutması LOT dağılımını kanıtlamaz.
6. **Excel** seçili görünümdeki tüm sayfaları ve varsa uyarıları içerir. Okunamayan dönemler belirtilir. Her dönem için LOT araması ve alternatif kod araması ayrı ayrı 500 satırla sınırlıdır. Eksik veri uyarısını kontrol edin.

### LOT izlenebilirliği

[İleri ve geri izleme demosunu açın](https://omercarnacar.github.io/logo-360/?liste=iz#demo)

1. Yerel SQL panelinde **LOT izlenebilirliği** listesini seçin. LOT kodu, malzeme, satış faturası veya müşteri alanlarından birinde arayın. Arama boşken tarih aralığındaki son 30 satış faturasının LOT’ları listelenir. Ambar seçimi bu listedeki hareketleri süzer. LOT ve malzeme aramaları hareket tarihini, müşteri ve fatura aramaları fatura tarihini kullanır.
2. **İleri / geri izle** ile ayrıntıyı açın. Ayrıntı, aynı firma ve dönemin tüm ambarlarını kapsar. Fatura, irsaliye, üretim emri, üretim fişi ve LOT bakiyesi üzerinden de LOT seçerek başlayabilirsiniz.
3. İleri izleme için hammadde LOT’undan başlayın. **İleri · Mamuller** ile sarf yapılan emirlerdeki mamulleri görün. **Satış ve sevk** üzerinden müşteri, fatura, sevk ve miktarları kontrol edin. Bir sonraki üretim aşamasına geçmek için ara mamul LOT’unu açın.
4. Geri izleme için satış faturasından mamul LOT’unu açın. **Geri · Sarf ve fire** ile ilgili emirlerin sarf ettiği malzemeleri ve ayrı fire kayıtlarını inceleyin. Fire, üretilen miktara dahil edilmez. LOT, emir, fiş veya fatura numarasına tıklayın. **Kaynağa dön** ile önceki seçime dönebilirsiniz.
5. **Bağlantı** sütununu okuyun. Satışın kaynak girişi, aynı malzeme ve LOT referanslarıyla ambar transferleri üzerinden izlenir. Aynı emre ait sarf ve mamul kayıtları birlikte gösterilir. Birden çok mamul LOT’u olduğunda hangi hammaddenin hangi mamule ne kadar dağıtıldığı tahmin edilmez. Bağlantısı farklı bir girişe giden satışlar o emre yazılmaz. Hammadde üzerinden izlerken yalnız LOT ortaksa **Olası satış** veya **Olası sevk** gösterilir. Olası satışlar fatura sayısına eklenmez.
6. Faturasız sevk, iade, eksik veya geçersiz bağlantılar ayrı gösterilir. Satış miktarları brüttür. İadeler ayrı incelenir. Excel seçilen görünümün tüm sayfalarını içerir. Sorgu başına 12.000 hareket aşılırsa ayrıntı kesilmeden uyarı verilir. İlgili mamul LOT’unu doğrudan açın. Farklı firmaların referansları yalnız ilgili dönemde açılır. Ortak LOT metni tek başına bir devir veya sevk bağlantısını kanıtlamaz.

### LOT bazında üretim takibi

[Örnek üretim emrini inceleyin](https://omercarnacar.github.io/logo-360/?liste=uretim#demo)

1. `python panel.py` ile yerel SQL panelini açın. **Üretim emirleri** veya **Hızlı üretim** listesini seçin. Tarih aralığını girin. İsterseniz ambar seçin, emir, fiş, malzeme ya da LOT koduyla arayın.
2. **Hareketler** ile seçili dönemdeki gerçekleşen giriş, sarf ve fire satırlarını açın. Fiş numarasıyla fişe, LOT koduyla aynı ambar ve malzemenin LOT hareketlerine geçin. **Kaynağa dön** önceki ekranı açar.
3. **Üretimden giriş fişleri**, **Sarf fişleri** ve **Fire fişleri** listeleri bağımsız da açılır. Logo'da emir bağlantısı olmayan fişler ayrıca belirtilir. Aynı emirde görünen farklı LOT’lar arasında bire bir tüketim ilişkisi varsayılmaz.
4. Liste tarihi, seçilen listenin emir veya fiş tarihidir. Arama ve ambar filtreleri listeyi daraltır. Ayrıntı tüm fiş satırlarını, LOT geçmişi seçili tarih aralığını gösterir. Standart emirler firma düzeyindedir. Emir başlığındaki miktarlar emrin kendi biriminde, fiş satırları ana birimdedir.
5. İptal ve plan fişleri hariçtir. Her LOT'un dağıtılan miktarı ayrı satırdadır. Dağıtım yoksa satır miktarı gösterilir. **Takipsiz** ve **LOT / seri eksik** ayrımını kontrol edin. Listeyi veya açık ayrıntı sayfasını Excel'e alabilirsiniz. Liste sınırı 50.000 kayıt, ayrıntı sayfası 200 harekettir.

### Malzeme ekstresi ve LOT bakiyeleri

1. **python panel.py** ile yerel paneli açın. Firma ve dönem seçin. **Ambar stok bakiyeleri** veya **LOT bakiyeleri** listesini açın. İsterseniz ambar seçin veya malzeme kodu, malzeme adı ya da LOT koduyla arayın.
2. Önceki bakiye, seçili dönem içinde başlangıç tarihinden önceki hareketleri kapsar. Seçilen iki gün dahildir. Giriş ve çıkışlar malzemenin ana biriminde gösterilir. Tarih sonu bakiyesi önceki bakiye + giriş − çıkıştır. **Bakiyeli** filtresi sıfırdan farklı, **Negatif** filtresi sıfırın altındaki miktarları gösterir.
3. Malzeme satırını seçin. LOT izlenen malzemelerde **LOT bakiyelerini aç** ile aynı ambarın partilerini inceleyin. LOT koduna, ardından fiş numarasına tıklayın. Fiş açıldığında ilgili malzeme satırı vurgulanır. **Kaynağa dön** ile aynı hareket sayfasına dönebilirsiniz.
4. Ambar miktarları stok satırlarından, LOT miktarları parti hareketlerinin giriş ve çıkışlarından hesaplanır. LOT ekranı tarih sonu hareket bakiyesini gösterir. Güncel kalan miktar alanı geçmiş tarihlere uygulanmaz. **Fiş satırı eksik** filtresi kaynak satır referansı bulunmayan hareketleri olan LOT’ları getirir. Bağlantısı doğrulanamayan hareketler miktara dahil edilir ve fişe geçiş sunulmaz.
5. Liste çıktısında en çok 50.000 bakiye satırı, hareket çıktısında görüntülenen 200 satırlık sayfa yer alır. Daha büyük listelerde ambar ve malzeme filtrelerini kullanın. Seçili fişi ayrıca Excel’e aktarabilirsiniz.

### Kasa ve banka ekstreleri

**Kasa bakiyeleri** veya **Banka bakiyeleri** listesini seçin. Tarih aralığını girin ve **Listele** düğmesine basın. Önceki bakiye, seçili dönemde başlangıç gününden önceki hareketleri kapsar. Borç ve alacak sütunları seçilen günleri içerir. Son bakiye önceki bakiyeye borç eklenip alacak çıkarılarak hesaplanır. İptal edilmiş satırlar dahil edilmez. Hesap döviz kodu bilgi amaçlıdır. Tutarlar yerel para birimindedir ve TL varsayılır.

**Hareketler** düğmesine basın. Ekstrede her hareketten sonraki bakiye görünür. Aynı günün satırları Logo kayıt referansına göre sıralanır. Fiş numarasına tıklayarak ayrıntıları inceleyin. Cari ve muhasebe hareketleri de aynı şekilde açılabilir.

- Çok satırlı bir banka fişinde seçili hareket vurgulanır. Fiş toplamı diğer hesapların satırlarını da kapsayabilir.
- Kasa ve banka arasında doğrulanmış bağlantı varsa bağlı fişe geçebilirsiniz. Kaynak fiş numarası yoksa hareket referansı gösterilir. Ayrı bir fiş başlığı bulunmayan kayıtlar tek satır açılır.
- **Önceki** ve **Sonraki** aynı sayfadaki hareketler arasında geçiş yapar. **Kaynağa dön** ekstre sayfasına geri döner.
- Liste, ekstre sayfası veya seçili fiş için Excel çıktısı alabilirsiniz. Fiş çıktısında özet ve satırlar ayrı sayfalardadır.

**index.html** dosyasını doğrudan açmak, sunucusuz dosya modunu başlatır. Bu mod ve tek seferlik HTML raporları canlı SQL sorgusu çalıştırmaz. Demo verileri yalnız tanıtım sayfasındadır.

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
