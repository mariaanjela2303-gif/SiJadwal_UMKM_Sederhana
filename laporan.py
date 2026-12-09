"""Pembuat laporan Excel SiJadwal UMKM.

Seluruh isi diambil dari hasil analisis yang sedang tampil (CPM, PERT, simulasi),
bukan data yang diketik ulang (UAS Tahap 9).
"""
import io

import pandas as pd

import analisis


def bangun_excel(project, rows, cpm, pert_res, sensitivitas, skenario, kes):
    """Kembalikan isi berkas .xlsx (bytes).

    Sheet: Proyek, Aktivitas, CPM, Jalur_Kritis, PERT_Aktivitas, Jadwal_PERT,
    Statistik_PERT, Sensitivitas, [Simulasi, Perbandingan], Kesimpulan.
    """
    jadwal_pert = pert_res["schedule"]
    stat = analisis.pilih_jalur_pert(pert_res["path_stats"])
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        pd.DataFrame({
            "Informasi": ["ID Proyek", "Nama Proyek", "Deskripsi", "Tanggal Mulai", "Target Penyelesaian",
                          "Satuan Waktu", "Durasi CPM", "Durasi PERT (TEp)", "Varians Proyek",
                          "Standar Deviasi Proyek", "Nilai Z", "Probabilitas Target"],
            "Nilai": [
                project["id"], project["nama"], project["deskripsi"], project["mulai"], project["target"],
                project["satuan"], cpm["duration"], jadwal_pert["duration"],
                stat["varians"] if stat else "—", stat["standar_deviasi"] if stat else "—",
                (stat["Z"] if stat and stat["Z"] is not None else "—"),
                stat["probabilitas"] if stat else "—",
            ],
        }).to_excel(w, sheet_name="Proyek", index=False)

        pd.DataFrame(rows)[["id", "nama", "predecessor", "durasi_cpm", "a", "m", "b"]].to_excel(
            w, sheet_name="Aktivitas", index=False)
        pd.DataFrame(cpm["table"]).to_excel(w, sheet_name="CPM", index=False)

        jalur = []
        for metode, res in (("CPM", cpm), ("PERT", jadwal_pert)):
            for n, (path, d) in enumerate(zip(res["paths"], analisis.durasi_jalur(res["paths"], res["table"])), 1):
                jalur.append(dict(metode=metode, jalur=n, urutan=" → ".join(path), durasi_jalur=d,
                                  durasi_proyek=res["duration"]))
        pd.DataFrame(jalur).to_excel(w, sheet_name="Jalur_Kritis", index=False)

        pd.DataFrame(pert_res["activity"]).merge(
            pd.DataFrame(rows)[["id", "nama", "a", "m", "b"]], on="id"
        )[["id", "nama", "a", "m", "b", "TE", "varians", "standar_deviasi"]].to_excel(
            w, sheet_name="PERT_Aktivitas", index=False)
        pd.DataFrame(jadwal_pert["table"]).to_excel(w, sheet_name="Jadwal_PERT", index=False)
        if pert_res["path_stats"]:
            pd.DataFrame(pert_res["path_stats"]).to_excel(w, sheet_name="Statistik_PERT", index=False)
        pd.DataFrame(sensitivitas).to_excel(w, sheet_name="Sensitivitas", index=False)

        if skenario:
            rg = skenario["ringkasan"]
            pd.DataFrame({
                "Informasi": ["Metode", "Aktivitas diubah", "Perubahan durasi", "Durasi aktivitas awal",
                              "Durasi aktivitas simulasi", "Slack awal aktivitas", "Durasi proyek awal",
                              "Durasi proyek simulasi", "Perubahan durasi proyek", "Aktivitas kritis awal",
                              "Aktivitas kritis simulasi", "Menjadi kritis", "Tidak lagi kritis",
                              "Jalur kritis awal", "Jalur kritis simulasi", "Peluang target awal",
                              "Peluang target simulasi"],
                "Nilai": [
                    skenario["metode"], f"{skenario['act_id']} — {skenario['nama']}", skenario["delta"],
                    skenario["dur_aktivitas_awal"], skenario["dur_aktivitas_simulasi"], skenario["slack0"],
                    rg["durasi_awal"], rg["durasi_simulasi"], rg["selisih"], rg["n_kritis_awal"],
                    rg["n_kritis_simulasi"], ", ".join(rg["menjadi_kritis"]) or "—",
                    ", ".join(rg["tidak_lagi_kritis"]) or "—", " | ".join(rg["jalur_awal"]),
                    " | ".join(rg["jalur_simulasi"]),
                    skenario["prob_awal"] if skenario["prob_awal"] is not None else "—",
                    skenario["prob_simulasi"] if skenario["prob_simulasi"] is not None else "—",
                ],
            }).to_excel(w, sheet_name="Simulasi", index=False)
            pd.DataFrame(skenario["perbandingan"]).to_excel(w, sheet_name="Perbandingan", index=False)

        isi = [("Kesimpulan", t) for t in kes["kesimpulan"]] + [("Rekomendasi", t) for t in kes["rekomendasi"]]
        pd.DataFrame(isi, columns=["Jenis", "Isi"]).to_excel(w, sheet_name="Kesimpulan", index=False)
    return out.getvalue()
