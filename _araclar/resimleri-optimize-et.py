# -*- coding: utf-8 -*-
"""
Sitedeki resimleri web için küçültür ve galeriler için küçük önizlemeler üretir.

KULLANIM (proje klasöründe):   python _araclar/resimleri-optimize-et.py

Ne yapar?
- Galeri fotoğrafları (resimler/galeri/<model>/1.jpg, 2.jpg …):
  uzun kenarı en fazla 2000 piksel olacak şekilde küçültülür ve sıkıştırılır.
- Sayfadaki diğer resimler (resimler/*.jpg): ölçüsü en fazla 1600 piksel olacak şekilde
  küçültülür ve sıkıştırılır.
- Galerinin altındaki şerit için küçük önizlemeler üretir:
  resimler/galeri/<model>/kucuk/1.jpg, 2.jpg … (bu klasörü elle düzenlemeyin).
- Telefonun fotoğrafa eklediği konum/cihaz bilgilerini siler; fotoğrafın yönünü korur.
- Her dosyanın ORİJİNALİ, değiştirilmeden önce Masaüstündeki
  "sanat-perde-orijinal-resimler" klasörüne aynı yerleşimle kopyalanır.
- Zaten küçük olan dosyalara dokunmaz; betiği istediğiniz kadar tekrar çalıştırabilirsiniz.
  Yeni fotoğraf ekledikten sonra çalıştırmanız yeterlidir.
- Videolara (.mp4) dokunmaz.
"""
import io, os, shutil, sys
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESIM = os.path.join(ROOT, 'resimler')
GALERI = os.path.join(RESIM, 'galeri')
YEDEK = os.path.join(os.path.expanduser('~'), 'Desktop', 'sanat-perde-orijinal-resimler')

GALERI_KENAR, GALERI_KALITE = 2000, 82
SAYFA_KENAR, SAYFA_KALITE = 1600, 80
KUCUK_KENAR, KUCUK_KALITE = 320, 72
ESIK_KB = 700          # bu boyutun altındaki ve ölçüsü uygun dosyalar zaten optimize sayılır


def kaydet(im, kalite):
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=kalite, optimize=True, progressive=True)
    return b.getvalue()


def ac(yol):
    im = Image.open(yol)
    im = ImageOps.exif_transpose(im)        # telefonun döndürme bilgisini uygula
    return im.convert('RGB')                 # EXIF/konum bilgisi yeni dosyaya yazılmaz


def optimize(yol, kenar, kalite):
    """Gerekirse küçültür; (önceki_bayt, sonraki_bayt) ya da None döner."""
    once = os.path.getsize(yol)
    with Image.open(yol) as kontrol:
        w, h = kontrol.size
    if max(w, h) <= kenar and once <= ESIK_KB * 1024:
        return None
    im = ac(yol)
    im.thumbnail((kenar, kenar), Image.LANCZOS)
    veri = kaydet(im, kalite)
    # Ölçüsü zaten uygunsa yalnızca belirgin kazanç (%15+) varsa yeniden sıkıştır;
    # böylece aynı dosya her çalıştırmada tekrar tekrar sıkıştırılıp bozulmaz.
    if len(veri) >= once or (max(w, h) <= kenar and len(veri) > once * 0.85):
        return None
    yedek = os.path.join(YEDEK, os.path.relpath(yol, RESIM))
    if not os.path.exists(yedek):                       # ilk orijinal korunur
        os.makedirs(os.path.dirname(yedek), exist_ok=True)
        shutil.copy2(yol, yedek)
    with open(yol, 'wb') as f:
        f.write(veri)
    return once, len(veri)


def kucuk_uret(yol):
    hedef = os.path.join(os.path.dirname(yol), 'kucuk', os.path.basename(yol))
    if os.path.exists(hedef) and os.path.getmtime(hedef) >= os.path.getmtime(yol):
        return False
    im = ac(yol)
    im.thumbnail((KUCUK_KENAR, KUCUK_KENAR), Image.LANCZOS)
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    with open(hedef, 'wb') as f:
        f.write(kaydet(im, KUCUK_KALITE))
    return True


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    toplam_once = toplam_sonra = 0
    sayi = kucuk = 0
    isler = [(os.path.join(RESIM, f), SAYFA_KENAR, SAYFA_KALITE, False)
             for f in sorted(os.listdir(RESIM)) if f.lower().endswith('.jpg')]
    for model in sorted(os.listdir(GALERI)):
        klasor = os.path.join(GALERI, model)
        if not os.path.isdir(klasor):
            continue
        for f in sorted(os.listdir(klasor)):
            if f.lower().endswith('.jpg'):
                isler.append((os.path.join(klasor, f), GALERI_KENAR, GALERI_KALITE, True))
    for i, (yol, kenar, kalite, galeri) in enumerate(isler, 1):
        ad = os.path.relpath(yol, ROOT)
        try:
            s = optimize(yol, kenar, kalite)
            if s:
                sayi += 1
                toplam_once += s[0]
                toplam_sonra += s[1]
                print('[%d/%d] %s: %.1f MB -> %.2f MB' % (i, len(isler), ad, s[0] / 1e6, s[1] / 1e6))
            if galeri and kucuk_uret(yol):
                kucuk += 1
        except Exception as e:
            print('[%d/%d] %s: ATLANDI (%s)' % (i, len(isler), ad, e))
    print()
    print('Optimize edilen: %d dosya, %.1f MB -> %.1f MB' % (sayi, toplam_once / 1e6, toplam_sonra / 1e6))
    print('Üretilen küçük önizleme: %d' % kucuk)
    if sayi:
        print('Orijinaller: %s' % YEDEK)


if __name__ == '__main__':
    main()
