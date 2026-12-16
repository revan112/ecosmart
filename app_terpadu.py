import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import pandas as pd
import numpy as np
import qrcode
import socket
import base64
import json
import os
import time
from io import BytesIO
from datetime import datetime
from PIL import Image, ImageSequence
import tensorflow as tf
from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2, preprocess_input, decode_predictions

# --- KONFIGURASI HALAMAN ---
st.set_page_config(
    page_title="EcoSmart Cijaura - Sistem Terpadu Pengelolaan Sampah",
    page_icon="♻️",
    layout="wide"
)

# --- DIREKTORI BASE APLIKASI (E:\REVAN\LOMBS 3) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else r"E:\REVAN\LOMBS 3"

def resolve_asset_path(filename):
    p1 = os.path.join(BASE_DIR, filename)
    if os.path.exists(p1):
        return p1
    p2 = os.path.join(r"E:\REVAN\LOMBS 3", filename)
    if os.path.exists(p2):
        return p2
    if os.path.exists(filename):
        return filename
    return None

def get_file_base64(filename, mime="image/png"):
    path = resolve_asset_path(filename)
    if path:
        with open(path, "rb") as f:
            return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"
    return None

@st.cache_data
def load_background_uri(base_name="BG 1"):
    for ext, mime in [(".jpg", "image/jpeg"), (".jpeg", "image/jpeg"), (".png", "image/png"), (".webp", "image/webp")]:
        uri = get_file_base64(f"{base_name}{ext}", mime)
        if uri:
            return uri
    return None

@st.cache_data
def load_cropped_mascot_uri(base_filename, max_size=170):
    path = None
    found_ext = None
    for ext in [".gif", ".png", ".jpg", ".jpeg"]:
        candidate = resolve_asset_path(f"{base_filename}{ext}")
        if candidate:
            path = candidate
            found_ext = ext
            break
    if not path:
        return None

    img = Image.open(path)
    if found_ext == ".gif":
        frames = [frame.convert("RGBA") for frame in ImageSequence.Iterator(img)]
        if not frames:
            return None

        union_bbox = None
        for f in frames:
            bbox = f.getbbox()
            if bbox:
                if union_bbox is None:
                    union_bbox = bbox
                else:
                    union_bbox = (
                        min(union_bbox[0], bbox[0]),
                        min(union_bbox[1], bbox[1]),
                        max(union_bbox[2], bbox[2]),
                        max(union_bbox[3], bbox[3]),
                    )

        cropped_frames = []
        for f in frames:
            cf = f.crop(union_bbox) if union_bbox else f
            cf.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            cropped_frames.append(cf)

        buf = BytesIO()
        durations = [frame.info.get("duration", 80) for frame in ImageSequence.Iterator(img)]
        cropped_frames[0].save(
            buf,
            format="GIF",
            save_all=True,
            append_images=cropped_frames[1:],
            loop=0,
            duration=durations,
            disposal=2
        )
        return f"data:image/gif;base64,{base64.b64encode(buf.getvalue()).decode()}"
    else:
        rgba = img.convert("RGBA")
        bbox = rgba.getbbox()
        if bbox:
            rgba = rgba.crop(bbox)
        rgba.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        buf = BytesIO()
        rgba.save(buf, format="PNG")
        return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"

@st.cache_data
def load_floating_sticker_base64(base_name):
    path = None
    for ext in [".png", ".jpg", ".jpeg"]:
        candidate = resolve_asset_path(f"{base_name}{ext}")
        if candidate:
            path = candidate
            break
    if not path:
        return None

    img = Image.open(path).convert("RGBA")
    arr = np.array(img)
    white_mask = (arr[:, :, 0] > 238) & (arr[:, :, 1] > 238) & (arr[:, :, 2] > 238)
    arr[white_mask, 3] = 0
    clean_img = Image.fromarray(arr)
    bbox = clean_img.getbbox()
    if bbox:
        clean_img = clean_img.crop(bbox)
    clean_img.thumbnail((120, 120), Image.Resampling.LANCZOS)
    buf = BytesIO()
    clean_img.save(buf, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"

bg_image_uri = load_background_uri("BG 1")
logo_data_uri = get_file_base64("logo_ub.png", "image/png") or get_file_base64("logo_ub.jpg", "image/jpeg")
gif_think_uri = get_file_base64("miku 3_Think (Serious)_2026-12-03-13-41-18.gif", "image/gif")
gif_tea_uri = get_file_base64("miku 2_Tea 1_2026-12-03-14-25-19.gif", "image/gif")
gif_noted_uri = load_cropped_mascot_uri("miku 3_Noted 1_2026-12-03-13-45-04", max_size=170)
gif_loading_uri = load_cropped_mascot_uri("miku 2_Loading (Mug)_2026-12-03-14-22-31", max_size=190)

# --- INISIALISASI STATE NAVIGASI & LOGIN LEBIH AWAL ---
if "app_mode" not in st.session_state:
    st.session_state.app_mode = "landing"
if "role" not in st.session_state:
    st.session_state.role = None
if "warga_id" not in st.session_state:
    st.session_state.warga_id = None
if "petugas_name" not in st.session_state:
    st.session_state.petugas_name = None

query_params = st.query_params
scanned_id = query_params.get("id", None)

if scanned_id:
    st.session_state.app_mode = "monitoring"
    if st.session_state.get("last_scanned") != scanned_id:
        st.session_state.last_scanned = scanned_id
        if st.session_state.role == "warga":
            st.session_state.role = None
            st.session_state.warga_id = None

# --- GABUNGAN 5 ASET GAMBAR ILUSTRASI (1-5) + 8 ASET EMOJI ---
RAW_FLOATING_ASSETS = [
    {
        "file": "1",
        "fallback": "🌿",
        "title": "Sampah Daun & Organik Hijau",
        "bg": "#e6f4ea",
        "desc": "Daun gugur dan sisa sayuran mudah terurai menjadi kompos padat, kasgot (bekas maggot BSF), serta pupuk organik cair penyubur tanaman."
    },
    {
        "file": "2",
        "fallback": "🧴",
        "title": "Botol Plastik PET",
        "bg": "#e8f0fe",
        "desc": "Kosongkan airnya, bilas singkat, lalu pipihkan sebelum disetor ke Bank Sampah agar bernilai poin tinggi dan mudah didaur ulang menjadi bijih plastik."
    },
    {
        "file": "3",
        "fallback": "🥤",
        "title": "Sedotan Plastik Sekali Pakai",
        "bg": "#fce8e6",
        "desc": "Sedotan plastik sulit terurai alami dan sering tercecer ke saluran air. Kurangi pemakaiannya dengan tumbler atau kumpulkan bersih untuk bahan eco-brick."
    },
    {
        "file": "4",
        "fallback": "🛍️",
        "title": "Kantong Plastik / Kresek",
        "bg": "#e8f0fe",
        "desc": "Gunakan ulang kantong kresek yang masih bersih dan kering, atau padatkan ke dalam botol plastik (eco-brick) daripada membakarnya yang memicu polusi."
    },
    {
        "file": "5",
        "fallback": "🪵",
        "title": "Ranting Kayu & Sampah Kebun",
        "bg": "#fef7e0",
        "desc": "Ranting kayu kering dapat dicacah menjadi bahan penyeimbang karbon (cokelat) pada komposter agar proses penguraian sampah dapur tidak berbau."
    },
    {
        "file": None,
        "fallback": "♻️",
        "title": "Ekonomi Sirkular & Daur Ulang",
        "bg": "#e8f0fe",
        "desc": "Memilah plastik, kertas, dan logam bersih dari rumah mengubah sampah menjadi tabungan poin Eco-Bazaar bernilai ekonomi."
    },
    {
        "file": None,
        "fallback": "🌱",
        "title": "Biokonversi Maggot BSF",
        "bg": "#e6f4ea",
        "desc": "Sampah organik dapur dapat diurai larva Black Soldier Fly (BSF) dalam 24 jam menjadi pakan ternak berprotein tinggi."
    },
    {
        "file": None,
        "fallback": "🌍",
        "title": "Reduksi Emisi Gas Metana",
        "bg": "#e8f0fe",
        "desc": "Pemilahan sampah dari sumbernya mencegah penumpukan di TPA yang memicu gas metana penyebab pemanasan global."
    },
    {
        "file": None,
        "fallback": "🌿",
        "title": "Kasgot & Pupuk Kompos",
        "bg": "#e6f4ea",
        "desc": "Sisa penguraian organik menghasilkan kasgot (bekas maggot) dan kompos padat kaya hara untuk menyuburkan tanaman warga."
    },
    {
        "file": None,
        "fallback": "💧",
        "title": "Pupuk Organik Cair (POC)",
        "bg": "#e8f0fe",
        "desc": "Fermentasi kulit buah dan sayur menghasilkan cairan nutrisi alami sekaligus menjaga kualitas air tanah lingkungan tetap bersih."
    },
    {
        "file": None,
        "fallback": "✨",
        "title": "Digital Green Ledger",
        "bg": "#fef7e0",
        "desc": "Setiap aksi pemilahan tervalidasi AI Vision dan tercatat transparan lewat stiker QR rumah menjadi saldo poin digital."
    },
    {
        "file": None,
        "fallback": "🍃",
        "title": "Zero Waste Kelurahan",
        "bg": "#e6f4ea",
        "desc": "Kolaborasi warga RW dan kader bank sampah mewujudkan lingkungan bersih, bebas bau, dan mandiri mengelola sampah."
    },
    {
        "file": None,
        "fallback": "🔋",
        "title": "Pemisahan Limbah B3",
        "bg": "#fef7e0",
        "desc": "Baterai, lampu neon, dan elektronik bekas wajib dipisah agar kandungan logam beratnya tidak mencemari lingkungan."
    }
]

prepared_assets = []
for item in RAW_FLOATING_ASSETS:
    img_uri = load_floating_sticker_base64(item["file"]) if item["file"] else None
    prepared_assets.append({
        "img": img_uri,
        "fallback": item["fallback"],
        "title": item["title"],
        "bg": item["bg"],
        "desc": item["desc"]
    })

if st.session_state.app_mode in ["vision", "monitoring"]:
    active_assets = prepared_assets[:4]
else:
    active_assets = prepared_assets

assets_json = json.dumps(active_assets)
is_landing_js = "true" if st.session_state.app_mode == "landing" else "false"
is_side_only_js = "true" if st.session_state.app_mode in ["vision", "monitoring"] else "false"
is_petugas_dashboard_js = "true" if (st.session_state.app_mode == "monitoring" and st.session_state.role == "petugas") else "false"
# Layer paling belakang (di atas BG 1, di bawah konten utama & video)
float_layer_z_js = "'5'" if st.session_state.app_mode == "landing" else "'985'"

# --- BACKGROUND UTAMA DARI FILE "BG 1.jpg" + STYLING KARTU SKETSA ---
if bg_image_uri:
    app_bg_css = f"""
    background-color: #E8F4F8;
    background-image: url("{bg_image_uri}");
    background-size: cover;
    background-position: center center;
    background-repeat: no-repeat;
    background-attachment: fixed;
    """
else:
    app_bg_css = """
    background-color: #FAF9F5;
    background-image: 
        radial-gradient(#C8D6CF 1.2px, transparent 1.2px),
        linear-gradient(to right, rgba(30, 107, 123, 0.04) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(30, 107, 123, 0.04) 1px, transparent 1px);
    background-size: 24px 24px, 48px 48px, 48px 48px;
    """

st.markdown(f"""
<style>
/* 1. Background Utama Menggunakan BG 1.jpg */
[data-testid="stAppViewContainer"] {{
    {app_bg_css}
}}

/* 2. Scrollbar Kanan Permanen Selalu Ada */
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
    overflow-y: scroll !important;
}}

[data-testid="stMain"] {{
    position: relative;
    z-index: 10 !important;
}}

[data-testid="stMain"]::-webkit-scrollbar,
::-webkit-scrollbar {{
    width: 12px !important;
    height: 12px !important;
    display: block !important;
}}
[data-testid="stMain"]::-webkit-scrollbar-track,
::-webkit-scrollbar-track {{
    background: rgba(240, 239, 234, 0.90) !important;
}}
[data-testid="stMain"]::-webkit-scrollbar-thumb,
::-webkit-scrollbar-thumb {{
    background: #5E8B7E !important;
    border-radius: 6px !important;
    border: 2px solid rgba(240, 239, 234, 0.90) !important;
}}
[data-testid="stMain"]::-webkit-scrollbar-thumb:hover,
::-webkit-scrollbar-thumb:hover {{
    background: #163A32 !important;
}}

/* 3. Header Atas Transparan Lembut */
[data-testid="stHeader"] {{
    background-color: rgba(255, 255, 255, 0.45);
    backdrop-filter: blur(4px);
    z-index: 12 !important;
}}

/* 4. Seluruh elemen konten di z-index: 10 */
[data-testid="stAppViewBlockContainer"],
[data-testid="stMainBlockContainer"],
.block-container,
[data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"],
[data-testid="stMarkdownContainer"],
[data-testid="stForm"],
[data-testid="stMetric"],
[data-testid="stTabs"],
[data-testid="stCameraInput"],
[data-testid="stFileUploader"],
[data-testid="stImage"],
[data-testid="stRadio"],
[data-testid="stSelectbox"],
[data-testid="stTextInput"],
[data-testid="stNumberInput"],
[data-testid="stCheckbox"],
[data-testid="stAlert"],
[data-testid="stDataFrame"],
[data-testid="stVegaLiteChart"],
div.stButton,
.hero-banner,
.gif-perch-row,
.scan-cloud-wrapper,
.linneaus-loading-wrapper {{
    position: relative;
    z-index: 10 !important;
}}

/* Kartu Konten pada Sub-Halaman agar tetap terbaca jelas di atas BG 1 */
[data-testid="stTabs"] [data-baseweb="tab-panel"] {{
    background-color: rgba(255, 255, 255, 0.90);
    border: 2px solid #163A32;
    border-radius: 16px;
    padding: 18px;
    box-shadow: 4px 4px 0px rgba(22, 58, 50, 0.22);
}}

[data-testid="stTabs"] [data-baseweb="tab-list"] {{
    background-color: rgba(255, 255, 255, 0.88);
    border-radius: 12px;
    padding: 4px 10px;
    border: 1.5px solid #163A32;
}}

/* 5. Kotak Gambar / QR Code Berlatar Putih Solid */
[data-testid="stImage"] {{
    background-color: #FFFFFF !important;
    border: 2px solid #163A32 !important;
    border-radius: 14px !important;
    padding: 10px !important;
    box-shadow: 4px 4px 0px rgba(22, 58, 50, 0.18) !important;
}}

/* 6. Tombol Bergaya Sketch Card */
div.stButton > button {{
    border: 2px solid #163A32 !important;
    border-radius: 12px !important;
    box-shadow: 4px 4px 0px #163A32 !important;
    font-weight: 700 !important;
    background-color: #FFFFFF !important;
    color: #163A32 !important;
    transition: all 0.15s ease-in-out !important;
}}

div.stButton > button:hover {{
    transform: translate(-2px, -2px) !important;
    box-shadow: 6px 6px 0px #163A32 !important;
}}

div.stButton > button:active {{
    transform: translate(2px, 2px) !important;
    box-shadow: 1px 1px 0px #163A32 !important;
}}

/* 7. Kotak Form & Metric Bergaya Kartu Sketsa */
[data-testid="stForm"], [data-testid="stMetric"] {{
    background-color: rgba(255, 255, 255, 0.95) !important;
    border: 2px solid #163A32 !important;
    border-radius: 14px !important;
    box-shadow: 4px 4px 0px rgba(22, 58, 50, 0.18) !important;
    padding: 14px !important;
}}

/* 8. Style Loading Maskot Linneaus */
.linneaus-loading-wrapper {{
    margin-top: 14px;
    margin-bottom: 18px;
    text-align: center;
}}

.linneaus-loading-mascot {{
    display: flex;
    justify-content: center;
    align-items: flex-end;
    margin-bottom: -12px;
    position: relative;
    z-index: 12 !important;
}}

.linneaus-loading-mascot img {{
    width: 175px;
    height: auto;
    object-fit: contain;
    filter: drop-shadow(0px 4px 4px rgba(0, 0, 0, 0.2));
}}

.linneaus-loading-box {{
    background: #FFFFFF;
    border: 2.5px solid #163A32;
    border-radius: 22px;
    box-shadow: 5px 5px 0px #163A32;
    padding: 18px 20px;
    color: #163A32;
    position: relative;
    z-index: 11 !important;
}}

.scan-progress-track {{
    width: 100%;
    max-width: 420px;
    height: 14px;
    background: #E8F0EE;
    border: 2px solid #163A32;
    border-radius: 999px;
    margin: 12px auto 4px auto;
    overflow: hidden;
}}

.scan-progress-fill {{
    height: 100%;
    background: linear-gradient(90deg, #0f4c81 0%, #137333 100%);
    border-radius: 999px;
    transition: width 0.35s ease;
}}

@keyframes pulseDots {{
    0%, 100% {{ opacity: 0.35; }}
    50% {{ opacity: 1; }}
}}

.loading-dots {{
    display: inline-block;
    animation: pulseDots 1.2s infinite ease-in-out;
}}

/* 9. Style GIF Maskot & Chat Box Awan Hasil Pemindaian */
.scan-cloud-wrapper {{
    margin-top: 12px;
    margin-bottom: 22px;
}}

.scan-mascot-top {{
    display: flex;
    justify-content: flex-end;
    align-items: flex-end;
    padding-right: 36px;
    margin-bottom: -18px;
    position: relative;
    z-index: 12 !important;
}}

.scan-mascot-top img {{
    width: 128px;
    height: auto;
    object-fit: contain;
    filter: drop-shadow(0px 4px 4px rgba(0, 0, 0, 0.2));
}}

.cloud-speech-box {{
    position: relative;
    background: #FFFFFF;
    border: 3px solid #163A32;
    border-radius: 38px 46px 40px 44px / 32px 36px 34px 38px;
    padding: 26px 26px 24px 26px;
    box-shadow:
        0 -8px 0 -2px #FFFFFF,
        0 -8px 0 1px #163A32,
        -10px 4px 0 -3px #FFFFFF,
        -10px 4px 0 0px #163A32,
        10px 4px 0 -3px #FFFFFF,
        10px 4px 0 0px #163A32,
        6px 10px 0px #163A32;
    color: #163A32;
    z-index: 11 !important;
}}

.cloud-speech-box::before {{
    content: "";
    position: absolute;
    top: -16px;
    right: 88px;
    width: 24px;
    height: 24px;
    background: #FFFFFF;
    border: 3px solid #163A32;
    border-radius: 50%;
    z-index: 11 !important;
}}

.cloud-speech-box::after {{
    content: "";
    position: absolute;
    top: -28px;
    right: 76px;
    width: 14px;
    height: 14px;
    background: #FFFFFF;
    border: 2.5px solid #163A32;
    border-radius: 50%;
    z-index: 11 !important;
}}

.cloud-section-card {{
    background: #FAF9F5;
    border: 1.8px solid #163A32;
    border-radius: 18px;
    padding: 14px 16px;
    margin-top: 14px;
}}

/* 10. Sidebar Petugas */
[data-testid="stSidebar"] {{
    background-color: rgba(242, 246, 244, 0.94) !important;
    backdrop-filter: blur(6px);
    border-right: 2px solid #163A32 !important;
    z-index: 15 !important;
}}
</style>
""", unsafe_allow_html=True)

# --- ENGINE JAVASCRIPT: ASET MELAYANG & PEMBERSIHAN BACKDROP SAAT PINDAH HALAMAN ---
components.html(f"""
<script>
(function() {{
    const parentWin = window.parent;
    const parentDoc = parentWin.document;
    const assetsInfo = {assets_json};
    const isLandingPage = {is_landing_js};
    const sideMarginOnly = {is_side_only_js};
    const isPetugasDashboard = {is_petugas_dashboard_js};
    const floatLayerZ = {float_layer_z_js};
    const instanceToken = Date.now() + "_" + Math.random();

    parentWin.__ecosmartActiveToken = instanceToken;
    parentWin.__ecosmartIsLanding = isLandingPage;
    parentWin.__ecosmartSideMarginOnly = sideMarginOnly;
    parentWin.__ecosmartIsPetugasDashboard = isPetugasDashboard;

    parentDoc.querySelectorAll('#ecosmart-free-float-layer').forEach(el => el.remove());
    parentDoc.querySelectorAll('#ecosmart-asset-popup').forEach(el => el.remove());
    parentDoc.querySelectorAll('#ecosmart-reveal-backdrop').forEach(el => el.remove());

    const layer = parentDoc.createElement('div');
    layer.id = 'ecosmart-free-float-layer';
    Object.assign(layer.style, {{
        position: 'fixed',
        top: '0',
        left: '0',
        width: 'calc(100vw - 14px)',
        height: '100vh',
        pointerEvents: 'none',
        zIndex: floatLayerZ,
        overflow: 'hidden'
    }});
    parentDoc.body.appendChild(layer);

    const popup = parentDoc.createElement('div');
    popup.id = 'ecosmart-asset-popup';
    Object.assign(popup.style, {{
        position: 'fixed',
        bottom: '24px',
        right: '28px',
        maxWidth: '340px',
        width: 'calc(100vw - 56px)',
        background: '#FFFFFF',
        border: '2.5px solid #163A32',
        borderRadius: '16px',
        boxShadow: '6px 6px 0px #163A32',
        padding: '16px 18px',
        zIndex: '1025',
        display: 'none',
        fontFamily: 'sans-serif',
        color: '#163A32',
        pointerEvents: 'auto'
    }});
    parentDoc.body.appendChild(popup);

    let popupTimer = null;

    function showAssetPopup(assetData) {{
        if (popupTimer) clearTimeout(popupTimer);
        const iconVisual = assetData.img
            ? `<img src="${{assetData.img}}" style="width: 34px; height: 34px; object-fit: contain;">`
            : `<span style="font-size: 22px;">${{assetData.fallback}}</span>`;

        popup.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; gap: 8px;">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <div style="background: ${{assetData.bg}}; border: 1.5px solid #163A32; border-radius: 50%; width: 46px; height: 46px; flex-shrink: 0; display: flex; align-items: center; justify-content: center;">
                        ${{iconVisual}}
                    </div>
                    <strong style="font-size: 15px; color: #0f4c81; line-height: 1.25;">${{assetData.title}}</strong>
                </div>
                <button id="close-ecosmart-popup" style="background: #fce8e6; color: #c5221f; border: 1.5px solid #163A32; border-radius: 8px; font-weight: bold; cursor: pointer; padding: 2px 8px; font-size: 13px;">✕</button>
            </div>
            <p style="margin: 0; font-size: 13.5px; line-height: 1.48; color: #243B35;">${{assetData.desc}}</p>
        `;
        popup.style.display = 'block';

        const closeBtn = parentDoc.getElementById('close-ecosmart-popup');
        if (closeBtn) {{
            closeBtn.onclick = (ev) => {{
                ev.stopPropagation();
                popup.style.display = 'none';
            }};
        }}

        popupTimer = setTimeout(() => {{
            popup.style.display = 'none';
        }}, 8500);
    }}

    function getStrictSideZones(sizePx) {{
        const winW = parentWin.innerWidth;
        const sidebarEl = parentDoc.querySelector('[data-testid="stSidebar"]');
        const sidebarW = (sidebarEl && sidebarEl.offsetWidth > 0 && parentWin.__ecosmartIsPetugasDashboard)
            ? sidebarEl.offsetWidth
            : 0;

        if (parentWin.__ecosmartIsPetugasDashboard) {{
            const leftZoneMin = 10;
            const leftZoneMax = Math.max(14, sidebarW - sizePx - 12);
            const rightZoneMax = winW - sizePx - 14;
            const rightZoneMin = Math.max(sidebarW + 40, rightZoneMax - 36);
            return {{
                left: {{ min: leftZoneMin, max: leftZoneMax, active: sidebarW > 120 }},
                right: {{ min: rightZoneMin, max: rightZoneMax, active: (winW - sidebarW) >= 420 }}
            }};
        }}

        const availW = winW - sidebarW;
        const centerSafeWidth = Math.min(720, availW * 0.65);

        const leftMin = sidebarW + 10;
        const leftMax = sidebarW + (availW - centerSafeWidth) / 2 - sizePx - 10;

        const rightMin = sidebarW + (availW + centerSafeWidth) / 2 + 10;
        const rightMax = winW - sizePx - 18;

        return {{
            left: {{ min: leftMin, max: leftMax, active: (leftMax - leftMin) >= 6 }},
            right: {{ min: rightMin, max: rightMax, active: (rightMax - rightMin) >= 6 }}
        }};
    }}

    const items = [];
    const totalCount = assetsInfo.length;

    function triggerAssetHit(item, asset, e) {{
        if (e) {{
            e.preventDefault();
            e.stopPropagation();
        }}
        const angle = Math.random() * Math.PI * 2;
        const boost = 6.5 + Math.random() * 3.0;
        item.vx = Math.cos(angle) * boost;
        item.vy = Math.sin(angle) * boost;
        item.vRot = (Math.random() - 0.5) * 12;

        item.el.style.opacity = '1';
        item.el.style.boxShadow = '6px 6px 0px #C5221F';
        setTimeout(() => {{
            item.el.style.opacity = '0.94';
            item.el.style.boxShadow = '3px 3px 0px rgba(22, 58, 50, 0.8)';
        }}, 300);

        showAssetPopup(asset);
    }}

    assetsInfo.forEach((asset, idx) => {{
        const el = parentDoc.createElement('div');
        el.title = 'Klik untuk informasi singkat';
        const isImageAsset = Boolean(asset.img);
        const sizePx = isImageAsset ? 50 : 42;
        const side = idx % 2 === 0 ? 'left' : 'right';

        Object.assign(el.style, {{
            position: 'absolute',
            background: '#FFFFFF',
            border: '2.2px solid #163A32',
            borderRadius: '50%',
            width: sizePx + 'px',
            height: sizePx + 'px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: '3px 3px 0px rgba(22, 58, 50, 0.8)',
            cursor: 'pointer',
            userSelect: 'none',
            pointerEvents: 'auto',
            opacity: '0.94',
            padding: isImageAsset ? '6px' : '0px',
            boxSizing: 'border-box',
            transition: 'box-shadow 0.12s ease, opacity 0.15s ease'
        }});

        if (isImageAsset) {{
            const imgTag = parentDoc.createElement('img');
            imgTag.src = asset.img;
            imgTag.draggable = false;
            Object.assign(imgTag.style, {{
                width: '100%',
                height: '100%',
                objectFit: 'contain',
                pointerEvents: 'none'
            }});
            el.appendChild(imgTag);
        }} else {{
            el.innerText = asset.fallback;
            el.style.fontSize = '20px';
        }}

        let x = Math.random() * (parentWin.innerWidth - 95) + 10;
        const slotIndex = Math.floor(idx / 2);
        const totalSlots = Math.ceil(totalCount / 2);
        const bandHeight = (parentWin.innerHeight - 120) / Math.max(1, totalSlots);
        let y = 45 + slotIndex * bandHeight + Math.random() * Math.max(15, bandHeight * 0.45);

        if (parentWin.__ecosmartSideMarginOnly) {{
            const zones = getStrictSideZones(sizePx);
            let targetZone = (side === 'left' && zones.left.active) ? zones.left : zones.right;
            if (!targetZone.active && zones.left.active) targetZone = zones.left;
            if (targetZone.active) {{
                x = targetZone.min + Math.random() * Math.max(2, targetZone.max - targetZone.min);
            }} else {{
                el.style.display = 'none';
            }}
        }}

        let vx = (Math.random() - 0.5) * 0.9;
        let vy = (idx % 4 < 2 ? 0.45 : -0.45) + (Math.random() - 0.5) * 0.3;
        if (Math.abs(vx) < 0.25) vx = vx >= 0 ? 0.35 : -0.35;

        let rot = (Math.random() - 0.5) * 28;
        let vRot = (Math.random() - 0.5) * 0.55;

        const itemObj = {{ el, asset, sizePx, side, x, y, vx, vy, rot, vRot }};

        function handleAssetClick(e) {{
            triggerAssetHit(itemObj, asset, e);
        }}

        el.addEventListener('pointerdown', handleAssetClick);
        el.addEventListener('click', handleAssetClick);

        layer.appendChild(el);
        items.push(itemObj);
    }});

    // Deteksi klik pada ikon melayang di layer paling belakang (z-index: 5) ketika area di atasnya tembus klik
    if (parentWin.__ecosmartFloatHitHandler) {{
        parentDoc.removeEventListener('click', parentWin.__ecosmartFloatHitHandler, false);
    }}
    parentWin.__ecosmartFloatHitHandler = function(e) {{
        if (!parentWin.__ecosmartIsLanding) return;
        if (e.target.closest('.hero-banner, .gif-perch-row, .landing-video-frame, #ecosmart-asset-popup, button')) return;
        for (let i = items.length - 1; i >= 0; i--) {{
            const it = items[i];
            if (it.el.style.display === 'none') continue;
            if (
                e.clientX >= it.x &&
                e.clientX <= it.x + it.sizePx &&
                e.clientY >= it.y &&
                e.clientY <= it.y + it.sizePx
            ) {{
                triggerAssetHit(it, it.asset, e);
                return;
            }}
        }}
    }};
    parentDoc.addEventListener('click', parentWin.__ecosmartFloatHitHandler, false);

    layer.addEventListener('wheel', (e) => {{
        const mainScroll = parentDoc.querySelector('[data-testid="stMain"]');
        if (mainScroll) {{
            mainScroll.scrollTop += e.deltaY;
        }}
    }}, {{ passive: true }});

    function animate() {{
        if (parentWin.__ecosmartActiveToken !== instanceToken) return;
        if (!parentDoc.getElementById('ecosmart-free-float-layer')) return;

        const maxH = parentWin.innerHeight - 10;

        for (let i = 0; i < items.length; i++) {{
            for (let j = i + 1; j < items.length; j++) {{
                const a = items[i];
                const b = items[j];
                const dx = b.x - a.x;
                const dy = b.y - a.y;
                const dist = Math.hypot(dx, dy);
                const minDist = (a.sizePx + b.sizePx) * 0.65;
                if (dist > 0 && dist < minDist) {{
                    const push = (minDist - dist) * 0.03;
                    const nx = dx / dist;
                    const ny = dy / dist;
                    a.x -= nx * push;
                    a.y -= ny * push;
                    b.x += nx * push;
                    b.y += ny * push;
                    a.vy = -a.vy;
                    b.vy = -b.vy;
                }}
            }}
        }}

        items.forEach(item => {{
            item.x += item.vx;
            item.y += item.vy;
            item.rot += item.vRot;

            const speed = Math.hypot(item.vx, item.vy);
            if (speed > 1.05) {{
                item.vx *= 0.95;
                item.vy *= 0.95;
                item.vRot *= 0.94;
            }}

            if (parentWin.__ecosmartSideMarginOnly) {{
                const zones = getStrictSideZones(item.sizePx);
                let z = item.side === 'left' ? zones.left : zones.right;
                if (!z.active) {{
                    z = zones.right.active ? zones.right : zones.left;
                }}

                if (!z.active) {{
                    item.el.style.display = 'none';
                    return;
                }} else {{
                    item.el.style.display = 'flex';
                }}

                if (item.x <= z.min) {{
                    item.x = z.min;
                    item.vx = Math.abs(item.vx);
                }}
                if (item.x >= z.max) {{
                    item.x = z.max;
                    item.vx = -Math.abs(item.vx);
                }}
            }} else {{
                item.el.style.display = 'flex';
                const maxW = parentWin.innerWidth - item.sizePx - 20;
                if (item.x <= 6) {{ item.x = 6; item.vx = Math.abs(item.vx); }}
                if (item.x >= maxW) {{ item.x = maxW; item.vx = -Math.abs(item.vx); }}
            }}

            const bottomLimit = maxH - item.sizePx;
            if (item.y <= 12) {{ item.y = 12; item.vy = Math.abs(item.vy); }}
            if (item.y >= bottomLimit) {{ item.y = bottomLimit; item.vy = -Math.abs(item.vy); }}

            item.el.style.transform = `translate(${{item.x}}px, ${{item.y}}px) rotate(${{item.rot}}deg)`;
        }});

        parentWin.requestAnimationFrame(animate);
    }}

    parentWin.requestAnimationFrame(animate);
}})();
</script>
""", height=0, width=0)

# --- AKUN PETUGAS ---
PETUGAS_USER = "Agus"
PETUGAS_PASS = "1234567890"

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "localhost"

# --- INISIALISASI DATABASE SMART MONITORING (sampah_warga.db) ---
def init_db_monitoring():
    conn = sqlite3.connect('sampah_warga.db', check_same_thread=False)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS warga (
                    id_rumah TEXT PRIMARY KEY,
                    nama_kk TEXT,
                    wilayah TEXT,
                    teredukasi INTEGER,
                    memilah INTEGER,
                    poin INTEGER
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS transaksi (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tanggal TEXT,
                    id_rumah TEXT,
                    jenis_sampah TEXT,
                    berat_kg REAL,
                    poin_didapat INTEGER
                )''')
    
    c.execute("SELECT COUNT(*) FROM warga")
    if c.fetchone()[0] == 0:
        sample_warga = [
            ("CJ-RW06-01", "Bpk. Ahmad", "RW 06", 1, 1, 1500),
            ("CJ-RW06-02", "Ibu Siti", "RW 06", 1, 1, 2200),
            ("CJ-RW09-01", "Bpk. Dedi", "RW 09", 1, 0, 500),
            ("CJ-RW09-02", "Ibu Rina", "RW 09", 0, 0, 0),
        ]
        c.executemany("INSERT INTO warga VALUES (?, ?, ?, ?, ?, ?)", sample_warga)
        conn.commit()
    return conn

# --- INISIALISASI DATABASE SMART VISION (smart_vision_sampah.db) ---
def init_db_vision():
    conn = sqlite3.connect("smart_vision_sampah.db", check_same_thread=False)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS log_scan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TEXT,
            nama_warga TEXT,
            objek_terdeteksi TEXT,
            kategori_pilah TEXT,
            confidence REAL,
            poin INTEGER
        )
    ''')
    conn.commit()
    return conn

conn_mon = init_db_monitoring()
conn_vis = init_db_vision()

@st.cache_resource
def load_cv_model():
    return MobileNetV2(weights="imagenet")

KATEGORI_MAP = {
    "organik": {
        "keywords": [
            "banana", "orange", "apple", "broccoli", "carrot", "cucumber",
            "mushroom", "leaf", "corn", "bread", "pizza", "food", "lemon",
            "pineapple", "cabbage", "potato", "tomato", "egg", "rice", "meat"
        ],
        "label": "Organik (Sisa Makanan / Sayur / Buah)",
        "poin": 15,
        "warna_bg": "#e6f4ea",
        "warna_teks": "#137333",
        "border": "#2e8b57",
        "bisa_dijadikan": [
            "🪱 <b>Pakan Maggot BSF (Black Soldier Fly):</b> Mengurai sampah dapur dalam 24 jam menjadi larva tinggi protein untuk pakan ternak/ikan.",
            "🌱 <b>Kasgot (Bekas Maggot) & Kompos Padat:</b> Pupuk organik kaya unsur hara untuk tanaman pekarangan atau ditukar di Eco-Bazaar.",
            "💧 <b>Pupuk Organik Cair (POC) & Eco-Enzyme:</b> Fermentasi kulit buah/sayur menjadi cairan penyubur tanaman dan pembersih alami."
        ],
        "langkah_rumah": "Tiriskan air atau kuah terlebih dahulu, pisahkan dari tusuk sate/karet/plastik pembungkus, lalu simpan di wadah tertutup (ember organik) sebelum disetor atau dimasukkan ke biopori/komposter.",
        "jangan_campur": "Jangan campurkan dengan plastik, tisu basah, puntung rokok, atau minyak jelantah berlebih karena dapat mematikan maggot dan merusak proses kompos."
    },
    "anorganik": {
        "keywords": [
            "bottle", "can", "carton", "cup", "packet", "bag", "box", "jar",
            "jug", "pitcher", "tub", "bucket", "paper", "cardboard", "book",
            "newspaper", "tin", "glass", "plastic"
        ],
        "label": "Anorganik Daur Ulang (Bernilai Ekonomi)",
        "poin": 20,
        "warna_bg": "#e8f0fe",
        "warna_teks": "#0f4c81",
        "border": "#0f4c81",
        "bisa_dijadikan": [
            "♻️ <b>Bijih Plastik & Serat Daur Ulang:</b> Botol PET dan gelas plastik dicacah menjadi bahan baku botol baru, tali rafia, atau dakron.",
            "📦 <b>Bubur Kertas (Pulp) & Karton Baru:</b> Kardus dan kertas kering diolah kembali menjadi kemasan kertas ramah lingkungan.",
            "🧱 <b>Eco-Brick & Kerajinan Tangan:</b> Kemasan plastik bersih dapat dipadatkan menjadi bata ramah lingkungan atau tas/dompet daur ulang.",
            "💰 <b>Tabungan Poin Bank Sampah:</b> Langsung dikonversi menjadi poin Digital Green Ledger untuk ditukar sembako/produk di Eco-Bazaar."
        ],
        "langkah_rumah": "Kosongkan isi kemasan, bilas singkat dari sisa makanan/minuman, keringkan, lalu pipihkan (remas botol/lipat kardus) agar hemat ruang simpan sebelum ditimbang petugas.",
        "jangan_campur": "Jangan menyetor botol berisi cairan, kardus berminyak (seperti bekas kotak pizza kotor), atau kertas berlapis plastik kotor."
    },
    "b3_elektronik": {
        "keywords": [
            "battery", "cellphone", "remote", "mouse", "keyboard", "bulb",
            "syringe", "pill", "medicine", "lighter", "spray", "canister"
        ],
        "label": "Limbah B3 / Elektronik (Penanganan Khusus)",
        "poin": 10,
        "warna_bg": "#fef7e0",
        "warna_teks": "#b06000",
        "border": "#f29900",
        "bisa_dijadikan": [
            "🔩 <b>Pemulihan Logam Mulia & Komponen (Urban Mining):</b> Komponen elektronik bekas diekstrak tembaga, aluminium, dan timahnya secara aman di fasilitas berizin.",
            "🛡️ <b>Netralisasi Bahan Berbahaya:</b> Baterai, lampu neon, dan kaleng aerosol diamankan agar merkuri dan logam beratnya tidak mencemari air tanah warga."
        ],
        "langkah_rumah": "Simpan terpisah di wadah kering dan tertutup rapat, jauhkan dari jangkauan anak-anak, dan serahkan khusus ke titik kumpul limbah B3 RW/Kelurahan.",
        "jangan_campur": "Dilarang keras dibakar, dibuang ke saluran air/sungai, atau dicampur ke tong sampah organik maupun anorganik biasa."
    }
}

def klasifikasi_sampah(img: Image.Image, model):
    img_resized = img.convert("RGB").resize((224, 224))
    arr = np.array(img_resized, dtype=np.float32)
    arr = np.expand_dims(arr, axis=0)
    arr = preprocess_input(arr)

    preds = model.predict(arr, verbose=0)
    decoded = decode_predictions(preds, top=3)[0]

    for _, label_en, score in decoded:
        label_clean = label_en.lower().replace("_", " ")
        for key, info in KATEGORI_MAP.items():
            if any(kw in label_clean for kw in info["keywords"]):
                return {
                    "objek": label_clean.title(),
                    "kategori": info["label"],
                    "confidence": round(float(score) * 100, 2),
                    "poin": info["poin"],
                    "warna_bg": info["warna_bg"],
                    "warna_teks": info["warna_teks"],
                    "border": info["border"],
                    "bisa_dijadikan": info["bisa_dijadikan"],
                    "langkah_rumah": info["langkah_rumah"],
                    "jangan_campur": info["jangan_campur"],
                    "status": "terpilah"
                }

    top_obj = decoded[0][1].replace("_", " ").title()
    top_conf = round(float(decoded[0][2]) * 100, 2)
    return {
        "objek": top_obj,
        "kategori": "Residu / Belum Terpilah",
        "confidence": top_conf,
        "poin": 0,
        "warna_bg": "#fce8e6",
        "warna_teks": "#c5221f",
        "border": "#c5221f",
        "bisa_dijadikan": [
            "⚠️ <b>Belum Bisa Diolah Langsung (0 Poin):</b> Objek terdeteksi sebagai sampah tercampur atau residu (seperti popok, tisu kotor, styrofoam, atau bungkus berlapis kotor).",
            "🔍 <b>Solusi Pemilahan Ulang:</b> Jika di dalamnya masih terdapat botol plastik, kardus, atau sisa makanan, pisahkan terlebih dahulu lalu pindai ulang tiap jenisnya."
        ],
        "langkah_rumah": "Bongkar kembali kantong sampah, pisahkan komponen organik dan anorganik bernilai jual, sedangkan sisa residu murni dikemas rapat untuk diangkut ke TPS.",
        "jangan_campur": "Menyetor sampah tercampur ke Bank Sampah akan mendapatkan 0 poin karena berisiko mengontaminasi sampah warga lain yang sudah terpilah.",
        "status": "residu"
    }

def generate_qr(data_text):
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(data_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f4c81", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

# ==============================================================================
# 0. HALAMAN PEMBUKA: FULL 1 LAYAR + TOMBOL FLYING UP TO MIDDLE SAAT DIKLIK
# ==============================================================================
if st.session_state.app_mode == "landing":
    st.markdown("""
<style>
[data-testid="stSidebar"] {display: none;}
[data-testid="collapsedControl"] {display: none;}
[data-testid="stHeader"] {display: none;}

/* Scrollbar kanan tetap aktif di stMain; wadah di dalamnya tembus klik ke aset melayang di layer paling belakang (z-index: 5) */
[data-testid="stMain"] {
    pointer-events: auto !important;
    overflow-y: scroll !important;
}

[data-testid="stAppViewBlockContainer"],
[data-testid="stMainBlockContainer"],
.block-container,
[data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"],
[data-testid="column"],
[data-testid="stElementContainer"],
[data-testid="stMarkdownContainer"] {
    pointer-events: none !important;
}

/* Hanya komponen interaktif & kartu utama yang menangkap klik */
.hero-banner,
.gif-perch-row img,
.landing-video-frame,
.landing-video-frame iframe,
div.stButton > button {
    pointer-events: auto !important;
}

.block-container {
    padding-top: 0.9rem !important;
    padding-bottom: 1.5rem !important;
    max-width: 1120px !important;
}

.gif-perch-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    padding: 0 34px;
    margin-bottom: -14px;
    position: relative;
    z-index: 25 !important;
}

.gif-perch-row img {
    width: 112px;
    height: auto;
    object-fit: contain;
    filter: drop-shadow(0px 4px 4px rgba(0, 0, 0, 0.22));
}

.hero-banner {
    background: linear-gradient(135deg, #0f4c81 0%, #137333 100%);
    padding: 18px 20px;
    border-radius: 16px;
    border: 2px solid #163A32;
    color: white;
    text-align: center;
    margin-bottom: 14px;
    box-shadow: 5px 5px 0px #163A32;
    position: relative;
    z-index: 20 !important;
}

.landing-video-frame {
    position: relative;
    z-index: 20 !important;
    width: 100%;
    height: calc(100vh - 235px);
    min-height: 300px;
    max-height: 470px;
    overflow: hidden;
    border-radius: 14px;
    border: 2px solid #163A32;
    box-shadow: 5px 5px 0px #163A32;
    background: #000000;
}

@keyframes flyUpToMiddle {
    0% {
        opacity: 0;
        transform: translate(-50%, calc(-50% + 95px)) scale(0.88);
    }
    100% {
        opacity: 1;
        transform: translate(-50%, -50%) scale(1);
    }
}

@keyframes fadeInBackdrop {
    0% { opacity: 0; }
    100% { opacity: 1; }
}

#ecosmart-reveal-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(16, 36, 30, 0.42);
    z-index: 990 !important;
    display: none;
    animation: fadeInBackdrop 0.3s ease-out forwards;
}

#ecosmart-reveal-backdrop.is-visible {
    display: block !important;
}

body:has(#ecosmart-reveal-backdrop.is-visible) [data-testid="stMain"] {
    z-index: 1005 !important;
}

div[data-testid="stHorizontalBlock"]:has(.st-key-open_vision_btn) {
    position: fixed !important;
    top: 50% !important;
    left: 50% !important;
    transform: translate(-50%, -50%) !important;
    z-index: 1010 !important;
    width: min(560px, 92vw) !important;
    background: #FAF9F5 !important;
    border: 3px solid #163A32 !important;
    border-radius: 22px !important;
    box-shadow: 8px 8px 0px #163A32 !important;
    padding: 28px 24px !important;
    opacity: 0;
    visibility: hidden;
    pointer-events: none !important;
}

div[data-testid="stHorizontalBlock"]:has(.st-key-open_vision_btn).is-visible {
    visibility: visible !important;
    pointer-events: auto !important;
    animation: flyUpToMiddle 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards !important;
}

div[data-testid="stHorizontalBlock"]:has(.st-key-open_vision_btn) div.stButton > button {
    height: 68px !important;
    font-size: 15px !important;
    white-space: normal !important;
    line-height: 1.3 !important;
    background-color: #C5221F !important;
    color: #FFFFFF !important;
    border: 2px solid #163A32 !important;
    pointer-events: auto !important;
    cursor: pointer !important;
}

div[data-testid="stHorizontalBlock"]:has(.st-key-open_vision_btn) div.stButton > button:hover {
    background-color: #A51B18 !important;
    color: #FFFFFF !important;
}
</style>
""", unsafe_allow_html=True)

    col_l, col_c, col_r = st.columns([1, 3.2, 1])
    with col_c:
        gifs_html = ""
        if gif_think_uri or gif_tea_uri:
            left_gif = f'<img src="{gif_think_uri}" alt="Miku Think">' if gif_think_uri else '<div></div>'
            right_gif = f'<img src="{gif_tea_uri}" alt="Miku Tea">' if gif_tea_uri else '<div></div>'
            gifs_html = f'<div class="gif-perch-row">{left_gif}{right_gif}</div>'

        logo_html = ""
        if logo_data_uri:
            logo_html = f'<img src="{logo_data_uri}" style="width: 58px; background: white; padding: 4px; border-radius: 9px; border: 2px solid #163A32; margin-bottom: 6px;">'

        banner_html = f"""
{gifs_html}
<div class="hero-banner">
{logo_html}
<h3 style="margin: 0; color: white; font-size: 21px;">Sistem Terpadu Pengelolaan Sampah Digital</h3>
<p style="margin: 4px 0 0 0; opacity: 0.92; font-size: 13.5px;">Computer Smart Vision & Smart Monitoring Sampah Warga • Universitas Bandung</p>
</div>
"""
        st.markdown(banner_html, unsafe_allow_html=True)

        st.markdown("""
<div class="landing-video-frame">
<iframe src="https://www.youtube.com/embed/eMxRoxwtg5M?autoplay=1&mute=1&rel=0" 
style="width: 100%; height: 100%; border: 0;" 
allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" 
allowfullscreen></iframe>
</div>
""", unsafe_allow_html=True)

    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("📷 Computer Smart Vision Sampah", use_container_width=True, key="open_vision_btn"):
            st.session_state.app_mode = "vision"
            st.rerun()
    with btn_col2:
        if st.button("📊 Smart Monitoring Sampah Warga", use_container_width=True, key="open_mon_btn"):
            st.session_state.app_mode = "monitoring"
            st.rerun()

    components.html("""
<script>
(function() {
    const parentWin = window.parent;
    const parentDoc = parentWin.document;

    parentDoc.querySelectorAll('#ecosmart-reveal-backdrop').forEach(el => el.remove());
    const backdrop = parentDoc.createElement('div');
    backdrop.id = 'ecosmart-reveal-backdrop';
    parentDoc.body.appendChild(backdrop);

    function getFloatingButtonsRow() {
        const visionWrap = parentDoc.querySelector('.st-key-open_vision_btn');
        if (!visionWrap) return null;
        return visionWrap.closest('[data-testid="stHorizontalBlock"]');
    }

    function showPopup() {
        const bg = parentDoc.getElementById('ecosmart-reveal-backdrop');
        const row = getFloatingButtonsRow();
        if (bg) bg.classList.add('is-visible');
        if (row) row.classList.add('is-visible');
    }

    function hidePopup() {
        const bg = parentDoc.getElementById('ecosmart-reveal-backdrop');
        const row = getFloatingButtonsRow();
        if (bg) bg.classList.remove('is-visible');
        if (row) row.classList.remove('is-visible');
    }

    hidePopup();

    backdrop.onclick = function(e) {
        e.stopPropagation();
        hidePopup();
    };

    if (parentWin.__ecosmartLandingClickHandler) {
        parentDoc.removeEventListener('click', parentWin.__ecosmartLandingClickHandler, true);
    }

    parentWin.__ecosmartLandingClickHandler = function(e) {
        if (!parentWin.__ecosmartIsLanding) return;

        // Jangan buka pop-up jika user mengklik area scrollbar kanan (16px paling kanan)
        if (e.clientX >= parentWin.innerWidth - 16) return;

        const row = getFloatingButtonsRow();
        const bg = parentDoc.getElementById('ecosmart-reveal-backdrop');
        if (!row || !bg) return;

        const isPopupOpen = row.classList.contains('is-visible');

        if (isPopupOpen) {
            if (
                e.target.closest('[data-testid="stHorizontalBlock"]:has(.st-key-open_vision_btn)') ||
                e.target.closest('#ecosmart-asset-popup')
            ) {
                return;
            }
            hidePopup();
            return;
        }

        // Jika klik mengenai ikon melayang di layer paling belakang, biarkan handler ikon memprosesnya
        if (e.target.closest('#ecosmart-free-float-layer')) {
            return;
        }

        if (
            e.target.closest('#ecosmart-asset-popup') ||
            e.target.closest('.hero-banner') ||
            e.target.closest('.gif-perch-row') ||
            e.target.closest('.landing-video-frame') ||
            e.target.closest('button')
        ) {
            return;
        }

        // Cek apakah ada ikon melayang di koordinat klik (untuk kasus lapisan atas tembus klik)
        const layerEl = parentDoc.getElementById('ecosmart-free-float-layer');
        if (layerEl) {
            const floatNodes = Array.from(layerEl.children);
            for (let i = floatNodes.length - 1; i >= 0; i--) {
                const node = floatNodes[i];
                if (node.style.display === 'none') continue;
                const rect = node.getBoundingClientRect();
                if (
                    e.clientX >= rect.left &&
                    e.clientX <= rect.right &&
                    e.clientY >= rect.top &&
                    e.clientY <= rect.bottom
                ) {
                    node.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
                    return;
                }
            }
        }

        showPopup();
    };

    parentDoc.addEventListener('click', parentWin.__ecosmartLandingClickHandler, true);
})();
</script>
""", height=0, width=0)

    st.stop()

# ==============================================================================
# 1. SISTEM COMPUTER SMART VISION SAMPAH (LOADING MASKOT MINIMAL 7 DETIK + CHAT BOX AWAN)
# ==============================================================================
if st.session_state.app_mode == "vision":
    st.markdown("""
<style>
[data-testid="stSidebar"] {display: none;}
[data-testid="collapsedControl"] {display: none;}
</style>
""", unsafe_allow_html=True)

    col_l, col_c, col_r = st.columns([1, 3, 1])
    with col_c:
        nav1, nav2 = st.columns(2)
        with nav1:
            if st.button("⬅️ Kembali ke Video Perkenalan", use_container_width=True):
                st.session_state.app_mode = "landing"
                st.rerun()
        with nav2:
            if st.button("📊 Pindah ke Smart Monitoring", use_container_width=True):
                st.session_state.app_mode = "monitoring"
                st.rerun()

        header_logo_html = f'<img src="{logo_data_uri}" style="width: 68px; background: white; padding: 5px; border-radius: 10px; border: 2px solid #163A32; flex-shrink: 0;">' if logo_data_uri else ""
        st.markdown(f"""
<div style="background: rgba(255, 255, 255, 0.92); border: 2px solid #163A32; border-radius: 16px; padding: 14px 18px; margin-bottom: 12px; box-shadow: 4px 4px 0px #163A32; display: flex; align-items: center; gap: 14px;">
{header_logo_html}
<div>
<h2 style="margin: 0; color: #163A32; font-size: 22px;">♻️ Smart Vision Pemilahan Sampah</h2>
<div style="font-size: 13px; color: #3A524B; margin-top: 2px;">Sistem Verifikasi Visual, Edukasi Daur Ulang & Poin Pemilahan Berbasis AI • Universitas Bandung</div>
</div>
</div>
""", unsafe_allow_html=True)

        model = load_cv_model()

        tab_scan, tab_riwayat, tab_gap = st.tabs(["📷 Pindai & Edukasi Sampah", "📊 Rekap & Poin", "💡 Inovasi & Gap Sistem"])

        with tab_scan:
            nama_warga = st.text_input(
                "Nama / ID Rumah Warga (Isi ID seperti CJ-RW06-01 agar poin otomatis masuk ke Monitoring):",
                placeholder="Contoh: CJ-RW06-01 atau Warga RW 06 - Budi"
            )
            
            metode = st.radio(
                "Sumber Gambar:",
                ["Kamera HP / Webcam", "Unggah Foto dari Galeri"],
                horizontal=True
            )

            gambar_input = None
            if metode == "Kamera HP / Webcam":
                gambar_input = st.camera_input("Arahkan kamera ke sampah yang sudah dipilah")
            else:
                gambar_input = st.file_uploader("Pilih foto sampah (JPG/PNG)", type=["jpg", "jpeg", "png"])

            if gambar_input is not None:
                img = Image.open(gambar_input)
                st.image(img, caption="Gambar yang dipindai", use_container_width=True)

                loading_placeholder = st.empty()
                loading_gif_html = ""
                if gif_loading_uri:
                    loading_gif_html = f'<div class="linneaus-loading-mascot"><img src="{gif_loading_uri}" alt="Linneaus Loading"></div>'

                def render_scan_loading(persen, pesan_tahap):
                    return f"""
<div class="linneaus-loading-wrapper">
{loading_gif_html}
<div class="linneaus-loading-box">
<div style="font-size: 17px; font-weight: 800; color: #0f4c81;">
🔍 Linneaus sedang memindai foto sampah<span class="loading-dots">...</span>
</div>
<div style="font-size: 13.5px; color: #243B35; margin-top: 6px; font-weight: 600;">
{pesan_tahap} ({persen}%)
</div>
<div class="scan-progress-track">
<div class="scan-progress-fill" style="width: {persen}%;"></div>
</div>
<div style="font-size: 12px; color: #526660; margin-top: 4px;">
Tunggu sebentar ya, sistem AI sedang memeriksa jenis dan manfaat daur ulangnya!
</div>
</div>
</div>
"""

                waktu_mulai = time.time()
                loading_placeholder.markdown(
                    render_scan_loading(20, "📸 Membaca gambar & mengenali bentuk objek sampah..."),
                    unsafe_allow_html=True
                )

                hasil = klasifikasi_sampah(img, model)

                MIN_SCAN_SECONDS = 7.0
                tahapan_edukatif = [
                    (35, "🔎 Memeriksa tekstur & warna permukaan sampah..."),
                    (52, "🧠 Mencocokkan dengan bank pengetahuan jenis sampah..."),
                    (70, "♻️ Mengecek apakah sampah termasuk Organik, Anorganik, atau B3..."),
                    (86, "💡 Menyusun ide pemanfaatan & potensi poin untuk kamu..."),
                    (100, "✨ Selesai memindai! Menyiapkan catatan hasil...")
                ]

                for pct, teks_tahap in tahapan_edukatif:
                    loading_placeholder.markdown(
                        render_scan_loading(pct, teks_tahap),
                        unsafe_allow_html=True
                    )
                    sisa_waktu = MIN_SCAN_SECONDS - (time.time() - waktu_mulai)
                    if sisa_waktu > 0:
                        time.sleep(max(0.45, sisa_waktu / len(tahapan_edukatif)))

                sisa_akhir = MIN_SCAN_SECONDS - (time.time() - waktu_mulai)
                if sisa_akhir > 0:
                    time.sleep(sisa_akhir)

                loading_placeholder.empty()

                st.subheader("🔍 Hasil Analisis & Catatan Pemilahan")

                list_olahan_html = "".join([
                    f"<li style='margin-bottom: 6px; line-height: 1.45;'>{item}</li>"
                    for item in hasil["bisa_dijadikan"]
                ])

                mascot_top_html = ""
                if gif_noted_uri:
                    mascot_top_html = f'<div class="scan-mascot-top"><img src="{gif_noted_uri}" alt="Miku Noted"></div>'

                cloud_result_html = f"""
<div class="scan-cloud-wrapper">
{mascot_top_html}
<div class="cloud-speech-box">
<div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; background: {hasil['warna_bg']}; border: 2px solid #163A32; border-left: 8px solid {hasil['border']}; border-radius: 20px; padding: 14px 18px;">
<div>
<div style="font-size: 12px; font-weight: 800; letter-spacing: 0.5px; color: {hasil['warna_teks']};">
📝 CATATAN AI: {hasil['objek'].upper()} (AKURASI {hasil['confidence']}%)
</div>
<div style="font-size: 20px; font-weight: 800; color: {hasil['warna_teks']}; margin-top: 3px;">
{hasil['kategori']}
</div>
</div>
<div style="background: #FFFFFF; border: 2px solid #163A32; border-radius: 14px; padding: 8px 14px; text-align: center; box-shadow: 3px 3px 0px #163A32;">
<div style="font-size: 11px; font-weight: 700; color: #526660;">POTENSI POIN</div>
<div style="font-size: 20px; font-weight: 900; color: #137333;">+{hasil['poin']} Poin</div>
</div>
</div>
<div class="cloud-section-card">
<div style="font-size: 15px; font-weight: 800; color: #0f4c81; margin-bottom: 8px;">
💡 Sampah Ini Bisa Dijadikan Apa?
</div>
<ul style="margin: 0; padding-left: 20px; font-size: 14px; color: #1F332E;">
{list_olahan_html}
</ul>
</div>
<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 10px; margin-top: 12px;">
<div style="background: #E8F4F8; border: 1.8px solid #163A32; border-radius: 16px; padding: 12px 14px; font-size: 13.5px; line-height: 1.45; color: #163A32;">
<strong style="color: #0f4c81;">🏠 Langkah di Rumah:</strong><br>{hasil['langkah_rumah']}
</div>
<div style="background: #FEF7E0; border: 1.8px solid #163A32; border-radius: 16px; padding: 12px 14px; font-size: 13.5px; line-height: 1.45; color: #163A32;">
<strong style="color: #b06000;">⚠️ Hindari:</strong><br>{hasil['jangan_campur']}
</div>
</div>
</div>
</div>
"""
                st.markdown(cloud_result_html, unsafe_allow_html=True)

                if st.button("💾 Simpan ke Buku Poin Warga", type="primary", use_container_width=True):
                    if not nama_warga.strip():
                        st.error("Masukkan Nama / ID Warga terlebih dahulu sebelum menyimpan.")
                    else:
                        waktu_skrg = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        c_vis = conn_vis.cursor()
                        c_vis.execute(
                            "INSERT INTO log_scan (waktu, nama_warga, objek_terdeteksi, kategori_pilah, confidence, poin) VALUES (?, ?, ?, ?, ?, ?)",
                            (waktu_skrg, nama_warga.strip(), hasil["objek"], hasil["kategori"], hasil["confidence"], hasil["poin"])
                        )
                        conn_vis.commit()

                        c_mon = conn_mon.cursor()
                        c_mon.execute("SELECT id_rumah, nama_kk FROM warga WHERE LOWER(id_rumah) = LOWER(?)", (nama_warga.strip(),))
                        match_warga = c_mon.fetchone()
                        if match_warga and hasil["poin"] > 0:
                            c_mon.execute(
                                "UPDATE warga SET poin = poin + ?, memilah = 1 WHERE id_rumah = ?",
                                (hasil["poin"], match_warga[0])
                            )
                            conn_mon.commit()
                            st.toast("Poin juga tersinkron ke Smart Monitoring!", icon="🔄")
                            st.success(f"Poin (+{hasil['poin']}) tercatat di Smart Vision dan otomatis ditambahkan ke saldo **{match_warga[1]} ({match_warga[0]})** di Smart Monitoring!")
                        else:
                            st.toast("Data berhasil disimpan ke sistem!", icon="✅")
                            st.success(f"Poin untuk **{nama_warga}** berhasil dicatat!")

        with tab_riwayat:
            st.subheader("Log Pemindaian & Klasemen Poin")
            df = pd.read_sql_query("SELECT * FROM log_scan ORDER BY id DESC", conn_vis)

            if df.empty:
                st.info("Belum ada data pemindaian. Silakan pindai sampah pada tab pertama.")
            else:
                rekap = df.groupby("nama_warga", as_index=False)["poin"].sum().sort_values(by="poin", ascending=False)
                st.write("**Peringkat Keaktifan Pemilahan:**")
                st.dataframe(rekap, use_container_width=True, hide_index=True)

                st.divider()
                st.write("**Riwayat Deteksi Terbaru:**")
                st.dataframe(df[["waktu", "nama_warga", "objek_terdeteksi", "kategori_pilah", "poin"]], use_container_width=True, hide_index=True)

        with tab_gap:
            st.subheader("Keunggulan & Gap Inovasi")
            st.markdown("""
1. **Edukasi Sirkular Berbasis Visual (Bukan Sekadar Label):** Warga tidak hanya diberi tahu kategori sampah, tetapi langsung mendapat panduan produk turunan nyata (maggot BSF, kasgot, POC, eco-brick, dan penukaran poin Eco-Bazaar).
2. **Verifikasi Berbasis Insentif (Audit Visual):** Mencegah kecurangan atau kesalahan pemilahan karena setiap setoran divalidasi oleh model *Computer Vision* sebelum poin diberikan.
3. **Ekosistem Terhubung dengan Digital Green Ledger:** Poin hasil pemindaian visual dapat langsung disinkronkan dengan ID stiker QR rumah pada sistem Smart Monitoring.
            """)
    st.stop()

# ==============================================================================
# 2. SISTEM SMART MONITORING SAMPAH WARGA
# ==============================================================================
if st.session_state.app_mode == "monitoring":
    if st.session_state.role is None:
        st.markdown("""
<style>
[data-testid="stSidebar"] {display: none;}
[data-testid="collapsedControl"] {display: none;}
</style>
""", unsafe_allow_html=True)

        col_kiri, col_tengah, col_kanan = st.columns([1, 2, 1])
        with col_tengah:
            nav_m1, nav_m2 = st.columns(2)
            with nav_m1:
                if st.button("⬅️ Video Perkenalan", use_container_width=True):
                    st.query_params.clear()
                    st.session_state.app_mode = "landing"
                    st.rerun()
            with nav_m2:
                if st.button("📷 Computer Smart Vision", use_container_width=True):
                    st.query_params.clear()
                    st.session_state.app_mode = "vision"
                    st.rerun()

            login_logo_html = f'<img src="{logo_data_uri}" style="width: 82px; margin-bottom: 8px;">' if logo_data_uri else ""
            st.markdown(f"""
<div style="background: rgba(255, 255, 255, 0.92); border: 2px solid #163A32; border-radius: 16px; padding: 16px; margin: 10px 0 12px 0; text-align: center; box-shadow: 4px 4px 0px #163A32;">
{login_logo_html}
<h3 style="margin: 0 0 4px 0; color: #163A32;">Smart Monitoring Sampah Warga</h3>
<p style="margin: 0; color: #3A524B; font-size: 13.5px;">Digital Green Ledger • Universitas Bandung</p>
</div>
""", unsafe_allow_html=True)

            if scanned_id:
                st.info(f"📷 Kode Stiker QR Terdeteksi: **{scanned_id}**")

            tab_warga, tab_petugas = st.tabs(["🏠 Masuk sebagai Warga", "👷 Masuk sebagai Petugas"])

            with tab_warga:
                with st.form("login_warga_form"):
                    st.write("Masukkan **ID Rumah** atau **Nama Kepala Keluarga** untuk melihat poin dan status edukasi:")
                    default_warga_input = scanned_id if scanned_id else ""
                    user_warga = st.text_input(
                        "Username Warga (ID Rumah / Nama KK):",
                        value=default_warga_input,
                        placeholder="Contoh: CJ-RW06-01 atau Bpk. Ahmad"
                    )
                    if st.form_submit_button("Masuk sebagai Warga", use_container_width=True):
                        keyword = user_warga.strip()
                        if not keyword:
                            st.warning("Harap masukkan username (ID Rumah atau Nama KK).")
                        else:
                            df_cari = pd.read_sql_query(
                                "SELECT * FROM warga WHERE LOWER(id_rumah) = LOWER(?) OR LOWER(nama_kk) LIKE LOWER(?)",
                                conn_mon,
                                params=(keyword, f"%{keyword}%")
                            )
                            if df_cari.empty:
                                st.error("Data warga tidak ditemukan. Periksa kembali ID Rumah atau Nama KK.")
                            else:
                                st.session_state.role = "warga"
                                st.session_state.warga_id = df_cari.iloc[0]["id_rumah"]
                                st.rerun()

            with tab_petugas:
                with st.form("login_petugas_form"):
                    st.write("Khusus petugas lapangan & pengelola:")
                    user_ptg = st.text_input("Username Petugas:", placeholder="Contoh: Agus")
                    pass_ptg = st.text_input("Password:", type="password", placeholder="Masukkan password petugas")
                    if st.form_submit_button("Masuk ke Dashboard Petugas", use_container_width=True):
                        if user_ptg.strip() == PETUGAS_USER and pass_ptg == PETUGAS_PASS:
                            st.session_state.role = "petugas"
                            st.session_state.petugas_name = user_ptg.strip()
                            st.rerun()
                        else:
                            st.error("Username atau password petugas salah!")
        st.stop()

    if st.session_state.role == "warga":
        st.markdown("""
<style>
[data-testid="stSidebar"] {display: none;}
[data-testid="collapsedControl"] {display: none;}
</style>
""", unsafe_allow_html=True)

        df_warga = pd.read_sql_query("SELECT * FROM warga WHERE id_rumah = ?", conn_mon, params=(st.session_state.warga_id,))
        if df_warga.empty:
            st.error("Data rumah tidak ditemukan.")
        else:
            data_rumah = df_warga.iloc[0]
            status_teks = "✅ SUDAH TER-EDUKASI" if data_rumah['teredukasi'] else "❌ BELUM TER-EDUKASI"
            warna_box = "#e6f4ea" if data_rumah['teredukasi'] else "#fce8e6"
            warna_teks = "#137333" if data_rumah['teredukasi'] else "#c5221f"

            logo_card_html = ""
            if logo_data_uri:
                logo_card_html = f'<div style="background-color: white; padding: 6px 8px; border-radius: 10px; border: 2px solid #163A32; display: flex; align-items: center; justify-content: center; flex-shrink: 0;"><img src="{logo_data_uri}" style="width: 54px; height: auto;"></div>'

            kartu_html = f"""
<div style="position: relative; z-index: 10; max-width: 480px; margin: 10px auto; padding: 24px; border-radius: 16px; border: 2px solid #163A32; background-color: #0f4c81; color: white; font-family: sans-serif; box-shadow: 6px 6px 0px #163A32;">
<div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 18px;">
<div>
<div style="font-size: 12px; opacity: 0.85; letter-spacing: 1px;">KARTU DIGITAL SAMPAH TUNTAS</div>
<h2 style="margin: 4px 0 2px 0; color: white; font-size: 22px;">Keluarga {data_rumah['nama_kk']}</h2>
<div style="font-size: 13px; opacity: 0.9;">ID: {data_rumah['id_rumah']} • {data_rumah['wilayah']}</div>
</div>
{logo_card_html}
</div>
<div style="background-color: rgba(255,255,255,0.12); padding: 16px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.25); margin-bottom: 14px;">
<div style="font-size: 13px; opacity: 0.9;">Saldo Poin Saat Ini</div>
<div style="font-size: 34px; font-weight: bold; margin-top: 4px;">{data_rumah['poin']:,} Poin</div>
</div>
<div style="background-color: {warna_box}; color: {warna_teks}; padding: 14px; border-radius: 12px; border: 2px solid #163A32; text-align: center; font-weight: bold; font-size: 16px;">
{status_teks}
</div>
</div>
"""
            st.markdown(kartu_html, unsafe_allow_html=True)

            col_b1, col_b2, col_b3 = st.columns([1, 2, 1])
            with col_b2:
                if st.button("🚪 Keluar / Ganti Akun", use_container_width=True):
                    st.session_state.role = None
                    st.session_state.warga_id = None
                    st.rerun()
        st.stop()

    if logo_data_uri:
        st.sidebar.markdown(
            f'<div style="text-align: center; padding: 8px 0 12px 0;"><img src="{logo_data_uri}" style="width: 110px;"></div>',
            unsafe_allow_html=True
        )

    st.sidebar.success(f"👷 Petugas Aktif: **{st.session_state.petugas_name}**")
    if st.sidebar.button("🚪 Logout Petugas", use_container_width=True):
        st.session_state.role = None
        st.session_state.petugas_name = None
        st.rerun()
    if st.sidebar.button("📷 Buka Smart Vision AI", use_container_width=True):
        st.query_params.clear()
        st.session_state.app_mode = "vision"
        st.rerun()
    if st.sidebar.button("🏠 Beranda Utama (Video)", use_container_width=True):
        st.query_params.clear()
        st.session_state.role = None
        st.session_state.petugas_name = None
        st.session_state.app_mode = "landing"
        st.rerun()

    st.sidebar.divider()
    default_url = "https://ecosmart-ub.streamlit.app"
    st.sidebar.markdown("### ⚙️ Pengaturan Link QR")
    base_url = st.sidebar.text_input(
        "Alamat Server (Otomatis Terdeteksi):",
        value=default_url,
        help="URL aplikasi online EcoSmart Cijaura."
    )

    menu_options = [
        "📝 Mode Petugas (Input Setoran)",
        "📊 Dashboard Pengelola (Analitik Lomba)",
        "📱 Generator QR Stiker Rumah"
    ]
    menu = st.sidebar.radio("Pilih Menu:", menu_options, index=0)

    mon_logo_html = f'<img src="{logo_data_uri}" style="width: 72px; background: white; padding: 5px; border-radius: 10px; border: 2px solid #163A32; flex-shrink: 0;">' if logo_data_uri else ""
    st.markdown(f"""
<div style="background: rgba(255, 255, 255, 0.92); border: 2px solid #163A32; border-radius: 16px; padding: 14px 18px; margin-bottom: 14px; box-shadow: 4px 4px 0px #163A32; display: flex; align-items: center; gap: 14px;">
{mon_logo_html}
<div>
<h2 style="margin: 0; color: #163A32; font-size: 23px;">♻️ Smart Monitoring Sampah Warga (Digital Green Ledger)</h2>
<div style="font-size: 13.5px; color: #3A524B; margin-top: 2px;">Sistem Pemantauan Pemilahan Sampah Berbasis QR Code & Web Terintegrasi • Universitas Bandung</div>
</div>
</div>
""", unsafe_allow_html=True)

    if "Mode Petugas" in menu:
        st.subheader("📝 Input Penimbangan & Manajemen Data Warga (HP Petugas)")
        
        tab1, tab2, tab3 = st.tabs(["Input Setoran Sampah", "Daftarkan Rumah Baru", "Edit / Hapus Data Warga"])
        
        with tab1:
            df_warga = pd.read_sql_query("SELECT id_rumah, nama_kk FROM warga", conn_mon)
            if df_warga.empty:
                st.warning("Belum ada data rumah warga.")
            else:
                list_id_warga = df_warga["id_rumah"].tolist()
                default_target_idx = list_id_warga.index(scanned_id) if (scanned_id and scanned_id in list_id_warga) else 0

                with st.form("form_setor"):
                    target = st.selectbox(
                        "ID Rumah Warga:",
                        df_warga["id_rumah"] + " - " + df_warga["nama_kk"],
                        index=default_target_idx
                    )
                    jenis = st.selectbox(
                        "Jenis Sampah:",
                        [
                            "Organik (Sisa Makanan/Daun)",
                            "Anorganik (Plastik/Kardus/Botol)",
                            "Belum Terpilah (Campur)"
                        ]
                    )
                    berat = st.number_input("Berat Sampah (Kg):", min_value=0.1, max_value=100.0, step=0.1)
                    status_edukasi = st.checkbox("Warga Sudah Ter-edukasi", value=True)
                    status_pilah = st.checkbox("Sampah Sudah Terpilah dari Rumah", value=True)
                    
                    if st.form_submit_button("Simpan Data"):
                        id_rmh = target.split(" - ")[0]
                        
                        if "Belum Terpilah" in jenis:
                            rate = 0
                            pilah_final = 0
                        elif "Organik" in jenis:
                            rate = 500
                            pilah_final = int(status_pilah)
                        else:
                            rate = 1000
                            pilah_final = int(status_pilah)
                            
                        poin_baru = int(berat * rate)
                        tgl = datetime.now().strftime("%Y-%m-%d %H:%M")
                        
                        c = conn_mon.cursor()
                        c.execute(
                            "INSERT INTO transaksi (tanggal, id_rumah, jenis_sampah, berat_kg, poin_didapat) VALUES (?, ?, ?, ?, ?)",
                            (tgl, id_rmh, jenis, berat, poin_baru)
                        )
                        c.execute(
                            "UPDATE warga SET poin = poin + ?, teredukasi = ?, memilah = ? WHERE id_rumah = ?",
                            (poin_baru, int(status_edukasi), pilah_final, id_rmh)
                        )
                        conn_mon.commit()
                        
                        if poin_baru == 0:
                            st.warning(f"Tercatat {berat} kg **{jenis}** untuk {id_rmh}. Poin ditambahkan: **0 Poin**.")
                        else:
                            st.success(f"Berhasil! {berat} kg **{jenis}** tercatat untuk {id_rmh}. (+{poin_baru} Poin)")

        with tab2:
            with st.form("form_warga_baru"):
                new_id = st.text_input("Kode Stiker QR Baru (contoh: CJ-RW06-03):")
                new_nama = st.text_input("Nama Kepala Keluarga:")
                new_rw = st.selectbox("Wilayah:", ["RW 06", "RW 09", "RW Lainnya"])
                if st.form_submit_button("Generate Stiker QR & Simpan"):
                    if new_id and new_nama:
                        clean_id = new_id.strip()
                        try:
                            c = conn_mon.cursor()
                            c.execute("INSERT INTO warga VALUES (?, ?, ?, 1, 0, 0)", (clean_id, new_nama.strip(), new_rw))
                            conn_mon.commit()
                            qr_link_baru = f"{base_url.rstrip('/')}/?id={clean_id}"
                            st.success(f"Rumah {clean_id} berhasil didaftarkan!")
                            st.image(generate_qr(qr_link_baru), caption=f"Scan QR ini untuk {new_nama} ({qr_link_baru})")
                        except sqlite3.IntegrityError:
                            st.error("Kode Stiker QR sudah terdaftar!")
                    else:
                        st.warning("Harap isi Kode Stiker QR dan Nama Kepala Keluarga.")

        with tab3:
            df_edit = pd.read_sql_query("SELECT * FROM warga", conn_mon)
            if df_edit.empty:
                st.info("Tidak ada data warga untuk diedit atau dihapus.")
            else:
                pilih_edit = st.selectbox(
                    "Pilih Data Warga yang Akan Diedit / Dihapus:",
                    df_edit["id_rumah"] + " - " + df_edit["nama_kk"],
                    key="select_edit_warga"
                )
                id_edit = pilih_edit.split(" - ")[0]
                row_edit = df_edit[df_edit["id_rumah"] == id_edit].iloc[0]

                st.markdown(f"#### Edit Profil: `{id_edit}`")
                with st.form("form_edit_warga"):
                    edit_nama = st.text_input("Nama Kepala Keluarga:", value=row_edit["nama_kk"])
                    opsi_rw = ["RW 06", "RW 09", "RW Lainnya"]
                    idx_rw = opsi_rw.index(row_edit["wilayah"]) if row_edit["wilayah"] in opsi_rw else 2
                    edit_rw = st.selectbox("Wilayah:", opsi_rw, index=idx_rw)
                    
                    col_e1, col_e2, col_e3 = st.columns(3)
                    with col_e1:
                        edit_poin = st.number_input("Koreksi Saldo Poin:", min_value=0, value=int(row_edit["poin"]), step=100)
                    with col_e2:
                        edit_edukasi = st.checkbox("Sudah Ter-edukasi", value=bool(row_edit["teredukasi"]))
                    with col_e3:
                        edit_pilah = st.checkbox("Aktif Memilah", value=bool(row_edit["memilah"]))

                    if st.form_submit_button("💾 Simpan Perubahan"):
                        c = conn_mon.cursor()
                        c.execute("""UPDATE warga 
                                     SET nama_kk = ?, wilayah = ?, poin = ?, teredukasi = ?, memilah = ? 
                                     WHERE id_rumah = ?""",
                                  (edit_nama.strip(), edit_rw, edit_poin, int(edit_edukasi), int(edit_pilah), id_edit))
                        conn_mon.commit()
                        st.success(f"Data warga {id_edit} berhasil diperbarui!")
                        st.rerun()

                st.divider()
                st.markdown("#### 🗑️ Hapus Data Warga")
                st.warning(f"Menghapus **{id_edit} ({row_edit['nama_kk']})** akan menghapus permanen profil rumah beserta seluruh riwayat setoran sampahnya.")
                konfirmasi_hapus = st.checkbox(f"Saya yakin ingin menghapus data {id_edit}", key="confirm_del")
                if st.button("Hapus Permanen Data Warga", type="primary", disabled=not konfirmasi_hapus):
                    c = conn_mon.cursor()
                    c.execute("DELETE FROM transaksi WHERE id_rumah = ?", (id_edit,))
                    c.execute("DELETE FROM warga WHERE id_rumah = ?", (id_edit,))
                    conn_mon.commit()
                    st.success(f"Data warga {id_edit} berhasil dihapus.")
                    st.rerun()

    elif "Dashboard Pengelola" in menu:
        st.subheader("📊 Dashboard Evaluasi Kinerja Pemilahan Sampah")
        
        df_warga = pd.read_sql_query("SELECT * FROM warga", conn_mon)
        df_tx = pd.read_sql_query("SELECT * FROM transaksi", conn_mon)
        
        total_rumah = len(df_warga)
        persen_pilah = (df_warga['memilah'].sum() / total_rumah * 100) if total_rumah > 0 else 0
        total_kg = df_tx['berat_kg'].sum() if not df_tx.empty else 0
        total_poin = df_warga['poin'].sum()
        
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Rumah Terdata", f"{total_rumah} KK")
        k2.metric("Tingkat Kepatuhan Pilah", f"{persen_pilah:.1f}%")
        k3.metric("Total Sampah Terkelola", f"{total_kg:.1f} Kg")
        k4.metric("Total Poin Eco-Bazaar", f"{total_poin:,}")
        
        st.divider()
        col_a, col_b = st.columns(2)
        
        with col_a:
            st.markdown("""<div style="background: rgba(255,255,255,0.92); border: 2px solid #163A32; border-radius: 12px; padding: 10px 14px; margin-bottom: 8px;"><strong>Kepatuhan Pemilahan per Wilayah (RW)</strong></div>""", unsafe_allow_html=True)
            if not df_warga.empty:
                rekap_rw = df_warga.groupby("wilayah")[["teredukasi", "memilah"]].sum()
                st.bar_chart(rekap_rw)
            else:
                st.write("Belum ada data untuk ditampilkan.")
            
        with col_b:
            st.markdown("""<div style="background: rgba(255,255,255,0.92); border: 2px solid #163A32; border-radius: 12px; padding: 10px 14px; margin-bottom: 8px;"><strong>Data Master Warga & Saldo Poin</strong></div>""", unsafe_allow_html=True)
            st.dataframe(df_warga, use_container_width=True)

    elif "Generator QR" in menu:
        st.subheader("📱 Generator & Pratinjau QR Stiker Rumah")
        st.info("Scan QR Code di bawah menggunakan kamera HP. Warga dan Petugas akan diarahkan ke halaman login sesuai perannya.")
        
        df_warga = pd.read_sql_query("SELECT * FROM warga", conn_mon)
        if df_warga.empty:
            st.warning("Belum ada data warga terdaftar.")
        else:
            pilihan_id = st.selectbox(
                "ID Stiker Rumah:",
                df_warga["id_rumah"] + " - " + df_warga["nama_kk"]
            )
            id_terpilih = pilihan_id.split(" - ")[0]
            data_rumah = df_warga[df_warga["id_rumah"] == id_terpilih].iloc[0]
            
            qr_link = f"{base_url.rstrip('/')}/?id={id_terpilih}"
            
            col1, col2 = st.columns([1, 2])
            with col1:
                st.image(generate_qr(qr_link), caption=f"Scan QR: {id_terpilih}")
                st.caption(f"Link tertanam: `{qr_link}`")
            with col2:
                st.markdown(f"""
<div style="background: rgba(255, 255, 255, 0.94); border: 2px solid #163A32; border-radius: 14px; padding: 16px; margin-bottom: 12px; box-shadow: 4px 4px 0px #163A32;">
<h3 style="margin: 0; color: #163A32;">Profil Stiker: {data_rumah['nama_kk']} ({data_rumah['wilayah']})</h3>
</div>
""", unsafe_allow_html=True)
                c1, c2 = st.columns(2)
                c1.metric("Saldo Poin", f"{data_rumah['poin']:,} Poin")
                c2.metric("Status Edukasi", "✅ Sudah Ter-edukasi" if data_rumah['teredukasi'] else "❌ Belum Ter-edukasi")
                st.markdown(f"[🔗 Uji Tampilan Scan di Tab Baru]({qr_link})")