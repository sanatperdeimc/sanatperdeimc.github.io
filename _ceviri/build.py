# -*- coding: utf-8 -*-
"""
Yabancı dil sayfalarını üretir: en/, de/, ru/, ar/, zh/ klasörlerindeki index.html dosyaları.

KULLANIM (proje klasöründe):   python _ceviri/build.py

- Kaynak her zaman Türkçe index.html'dir. Türkçe sayfada bir değişiklik yaptığınızda
  bu betiği yeniden çalıştırın; diğer dillerin sayfaları baştan oluşturulur.
- Çeviriler _ceviri/sozluk/<dil>.json dosyalarındadır: "Türkçe metin": "çevirisi".
  Türkçe sayfaya yeni bir metin eklerseniz veya bir metni değiştirirseniz, betik o metni
  "ÇEVRİLMEMİŞ" diye listeler; sözlüğe çevirisini ekleyip betiği tekrar çalıştırın.
  Çevirisi olmayan metin, yabancı sayfada Türkçe olarak kalır.
- en/, de/... klasörlerindeki dosyaları elle düzenlemeyin; her çalıştırmada üzerine yazılır.
"""
import html, json, os, re, sys, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DILLER = ['en', 'de', 'ru', 'ar', 'zh']
ALAN_ADI = 'https://sanatperdeimc.com'
OG_DIL = {'en': 'en_US', 'de': 'de_DE', 'ru': 'ru_RU', 'ar': 'ar_AR', 'zh': 'zh_CN'}

# Dile özel ek Google yazı tipleri (Latin dışı alfabeler için)
FONTLAR = {
    'ru': '&family=PT+Sans:wght@400;700&family=PT+Serif:wght@400;700',
    'ar': '&family=Noto+Naskh+Arabic:wght@400;700&family=Noto+Sans+Arabic:wght@400;500;600',
    'zh': '&family=Noto+Sans+SC:wght@400;500;600&family=Noto+Serif+SC:wght@400;700',
}

TOK = re.compile(r'(<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', re.S)
HARF = re.compile(r'[A-Za-zÇĞİÖŞÜçğıöşüâîû]')
TR_HARF = re.compile(r'[ÇĞİÖŞÜçğıöşü]')
ATTR = re.compile(r'\b(alt|aria-label|title|data-title|placeholder)="([^"]*)"')
WA = re.compile(r'(href="https://wa\.me/[^"?]*\?text=)([^"]*)(")')
# Çevrilmeden kalması normal olan metinler (marka, adres, e-posta, dil adları)
# Arapça (sağdan sola) sayfada soldan sağa kalması gereken parçalar: telefon, saat, e-posta, kullanıcı adı
LTR = re.compile(r'(Molla Hüsrev[^<]*?İstanbul|İ\.M\.Ç\.|Sanat Perde ve Döşemelik Kumaş|Sanat Perde|\+?\d[\d ]{6,}\d|\d{1,2}:\d{2}\s*[–-]\s*\d{1,2}:\d{2}|@\w+|[\w.]+@[\w.]+)')
SABIT = {'Sanat Perde', '@sanatperdeimc', 'sanatperdeimc@gmail.com', 'Türkçe', 'English', 'Deutsch'}


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def esc_text(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def esc_attr(s):
    return esc_text(s).replace('"', '&quot;')


def build(dil, kaynak, sozluk):
    eksik = []

    def cevir(s):
        if s in sozluk:
            return sozluk[s]
        if s not in SABIT and TR_HARF.search(s) and 'Sanat Perde ve Döşemelik' not in s and 'Molla Hüsrev' not in s:
            eksik.append(s)
        return None

    out = []
    for t in TOK.split(kaynak):
        if not t:
            continue
        if t.startswith('<!--') or t.startswith('<style'):
            out.append(t)
        elif t.startswith('<script'):
            for tr in ('Menüyü kapat', 'Menüyü aç'):
                if tr in sozluk:
                    t = t.replace("'" + tr + "'", "'" + sozluk[tr].replace("'", "\\'") + "'")
            out.append(t)
        elif t.startswith('<'):
            def attr_rep(m):
                v = cevir(m.group(2)) if HARF.search(m.group(2)) else None
                return m.group(0) if v is None else '%s="%s"' % (m.group(1), esc_attr(v))
            t = ATTR.sub(attr_rep, t)
            if t.startswith('<meta') and ('name="description"' in t or 'property="og:title"' in t or 'property="og:description"' in t):
                t = re.sub(r'content="([^"]*)"',
                           lambda m: 'content="%s"' % esc_attr(cevir(m.group(1)) or m.group(1)), t)

            def wa_rep(m):
                v = cevir(urllib.parse.unquote(m.group(2)))
                return m.group(0) if v is None else m.group(1) + urllib.parse.quote(v, safe='') + m.group(3)
            t = WA.sub(wa_rep, t)
            out.append(t)
        else:
            n = norm(t)
            if n and HARF.search(n):
                v = cevir(n)
                if v is not None:
                    bas = t[:len(t) - len(t.lstrip())]
                    son = t[len(t.rstrip()):]
                    t = bas + esc_text(v) + son
            if dil == 'ar':
                t = LTR.sub(lambda m: '\u2066' + m.group(0) + '\u2069', t)
            out.append(t)
    h = ''.join(out)

    # Dil ve yazı yönü
    h = h.replace('<html lang="tr">', '<html lang="%s"%s>' % (dil, ' dir="rtl"' if dil == 'ar' else ''), 1)
    # Göreli yollar bir üst klasöre (resimler, stil, ikonlar, dil bağlantıları)
    # (' ile başlayanlar galeri kodundaki JavaScript parçalarıdır; onlara dokunulmaz)
    h = re.sub(r'\b(src|href)="(?!https?:|#|\.\./|mailto:|tel:|data:|//|\')([^"]*)"',
               lambda m: '%s="../%s"' % (m.group(1), '' if m.group(2) == './' else m.group(2)), h)
    h = h.replace("url('resimler/", "url('../resimler/")
    h = h.replace("FOLDER = 'resimler/galeri/'", "FOLDER = '../resimler/galeri/'")
    # Dil seçicide geçerli dil
    h = h.replace(' aria-current="page">Türkçe', '>Türkçe')
    h = re.sub(r'(<a href="\.\./%s/" lang="%s" hreflang="%s"[^>]*)>' % (dil, dil, dil),
               r'\1 aria-current="page">', h)
    # Sayfanın kendi adresi
    h = h.replace('<link rel="canonical" href="%s/">' % ALAN_ADI,
                  '<link rel="canonical" href="%s/%s/">' % (ALAN_ADI, dil), 1)
    # Paylaşım önizlemesi: sayfa adresi ve dil
    h = h.replace('<meta property="og:url" content="%s/">' % ALAN_ADI,
                  '<meta property="og:url" content="%s/%s/">' % (ALAN_ADI, dil), 1)
    h = h.replace('<meta property="og:locale" content="tr_TR">',
                  '<meta property="og:locale" content="%s">' % OG_DIL[dil], 1)
    # Harita dili
    h = h.replace('!1str!2str', '!1s%s!2s%s' % (dil, dil))
    # Yazı tipleri
    if dil in FONTLAR:
        h = h.replace('family=Work+Sans:wght@400;500;600', 'family=Work+Sans:wght@400;500;600' + FONTLAR[dil], 1)
    return h, eksik


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    kaynak = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    hata = False
    for dil in DILLER:
        sozluk = json.load(open(os.path.join(ROOT, '_ceviri', 'sozluk', dil + '.json'), encoding='utf-8'))
        h, eksik = build(dil, kaynak, sozluk)
        os.makedirs(os.path.join(ROOT, dil), exist_ok=True)
        with open(os.path.join(ROOT, dil, 'index.html'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(h)
        eksik = list(dict.fromkeys(eksik))
        print('%s/index.html oluşturuldu' % dil + ('' if not eksik else '  –  ÇEVRİLMEMİŞ %d metin:' % len(eksik)))
        for e in eksik:
            hata = True
            print('    · ' + e[:110])
    if hata:
        print('\nÇevrilmemiş metinleri _ceviri/sozluk/<dil>.json dosyasına ekleyip betiği tekrar çalıştırın.')


if __name__ == '__main__':
    main()
