"""Pengujian SiJadwal UMKM (UAS: pengujian & validasi).

Jalankan dari folder proyek:  python -m unittest test_analisis -v
Tidak butuh Streamlit. Nilai "manual" dihitung tangan dari data contoh.
"""
import csv
import io
import itertools
import math
import sys
import unittest
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analisis  # noqa: E402
import laporan  # noqa: E402
from engine import pert, schedule, validate  # noqa: E402

CSV_UMKM = """id,nama,predecessor,durasi_cpm,a,m,b
A,Menentukan konsep produk dan target pasar,,2,1,2,3
B,Survei bahan baku dan pemasok,A,3,2,3,4
C,Menyusun resep awal,B,2,1,2,3
D,Produksi uji coba,C,2,1,2,4
E,Evaluasi dan penetapan spesifikasi produk,D,1,1,1,2
F,Mendesain kemasan dan label,E,3,2,3,4
G,Memesan dan menerima kemasan,F,5,3,5,8
H,Pengadaan bahan baku produksi perdana,E,2,1,2,4
I,Persiapan dan pemeriksaan peralatan,E,3,2,3,5
J,Melaksanakan produksi perdana,"H,I",2,1,2,3
K,Pemeriksaan mutu hasil produksi,J,1,1,1,2
L,Pengemasan dan pemberian label,"G,K",2,1,2,3
M,Pembuatan foto dan materi promosi,L,2,1,2,4
N,Persiapan katalog dan kanal penjualan,M,1,1,1,2
O,Peluncuran penjualan perdana,N,1,1,1,2
"""
UMKM = list(csv.DictReader(io.StringIO(CSV_UMKM)))
PROYEK = dict(id="KP-001", nama="Keripik Pisang", deskripsi="uji", mulai="2026-11-11", target=30.02, satuan="hari")
KRITIS_UMKM = list("ABCDEFGLMNO")


def contoh_uas():
    """Contoh dosen (UAS bagian 8). Tabel hasil di soal menunjukkan C slack 1 dan LF C = 7,
    artinya D bergantung pada B dan C; tabel predecessor di soal hanya menulis B."""
    def r(i, pred, d):
        return dict(id=i, nama=f"Aktivitas {i}", predecessor=pred, durasi_cpm=d, a=d, m=d, b=d)
    return [r("A", "", 3), r("B", "A", 4), r("C", "A", 3), r("D", "B,C", 5)]


def jalur_manual(rows, durasi):
    """Pembanding independen: enumerasi semua jalur awal→akhir, ambil yang terpanjang."""
    pred = {r["id"]: [x for x in r["predecessor"].split(",") if x] for r in rows}
    succ = {i: [] for i in pred}
    for i, ps in pred.items():
        for p in ps:
            succ[p].append(i)
    semua = []

    def dfs(i, path):
        if not succ[i]:
            semua.append(path)
        for s in succ[i]:
            dfs(s, path + [s])

    for i in pred:
        if not pred[i]:
            dfs(i, [i])
    panjang = {tuple(p): sum(durasi[i] for i in p) for p in semua}
    maks = max(panjang.values())
    return maks, {p for p, v in panjang.items() if abs(v - maks) < 1e-9}


class TestValidasi(unittest.TestCase):
    def baris(self, **kw):
        d = dict(id="A", nama="x", predecessor="", durasi_cpm=1, a=1, m=1, b=1)
        d.update(kw)
        return d

    def test_durasi_negatif(self):
        with self.assertRaises(ValueError):
            validate([self.baris(durasi_cpm=-1)])

    def test_urutan_abm_salah(self):
        with self.assertRaises(ValueError):
            validate([self.baris(a=3, m=2, b=4)])

    def test_id_duplikat(self):
        with self.assertRaises(ValueError):
            validate([self.baris(), self.baris()])

    def test_predecessor_tidak_ada(self):
        with self.assertRaises(ValueError):
            validate([self.baris(predecessor="Z")])

    def test_predecessor_diri_sendiri(self):
        with self.assertRaises(ValueError):
            validate([self.baris(predecessor="A")])

    def test_siklus(self):
        with self.assertRaises(ValueError):
            validate([self.baris(id="A", predecessor="B"), self.baris(id="B", predecessor="A")])

    def test_predecessor_valid(self):
        clean, pred, succ, order = validate(UMKM)
        self.assertEqual(len(clean), 15)
        self.assertEqual(pred["J"], ["H", "I"])
        self.assertEqual(order[0], "A")


class TestCPM(unittest.TestCase):
    def test_contoh_dosen(self):
        t = {r["id"]: r for r in schedule(contoh_uas())["table"]}
        harapan = dict(A=(0, 3, 0, 3, 0), B=(3, 7, 3, 7, 0), C=(3, 6, 4, 7, 1), D=(7, 12, 7, 12, 0))
        for i, (es, ef, ls, lf, sl) in harapan.items():
            self.assertEqual((t[i]["ES"], t[i]["EF"], t[i]["LS"], t[i]["LF"], t[i]["slack"]), (es, ef, ls, lf, sl), i)

    def test_umkm_hitungan_manual(self):
        r = schedule(UMKM)
        t = {x["id"]: x for x in r["table"]}
        self.assertEqual(r["duration"], 24)
        self.assertEqual([x for x in r["order"] if t[x]["kritis"]], KRITIS_UMKM)
        self.assertEqual(r["paths"], [KRITIS_UMKM])
        # slack manual: H=3; I,J,K=2
        self.assertEqual({i: t[i]["slack"] for i in "HIJK"}, dict(H=3, I=2, J=2, K=2))
        self.assertEqual((t["G"]["ES"], t["G"]["EF"]), (13, 18))
        self.assertEqual((t["L"]["ES"], t["L"]["EF"]), (18, 20))

    def test_enumerasi_jalur_independen(self):
        r = schedule(UMKM)
        dur = {x["id"]: x["durasi"] for x in r["table"]}
        maks, jalur = jalur_manual(UMKM, dur)
        self.assertAlmostEqual(r["duration"], maks)
        self.assertEqual({tuple(p) for p in r["paths"]}, jalur)

    def test_jalur_kritis_sama_dengan_durasi_proyek(self):
        r = schedule(UMKM)
        for d in analisis.durasi_jalur(r["paths"], r["table"]):
            self.assertAlmostEqual(d, r["duration"])

    def test_dua_jalur_kritis_paralel(self):
        rows = [dict(id=i, nama=i, predecessor=p, durasi_cpm=d, a=d, m=d, b=d)
                for i, p, d in [("A", "", 2), ("B", "A", 3), ("C", "A", 3), ("D", "B,C", 1)]]
        r = schedule(rows)
        self.assertEqual(sorted(r["paths"]), [["A", "B", "D"], ["A", "C", "D"]])


class TestPERT(unittest.TestCase):
    def test_umkm_hitungan_manual(self):
        p = pert(UMKM, 30.02)
        self.assertAlmostEqual(p["schedule"]["duration"], 25.0)          # TEp manual
        stat = analisis.pilih_jalur_pert(p["path_stats"])
        self.assertEqual(stat["jalur"], " → ".join(KRITIS_UMKM))
        self.assertAlmostEqual(stat["varians"], 11 / 6)                  # 1,8333
        sd = math.sqrt(11 / 6)
        self.assertAlmostEqual(stat["standar_deviasi"], sd)
        z = (30.02 - 25.0) / sd
        self.assertAlmostEqual(stat["Z"], z)
        self.assertAlmostEqual(stat["probabilitas"], NormalDist().cdf(z))

    def test_te_varians_per_aktivitas(self):
        a = {x["id"]: x for x in pert(UMKM, 30)["activity"]}
        self.assertAlmostEqual(a["D"]["TE"], 13 / 6)
        self.assertAlmostEqual(a["G"]["varians"], (5 / 6) ** 2)

    def test_target_sama_dengan_te_peluang_50_persen(self):
        stat = pert(UMKM, 25.0)["path_stats"][0]
        self.assertAlmostEqual(stat["probabilitas"], 0.5)

    def test_pilih_jalur_varians_terbesar(self):
        stats = [dict(jalur="X", varians=1.0), dict(jalur="Y", varians=2.5), dict(jalur="Z", varians=2.5)]
        self.assertEqual(analisis.pilih_jalur_pert(stats)["jalur"], "Y")
        self.assertIsNone(analisis.pilih_jalur_pert([]))

    def test_jalur_kritis_cpm_vs_pert(self):
        r = analisis.bandingkan_jalur_kritis(schedule(UMKM)["paths"], pert(UMKM, 30)["schedule"]["paths"])
        self.assertTrue(r["sama"])
        beda = analisis.bandingkan_jalur_kritis([["A", "B"]], [["A", "C"]])
        self.assertFalse(beda["sama"])
        self.assertEqual((beda["hanya_cpm"], beda["hanya_pert"]), (["A → B"], ["A → C"]))


class TestSimulasi(unittest.TestCase):
    def sim(self, act, delta, metode="CPM"):
        return analisis.jalankan_simulasi(UMKM, act, delta, metode, 30.02)

    def test_s1_nonkritis_dalam_slack(self):
        sc = self.sim("H", 2)
        self.assertEqual(sc["ringkasan"]["selisih"], 0)
        t = {r["id"]: r for r in sc["perbandingan"]}
        self.assertEqual((t["H"]["slack_awal"], t["H"]["slack_simulasi"]), (3, 1))
        self.assertEqual(sc["ringkasan"]["menjadi_kritis"], [])
        self.assertFalse(sc["ringkasan"]["jalur_berubah"])

    def test_nonkritis_tepat_sebesar_slack_menjadi_kritis(self):
        sc = self.sim("H", 3)
        self.assertEqual(sc["ringkasan"]["selisih"], 0)
        self.assertEqual(sc["ringkasan"]["menjadi_kritis"], ["H", "J", "K"])   # H habis slack → J, K ikut kritis
        self.assertTrue(sc["ringkasan"]["jalur_berubah"])

    def test_nonkritis_melebihi_slack(self):
        sc = self.sim("H", 5)                       # slack 3 → lebih 2
        self.assertEqual(sc["ringkasan"]["selisih"], 2)
        self.assertEqual(sc["ringkasan"]["durasi_simulasi"], 26)
        self.assertIn("H", sc["ringkasan"]["menjadi_kritis"])

    def test_s2_kritis_diperpanjang(self):
        sc = self.sim("A", 2)
        self.assertEqual(sc["ringkasan"]["selisih"], 2)
        t = {r["id"]: r for r in sc["perbandingan"]}
        self.assertEqual((t["B"]["ES_awal"], t["B"]["ES_simulasi"]), (2, 4))
        self.assertEqual(t["A"]["perubahan_durasi"], 2)
        self.assertEqual(sc["ringkasan"]["n_kritis_awal"], sc["ringkasan"]["n_kritis_simulasi"])

    def test_s3_percepatan_jalur_lain_menjadi_kritis(self):
        sc = self.sim("G", -3)
        rg = sc["ringkasan"]
        # G 5→2: jalur lewat G = 15, jalur lewat I,J,K = 16 → proyek 22 (bukan 21)
        self.assertEqual(rg["durasi_simulasi"], 22)
        self.assertEqual(rg["selisih"], -2)
        self.assertEqual(rg["menjadi_kritis"], ["I", "J", "K"])
        self.assertEqual(rg["tidak_lagi_kritis"], ["F", "G"])
        self.assertTrue(rg["jalur_berubah"])
        self.assertIn("hanya menurunkan", " ".join(sc["interpretasi"]))

    def test_simulasi_pert_memperbarui_hasil_pert(self):
        sc = self.sim("G", -3, "PERT")
        self.assertAlmostEqual(sc["ringkasan"]["durasi_awal"], 25.0)
        # jalur lewat G = 15,5 ; jalur lewat I = 16,6667 → TEp baru = 16,6667 + 6,5
        self.assertAlmostEqual(sc["ringkasan"]["durasi_simulasi"], 16 + 2 / 3 + 6.5)
        self.assertNotAlmostEqual(sc["prob_awal"], sc["prob_simulasi"])

    def test_data_asli_tidak_berubah(self):
        salinan = [dict(r) for r in UMKM]
        self.sim("G", -3)
        self.assertEqual(UMKM, salinan)

    def test_percepatan_melebihi_batas_ditolak(self):
        with self.assertRaises(ValueError):
            self.sim("G", -4)                       # batas = min(durasi 5, a 3) = 3
        with self.assertRaises(ValueError):
            self.sim("ZZ", 1)
        with self.assertRaises(ValueError):
            analisis.jalankan_simulasi(UMKM, "A", 1, "XYZ", 30)

    def test_delta_nol(self):
        sc = self.sim("A", 0)
        self.assertEqual(sc["ringkasan"]["selisih"], 0)
        self.assertIn("sama dengan jadwal awal", sc["interpretasi"][0])

    def test_skenario_contoh(self):
        s = analisis.skenario_contoh(schedule(UMKM), UMKM)
        self.assertEqual([(x["act_id"], x["delta"]) for x in s], [("H", 2.0), ("A", 2.0), ("G", -3.0)])
        for x in s:                                   # semua contoh harus bisa dijalankan
            analisis.jalankan_simulasi(UMKM, x["act_id"], x["delta"], "PERT", 30)

    def test_skenario_contoh_tanpa_nonkritis(self):
        rantai = [dict(id=i, nama=i, predecessor=p, durasi_cpm=2, a=1, m=2, b=3)
                  for i, p in [("A", ""), ("B", "A")]]
        s = analisis.skenario_contoh(schedule(rantai), rantai)
        self.assertIsNone(s[0]["act_id"])
        self.assertIsNotNone(s[1]["act_id"])


class TestSensitivitas(unittest.TestCase):
    def test_urutan_dan_nilai(self):
        s = analisis.analisis_sensitivitas(UMKM, "CPM", 1.0)
        t = {x["id"]: x for x in s}
        self.assertEqual([x["id"] for x in s[:11]], KRITIS_UMKM)       # kritis dulu
        self.assertEqual(t["G"]["dampak_perpanjangan"], 1)
        self.assertEqual(t["H"]["dampak_perpanjangan"], 0)
        self.assertEqual(t["G"]["penghematan_percepatan"], 1)
        self.assertEqual(t["H"]["penghematan_percepatan"], 0)
        self.assertEqual(t["G"]["jalur_dilalui"], 1)

    def test_pert(self):
        s = analisis.analisis_sensitivitas(UMKM, "PERT", 1.0)
        self.assertEqual(s[0]["dampak_perpanjangan"], 1)


class TestLaporan(unittest.TestCase):
    def test_excel_memuat_semua_komponen_uas(self):
        from openpyxl import load_workbook
        cpm, p = schedule(UMKM), pert(UMKM, 30.02)
        sens = analisis.analisis_sensitivitas(UMKM, "CPM")
        sc = analisis.jalankan_simulasi(UMKM, "G", -3, "CPM", 30.02)
        kes = analisis.kesimpulan_rekomendasi(PROYEK, UMKM, cpm, p, sens, sc)
        wb = load_workbook(io.BytesIO(laporan.bangun_excel(PROYEK, validate(UMKM)[0], cpm, p, sens, sc, kes)))
        for nama in ["Proyek", "Aktivitas", "CPM", "Jalur_Kritis", "PERT_Aktivitas", "Jadwal_PERT",
                     "Statistik_PERT", "Sensitivitas", "Simulasi", "Perbandingan", "Kesimpulan"]:
            self.assertIn(nama, wb.sheetnames)
        self.assertEqual(wb["Aktivitas"].max_row, 16)
        jalur = [[c.value for c in row] for row in wb["Jalur_Kritis"].iter_rows(min_row=2)]
        self.assertEqual(jalur[0][3], 24)                              # durasi jalur CPM
        self.assertTrue(any(r[0] == "Rekomendasi" for r in wb["Kesimpulan"].iter_rows(min_row=2, values_only=True)))

    def test_excel_tanpa_simulasi(self):
        from openpyxl import load_workbook
        cpm, p = schedule(UMKM), pert(UMKM, 30.02)
        sens = analisis.analisis_sensitivitas(UMKM)
        kes = analisis.kesimpulan_rekomendasi(PROYEK, UMKM, cpm, p, sens, None)
        wb = load_workbook(io.BytesIO(laporan.bangun_excel(PROYEK, validate(UMKM)[0], cpm, p, sens, None, kes)))
        self.assertNotIn("Simulasi", wb.sheetnames)
        self.assertIn("Kesimpulan", wb.sheetnames)

    def test_kesimpulan_berisi_angka_hasil(self):
        cpm, p = schedule(UMKM), pert(UMKM, 30.02)
        kes = analisis.kesimpulan_rekomendasi(PROYEK, UMKM, cpm, p, analisis.analisis_sensitivitas(UMKM), None)
        teks = " ".join(kes["kesimpulan"])
        self.assertIn("24 hari", teks)
        self.assertIn("1 jalur kritis", teks)
        self.assertIn("Z = 3.7", teks)


if __name__ == "__main__":
    unittest.main()
