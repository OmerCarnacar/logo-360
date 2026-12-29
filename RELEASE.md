## LOGO 360 v1.7.0 · Otomatik LOT devir denetimi

[Denetimi kurgusal verilerle deneyin](https://omercarnacar.github.io/logo-360/?liste=denetim#demo)

- Kapanışta pozitif miktarı olan LOT’ların açılışta korunup korunmadığını görün. Miktar farkı, eksik LOT izi ve belirsiz ortak kodlar ayrı listelenir.
- Malzeme, LOT veya fiş numarasıyla arayın. Malzemeyi seçip eski LOT’ları, ambarları, açılış satırlarını ve kontrol önerilerini inceleyin.
- Filtrelenmiş bulguları ve tarama kapsamını Excel’e aktarın.

### Kullanım

**LOGO-360-v1.7.0.zip** dosyasını yeni bir klasöre çıkarın. Alt klasörleri koruyun.

- **Dosyalarla** çalışmak için `index.html` dosyasını açın. LOT satırı içeren her karşılaştırmada denetim çalışır.
- **Yerel Logo bağlantısı** için README adımlarını izleyin ve `python panel.py` çalıştırın. Panel açıkken seçtiğiniz dönemler ilk açılışta ve her turdan 30 dakika sonra tekrar taranır. Sonuçlar bellekte tutulur. Kaynak dönemin bulunamadığı veya okunamayan kayıtları kapsam bölümünde kontrol edin.

Kurulum boş gelir. Firma, dönem, aşama veya bağlantı bilgisi içermez. Logo kayıtları değiştirilmez. Bulgu, fiziksel kaybın kanıtı değildir.
