"""Logika analisis dan simulasi SiJadwal UMKM (Python murni, tanpa Streamlit).

Semua fungsi di sini menerima dan mengembalikan struktur data biasa (dict/list),
sehingga dapat diuji langsung dengan data contoh (lihat tests/test_analisis.py).
Perhitungan CPM/PERT tetap dilakukan oleh engine.py.
"""
import math
from collections import Counter

from engine import EPS, pert, schedule, validate


# =========================================================
# Utilitas kecil
# =========================================================
def fmt(x, nd=2):
    """Angka ringkas: 5.0 -> '5', 2.1667 -> '2.17'."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return f"{v:.{nd}f}".rstrip("0").rstrip(".")


def _bersih(x):
    """Buang derau floating point (mis. 1e-15 atau -0.0)."""
    return 0.0 if abs(x) < EPS else float(x)


def durasi_jalur(paths, table):
    """Durasi tiap jalur = jumlah durasi aktivitas pada jalur (UAS Tahap 5)."""
    dur = {str(r["id"]): float(r["durasi"]) for r in table}
    return [sum(dur[str(i)] for i in path) for path in paths]


# =========================================================
# PERT: pemilihan jalur & interpretasi
# =========================================================
def pilih_jalur_pert(path_stats):
    """Jalur kritis PERT yang dipakai untuk varians proyek dan probabilitas.

    Bila ada beberapa jalur kritis, dipilih yang varians-nya terbesar
    (paling konservatif); jika seri, jalur pertama.
    """
    if not path_stats:
        return None
    return max(path_stats, key=lambda s: s["varians"])


def interpretasi_probabilitas(prob):
    if prob is None:
        return "Probabilitas belum dapat dihitung."
    if prob >= 0.8:
        tingkat = "tinggi"
    elif prob >= 0.5:
        tingkat = "sedang"
    else:
        tingkat = "rendah"
    return f"Peluang proyek selesai tepat target sebesar {prob * 100:.2f}% tergolong {tingkat}."


def bandingkan_jalur_kritis(cpm_paths, pert_paths):
    """Bandingkan jalur kritis CPM dan PERT (UAS Tahap 4)."""
    c = [tuple(map(str, p)) for p in cpm_paths]
    q = [tuple(map(str, p)) for p in pert_paths]
    hanya_cpm = [" → ".join(p) for p in c if p not in q]
    hanya_pert = [" → ".join(p) for p in q if p not in c]
    sama = not hanya_cpm and not hanya_pert
    if sama:
        teks = ("Jalur kritis CPM dan PERT sama. Aktivitas yang menentukan jadwal tidak berubah "
                "ketika ketidakpastian durasi (a, m, b) diperhitungkan.")
    else:
        teks = ("Jalur kritis CPM dan PERT berbeda. PERT memakai waktu harapan TE = (a + 4m + b) / 6, "
                "sehingga aktivitas dengan estimasi pesimistis jauh dari nilai paling mungkin menjadi lebih "
                "panjang dari durasi CPM dan dapat memindahkan jalur terpanjang.")
    return dict(sama=sama, hanya_cpm=hanya_cpm, hanya_pert=hanya_pert, penjelasan=teks)


# =========================================================
# Perubahan durasi aktivitas (dasar simulasi)
# =========================================================
def batas_percepatan(row):
    """Pengurangan durasi terbesar yang masih sah: tidak melewati durasi CPM maupun a."""
    return min(float(row["durasi_cpm"]), float(row["a"]))


def ubah_durasi(rows, act_id, delta):
    """Salinan rows dengan durasi aktivitas act_id digeser sebesar delta.

    Pergeseran diterapkan sekaligus ke durasi_cpm dan a, m, b, sehingga CPM
    maupun PERT dapat dihitung ulang dari data yang sama. Delta positif
    memperpanjang, negatif mempercepat.
    """
    delta = float(delta)
    if not math.isfinite(delta):
        raise ValueError("Perubahan durasi harus berupa angka berhingga.")
    hasil, ketemu = [], False
    for r in rows:
        r2 = dict(r)
        if str(r2["id"]) == str(act_id):
            ketemu = True
            batas = batas_percepatan(r2)
            if delta < -batas - EPS:
                raise ValueError(
                    f"Aktivitas {act_id} paling banyak dapat dipercepat {fmt(batas)} "
                    f"(batas durasi CPM dan a); diminta {fmt(abs(delta))}."
                )
            for k in ("durasi_cpm", "a", "m", "b"):
                r2[k] = max(0.0, float(r2[k]) + delta)
        hasil.append(r2)
    if not ketemu:
        raise ValueError(f"Aktivitas {act_id} tidak ditemukan.")
    return hasil


# =========================================================
# Perbandingan jadwal awal vs simulasi (UAS Tahap 8)
# =========================================================
def _status_kritis(awal, sim):
    if awal and sim:
        return "Tetap kritis"
    if not awal and sim:
        return "Menjadi kritis"
    if awal and not sim:
        return "Tidak lagi kritis"
    return "Tetap nonkritis"


def _status_jadwal(r, act_id):
    if str(r["id"]) == str(act_id) and abs(r["perubahan_durasi"]) > EPS:
        return "✏️ Durasi diubah"
    if abs(r["perubahan_mulai"]) > EPS or abs(r["perubahan_selesai"]) > EPS:
        return "↔ Jadwal bergeser"
    if abs(r["perubahan_slack"]) > EPS:
        return "↕ Slack berubah"
    return "— Tetap"


def bandingkan(base, sim, act_id=None):
    """Tabel perbandingan per aktivitas: durasi, ES/EF/LS/LF, slack, status kritis."""
    t0 = {r["id"]: r for r in base["table"]}
    t1 = {r["id"]: r for r in sim["table"]}
    hasil = []
    for i in base["order"]:
        a, b = t0[i], t1[i]
        r = dict(
            id=i, nama=a["nama"],
            durasi_awal=a["durasi"], durasi_simulasi=b["durasi"],
            perubahan_durasi=_bersih(b["durasi"] - a["durasi"]),
            ES_awal=a["ES"], ES_simulasi=b["ES"], perubahan_mulai=_bersih(b["ES"] - a["ES"]),
            EF_awal=a["EF"], EF_simulasi=b["EF"], perubahan_selesai=_bersih(b["EF"] - a["EF"]),
            LS_awal=a["LS"], LS_simulasi=b["LS"],
            LF_awal=a["LF"], LF_simulasi=b["LF"],
            slack_awal=a["slack"], slack_simulasi=b["slack"],
            perubahan_slack=_bersih(b["slack"] - a["slack"]),
            kritis_awal=bool(a["kritis"]), kritis_simulasi=bool(b["kritis"]),
        )
        r["status_kritis"] = _status_kritis(r["kritis_awal"], r["kritis_simulasi"])
        r["status"] = _status_jadwal(r, act_id)
        hasil.append(r)
    return hasil


def ringkas_perbandingan(base, sim, perb):
    """Ringkasan tingkat proyek: durasi, jumlah/daftar aktivitas kritis, jalur kritis."""
    jalur_awal = [" → ".join(p) for p in base["paths"]]
    jalur_sim = [" → ".join(p) for p in sim["paths"]]
    return dict(
        durasi_awal=base["duration"],
        durasi_simulasi=sim["duration"],
        selisih=_bersih(sim["duration"] - base["duration"]),
        n_kritis_awal=sum(r["kritis_awal"] for r in perb),
        n_kritis_simulasi=sum(r["kritis_simulasi"] for r in perb),
        menjadi_kritis=[r["id"] for r in perb if r["status_kritis"] == "Menjadi kritis"],
        tidak_lagi_kritis=[r["id"] for r in perb if r["status_kritis"] == "Tidak lagi kritis"],
        jalur_awal=jalur_awal,
        jalur_simulasi=jalur_sim,
        jalur_berubah=set(jalur_awal) != set(jalur_sim),
        n_bergeser=sum(
            1 for r in perb if abs(r["perubahan_mulai"]) > EPS or abs(r["perubahan_selesai"]) > EPS
        ),
        n_slack_berubah=sum(1 for r in perb if abs(r["perubahan_slack"]) > EPS),
    )


# =========================================================
# Simulasi perubahan durasi (UAS Tahap 7)
# =========================================================
def jalankan_simulasi(rows, act_id, delta, metode, target):
    """Ubah durasi satu aktivitas, lalu hitung ulang CPM dan PERT.

    metode ('CPM' atau 'PERT') menentukan jadwal mana yang dibandingkan;
    probabilitas PERT awal dan simulasi selalu dihitung.
    """
    if metode not in ("CPM", "PERT"):
        raise ValueError("Metode harus CPM atau PERT.")
    clean = validate(rows)[0]
    act_id = str(act_id)
    sim_rows = ubah_durasi(clean, act_id, delta)

    cpm0, cpm1 = schedule(clean), schedule(sim_rows)
    p0, p1 = pert(clean, target), pert(sim_rows, target)
    base = p0["schedule"] if metode == "PERT" else cpm0
    sim = p1["schedule"] if metode == "PERT" else cpm1

    baris = next(r for r in base["table"] if r["id"] == act_id)
    baris_sim = next(r for r in sim["table"] if r["id"] == act_id)
    perb = bandingkan(base, sim, act_id)
    stat0, stat1 = pilih_jalur_pert(p0["path_stats"]), pilih_jalur_pert(p1["path_stats"])
    sc = dict(
        metode=metode, act_id=act_id, nama=baris["nama"], delta=float(delta),
        dur_aktivitas_awal=baris["durasi"], dur_aktivitas_simulasi=baris_sim["durasi"],
        es0=baris["ES"], slack0=baris["slack"],
        base=base, sim=sim, cpm_awal=cpm0, cpm_simulasi=cpm1, pert_awal=p0, pert_simulasi=p1,
        prob_awal=stat0["probabilitas"] if stat0 else None,
        prob_simulasi=stat1["probabilitas"] if stat1 else None,
        perbandingan=perb, ringkasan=ringkas_perbandingan(base, sim, perb),
    )
    sc["interpretasi"] = interpretasi_simulasi(sc)
    return sc


def interpretasi_simulasi(sc):
    """Kalimat analisis otomatis dari hasil simulasi (dasar kesimpulan/rekomendasi)."""
    a, d, s0, rg = sc["act_id"], sc["delta"], sc["slack0"], sc["ringkasan"]
    sel = rg["selisih"]
    if abs(d) < EPS:
        return ["Perubahan durasi 0: jadwal simulasi sama dengan jadwal awal."]
    kritis = abs(s0) < EPS
    pesan = []
    if d > 0:
        if kritis:
            pesan.append(
                f"Aktivitas {a} berada di jalur kritis (slack 0), sehingga perpanjangan {fmt(d)} "
                f"memundurkan durasi proyek sebesar {fmt(sel)}."
            )
        elif d <= s0 + EPS:
            sisa = s0 - d
            akhir = (
                "slack habis sehingga aktivitas ini menjadi kritis"
                if sisa < EPS else f"sisa slack {fmt(sisa)}"
            )
            pesan.append(
                f"Aktivitas {a} nonkritis dengan slack {fmt(s0)}. Perpanjangan {fmt(d)} masih di dalam slack "
                f"({akhir}), sehingga durasi proyek tetap {fmt(sc['sim']['duration'])}."
            )
        else:
            pesan.append(
                f"Perpanjangan {fmt(d)} melebihi slack aktivitas {a} ({fmt(s0)}) sebesar {fmt(d - s0)}. "
                f"Aktivitas menjadi kritis dan durasi proyek mundur {fmt(sel)}."
            )
    else:
        cepat = abs(d)
        if kritis:
            hemat = -sel
            if hemat >= cepat - EPS:
                pesan.append(
                    f"Aktivitas {a} berada di jalur kritis; percepatan {fmt(cepat)} menurunkan durasi proyek "
                    f"sebesar {fmt(hemat)}."
                )
            elif hemat > EPS:
                pesan.append(
                    f"Percepatan {fmt(cepat)} pada aktivitas kritis {a} hanya menurunkan durasi proyek "
                    f"{fmt(hemat)}, karena jalur lain menjadi kritis lebih dulu."
                )
            else:
                pesan.append(
                    f"Percepatan aktivitas {a} tidak menurunkan durasi proyek karena masih ada jalur kritis paralel."
                )
        else:
            pesan.append(
                f"Aktivitas {a} nonkritis (slack {fmt(s0)}); mempercepatnya tidak menurunkan durasi proyek, "
                f"hanya menambah slack sebesar {fmt(cepat)}."
            )
    if rg["menjadi_kritis"]:
        pesan.append("Aktivitas yang menjadi kritis: " + ", ".join(rg["menjadi_kritis"]) + ".")
    if rg["tidak_lagi_kritis"]:
        pesan.append("Aktivitas yang tidak lagi kritis: " + ", ".join(rg["tidak_lagi_kritis"]) + ".")
    pesan.append(
        "Jalur kritis berubah." if rg["jalur_berubah"] else "Jalur kritis tidak berubah."
    )
    pesan.append(
        f"{rg['n_bergeser']} aktivitas bergeser jadwalnya dan {rg['n_slack_berubah']} aktivitas berubah slack-nya."
    )
    if sc["prob_awal"] is not None and sc["prob_simulasi"] is not None:
        pesan.append(
            f"Peluang mencapai target PERT berubah dari {sc['prob_awal'] * 100:.2f}% "
            f"menjadi {sc['prob_simulasi'] * 100:.2f}%."
        )
    return pesan


def skenario_contoh(result, rows):
    """Tiga skenario sesuai UAS, dipilih otomatis dari data saat ini.

    1. aktivitas nonkritis diperpanjang (di dalam slack),
    2. aktivitas kritis diperpanjang,
    3. aktivitas kritis dipercepat (dapat memunculkan jalur kritis baru).
    """
    clean = validate(rows)[0]
    by_id = {r["id"]: r for r in clean}
    table = result["table"]
    nonkritis = [r for r in table if r["slack"] > EPS]
    kritis = [r for r in table if r["slack"] <= EPS]

    s1 = dict(kode="S1", judul="01 · Nonkritis diperpanjang",
              deskripsi="Aktivitas nonkritis diperpanjang di dalam slack-nya: durasi proyek tetap, slack berkurang.",
              act_id=None, delta=0.0)
    s2 = dict(kode="S2", judul="02 · Kritis diperpanjang",
              deskripsi="Aktivitas kritis diperpanjang: durasi proyek ikut mundur dan jadwal sesudahnya bergeser.",
              act_id=None, delta=0.0)
    s3 = dict(kode="S3", judul="03 · Kritis dipercepat",
              deskripsi="Aktivitas kritis dipercepat: durasi proyek turun, dan jalur lain dapat menjadi kritis.",
              act_id=None, delta=0.0)

    if nonkritis:
        r = max(nonkritis, key=lambda x: x["slack"])
        d = float(max(1, math.floor(0.6 * r["slack"] + 0.5)))
        if d >= r["slack"]:
            d = round(0.6 * r["slack"], 2)
        s1.update(act_id=r["id"], delta=d)
    if kritis:
        s2.update(act_id=kritis[0]["id"], delta=2.0)
        terbaik = max(kritis, key=lambda x: batas_percepatan(by_id[x["id"]]))
        ruang = batas_percepatan(by_id[terbaik["id"]])
        if ruang > EPS:
            s3.update(act_id=terbaik["id"], delta=-min(ruang, 3.0))
    return [s1, s2, s3]


# =========================================================
# Aktivitas paling berpengaruh (UAS Tahap 8)
# =========================================================
def analisis_sensitivitas(rows, metode="CPM", delta=1.0):
    """Dampak ke durasi proyek bila tiap aktivitas diperpanjang/dipercepat sebesar delta."""
    field = "te" if metode == "PERT" else "durasi_cpm"
    clean = validate(rows)[0]
    dasar = schedule(clean, field)
    tabel = {r["id"]: r for r in dasar["table"]}
    dilalui = Counter(str(i) for jalur in dasar["paths"] for i in jalur)
    hasil = []
    for r in clean:
        i = r["id"]
        naik = schedule(ubah_durasi(clean, i, delta), field)["duration"] - dasar["duration"]
        ruang = min(float(delta), batas_percepatan(r))
        turun = 0.0
        if ruang > EPS:
            turun = dasar["duration"] - schedule(ubah_durasi(clean, i, -ruang), field)["duration"]
        slack = tabel[i]["slack"]
        if tabel[i]["kritis"]:
            ket = "Kritis: langsung memengaruhi durasi proyek"
        elif slack >= delta - EPS:
            ket = f"Aman: slack {fmt(slack)} ≥ {fmt(delta)}"
        else:
            ket = f"Hampir kritis: slack hanya {fmt(slack)}"
        hasil.append(dict(
            id=i, nama=r["nama"], kritis=tabel[i]["kritis"], slack=slack,
            dampak_perpanjangan=_bersih(naik), penghematan_percepatan=_bersih(turun),
            jalur_dilalui=dilalui.get(i, 0), pengaruh=ket,
        ))
    hasil.sort(key=lambda x: (-round(x["dampak_perpanjangan"], 9), -round(x["penghematan_percepatan"], 9),
                              -x["jalur_dilalui"], x["slack"]))
    return hasil


# =========================================================
# Kesimpulan dan rekomendasi (UAS Tahap 9)
# =========================================================
def kesimpulan_rekomendasi(project, rows, cpm, pert_res, sensitivitas, skenario=None):
    """Kesimpulan dan rekomendasi yang disusun dari angka hasil analisis (bukan teks ketikan)."""
    satuan = project["satuan"]
    target = float(project["target"])
    kritis = [r["id"] for r in cpm["table"] if r["kritis"]]
    jadwal_pert = pert_res["schedule"]
    stat = pilih_jalur_pert(pert_res["path_stats"])
    banding = bandingkan_jalur_kritis(cpm["paths"], jadwal_pert["paths"])

    kes = [
        f"Durasi proyek menurut CPM adalah {fmt(cpm['duration'])} {satuan} dengan {len(cpm['paths'])} jalur kritis; "
        f"{len(kritis)} dari {len(rows)} aktivitas bersifat kritis ({', '.join(kritis)}).",
        f"Durasi harapan proyek menurut PERT (TEp) adalah {fmt(jadwal_pert['duration'], 4)} {satuan}.",
    ]
    if stat:
        z = "tidak terdefinisi" if stat["Z"] is None else f"{stat['Z']:.4f}"
        kes.append(
            f"Pada jalur kritis PERT (varians {stat['varians']:.4f}, σ = {stat['standar_deviasi']:.4f}) dengan target "
            f"{fmt(target)} {satuan}, nilai Z = {z}. " + interpretasi_probabilitas(stat["probabilitas"])
        )
    kes.append(banding["penjelasan"])
    nonkritis = [r for r in cpm["table"] if r["slack"] > EPS]
    if nonkritis:
        r = max(nonkritis, key=lambda x: x["slack"])
        kes.append(f"Aktivitas nonkritis dengan kelonggaran terbesar adalah {r['id']} (slack {fmt(r['slack'])} {satuan}).")
    teratas = [s for s in sensitivitas if s["dampak_perpanjangan"] > EPS][:3]
    if teratas:
        kes.append(
            "Aktivitas paling berpengaruh terhadap durasi proyek: "
            + ", ".join(f"{s['id']} (+1 {satuan} → +{fmt(s['dampak_perpanjangan'])})" for s in teratas) + "."
        )
    if skenario:
        kes.append(
            f"Simulasi {skenario['metode']} (aktivitas {skenario['act_id']}, perubahan {fmt(skenario['delta'])} {satuan}): "
            + " ".join(skenario["interpretasi"])
        )

    rek = [
        f"Prioritaskan pengawasan aktivitas kritis ({', '.join(kritis)}) karena keterlambatan pada aktivitas ini "
        "langsung menunda penyelesaian proyek."
    ]
    if stat and stat["probabilitas"] is not None:
        if stat["probabilitas"] < 0.8:
            hemat = [s for s in sensitivitas if s["penghematan_percepatan"] > EPS][:2]
            tambahan = (
                " Percepatan paling efektif pada " + ", ".join(s["id"] for s in hemat) + "." if hemat else ""
            )
            rek.append(
                "Peluang mencapai target belum tinggi; pertimbangkan menambah waktu cadangan (buffer) atau "
                "mempercepat aktivitas kritis." + tambahan
            )
        else:
            rek.append(
                "Peluang mencapai target tinggi, namun tetap pantau aktivitas kritis dengan ketidakpastian "
                "terbesar agar jadwal tidak bergeser."
            )
        ids = stat["jalur"].split(" → ")
        var = {a["id"]: a["varians"] for a in pert_res["activity"]}
        riskan = max(ids, key=lambda i: var[i])
        rek.append(f"Aktivitas dengan ketidakpastian terbesar pada jalur kritis PERT adalah {riskan}; "
                   "kurangi ketidakpastiannya (mis. kepastian pemasok atau bahan) bila memungkinkan.")
    if nonkritis:
        rek.append("Manfaatkan slack aktivitas nonkritis untuk menggeser sumber daya ke aktivitas kritis, "
                   "selama keterlambatannya tidak melebihi slack.")
    if skenario and skenario["ringkasan"]["menjadi_kritis"]:
        rek.append(
            "Hasil simulasi menunjukkan jalur lain dapat menjadi kritis (" + ", ".join(skenario["ringkasan"]["menjadi_kritis"])
            + "); setelah mempercepat satu aktivitas, jadwal harus dihitung ulang karena penghematan dapat tertahan jalur ini."
        )
    return dict(kesimpulan=kes, rekomendasi=rek)
