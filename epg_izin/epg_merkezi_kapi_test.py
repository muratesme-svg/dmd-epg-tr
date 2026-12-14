# G043 lisans kapisi testleri (Sahibi: MURAT EŞME). Calistir: python3 -I epg_izin/epg_merkezi_kapi_test.py
import json
import os
import subprocess
import sys
import tempfile
import unittest

BURASI = os.path.dirname(os.path.abspath(__file__))
KAPI = os.path.join(BURASI, 'epg_merkezi_kapi.py')
KAYIT = os.path.join(BURASI, 'epg_merkezi_izin.json')
IS_AKISLARI = [os.path.join(BURASI, '..', '.github', 'workflows', a) for a in ('epg-tr-vpn.yml', 'epg-tr.yml')]
KANIT = {'belgeTuru': 'yazili_izin', 'belgeUrl': 'https://ornek.invalid/izin.pdf',
         'alinti': 'Sentetik: merkezi yeniden dagitima yazili izin verilmistir.', 'dogrulamaTarihi': '2026-12-14'}


def calistir(kayit, siteler):
    r = subprocess.run([sys.executable, '-I', KAPI, '--kayit', kayit, '--siteler', siteler],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def gecici(veri, bom=False):
    f = tempfile.NamedTemporaryFile('wb', suffix='.json', delete=False)
    f.write((b'\xef\xbb\xbf' if bom else b'') + json.dumps(veri).encode('utf-8'))
    f.close()
    return f.name


class Kapi(unittest.TestCase):
    def site(self, **d):
        s = {'site': 'a.com', 'merkeziYayinaDahil': True, 'merkeziYenidenDagitimIzni': 'dogrulandi',
             'merkeziIzinKaniti': dict(KANIT)}
        s.update(d)
        return s

    def test_gercek_kayit_tum_siteleri_reddeder(self):
        with open(KAYIT, encoding='utf-8') as f:
            siteler = [s['site'] for s in json.load(f)['siteler']]
        kod, cikti = calistir(KAYIT, ','.join(siteler))
        self.assertEqual(kod, 3, cikti)
        for s in siteler:
            self.assertIn(s, cikti)

    def test_kayit_yok_bozuk_bos(self):
        self.assertEqual(calistir('/yok/kayit.json', 'a.com')[0], 3)
        bozuk = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        bozuk.write('{bozuk')
        bozuk.close()
        self.assertEqual(calistir(bozuk.name, 'a.com')[0], 3)
        self.assertEqual(calistir(gecici({'siteler': []}), 'a.com')[0], 3)

    def test_belgesiz_dogrulandi_yetmez(self):
        for bozuk in [None, [], {'belgeTuru': 'robots'}, dict(KANIT, belgeUrl='http://x.com/a'),
                      dict(KANIT, alinti='kisa'), dict(KANIT, dogrulamaTarihi='14.12.2026')]:
            s = self.site(merkeziIzinKaniti=bozuk)
            kod, cikti = calistir(gecici({'siteler': [s]}), 'a.com')
            self.assertEqual(kod, 3, (bozuk, cikti))

    def test_dahil_degil_ya_da_dogrulanmadi(self):
        self.assertEqual(calistir(gecici({'siteler': [self.site(merkeziYayinaDahil='true')]}), 'a.com')[0], 3)
        self.assertEqual(calistir(gecici({'siteler': [self.site(merkeziYenidenDagitimIzni='yasak')]}), 'a.com')[0], 3)

    def test_tek_izinsiz_site_tumunu_durdurur(self):
        kayit = gecici({'siteler': [self.site(), self.site(site='b.com', merkeziYayinaDahil=False)]})
        self.assertEqual(calistir(kayit, 'a.com,b.com')[0], 3)
        self.assertEqual(calistir(kayit, 'a.com,c.com')[0], 3)  # kayit disi

    def test_belgeli_izin_gecer_bom_dahil(self):
        self.assertEqual(calistir(gecici({'siteler': [self.site()]}), 'a.com')[0], 0)
        self.assertEqual(calistir(gecici({'siteler': [self.site()]}, bom=True), 'a.com')[0], 0)

    def test_is_akislari_kapiyi_cekim_ve_gonderimden_once_calistirir(self):
        for yol in IS_AKISLARI:
            with open(yol, encoding='utf-8') as f:
                s = f.read()
            kapi = s.index('epg_izin/epg_merkezi_kapi.py')
            self.assertLess(kapi, s.index('npm run grab'), yol)
            son_kapi = s.rindex('epg_izin/epg_merkezi_kapi.py')
            self.assertLess(son_kapi, s.index('git push'), yol)
            self.assertGreater(son_kapi, kapi, yol)
            self.assertIn('--sites=${{ env.SITELER }}', s)
            self.assertNotIn('\n  push:', s)  # push tetikleyicisi yok


if __name__ == '__main__':
    unittest.main()
