"""SiJadwal UMKM — aplikasi CPM/PERT untuk proyek peluncuran produk UMKM."""
import csv
import html as htmllib
import io
import json
import math
import textwrap
import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from diagram_layout import layered_layout
from engine import pert, schedule, validate
from styles import CSS
import analisis
import laporan

# =========================================================
# 1. KONFIGURASI HALAMAN & TEMA
# =========================================================
st.set_page_config(
    page_title="SiJadwal UMKM",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)

ROOT = Path(__file__).parent
FONT = "Plus Jakarta Sans, system-ui, sans-serif"
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]

# =========================================================
# 2. MENU
# =========================================================
M_DASH = "🏠 Dashboard"
M_PROYEK = "📁 Manajemen Proyek"
M_DATA = "📝 Data Aktivitas"
M_NET = "🔗 Jaringan Proyek"
M_CPM = "📊 Analisis CPM"
M_PERT = "🎲 Analisis PERT"
M_GANTT = "📅 Gantt Chart"
M_SIM = "🔄 Simulasi"
M_LAP = "📄 Laporan"

MENU_GROUPS = [
    ("MENU UTAMA", "menu_navigasi", [M_DASH, M_PROYEK, M_DATA]),
    ("PEMODELAN PROYEK", "menu_pemodelan", [M_NET, M_CPM, M_PERT]),
    ("HASIL DAN SIMULASI", "menu_hasil", [M_GANTT, M_SIM, M_LAP]),
]

# ikon Material untuk menu sidebar
ICON = {
    M_DASH: "dashboard", M_PROYEK: "home_work", M_DATA: "format_list_bulleted",
    M_NET: "hub", M_CPM: "timeline", M_PERT: "show_chart",
    M_GANTT: "calendar_month", M_SIM: "sync", M_LAP: "description",
}
EYEBROW = {
    M_DASH: "RINGKASAN", M_PROYEK: "PENGATURAN", M_DATA: "DATA",
    M_NET: "PEMODELAN", M_CPM: "PEMODELAN", M_PERT: "PEMODELAN",
    M_GANTT: "HASIL", M_SIM: "SIMULASI", M_LAP: "HASIL",
}


PAGE_SUBTITLE = {
    M_DASH: "Ringkasan jadwal, jalur kritis, dan peluang proyek selesai tepat waktu.",
    M_PROYEK: "Atur informasi dasar proyek peluncuran produk UMKM.",
    M_DATA: "Edit aktivitas, durasi, estimasi PERT, dan hubungan predecessor.",
    M_NET: "Diagram AON interaktif lengkap dengan ES, EF, LS, LF, dan slack.",
    M_CPM: "Critical Path Method: durasi proyek, kelonggaran, dan jalur kritis.",
    M_PERT: "Estimasi tiga titik (a, m, b), varians, dan peluang mencapai target.",
    M_GANTT: "Jadwal pelaksanaan aktivitas berdasarkan waktu mulai dan durasi.",
    M_SIM: "Uji dampak perubahan durasi aktivitas terhadap jadwal, jalur kritis, dan peluang target.",
    M_LAP: "Ringkasan hasil dan unduhan laporan dalam berbagai format.",
}

# =========================================================
# 3. UTILITAS UMUM
# =========================================================
esc = htmllib.escape


def num(x, nd=2):
    """Angka ringkas: 5.0 -> '5', 2.1667 -> '2.17'."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return str(x)
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return f"{v:.{nd}f}".rstrip("0").rstrip(".")


def short(text, n):
    text = str(text)
    return text if len(text) <= n else text[: n - 1] + "…"


def fmt_date(d):
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def critical_ids(result):
    return {
        str(row["id"])
        for row in result["table"]
        if float(row.get("slack", 0)) <= 1e-8
    }


def sample_rows():
    file_path = ROOT / "data" / "aktivitas.csv"
    if not file_path.exists():
        st.error("File data/aktivitas.csv tidak ditemukan.")
        st.stop()
    with open(file_path, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    clean, _pred, _succ, _order = validate(rows)
    return clean


# =========================================================
# 4. KOMPONEN TAMPILAN
# =========================================================
_card_n = 0


def card():
    """Kartu putih berbayang (di-style lewat CSS kelas st-key-card_*)."""
    global _card_n
    _card_n += 1
    return st.container(key=f"card_{_card_n}")


def section(title, sub=None, icon=""):
    sub_html = f'<div class="sec-s">{esc(sub)}</div>' if sub else ""
    st.markdown(
        f'<div class="sec"><div class="sec-bar"></div><div>'
        f'<div class="sec-t">{icon} {esc(title)}</div>{sub_html}</div></div>',
        unsafe_allow_html=True,
    )


def page_header(menu, project):
    title = menu.split(" ", 1)[1]
    initial = esc(str(project["id"])[:1].upper() or "S")
    st.markdown(
        '<div class="topbar"><div><div class="tb-eyebrow">SISTEM MANAJEMEN PROYEK</div>'
        f'<div class="tb-title">{esc(str(project["nama"]))}</div></div>'
        f'<div class="tb-user"><span class="tb-av">{initial}</span>{esc(str(project["id"]))}</div></div>'
        f'<div class="ph"><div class="ph-eyebrow">{EYEBROW.get(menu, "")}</div>'
        f'<div class="ph-title">{esc(title)}</div>'
        f'<div class="ph-sub">{esc(PAGE_SUBTITLE.get(menu, ""))}</div></div>',
        unsafe_allow_html=True,
    )


def pills(items):
    body = "".join(f'<span class="pill"><b>{esc(k)}</b>{esc(str(v))}</span>' for k, v in items)
    st.markdown(f'<div class="pills">{body}</div>', unsafe_allow_html=True)


def paths_html(paths, tone="", limit=12, table=None):
    if not paths:
        return '<div class="path empty">Tidak ditemukan jalur kritis.</div>'
    durs = analisis.durasi_jalur(paths, table) if table else [None] * len(paths)
    out = []
    for n, path in enumerate(paths[:limit], 1):
        nodes = '<span class="pa">→</span>'.join(
            f'<span class="pn">{esc(str(x))}</span>' for x in path
        )
        bagian = []
        if len(paths) > 1:
            bagian.append(f"Jalur {n}")
        if durs[n - 1] is not None:
            bagian.append(f"durasi {num(durs[n - 1])}")
        label = f'<span class="pl">{" · ".join(bagian)}</span>' if bagian else ""
        out.append(f'<div class="path {tone}">{label}{nodes}</div>')
    if len(paths) > limit:
        out.append(f'<div class="path-more">… dan {len(paths) - limit} jalur lain</div>')
    return "".join(out)


def show_paths(paths, tone="", table=None):
    """Tampilkan jalur kritis; bila table diberikan, durasi tiap jalur ikut ditampilkan."""
    st.markdown(paths_html(paths, tone, table=table), unsafe_allow_html=True)


def aon_legend():
    st.markdown(
        '<div class="legend">'
        '<span><span class="sw" style="background:#FEE2E2;border:2px solid #EF4444"></span>Aktivitas kritis</span>'
        '<span><span class="sw" style="background:#E8EEF8;border:2px solid #9FB3D1"></span>Nonkritis</span>'
        '<span><span class="sw" style="background:#FCD978;border:2px solid #F59E0B"></span>ID dan durasi</span>'
        '<span>Sudut node: ES (kiri atas) • EF (kanan atas) • LS (kiri bawah) • LF (kanan bawah)</span>'
        "</div>",
        unsafe_allow_html=True,
    )


def flash(kind, message):
    """Simpan pesan agar tetap tampil setelah st.rerun()."""
    st.session_state["_flash"] = (kind, message)


def show_flash():
    item = st.session_state.pop("_flash", None)
    if not item:
        return
    kind, message = item
    if kind == "error":
        st.error(message, icon="⚠️")
    else:
        st.success(message, icon="✅")


def table_cfg(df):
    """Judul kolom berbahasa Indonesia + format angka seragam."""
    n2 = "%.2f"
    spec = {
        "id": st.column_config.TextColumn("ID", width="small"),
        "nama": st.column_config.TextColumn("Aktivitas", width="large"),
        "predecessor": st.column_config.TextColumn("Predecessor", width="small"),
        "durasi": st.column_config.NumberColumn("Durasi", format=n2),
        "durasi_cpm": st.column_config.NumberColumn("Durasi CPM", format="%g"),
        "ES": st.column_config.NumberColumn("ES", format=n2, help="Early Start"),
        "EF": st.column_config.NumberColumn("EF", format=n2, help="Early Finish"),
        "LS": st.column_config.NumberColumn("LS", format=n2, help="Late Start"),
        "LF": st.column_config.NumberColumn("LF", format=n2, help="Late Finish"),
        "slack": st.column_config.NumberColumn("Slack", format=n2),
        "kritis": st.column_config.CheckboxColumn("Kritis"),
        "tanggal_mulai": st.column_config.DateColumn("Tanggal Mulai", format="DD MMM YYYY"),
        "tanggal_selesai": st.column_config.DateColumn("Tanggal Selesai", format="DD MMM YYYY"),
        "a": st.column_config.NumberColumn("a (optimis)", format=n2),
        "m": st.column_config.NumberColumn("m (paling mungkin)", format=n2),
        "b": st.column_config.NumberColumn("b (pesimis)", format=n2),
        "TE": st.column_config.NumberColumn("TE", format="%.4f", help="Waktu harapan"),
        "varians": st.column_config.NumberColumn("Varians", format="%.4f"),
        "standar_deviasi": st.column_config.NumberColumn("Standar Deviasi", format="%.4f"),
        "Z": st.column_config.NumberColumn("Z", format="%.4f"),
        "probabilitas": st.column_config.ProgressColumn(
            "Probabilitas", min_value=0.0, max_value=1.0, format="%.4f"
        ),
        "jalur": st.column_config.TextColumn("Jalur", width="large"),
        "durasi_awal": st.column_config.NumberColumn("Durasi Awal", format=n2),
        "durasi_simulasi": st.column_config.NumberColumn("Durasi Simulasi", format=n2),
        "perubahan_durasi": st.column_config.NumberColumn("Δ Durasi", format="%+.2f"),
        "ES_awal": st.column_config.NumberColumn("ES Awal", format=n2),
        "ES_simulasi": st.column_config.NumberColumn("ES Simulasi", format=n2),
        "EF_awal": st.column_config.NumberColumn("EF Awal", format=n2),
        "EF_simulasi": st.column_config.NumberColumn("EF Simulasi", format=n2),
        "slack_awal": st.column_config.NumberColumn("Slack Awal", format=n2),
        "slack_simulasi": st.column_config.NumberColumn("Slack Simulasi", format=n2),
        "perubahan_slack": st.column_config.NumberColumn("Δ Slack", format="%+.2f"),
        "status": st.column_config.TextColumn("Status", width="medium"),
        "LS_awal": st.column_config.NumberColumn("LS Awal", format=n2),
        "LS_simulasi": st.column_config.NumberColumn("LS Simulasi", format=n2),
        "LF_awal": st.column_config.NumberColumn("LF Awal", format=n2),
        "LF_simulasi": st.column_config.NumberColumn("LF Simulasi", format=n2),
        "perubahan_mulai": st.column_config.NumberColumn("Δ Mulai", format="%+.2f"),
        "perubahan_selesai": st.column_config.NumberColumn("Δ Selesai", format="%+.2f"),
        "kritis_awal": st.column_config.CheckboxColumn("Kritis Awal"),
        "kritis_simulasi": st.column_config.CheckboxColumn("Kritis Simulasi"),
        "status_kritis": st.column_config.TextColumn("Status Kritis", width="medium"),
        "dampak_perpanjangan": st.column_config.NumberColumn(
            "Δ Durasi Proyek (+1)", format="%+.2f", help="Perubahan durasi proyek bila aktivitas diperpanjang 1 satuan"),
        "penghematan_percepatan": st.column_config.NumberColumn(
            "Penghematan (−1)", format="%.2f", help="Penurunan durasi proyek bila aktivitas dipercepat 1 satuan"),
        "jalur_dilalui": st.column_config.NumberColumn("Jalur Kritis Dilalui", format="%d"),
        "pengaruh": st.column_config.TextColumn("Keterangan", width="large"),
    }
    return {k: v for k, v in spec.items() if k in df.columns}


def show_df(df, key=None):
    st.dataframe(
        df,
        column_config=table_cfg(df),
        hide_index=True,
        width="stretch",
        height=int(min(40 + 35 * len(df), 640)),
        key=key,
    )


# =========================================================
# 5. GRAFIK
# =========================================================
def gantt(result, title, satuan="hari", target=None, xmax=None):
    df = pd.DataFrame(result["table"])
    if df.empty:
        return None

    fig = go.Figure()
    for _, row in df.iterrows():
        is_crit = float(row["slack"]) <= 1e-8
        fig.add_trace(
            go.Bar(
                x=[row["durasi"]],
                y=[f'{row["id"]} · {short(row["nama"], 36)}'],
                base=[row["ES"]],
                orientation="h",
                marker=dict(
                    color="#F59E0B" if is_crit else "#14B8A6",
                    line=dict(color="#B45309" if is_crit else "#0F766E", width=1),
                ),
                text=num(row["durasi"]),
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="#1E293B" if is_crit else "#FFFFFF", size=11),
                cliponaxis=False,
                customdata=[[row["nama"], row["ES"], row["EF"], row["slack"]]],
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "Mulai: %{customdata[1]:.2f}<br>"
                    "Selesai: %{customdata[2]:.2f}<br>"
                    "Durasi: %{x:.2f}<br>"
                    "Slack: %{customdata[3]:.2f}<extra></extra>"
                ),
                showlegend=False,
            )
        )

    # Legenda (jejak kosong agar muncul di legend)
    for name, color in (("Aktivitas kritis", "#F59E0B"), ("Nonkritis", "#14B8A6")):
        fig.add_trace(
            go.Scatter(
                x=[None], y=[None], mode="markers",
                marker=dict(size=11, symbol="square", color=color),
                name=name, showlegend=True,
            )
        )

    if target is not None:
        fig.add_vline(
            x=float(target), line_dash="dash", line_color="#DC2626", line_width=1.5,
            annotation_text=f"Target {num(target)}", annotation_position="top right",
            annotation_font=dict(color="#DC2626", size=11),
        )

    upper = xmax if xmax is not None else max(float(df["EF"].max()), float(target or 0))
    fig.update_layout(
        title=dict(text=title, x=0.01, font=dict(size=15)),
        height=max(380, 34 * len(df) + 150),
        margin=dict(l=10, r=20, t=80, b=50),
        xaxis_title=f"Waktu ({satuan})",
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        font=dict(color="#0F1F3A", family=FONT),
        legend=dict(orientation="h", x=0, y=1.06, yanchor="bottom"),
        bargap=0.32,
        hoverlabel=dict(font_family=FONT),
    )
    fig.update_xaxes(
        showgrid=True, gridcolor="#E8EEF6", zeroline=False, rangemode="tozero",
        range=[0, upper * 1.05 if upper > 0 else 1],
    )
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


def gauge(prob):
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=float(prob) * 100,
            number=dict(suffix="%", valueformat=".2f", font=dict(size=38, color="#0F1F3A")),
            gauge=dict(
                axis=dict(range=[0, 100], tickwidth=1, tickcolor="#94A3B8"),
                bar=dict(color="#0D9488", thickness=0.28),
                bgcolor="#EEF2F7",
                borderwidth=0,
                steps=[
                    dict(range=[0, 50], color="#FEE2E2"),
                    dict(range=[50, 80], color="#FEF3C7"),
                    dict(range=[80, 100], color="#DCFCE7"),
                ],
            ),
        )
    )
    fig.update_layout(
        height=240,
        margin=dict(l=25, r=25, t=25, b=5),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT),
    )
    return fig


# Dimensi diagram AON (satuan data). Lebar tampilan diasumsikan ±1100 px.
X_GAP, Y_GAP, R, ASSUMED_W = 2.3, 2.9, 0.52, 1100


def _edge_pt(c, toward, r=R):
    """Titik pada tepi lingkaran node c yang mengarah ke titik toward."""
    dx, dy = toward[0] - c[0], toward[1] - c[1]
    d = math.hypot(dx, dy) or 1.0
    return (c[0] + dx / d * r, c[1] + dy / d * r)


def aon_figure(result, rows, title, dragmode="pan"):
    """Diagram AON kiri→kanan, node lingkaran dibagi empat (ES | EF / LS | LF).
    Dipakai di halaman CPM, PERT, dan Jaringan Proyek."""
    table = {str(r["id"]): r for r in result["table"]}
    info = {str(r["id"]): r for r in rows}
    crit = critical_ids(result)

    crit_edges = set()
    for path in result["paths"]:
        path = [str(x) for x in path]
        crit_edges.update(zip(path, path[1:]))

    lay = layered_layout(result["order"], result["pred"])
    P = {n: (lay["level"][n] * X_GAP, -lay["x"][n] * Y_GAP) for n in lay["x"]}

    x_units = lay["max_level"] * X_GAP + 2.6
    ppu = ASSUMED_W / x_units
    fs_s, fs_c, fs_n = max(7, ppu * 0.27), max(8, ppu * 0.31), max(7, ppu * 0.24)

    shapes, notes = [], []
    line_xy = {True: ([], []), False: ([], [])}

    def arrow(tip, tail, is_c, width_scale=1.0):
        notes.append(dict(
            x=tip[0], y=tip[1], ax=tail[0], ay=tail[1],
            xref="x", yref="y", axref="x", ayref="y", text="", showarrow=True,
            arrowhead=3, arrowsize=1.1, standoff=0,
            arrowwidth=(2.8 if is_c else 1.5) * width_scale,
            arrowcolor="#EF4444" if is_c else "#94A3B8",
        ))

    # ----- Hubungan antar aktivitas -----
    for (u, v), chain in lay["chains"].items():
        is_c = (u, v) in crit_edges
        virt = chain[1:-1]
        if not virt:
            arrow(_edge_pt(P[v], P[u]), _edge_pt(P[u], P[v]), is_c)
            continue
        # lompat level: busur lengkung melewati lajur kosong
        mid = (sum(P[m][0] for m in virt) / len(virt), sum(P[m][1] for m in virt) / len(virt))
        a, b = _edge_pt(P[u], mid), _edge_pt(P[v], mid)
        avg = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        push = 0.7 if mid[1] >= avg[1] else -0.7
        ctrl = (2 * mid[0] - avg[0], 2 * mid[1] - avg[1] + push)
        pts = []
        for k in range(25):
            t = k / 24
            pts.append((
                (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * ctrl[0] + t ** 2 * b[0],
                (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * ctrl[1] + t ** 2 * b[1],
            ))
        xs, ys = line_xy[is_c]
        xs += [p[0] for p in pts[:-2]] + [None]
        ys += [p[1] for p in pts[:-2]] + [None]
        arrow(pts[-1], pts[-3], is_c)

    fig = go.Figure()
    for is_c, color, width in ((False, "#94A3B8", 1.5), (True, "#EF4444", 2.8)):
        xs, ys = line_xy[is_c]
        if xs:
            fig.add_trace(go.Scatter(
                x=xs, y=ys, mode="lines", line=dict(color=color, width=width),
                hoverinfo="skip", showlegend=False,
            ))

    def text(x, y, label, color, size, bold=False):
        notes.append(dict(
            x=x, y=y, text=f"<b>{label}</b>" if bold else label, showarrow=False,
            font=dict(size=size, color=color, family=FONT),
        ))

    # ----- Node aktivitas -----
    hit_x, hit_y, hit_c = [], [], []
    for i in [n for n in lay["x"] if n not in lay["virtual"]]:
        row = table[i]
        x, y = P[i]
        is_c = i in crit
        shapes += [
            dict(type="circle", x0=x - R, y0=y - R, x1=x + R, y1=y + R,
                 line=dict(color="#EF4444" if is_c else "#9FB3D1", width=3 if is_c else 2),
                 fillcolor="#FEE2E2" if is_c else "#E8EEF8", layer="below"),
            dict(type="line", x0=x - R, y0=y, x1=x + R, y1=y, line=dict(color="#FFFFFF", width=2), layer="below"),
            dict(type="line", x0=x, y0=y - R, x1=x, y1=y + R, line=dict(color="#FFFFFF", width=2), layer="below"),
            dict(type="rect", x0=x - 0.17, y0=y - R + 0.03, x1=x + 0.17, y1=y + R - 0.03,
                 line=dict(color="#F59E0B", width=1), fillcolor="#FCD978", layer="below"),
        ]
        text(x - 0.29, y + 0.24, num(row["ES"]), "#0284C7", fs_s)
        text(x + 0.29, y + 0.24, num(row["EF"]), "#B45309", fs_s)
        text(x - 0.29, y - 0.24, num(row["LS"]), "#64748B", fs_s)
        text(x + 0.29, y - 0.24, num(row["LF"]), "#059669", fs_s)
        text(x, y + 0.12, str(i), "#253047", fs_c, bold=True)
        text(x, y - 0.14, num(row["durasi"]), "#253047", fs_c, bold=True)

        name = "<br>".join(textwrap.wrap(str(info[i].get("nama", "")), 15)[:3])
        slack_color = "#DC2626" if is_c else "#475569"
        notes.append(dict(
            x=x, y=y - R - 0.1, yanchor="top", showarrow=False, align="center",
            text=f'<span style="color:{slack_color}">Slack = {num(row["slack"])}</span><br>{name}',
            font=dict(size=fs_n, color="#334155", family=FONT),
        ))

        detail = [
            i, str(info[i].get("nama", "")), num(row["durasi"]), num(row["ES"]), num(row["EF"]),
            num(row["LS"]), num(row["LF"]), num(row["slack"]),
            "Kritis" if is_c else "Nonkritis", str(info[i].get("predecessor", "") or "—"),
        ]
        for dx, dy in ((0, 0), (0.3, 0), (-0.3, 0), (0, 0.3), (0, -0.3)):
            hit_x.append(x + dx)
            hit_y.append(y + dy)
            hit_c.append(detail)

    fig.add_trace(go.Scatter(
        x=hit_x, y=hit_y, mode="markers",
        marker=dict(size=20, color="rgba(0,0,0,0.01)", line=dict(width=0)),
        customdata=hit_c, name="Pilih aktivitas", showlegend=False,
        hovertemplate=(
            "<b>%{customdata[0]} — %{customdata[1]}</b><br>"
            "Durasi: %{customdata[2]}<br>"
            "ES: %{customdata[3]} | EF: %{customdata[4]}<br>"
            "LS: %{customdata[5]} | LF: %{customdata[6]}<br>"
            "Slack: %{customdata[7]}<br>Status: %{customdata[8]}<br>"
            "Predecessor: %{customdata[9]}<extra></extra>"
        ),
    ))

    half_h = (lay["max_cols"] - 1) / 2 * Y_GAP
    y_top = half_h + R + 0.8
    y_bot = -half_h - R - 1.9
    fig.update_layout(
        title=dict(
            text=f"{title}<br><sup>ES | EF • ID dan Durasi • LS | LF • Slack  |  "
                 "merah = kritis  •  abu-abu = nonkritis</sup>",
            x=0.01, xanchor="left", font=dict(size=14),
        ),
        shapes=shapes, annotations=notes,
        height=int((y_top - y_bot) * ppu) + 100,
        margin=dict(l=10, r=10, t=80, b=10),
        plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
        font=dict(color="#0F1F3A", family=FONT),
        showlegend=False, clickmode="event+select", dragmode=dragmode,
        hoverlabel=dict(font_family=FONT),
        xaxis=dict(range=[-1.5, lay["max_level"] * X_GAP + 1.5], showgrid=False,
                   zeroline=False, showticklabels=False, fixedrange=False),
        yaxis=dict(range=[y_bot, y_top], showgrid=False, zeroline=False,
                   showticklabels=False, fixedrange=False, scaleanchor="x", scaleratio=1),
    )
    return fig


CHART_CFG = {"displayModeBar": True, "scrollZoom": True, "displaylogo": False}


def comparison(base_result, new_result):
    df1 = pd.DataFrame(base_result["table"])
    df2 = pd.DataFrame(new_result["table"])
    df = df1[["id", "nama", "durasi", "ES", "EF", "slack"]].merge(
        df2[["id", "durasi", "ES", "EF", "slack"]], on="id", suffixes=("_awal", "_simulasi")
    )
    df["perubahan_durasi"] = df["durasi_simulasi"] - df["durasi_awal"]
    df["perubahan_slack"] = df["slack_simulasi"] - df["slack_awal"]
    return df


def comparison_status(row, delayed=None):
    moved = abs(row["ES_simulasi"] - row["ES_awal"]) > 1e-9
    if delayed is not None and str(row["id"]) == str(delayed) and moved:
        return "⏳ Mulai diundur"
    if row["perubahan_durasi"] > 1e-9:
        return "🔺 Lebih lama"
    if row["perubahan_durasi"] < -1e-9:
        return "🔻 Lebih cepat"
    if moved or abs(row["perubahan_slack"]) > 1e-9:
        return "↔ Jadwal bergeser"
    return "— Tetap"


# =========================================================
# 6. SESSION STATE & PENYIMPANAN
# =========================================================
if "rows" not in st.session_state:
    st.session_state.rows = sample_rows()

if "project" not in st.session_state:
    st.session_state.project = {
        "id": "KP-001",
        "nama": "Peluncuran Produk Keripik Pisang UMKM",
        "deskripsi": (
            "Satu varian dan satu batch produksi perdana. "
            "Seluruh durasi merupakan asumsi akademik."
        ),
        "mulai": "2026-11-11",
        "target": 26,
        "satuan": "hari",
    }

if "revision" not in st.session_state:
    st.session_state.revision = 0


def commit(rows, project=None):
    clean, _pred, _succ, _order = validate(rows)
    st.session_state.rows = clean
    if project is not None:
        st.session_state.project = project
    st.session_state.revision += 1
    st.session_state.pop("scenario", None)


# =========================================================
# 7. SIDEBAR
# =========================================================
def go_menu(menu_name):
    st.session_state.active_menu = menu_name


if "active_menu" not in st.session_state:
    st.session_state.active_menu = M_DASH

with st.sidebar:
    st.markdown(
        '<div class="sb-brand"><div class="sb-logo">📊</div><div>'
        '<div class="sb-name">SIJADWAL UMKM</div>'
        '<div class="sb-tag">Project Management</div></div></div>',
        unsafe_allow_html=True,
    )
    nav_i = 0
    for group_title, _state_key, options in MENU_GROUPS:
        st.markdown(f'<div class="sb-group">{group_title}</div>', unsafe_allow_html=True)
        for m in options:
            aktif = m == st.session_state.active_menu
            # kunci kontainer dipakai CSS untuk menandai menu aktif
            with st.container(key=f"{'navon' if aktif else 'nav'}_{nav_i}"):
                st.button(
                    m.split(" ", 1)[1], key=f"btn_nav_{nav_i}", icon=f":material/{ICON[m]}:",
                    on_click=go_menu, args=(m,), width="stretch",
                )
            nav_i += 1
    menu = st.session_state.active_menu

    _p = st.session_state.project
    st.markdown(
        '<div class="sb-project"><div class="tile">📊</div><div>'
        f'<div class="v">{esc(short(str(_p["nama"]), 26))}</div>'
        f'<div class="s">{esc(str(_p["id"]))} • {len(st.session_state.rows)} aktivitas</div></div></div>',
        unsafe_allow_html=True,
    )

# =========================================================
# 8. PERHITUNGAN
# =========================================================
rows = st.session_state.rows
project = st.session_state.project
satuan = project["satuan"]

base = schedule(rows)
p = pert(rows, float(project["target"]))
critical = critical_ids(base)

pert_duration = p["schedule"]["duration"]
pert_path_stats = p.get("path_stats", [])
stats_df = pd.DataFrame(pert_path_stats)
pert_first_stats = analisis.pilih_jalur_pert(pert_path_stats)
pert_probability = pert_first_stats.get("probabilitas") if pert_first_stats is not None else None

start_date = date.fromisoformat(project["mulai"])
factor = 7 if satuan == "minggu" else 1


def date_at(t):
    return start_date + timedelta(days=float(t) * factor)


# =========================================================
# 9. HEADER HALAMAN
# =========================================================
page_header(menu, project)
show_flash()

# =========================================================
# 10. DASHBOARD
# =========================================================
if menu == M_DASH:
    st.caption(str(project["deskripsi"]))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Aktivitas", len(rows))
    c2.metric("Durasi CPM", f"{base['duration']:.2f} {satuan}")
    c3.metric("Aktivitas kritis", len(critical))
    c4.metric("Durasi PERT", f"{pert_duration:.2f} {satuan}")

    left, right = st.columns([3, 2], gap="large")
    with left:
        with card():
            section("Jalur kritis", f"Perkiraan selesai {fmt_date(date_at(base['duration']))}", "🔴")
            show_paths(base["paths"], table=base["table"])
    with right:
        with card():
            section("Peluang tepat waktu", f"Target {num(project['target'])} {satuan}", "🎯")
            if pert_probability is not None:
                st.plotly_chart(gauge(pert_probability), width="stretch", key="gauge_dash")
            else:
                st.info("Probabilitas belum tersedia.")

    with card():
        section("Jadwal pelaksanaan", "Batang oranye = aktivitas kritis.", "📅")
        fig = gantt(base, "Gantt Chart Proyek", satuan, target=project["target"])
        if fig:
            st.plotly_chart(fig, width="stretch", key="gantt_dash", config={"displaylogo": False})

    with st.expander("📋 Lihat tabel ringkasan aktivitas"):
        show_df(pd.DataFrame(base["table"]), key="tbl_dash")


# =========================================================
# 11. MANAJEMEN PROYEK
# =========================================================
elif menu == M_PROYEK:
    with card():
        with st.form("project_form", border=False):
            a1, a2, a3 = st.columns([1, 3, 2], gap="medium")
            id_proyek = a1.text_input("ID Proyek", value=project["id"])
            nama = a2.text_input("Nama Proyek", value=project["nama"])
            tanggal = a3.date_input(
                "Tanggal Mulai", value=date.fromisoformat(project["mulai"]), format="DD/MM/YYYY"
            )
            deskripsi = st.text_area("Deskripsi Proyek", value=project["deskripsi"], height=110)
            b1, b2 = st.columns(2, gap="medium")
            target = b1.number_input(
                "Target Penyelesaian (angka)", min_value=0.0,
                value=float(project["target"]), step=1.0,
            )
            satuan_in = b2.selectbox(
                "Satuan Waktu", ["hari", "minggu"],
                index=0 if project["satuan"] == "hari" else 1,
                format_func=str.capitalize,
            )
            submit = st.form_submit_button("Simpan Perubahan")

        if submit:
            if not id_proyek.strip() or not nama.strip():
                st.error("ID dan nama proyek wajib diisi.")
            else:
                commit(rows, {
                    "id": id_proyek.strip(), "nama": nama.strip(),
                    "deskripsi": deskripsi, "mulai": tanggal.isoformat(),
                    "target": target, "satuan": satuan_in,
                })
                flash("success", "Proyek berhasil disimpan.")
                st.rerun()

    st.write("")
    col_out, col_in = st.columns(2, gap="large")
    with col_out:
        with card():
            section("Ekspor Proyek", "Unduh seluruh proyek dan aktivitas sebagai JSON.", "📤")
            project_json = json.dumps(
                {"project": project, "activities": rows}, indent=4, ensure_ascii=False
            )
            st.download_button(
                "⬇️ Download JSON Proyek", project_json,
                file_name="proyek.json", mime="application/json", width="stretch",
            )
            st.caption("Data tidak otomatis tersimpan di server. Simpan JSON ini untuk memuatnya kembali.")
    with col_in:
        with card():
            section("Impor Proyek", "Muat proyek dari berkas JSON hasil ekspor.", "📥")
            uploaded = st.file_uploader("Upload JSON", type=["json"], key="project_json_upload")
            if uploaded:
                if st.button("📂 Terapkan Proyek"):
                    try:
                        data = json.load(uploaded)
                        imported_rows = data["activities"]
                        imported_project = data["project"]
                        validate(imported_rows)
                        commit(imported_rows, imported_project)
                        flash("success", "Proyek berhasil diimpor.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Gagal mengimpor: {e}")

# =========================================================
# 12. DATA AKTIVITAS
# =========================================================
elif menu == M_DATA:
    n_start = sum(1 for r in rows if not r["predecessor"])
    pills([
        ("Aktivitas", len(rows)),
        ("Aktivitas awal", n_start),
        ("Durasi proyek CPM", f"{base['duration']:g} {satuan}"),
    ])


    if True:
        with card():
            section("Tabel Aktivitas", "Klik sel untuk mengubah. Gunakan baris kosong di bawah tabel untuk menambah aktivitas.")
            st.markdown(
                '<div class="hint"><b>Aturan:</b> predecessor ditulis sebagai ID dipisahkan koma '
                "(contoh <code>G,K</code>), kosongkan untuk aktivitas awal. "
                "Estimasi harus memenuhi <code>a ≤ m ≤ b</code>.</div>",
                unsafe_allow_html=True,
            )
            df = pd.DataFrame(rows)
            edited = st.data_editor(
                df,
                column_config={
                    "id": st.column_config.TextColumn("ID", width="small", required=True),
                    "nama": st.column_config.TextColumn("Nama Aktivitas", width="large", required=True),
                    "predecessor": st.column_config.TextColumn("Predecessor", width="small"),
                    "durasi_cpm": st.column_config.NumberColumn("Durasi CPM", min_value=0, format="%g"),
                    "a": st.column_config.NumberColumn("a (optimis)", min_value=0, format="%g"),
                    "m": st.column_config.NumberColumn("m (paling mungkin)", min_value=0, format="%g"),
                    "b": st.column_config.NumberColumn("b (pesimis)", min_value=0, format="%g"),
                },
                width="stretch",
                num_rows="dynamic",
                hide_index=True,
                # kunci mengikuti revisi agar sisa suntingan lama tidak diterapkan ulang
                key=f"activity_editor_{st.session_state.revision}",
            )
            if st.button("💾 Simpan Data Aktivitas"):
                try:
                    commit(edited.to_dict("records"))
                    flash("success", "Data aktivitas berhasil disimpan.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with st.expander("➕ Tambah aktivitas baru"):
        with card():
            section("Tambah Aktivitas", "Isi data aktivitas baru dan pilih predecessor dari aktivitas yang sudah ada.")
            nama_by_id = {str(r["id"]): str(r["nama"]) for r in rows}
            with st.form("add_activity_form", border=False):
                f1, f2 = st.columns([1, 3], gap="medium")
                new_id = f1.text_input("ID Aktivitas")
                new_nama = f2.text_input("Nama Aktivitas")
                new_pred = st.multiselect(
                    "Predecessor", list(nama_by_id),
                    format_func=lambda i: f"{i} — {nama_by_id[i]}",
                    help="Kosongkan bila aktivitas ini adalah aktivitas awal.",
                )
                d1, d2, d3, d4 = st.columns(4, gap="medium")
                new_d = d1.number_input("Durasi CPM", min_value=0.0, value=1.0, step=1.0, format="%g")
                new_a = d2.number_input("a (optimis)", min_value=0.0, value=1.0, step=1.0, format="%g")
                new_m = d3.number_input("m (paling mungkin)", min_value=0.0, value=1.0, step=1.0, format="%g")
                new_b = d4.number_input("b (pesimis)", min_value=0.0, value=1.0, step=1.0, format="%g")
                add_submit = st.form_submit_button("Tambah Aktivitas")
            if add_submit:
                try:
                    commit(rows + [dict(
                        id=new_id.strip(), nama=new_nama.strip(), predecessor=",".join(new_pred),
                        durasi_cpm=new_d, a=new_a, m=new_m, b=new_b,
                    )])
                    flash("success", f"Aktivitas {new_id.strip()} berhasil ditambahkan.")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with st.expander("💾 Impor & ekspor CSV"):
        col_out, col_in = st.columns(2, gap="large")
        with col_out:
            with card():
                section("Ekspor CSV", "Unduh tabel aktivitas saat ini.", "📤")
                st.download_button(
                    "⬇️ Download Aktivitas", csv_bytes(df),
                    file_name="aktivitas.csv", mime="text/csv", width="stretch",
                )
        with col_in:
            with card():
                section("Impor CSV", "Kolom: id, nama, predecessor, durasi_cpm, a, m, b.", "📥")
                uploaded_csv = st.file_uploader("Upload file aktivitas", type=["csv"], key="activity_csv")
                if uploaded_csv:
                    if st.button("📂 Terapkan CSV"):
                        try:
                            imported = pd.read_csv(uploaded_csv, keep_default_na=False)
                            commit(imported.to_dict("records"))
                            flash("success", "CSV berhasil diterapkan.")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

# =========================================================
# 13. ANALISIS CPM
# =========================================================
elif menu == M_CPM:
    c1, c2, c3 = st.columns(3)
    c1.metric("⏱️ Durasi Proyek", f"{base['duration']:.2f} {satuan}")
    c2.metric("🔴 Aktivitas Kritis", len(critical))
    c3.metric("🔗 Jumlah Jalur Kritis", len(base["paths"]))

    st.write("")
    with card():
        section("Jalur Kritis", icon="🔴")
        show_paths(base["paths"], table=base["table"])

    st.write("")

    if True:
        with card():
            section("Jaringan Proyek CPM", "Diagram memakai durasi CPM dan hubungan predecessor dari data aktivitas.")
            aon_legend()
            st.plotly_chart(
                aon_figure(base, rows, "Diagram AON — Jaringan Proyek CPM"),
                width="stretch", key="aon_cpm", config=CHART_CFG,
            )

    with st.expander("📋 Tabel perhitungan CPM"):
        with card():
            section("Tabel Perhitungan CPM")
            cpm_df = pd.DataFrame(base["table"])
            show_df(cpm_df, key="tbl_cpm")
            st.download_button("⬇️ Download Hasil CPM", csv_bytes(cpm_df), "hasil_cpm.csv", "text/csv")

    with st.expander("📐 Rumus CPM"):
        with card():
            section("Rumus CPM", "Hitung maju untuk ES/EF, hitung mundur untuk LS/LF.")
            f1, f2 = st.columns(2)
            with f1:
                st.markdown("**Hitung maju**")
                st.latex(r"ES = \max(EF_{\text{predecessor}})")
                st.latex(r"EF = ES + Durasi")
            with f2:
                st.markdown("**Hitung mundur**")
                st.latex(r"LF = \min(LS_{\text{successor}})")
                st.latex(r"LS = LF - Durasi")
            st.latex(r"Slack = LS - ES")
            st.success("Aktivitas dengan Slack = 0 merupakan aktivitas kritis.")

# =========================================================
# 14. ANALISIS PERT
# =========================================================
elif menu == M_PERT:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("⏱️ Durasi Harapan", f"{pert_duration:.2f} {satuan}")
    if pert_first_stats is not None:
        c2.metric("📊 Varians Proyek", f'{pert_first_stats["varians"]:.4f}')
        c3.metric("📈 Standar Deviasi", f'{pert_first_stats["standar_deviasi"]:.4f}')
        c4.metric("🎯 Probabilitas", f'{pert_first_stats["probabilitas"] * 100:.2f}%')
    else:
        c2.metric("📊 Varians", "—")
        c3.metric("📈 Standar Deviasi", "—")
        c4.metric("🎯 Probabilitas", "—")

    st.write("")
    pert_result = p["schedule"]
    with card():
        section("Jalur Kritis PERT", "Berdasarkan waktu harapan (TE).", "🔴")
        show_paths(pert_result["paths"], table=pert_result["table"])
        st.caption(
            "Probabilitas memakai pendekatan distribusi normal pada jalur kritis PERT dengan varians terbesar "
            f"dengan target {num(project['target'])} {satuan}."
        )

    st.write("")
    st.write("")
    with card():
        section("Probabilitas Target Proyek", "TEp, varians proyek, σ, nilai Z, dan peluang selesai sesuai target.", "🎯")
        if pert_first_stats is not None:
            z_val = pert_first_stats["Z"]
            pills([
                ("TEp", f"{pert_duration:.4f} {satuan}"),
                ("Target (T)", f"{num(project['target'])} {satuan}"),
                ("Varians proyek", f'{pert_first_stats["varians"]:.4f}'),
                ("σ proyek", f'{pert_first_stats["standar_deviasi"]:.4f}'),
                ("Z", "—" if z_val is None else f"{z_val:.4f}"),
                ("P(selesai ≤ T)", f'{pert_first_stats["probabilitas"] * 100:.2f}%'),
            ])
            st.caption(analisis.interpretasi_probabilitas(pert_first_stats["probabilitas"]))
        else:
            st.info("Belum ada statistik jalur PERT.")

    st.write("")
    with card():
        section("Perbandingan Jalur Kritis CPM dan PERT", "Jika berbeda, perbedaannya dianalisis.", "⚖️")
        banding = analisis.bandingkan_jalur_kritis(base["paths"], pert_result["paths"])
        cc1, cc2 = st.columns(2, gap="large")
        with cc1:
            st.markdown("**Jalur kritis CPM**")
            show_paths(base["paths"], table=base["table"])
        with cc2:
            st.markdown("**Jalur kritis PERT**")
            show_paths(pert_result["paths"], tone="ok", table=pert_result["table"])
        if banding["sama"]:
            st.success(banding["penjelasan"], icon="✅")
        else:
            st.warning(banding["penjelasan"], icon="⚠️")
            if banding["hanya_cpm"]:
                st.write("**Hanya kritis pada CPM:**", "; ".join(banding["hanya_cpm"]))
            if banding["hanya_pert"]:
                st.write("**Hanya kritis pada PERT:**", "; ".join(banding["hanya_pert"]))

    st.write("")
    with card():
        section("Asumsi dan Keterbatasan PERT", icon="📝")
        st.markdown(
            "**Asumsi**\n"
            "- Durasi aktivitas diperkirakan dengan pendekatan distribusi beta: TE = (a + 4m + b) / 6 dan varians = ((b − a) / 6)².\n"
            "- Durasi aktivitas saling bebas, sehingga varians proyek = jumlah varians aktivitas pada jalur kritis PERT.\n"
            "- Total durasi jalur kritis dianggap berdistribusi normal (Teorema Limit Pusat), sehingga Z = (T − TEp) / σ.\n\n"
            "**Keterbatasan**\n"
            "- Hanya jalur kritis yang dihitung; jalur nonkritis dengan varians besar bisa lebih terlambat sehingga peluang cenderung terlalu optimistis.\n"
            "- Nilai a, m, b bersifat subjektif (asumsi akademik), dan jumlah aktivitas pada jalur yang sedikit membuat pendekatan normal kurang akurat.\n"
            "- Ketergantungan antar aktivitas (sumber daya yang sama, risiko bersama) tidak dimodelkan.\n"
            "- Bila ada beberapa jalur kritis PERT, dipakai jalur dengan varians terbesar (paling konservatif)."
        )


    with st.expander("📋 Estimasi per aktivitas"):
        with card():
            section("Perhitungan PERT per Aktivitas", "Dari estimasi a, m, b menjadi waktu harapan dan varians.")
            act_df = pd.DataFrame(p["activity"]).merge(
                pd.DataFrame(rows)[["id", "nama", "a", "m", "b"]], on="id"
            )[["id", "nama", "a", "m", "b", "TE", "varians", "standar_deviasi"]]
            show_df(act_df, key="tbl_pert_act")

    with st.expander("🔗 Diagram AON (berdasarkan TE)"):
        with card():
            section("Jaringan Proyek PERT", "Diagram memakai waktu harapan (TE) sebagai durasi aktivitas.")
            aon_legend()
            st.plotly_chart(
                aon_figure(pert_result, rows, "Diagram AON — Jaringan Proyek PERT (berdasarkan TE)"),
                width="stretch", key="aon_pert", config=CHART_CFG,
            )

    with st.expander("📈 Statistik jalur"):
        with card():
            section("Statistik Setiap Jalur Kritis")
            if not stats_df.empty:
                show_df(stats_df, key="tbl_pert_stat")
            else:
                st.info("Belum ada statistik jalur PERT yang dapat ditampilkan.")

    with st.expander("🗓️ Jadwal PERT"):
        with card():
            section("Jadwal PERT")
            show_df(pd.DataFrame(pert_result["table"]), key="tbl_pert_sch")

    with st.expander("📐 Rumus PERT"):
        with card():
            section("Rumus PERT")
            f1, f2, f3 = st.columns(3)
            with f1:
                st.markdown("**Waktu harapan**")
                st.latex(r"TE = \frac{a+4m+b}{6}")
            with f2:
                st.markdown("**Varians**")
                st.latex(r"Var = \left(\frac{b-a}{6}\right)^2")
            with f3:
                st.markdown("**Nilai Z**")
                st.latex(r"Z = \frac{T-TE}{\sigma}")

# =========================================================
# 15. JARINGAN PROYEK (AON INTERAKTIF)
# =========================================================
elif menu == M_NET:
    cpm_by_id = {str(r["id"]): r for r in base["table"]}
    rows_by_id = {str(r["id"]): r for r in rows}

    left, right = st.container(), st.container()

    with left:
        with card():
            section("Diagram AON", "Klik sebuah aktivitas untuk melihat detailnya. Gulir untuk memperbesar.")
            aon_legend()
            fig_aon = aon_figure(
                base, rows, "Diagram AON — Jaringan Proyek (CPM)", dragmode="select"
            )
            chart_event = st.plotly_chart(
                fig_aon, width="stretch", key="aon_interactive_chart",
                on_select="rerun", selection_mode="points", config=CHART_CFG,
            )

    selected_id = None
    try:
        pts = chart_event.selection.points
        if pts:
            cd = pts[-1].get("customdata")
            if cd:
                selected_id = str(cd[0])
    except Exception:
        selected_id = None

    with right:
        with card():
            section("Detail Aktivitas", icon="📌")
            if selected_id and selected_id in rows_by_id:
                sel_row = rows_by_id[selected_id]
                sel = cpm_by_id.get(selected_id, {})
                st.markdown(f"**{esc(selected_id)} — {esc(str(sel_row.get('nama', '')))}**")
                m1, m2 = st.columns(2)
                m1.metric("Durasi", f'{num(sel.get("durasi", sel_row.get("durasi_cpm", "—")))} {satuan}')
                m2.metric("Slack", num(sel.get("slack", "—")))
                m3, m4 = st.columns(2)
                m3.metric("ES / EF", f'{num(sel.get("ES", "—"))} / {num(sel.get("EF", "—"))}')
                m4.metric("LS / LF", f'{num(sel.get("LS", "—"))} / {num(sel.get("LF", "—"))}')
                st.write("**Predecessor:**", sel_row.get("predecessor", "") or "Tidak ada")
                st.write("**Status:**", "🔴 Kritis" if selected_id in critical else "🔵 Nonkritis")
            else:
                st.info("Pilih node aktivitas pada diagram untuk menampilkan detailnya.")

        st.write("")
        with card():
            section("Jalur Kritis", icon="🔴")
            st.metric("Durasi Proyek CPM", f"{base['duration']:.2f} {satuan}")
            show_paths(base["paths"], table=base["table"])

    st.write("")
    with card():
        section("Detail Perhitungan CPM", icon="📋")
        show_df(pd.DataFrame(base["table"]), key="tbl_net")
        st.download_button(
            "⬇️ Download Diagram AON (HTML interaktif)",
            fig_aon.to_html(include_plotlyjs="cdn"),
            "jaringan_proyek_aon.html", "text/html",
        )

# =========================================================
# 16. GANTT CHART
# =========================================================
elif menu == M_GANTT:
    c1, c2, c3 = st.columns(3)
    c1.metric("📆 Tanggal Mulai", fmt_date(start_date))
    c2.metric("🏁 Estimasi Selesai", fmt_date(date_at(base["duration"])))
    c3.metric("⏱️ Durasi", f"{base['duration']:.2f} {satuan}")

    st.write("")
    with card():
        section("Gantt Chart", "Batang kuning = aktivitas kritis. Garis putus-putus = target penyelesaian.")
        fig = gantt(base, "Gantt Chart Pelaksanaan Proyek", satuan, target=project["target"])
        if fig:
            st.plotly_chart(fig, width="stretch", key="gantt_page", config={"displaylogo": False})
            st.download_button(
                "⬇️ Download Gantt Chart HTML",
                fig.to_html(include_plotlyjs="cdn"), "gantt_chart.html", "text/html",
            )

    st.write("")
    with card():
        section("Tabel Jadwal", icon="📋")
        sched_df = pd.DataFrame(base["table"])
        sched_df["tanggal_mulai"] = sched_df["ES"].apply(date_at)
        sched_df["tanggal_selesai"] = sched_df["EF"].apply(date_at)
        sched_df = sched_df[[
            "id", "nama", "tanggal_mulai", "tanggal_selesai", "durasi",
            "ES", "EF", "LS", "LF", "slack", "kritis",
        ]]
        show_df(sched_df, key="tbl_gantt")

# =========================================================
# 17. SIMULASI
# =========================================================
elif menu == M_SIM:
    ids = [str(r["id"]) for r in rows]
    names = {str(r["id"]): str(r["nama"]) for r in rows}
    rows_by_id = {str(r["id"]): r for r in rows}

    def run_sim(method, act_id, delta):
        try:
            st.session_state.scenario = analisis.jalankan_simulasi(
                rows, act_id, delta, method, float(project["target"])
            )
        except ValueError as e:
            st.session_state.pop("scenario", None)
            st.error(str(e))

    # ----- Kartu 1: pengaturan -----
    with card():
        section(
            "Atur Skenario Perubahan Durasi",
            f"Pilih metode, aktivitas, dan perubahan durasinya dalam {satuan}. "
            "Nilai positif memperpanjang, nilai negatif mempercepat. Data baseline tidak berubah.",
        )
        c1, c2, c3, c4 = st.columns([1.3, 2.4, 1.8, 1.4], gap="medium")
        with c1:
            method = st.segmented_control("Metode", ["CPM", "PERT"], default="CPM", key="sim_metode") or "CPM"
        with c2:
            act = st.selectbox("Aktivitas yang diubah", ids, format_func=lambda i: f"{i} — {names[i]}")
        with c3:
            delta = st.number_input(f"Perubahan durasi ({satuan})", value=2.0, step=1.0, format="%g")
        with c4:
            st.markdown('<div style="height:1.8rem"></div>', unsafe_allow_html=True)
            if st.button("Jalankan Simulasi", width="stretch"):
                run_sim(method, act, delta)
        st.caption(
            f"Perubahan diterapkan ke durasi CPM dan estimasi a, m, b aktivitas {act} sekaligus, lalu CPM dan PERT "
            f"dihitung ulang. Percepatan maksimum aktivitas {act}: {num(analisis.batas_percepatan(rows_by_id[act]))} {satuan}."
        )

    # ----- Kartu 2: tiga skenario sesuai UAS (dipilih otomatis dari data saat ini) -----
    base_m = p["schedule"] if method == "PERT" else base
    examples = analisis.skenario_contoh(base_m, rows)

    st.write("")
    with card():
        section("Tiga skenario yang diuji", "Klik untuk menjalankan contoh otomatis dengan metode yang sedang dipilih.")
        for col, (n, ex) in zip(st.columns(3, gap="medium"), enumerate(examples, 1)):
            with col:
                with st.container(key=f"exc_{n}"):
                    if ex["act_id"]:
                        aksi = "diperpanjang" if ex["delta"] > 0 else "dipercepat"
                        contoh = f"<b>Contoh:</b> aktivitas {esc(ex['act_id'])} {aksi} {num(abs(ex['delta']))} {esc(satuan)}."
                    else:
                        contoh = "Tidak ada aktivitas yang sesuai pada data saat ini."
                    st.markdown(
                        f'<div class="ex-t">{esc(ex["judul"])}</div><div class="ex-d">{esc(ex["deskripsi"])}</div>'
                        f'<div class="ex-c">{contoh}</div>',
                        unsafe_allow_html=True,
                    )
                    with st.container(key=f"exb_{n}"):
                        if ex["act_id"] and st.button("Jalankan contoh", key=f"ex_btn_{n}"):
                            run_sim(method, ex["act_id"], ex["delta"])

    # ----- Hasil -----
    sc = st.session_state.get("scenario")
    if sc:
        base_res, sim_res, rg = sc["base"], sc["sim"], sc["ringkasan"]
        a_id, a_delta = sc["act_id"], sc["delta"]
        diff = rg["selisih"]
        arah = "diperpanjang" if a_delta > 0 else "dipercepat"

        st.write("")
        section(
            "Hasil Simulasi",
            f"Metode {sc['metode']} • aktivitas {a_id} {arah} {num(abs(a_delta))} {satuan}. Data baseline tidak berubah.",
            "📊",
        )
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Durasi Awal", f'{base_res["duration"]:.2f}')
        c2.metric("Durasi Simulasi", f'{sim_res["duration"]:.2f}')
        c3.metric(
            "Perubahan Durasi", f"{diff:+.2f}",
            delta=f"{diff:+.2f} {satuan}" if abs(diff) > 1e-9 else None,
            delta_color="inverse",
        )
        c4.metric("Aktivitas Kritis", f'{rg["n_kritis_awal"]} → {rg["n_kritis_simulasi"]}')

        info = [
            ("Metode", sc["metode"]),
            (f"Durasi {a_id}", f'{num(sc["dur_aktivitas_awal"])} → {num(sc["dur_aktivitas_simulasi"])} {satuan}'),
        ]
        if sc["prob_awal"] is not None and sc["prob_simulasi"] is not None:
            info += [
                ("Peluang target awal", f'{sc["prob_awal"] * 100:.2f}%'),
                ("Peluang target simulasi", f'{sc["prob_simulasi"] * 100:.2f}%'),
            ]
        pills(info)

        with card():
            section("Analisis Hasil", "Dihitung otomatis dari perbandingan jadwal awal dan simulasi.", "🧭")
            for msg in sc["interpretasi"]:
                st.markdown(f"- {msg}")

        pa, pb = st.columns(2, gap="large")
        with pa:
            with card():
                section("Jalur Kritis Sebelum", icon="⬅️")
                show_paths(base_res["paths"], table=base_res["table"])
        with pb:
            with card():
                section("Jalur Kritis Sesudah", icon="➡️")
                show_paths(sim_res["paths"], tone="ok", table=sim_res["table"])

        st.write("")
        if True:
            with card():
                xmax = max(base_res["duration"], sim_res["duration"], float(project["target"]))
                fig1 = gantt(base_res, "Jadwal Awal", satuan, target=project["target"], xmax=xmax)
                fig2 = gantt(sim_res, "Jadwal Simulasi", satuan, target=project["target"], xmax=xmax)
                st.plotly_chart(fig1, width="stretch", key="gantt_sim_awal", config={"displaylogo": False})
                st.plotly_chart(fig2, width="stretch", key="gantt_sim_akhir", config={"displaylogo": False})
                d1, d2 = st.columns(2, gap="medium")
                d1.download_button(
                    "⬇️ Gantt Awal (HTML)", fig1.to_html(include_plotlyjs="cdn"),
                    "gantt_awal.html", "text/html", width="stretch",
                )
                d2.download_button(
                    "⬇️ Gantt Simulasi (HTML)", fig2.to_html(include_plotlyjs="cdn"),
                    "gantt_simulasi.html", "text/html", width="stretch",
                )
        with st.expander("📋 Tabel perbandingan aktivitas"):
            with card():
                comp = pd.DataFrame(sc["perbandingan"])
                disp = comp[[
                    "id", "nama", "durasi_awal", "durasi_simulasi", "perubahan_durasi",
                    "ES_awal", "ES_simulasi", "EF_awal", "EF_simulasi",
                    "LS_awal", "LS_simulasi", "LF_awal", "LF_simulasi",
                    "slack_awal", "slack_simulasi", "perubahan_slack", "status_kritis", "status",
                ]]
                show_df(disp, key="tbl_sim")
                st.download_button(
                    "⬇️ Download Perbandingan Simulasi", csv_bytes(comp),
                    "perbandingan_simulasi.csv", "text/csv",
                )

    # ----- Aktivitas paling berpengaruh -----
    st.write("")
    with card():
        section(
            "Aktivitas Paling Berpengaruh",
            f"Dampak pada durasi proyek ({method}) bila durasi tiap aktivitas ditambah atau dikurangi 1 {satuan}.",
            "🎯",
        )
        sens = analisis.analisis_sensitivitas(rows, method, 1.0)
        show_df(pd.DataFrame(sens)[[
            "id", "nama", "kritis", "slack", "dampak_perpanjangan",
            "penghematan_percepatan", "jalur_dilalui", "pengaruh",
        ]], key="tbl_sens")

# =========================================================
# 18. LAPORAN
# =========================================================
elif menu == M_LAP:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📋 Total Aktivitas", len(rows))
    c2.metric("⏱️ Durasi CPM", f'{base["duration"]:.2f}')
    c3.metric("🎲 Durasi PERT", f"{pert_duration:.2f}")
    c4.metric("🎯 Probabilitas", f"{pert_probability * 100:.2f}%" if pert_probability is not None else "—")

    st.write("")
    pills([
        ("Proyek", f'{project["id"]} — {project["nama"]}'),
        ("Mulai", fmt_date(start_date)),
        ("Target", f"{num(project['target'])} {satuan}"),
    ])

    # --- Excel: seluruh isi diambil dari hasil analisis yang sedang tampil ---
    sc_lap = st.session_state.get("scenario")
    sens_lap = analisis.analisis_sensitivitas(rows, "CPM", 1.0)
    kes = analisis.kesimpulan_rekomendasi(project, rows, base, p, sens_lap, sc_lap)
    excel_bytes = laporan.bangun_excel(project, rows, base, p, sens_lap, sc_lap, kes)

    fig_report = gantt(base, "Gantt Chart Proyek", satuan, target=project["target"])

    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        with card():
            st.markdown('<div class="dl-title">📗 Laporan Excel</div>', unsafe_allow_html=True)
            st.markdown('<div class="dl-desc">Sheet Proyek, Aktivitas, CPM, Jalur Kritis, PERT, Sensitivitas, Simulasi, Perbandingan, dan Kesimpulan.</div>', unsafe_allow_html=True)
            st.download_button(
                "⬇️ Download Laporan Excel", excel_bytes, "laporan_sijadwal_umkm.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch",
            )
    with col_b:
        with card():
            st.markdown('<div class="dl-title">📅 Gantt Chart (HTML)</div>', unsafe_allow_html=True)
            st.markdown('<div class="dl-desc">Grafik interaktif mandiri yang dapat dibuka di peramban.</div>', unsafe_allow_html=True)
            if fig_report:
                st.download_button(
                    "⬇️ Download Gantt HTML", fig_report.to_html(include_plotlyjs="cdn"),
                    "jadwal_gantt.html", "text/html", width="stretch",
                )

    st.write("")
    col_c, col_d = st.columns(2, gap="large")
    with col_c:
        with card():
            st.markdown('<div class="dl-title">📊 Hasil CPM (CSV)</div>', unsafe_allow_html=True)
            st.markdown('<div class="dl-desc">ES, EF, LS, LF, slack, dan status kritis tiap aktivitas.</div>', unsafe_allow_html=True)
            st.download_button(
                "⬇️ Download CPM CSV", csv_bytes(pd.DataFrame(base["table"])),
                "laporan_cpm.csv", "text/csv", width="stretch",
            )
    with col_d:
        with card():
            st.markdown('<div class="dl-title">🎲 Hasil PERT (CSV)</div>', unsafe_allow_html=True)
            st.markdown('<div class="dl-desc">Waktu harapan, varians, dan standar deviasi tiap aktivitas.</div>', unsafe_allow_html=True)
            st.download_button(
                "⬇️ Download PERT CSV", csv_bytes(pd.DataFrame(p["activity"])),
                "laporan_pert.csv", "text/csv", width="stretch",
            )

    st.write("")
    with card():
        section("Kesimpulan dan Rekomendasi", "Disusun otomatis dari hasil CPM, PERT, sensitivitas, dan simulasi yang sedang tampil.", "✅")
        st.markdown("**Kesimpulan**")
        for line in kes["kesimpulan"]:
            st.markdown(f"- {line}")
        st.markdown("**Rekomendasi**")
        for line in kes["rekomendasi"]:
            st.markdown(f"- {line}")
        if sc_lap is None:
            st.caption("Jalankan simulasi pada menu Simulasi agar hasil simulasi dan perbandingan jadwal ikut masuk ke laporan.")

# =========================================================
# 19. FOOTER
# =========================================================
st.markdown(
    '<div class="app-footer"><b>SiJadwal UMKM</b> • Sistem manajemen proyek '
    "menggunakan CPM, PERT, dan Gantt Chart</div>",
    unsafe_allow_html=True,
)
