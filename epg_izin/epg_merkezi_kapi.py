#!/usr/bin/env python3
# G043 merkezi EPG lisans kapisi (Sahibi: MURAT EŞME).
# dmd-pro epg/epg_lisans_kapisi.js ile AYNI kural: bir site merkezi yayina ancak kayitta
# merkeziYayinaDahil == true, merkeziYenidenDagitimIzni == "dogrulandi" ve hak sahibinin
# belgesine dayanan gecerli merkeziIzinKaniti varsa girer. Kayit yoksa / bozuksa / tek bir
# site bile izinsizse cikis kodu 3 (yayin YAPILMAZ). Varsayilan: KAPALI.
# Kullanim: python3 epg_izin/epg_merkezi_kapi.py --kayit epg_izin/epg_merkezi_izin.json --siteler a.com,b.com
import json
import re
import sys

KANIT_TURLERI = {'acik_lisans_metni', 'yazili_izin', 'sozlesme'}


def kanit_reddi(k):
    if not isinstance(k, dict):
        return 'merkeziIzinKaniti=yok'
    if k.get('belgeTuru') not in KANIT_TURLERI:
        return 'merkeziIzinKaniti.belgeTuru=gecersiz'
    url = k.get('belgeUrl')
    if not isinstance(url, str) or not re.fullmatch(r'https://[^\s/]+\.[^\s]+', url):
        return 'merkeziIzinKaniti.belgeUrl=gecersiz'
    alinti = k.get('alinti')
    if not isinstance(alinti, str) or len(alinti.strip()) < 20:
        return 'merkeziIzinKaniti.alinti=eksik'
    tarih = k.get('dogrulamaTarihi')
    if not isinstance(tarih, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', tarih):
        return 'merkeziIzinKaniti.dogrulamaTarihi=gecersiz'
    return None


def site_reddi(harita, site):
    p = harita.get(site)
    if p is None:
        return 'kayit_disi'
    if p.get('merkeziYayinaDahil') is not True:
        return 'merkeziYayinaDahil=%s' % json.dumps(p.get('merkeziYayinaDahil'))
    if p.get('merkeziYenidenDagitimIzni') != 'dogrulandi':
        return 'merkeziYenidenDagitimIzni=%s' % p.get('merkeziYenidenDagitimIzni')
    return kanit_reddi(p.get('merkeziIzinKaniti'))


def main(argv):
    kayit, siteler = None, None
    i = 0
    while i < len(argv):
        if argv[i] == '--kayit' and i + 1 < len(argv):
            kayit = argv[i + 1]
            i += 2
        elif argv[i] == '--siteler' and i + 1 < len(argv):
            siteler = [s.strip() for s in argv[i + 1].split(',') if s.strip()]
            i += 2
        else:
            print('[KAPI RED] kullanim: --kayit <json> --siteler a,b', file=sys.stderr)
            return 2
    if not kayit or not siteler:
        print('[KAPI RED] --kayit ve en az bir site gerekli', file=sys.stderr)
        return 2
    try:
        with open(kayit, encoding='utf-8-sig') as f:
            veri = json.load(f)
        harita = {}
        for s in veri.get('siteler', []):
            if isinstance(s, dict) and isinstance(s.get('site'), str) and s['site']:
                harita[s['site']] = s
    except Exception as e:  # kayit yok / okunamadi / bozuk: yayin yok
        print('[KAPI RED] izin kaydi okunamadi: %s' % e, file=sys.stderr)
        return 3
    if not harita:
        print('[KAPI RED] izin kaydi bos', file=sys.stderr)
        return 3
    red = [(s, site_reddi(harita, s)) for s in siteler]
    red = [(s, n) for s, n in red if n]
    if red:
        print('[KAPI RED] merkezi yeniden dagitim izni kanitlanmamis: '
              + ', '.join('%s (%s)' % (s, n) for s, n in red), file=sys.stderr)
        return 3
    print('[KAPI] yayin uygun: ' + ', '.join(siteler))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
