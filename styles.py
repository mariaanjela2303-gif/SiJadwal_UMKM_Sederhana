"""CSS global SiJadwal UMKM (dipisah dari app.py agar mudah dirawat)."""

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root{
  --navy:#0B2239; --navy2:#0A1B2E; --teal:#0D9488; --teal2:#14B8A6; --tealbg:#E6F6F3;
  --amber:#F59E0B; --red:#DC2626; --ink:#0F1F3A; --muted:#64748B; --line:#E2E8F0;
}

/* ---------- Dasar ---------- */
.stApp{ background:#EEF2F6; color:var(--ink); }
.stApp, .stApp p, .stApp li, .stApp label, .stApp button, .stApp input,
.stApp textarea, .stApp h1, .stApp h2, .stApp h3, .stApp h4{
  font-family:'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
}
.block-container{ padding-top:1.3rem; padding-bottom:3rem; max-width:1280px; }
footer{ visibility:hidden; }
header[data-testid="stHeader"]{ background:transparent; }
hr{ border-color:var(--line); }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#0B2239 0%,#0A1B2E 100%);
  border-right:1px solid rgba(255,255,255,.05);
}
[data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] label p{ color:#C7D3E0; }
.sb-brand{ display:flex; align-items:center; gap:14px; padding:6px 4px 12px 4px; }
.sb-logo{
  width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center;
  font-size:1.35rem; background:linear-gradient(135deg,#14B8A6,#0D9488);
  box-shadow:0 8px 20px rgba(20,184,166,.35);
}
.sb-name{ color:#FFFFFF !important; font-weight:800; font-size:1.05rem; letter-spacing:.07em; line-height:1.1; }
.sb-tag{ color:#8FA6BD !important; font-size:.76rem; margin-top:4px; }
.sb-group{
  color:#6F8AA6 !important; font-weight:700; font-size:.68rem; letter-spacing:.14em; margin:20px 0 6px 8px;
}
/* navigasi: tombol per menu (kunci kontainer nav_* dan navon_* untuk menu aktif) */
[class*="st-key-nav_"], [class*="st-key-navon_"]{ margin-bottom:-0.3rem; }
[class*="st-key-nav_"] button, [class*="st-key-navon_"] button{
  justify-content:flex-start; text-align:left; width:100%; min-height:46px;
  background:transparent !important; border:none !important; box-shadow:none !important;
  border-radius:14px; padding:6px 14px; transform:none !important;
  color:#C7D3E0 !important; font-weight:500;
}
[class*="st-key-nav_"] button p, [class*="st-key-navon_"] button p{
  color:inherit !important; font-size:.95rem; text-align:left;
}
[class*="st-key-nav_"] button:hover{ background:rgba(255,255,255,.07) !important; color:#FFFFFF !important; }
[class*="st-key-navon_"] button{
  background:rgba(20,184,166,.20) !important; color:#FFFFFF !important; font-weight:700;
}
[class*="st-key-nav_"] [data-testid="stIconMaterial"], [class*="st-key-navon_"] [data-testid="stIconMaterial"]{
  font-size:22px !important; margin-right:6px; color:#8FD8CF;
}
[class*="st-key-navon_"] [data-testid="stIconMaterial"]{ color:#5EEAD4; }
.sb-project{
  display:flex; align-items:center; gap:12px; margin-top:26px; padding:12px 14px; border-radius:16px;
  background:rgba(255,255,255,.05); border:1px solid rgba(255,255,255,.09);
}
.sb-project .tile{
  width:40px; height:40px; border-radius:12px; background:rgba(20,184,166,.22);
  display:flex; align-items:center; justify-content:center; font-size:1.15rem;
}
.sb-project .v{ color:#FFFFFF !important; font-size:.9rem; font-weight:700; line-height:1.25; }
.sb-project .s{ color:#8FA6BD !important; font-size:.75rem; margin-top:2px; }

/* ---------- Bilah atas & judul halaman ---------- */
.topbar{
  display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap;
  background:#FFFFFF; border:1px solid var(--line); border-radius:16px;
  padding:14px 22px; margin-bottom:26px; box-shadow:0 4px 16px rgba(15,31,58,.04);
}
.tb-eyebrow{ color:var(--teal); font-size:.7rem; font-weight:700; letter-spacing:.16em; }
.tb-title{ color:var(--ink); font-size:1.08rem; font-weight:700; margin-top:2px; }
.tb-user{
  display:flex; align-items:center; gap:10px; border:1px solid var(--line); border-radius:999px;
  padding:5px 16px 5px 6px; font-weight:600; font-size:.9rem; color:var(--ink);
}
.tb-av{
  width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center;
  background:linear-gradient(135deg,#14B8A6,#0D9488); color:#FFFFFF; font-weight:800; font-size:.9rem;
}
.ph{ margin:2px 0 22px 2px; }
.ph-eyebrow{ color:var(--teal); font-size:.78rem; font-weight:700; letter-spacing:.18em; }
.ph-title{ color:var(--ink); font-size:2.35rem; font-weight:800; letter-spacing:-.03em; line-height:1.15; margin-top:4px; }
.ph-sub{ color:var(--muted); font-size:.98rem; margin-top:4px; }

/* ---------- Judul bagian ---------- */
.sec{ display:flex; align-items:flex-start; gap:10px; margin:2px 0 14px 0; }
.sec-bar{ width:5px; min-height:24px; align-self:stretch; border-radius:4px;
  background:linear-gradient(180deg,#14B8A6,#F59E0B); }
.sec-t{ font-size:1.12rem; font-weight:800; color:var(--ink); line-height:1.3; }
.sec-s{ font-size:.86rem; color:var(--muted); margin-top:2px; }

/* ---------- Kartu (st.container(key="card_*")) ---------- */
[class*="st-key-card_"]{
  background:#FFFFFF; border:1px solid var(--line); border-radius:20px;
  padding:22px 26px 24px 26px; box-shadow:0 6px 22px rgba(15,31,58,.06);
}
/* kartu skenario contoh */
[class*="st-key-exc_"]{
  background:#F4FAF9; border:1px solid #D8EEEA; border-radius:16px; padding:16px 18px 18px 18px;
}
.ex-t{ color:#0F766E; font-weight:800; font-size:.98rem; line-height:1.35; }
.ex-d{ color:var(--muted); font-size:.86rem; margin:8px 0 8px 0; line-height:1.5; min-height:4.2em; }
.ex-c{ color:var(--ink); font-size:.86rem; margin-bottom:10px; }
.ex-c b{ color:#0F766E; }
[class*="st-key-exb_"] .stButton > button{
  background:#DDF3EF; color:#0F766E; box-shadow:none; width:100%;
}
[class*="st-key-exb_"] .stButton > button:hover{ background:#0D9488; color:#FFFFFF; transform:none; }

/* ---------- Formulir & input ---------- */
[data-testid="stWidgetLabel"] p{ font-weight:700; font-size:.84rem; color:var(--ink); }
div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="select"] > div{
  border-radius:12px !important; border:1px solid #D5DEE8 !important; background:#FFFFFF !important;
}
div[data-baseweb="input"]:focus-within, div[data-baseweb="textarea"]:focus-within{
  border-color:var(--teal) !important; box-shadow:0 0 0 3px rgba(13,148,136,.15);
}
[data-testid="stForm"]{ border:none; padding:0; background:transparent; }
[data-testid="stButtonGroup"] button{ border-radius:12px; font-weight:700; }
button[data-testid="stBaseButton-segmented_controlActive"]{ background:#0D9488 !important; color:#FFFFFF !important; border-color:#0D9488 !important; }
button[data-testid="stBaseButton-segmented_controlActive"] p{ color:#FFFFFF !important; }

/* ---------- Metrik ---------- */
[data-testid="stMetric"]{
  background:#FFFFFF; border:1px solid var(--line); border-left:5px solid var(--teal);
  border-radius:16px; padding:14px 18px; box-shadow:0 4px 14px rgba(15,31,58,.05);
}
[data-testid="stMetricLabel"] p{ color:var(--muted) !important; font-weight:600; font-size:.8rem; }
[data-testid="stMetricValue"]{ color:var(--ink) !important; font-weight:800; font-size:1.65rem; }

/* ---------- Jalur kritis ---------- */
.path{
  display:flex; flex-wrap:wrap; align-items:center; gap:6px; padding:11px 14px;
  border-radius:14px; margin-bottom:8px; background:#FFF7ED; border:1px solid #FED7AA;
}
.path.ok{ background:#ECFDF5; border-color:#A7F3D0; }
.path.empty{ color:var(--muted); background:#F8FAFC; border-color:var(--line); }
.pl{ font-size:.72rem; font-weight:700; color:#9A3412; margin-right:6px; text-transform:uppercase; letter-spacing:.05em; }
.path.ok .pl{ color:#047857; }
.pn{
  min-width:30px; text-align:center; padding:4px 9px; border-radius:9px;
  background:#F59E0B; color:#1E293B !important; font-weight:800; font-size:.84rem;
}
.path.ok .pn{ background:#10B981; color:#FFFFFF !important; }
.pa{ color:#94A3B8; font-weight:700; }
.path-more{ font-size:.8rem; color:var(--muted); margin:2px 0 6px 4px; }

/* ---------- Pil informasi & legenda ---------- */
.pills{ display:flex; flex-wrap:wrap; gap:8px; margin:2px 0 14px 0; }
.pill{
  background:#FFFFFF; border:1px solid var(--line); border-radius:999px; padding:6px 14px;
  font-size:.8rem; color:var(--ink); box-shadow:0 2px 8px rgba(15,31,58,.04);
}
.pill b{ color:var(--teal); margin-right:4px; }
.legend{ display:flex; flex-wrap:wrap; gap:14px; margin:4px 0 10px 0; font-size:.8rem; color:var(--muted); }
.legend span.sw{ display:inline-block; width:13px; height:13px; border-radius:4px; margin-right:6px; vertical-align:-2px; }
.hint{
  background:#ECF8F6; border:1px solid #CBEBE6; color:#115E59; border-radius:12px;
  padding:10px 14px; font-size:.85rem; margin-bottom:12px;
}
.dl-title{ font-weight:800; color:var(--ink); font-size:.98rem; }
.dl-desc{ color:var(--muted); font-size:.82rem; margin:2px 0 10px 0; min-height:2.4em; }

/* ---------- Tab ---------- */
button[data-baseweb="tab"]{ font-weight:600; padding:10px 16px; }
button[data-baseweb="tab"][aria-selected="true"] p{ color:var(--teal) !important; }
[data-baseweb="tab-highlight"]{ background:var(--teal) !important; }

/* ---------- Tombol ---------- */
.stButton > button, [data-testid="stFormSubmitButton"] > button{
  background:linear-gradient(135deg,#0D9488,#0F766E); color:#FFFFFF; border:none;
  border-radius:12px; padding:10px 22px; font-weight:700; transition:all .2s;
  box-shadow:0 6px 16px rgba(13,148,136,.28);
}
.stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover{
  background:#0B2239; color:#5EEAD4; border:none; transform:translateY(-1px);
}
.stButton > button p, [data-testid="stFormSubmitButton"] > button p{ color:inherit !important; }
[data-testid="stDownloadButton"] button{
  background:#FFFFFF; color:var(--teal); border:1.5px solid var(--teal);
  border-radius:12px; font-weight:700; transition:all .2s;
}
[data-testid="stDownloadButton"] button:hover{ background:var(--teal); color:#FFFFFF; border-color:var(--teal); }
[data-testid="stDownloadButton"] button p{ color:inherit !important; }

/* ---------- Komponen lain ---------- */
[data-testid="stDataFrame"], [data-testid="stDataEditor"]{
  border:1px solid var(--line); border-radius:12px; overflow:hidden;
}
[data-testid="stAlert"]{ border-radius:12px; }
[data-testid="stExpander"]{ background:#FFFFFF; border:1px solid var(--line); border-radius:12px; }
[data-testid="stFileUploaderDropzone"]{
  border:2px dashed #7DD3C8; background:#F6FBFA; border-radius:14px;
}
div[data-testid="stPlotlyChart"]{ border-radius:12px; }

/* ---------- Footer ---------- */
.app-footer{ text-align:center; color:var(--muted); font-size:.8rem; padding:26px 0 6px 0; }
.app-footer b{ color:var(--ink); }

/* ================= Sentuhan visual ================= */
@keyframes sijFade { from { opacity:0; transform:translateY(6px);} to { opacity:1; transform:none;} }
[class*="st-key-card_"], [data-testid="stMetric"], .topbar, .ph { animation: sijFade .35s ease both; }
[class*="st-key-card_"]{ transition: box-shadow .2s, transform .2s; }
[class*="st-key-card_"]:hover{ box-shadow:0 10px 30px rgba(15,31,58,.09); }
[data-testid="stMetric"]{ transition: transform .2s, box-shadow .2s; }
[data-testid="stMetric"]:hover{ transform:translateY(-2px); box-shadow:0 10px 24px rgba(15,31,58,.09); }
.stTabs [data-baseweb="tab-list"]{ gap:6px; flex-wrap:wrap; }
.stTabs [data-baseweb="tab-border"]{ background:var(--line); }
.stApp ::-webkit-scrollbar{ width:8px; height:8px; }
.stApp ::-webkit-scrollbar-thumb{ background:#CBD5E1; border-radius:8px; }
[class*="st-key-nav_"] button:focus-visible, [class*="st-key-navon_"] button:focus-visible{
  outline:2px solid #5EEAD4; outline-offset:2px;
}
[data-testid="stDataFrame"]{ max-width:100%; overflow-x:auto; }
.legend{ row-gap:8px; }

/* ================= Responsif ================= */
.block-container{ padding-left:clamp(.9rem, 2.5vw, 2rem); padding-right:clamp(.9rem, 2.5vw, 2rem); }
[data-testid="stHorizontalBlock"]{ gap:1rem; }
.ph-title{ font-size:clamp(1.55rem, 3.6vw, 2.35rem); }
.tb-title{ font-size:clamp(.95rem, 2vw, 1.08rem); overflow-wrap:anywhere; }
.topbar{ padding:12px 16px; margin-bottom:18px; }
.ph{ margin-bottom:16px; }
.ph-sub{ font-size:clamp(.88rem, 1.8vw, .98rem); }
[data-testid="stMetricValue"]{ font-size:clamp(1.25rem, 2.6vw, 1.65rem); }
.pill{ font-size:.76rem; }
.path{ word-break:break-word; }
[data-testid="stExpander"] summary p{ font-size:.92rem; }

@media (max-width: 992px){
  .block-container{ padding-top:.9rem; }
  [class*="st-key-card_"]{ padding:16px 18px 18px 18px; border-radius:16px; }
  [class*="st-key-exc_"]{ padding:14px 14px 16px 14px; }
  .ex-d{ min-height:0; }
  .topbar{ flex-direction:column; align-items:flex-start; }
  .tb-user{ align-self:flex-end; }
  [data-testid="stHorizontalBlock"]{ gap:.75rem; }
  .stTabs [data-baseweb="tab"]{ padding:8px 10px; font-size:.86rem; }
}
@media (max-width: 640px){
  .block-container{ padding-top:.7rem; padding-bottom:2rem; }
  [class*="st-key-card_"]{ padding:14px 14px 16px 14px; border-radius:14px; }
  .sec-t{ font-size:1rem; }
  .sec-s{ font-size:.8rem; }
  .ph-eyebrow, .tb-eyebrow{ letter-spacing:.12em; }
  .tb-av{ width:30px; height:30px; font-size:.8rem; }
  .tb-user{ font-size:.82rem; padding:4px 12px 4px 5px; }
  .pills{ gap:6px; }
  .pill{ padding:5px 11px; }
  .path{ gap:4px; padding:9px 10px; }
  .pn{ min-width:26px; padding:3px 7px; font-size:.78rem; }
  .legend{ font-size:.74rem; gap:10px; }
  .stButton > button, [data-testid="stFormSubmitButton"] > button{ width:100%; }
  [data-testid="stDownloadButton"] button{ width:100%; }
  [data-testid="stMetric"]{ padding:12px 14px; }
  .dl-desc{ min-height:0; }
  [data-testid="stDataFrame"]{ font-size:.8rem; }
}
@media (prefers-reduced-motion: reduce){
  [class*="st-key-card_"], [data-testid="stMetric"], .topbar, .ph{ animation:none; }
  .stButton > button{ transition:none; }
}
"""
