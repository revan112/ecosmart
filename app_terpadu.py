import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import pandas as pd
from datetime import datetime
import base64
import hashlib
import os
import io
import json
import time
import random
import re
import urllib.parse
from collections import deque
from PIL import Image, ImageSequence
import numpy as np

# ==========================================
# 1. KONFIGURASI HALAMAN & TEMA BIRU-HIJAU
# ==========================================
st.set_page_config(
    page_title="SIGHT - Edukasi & Monitoring Sampah",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed"
)

APP_BASE_URL = "https://ecosmart-ub.streamlit.app"
DB_WARGA = "sampah_warga.db"
DB_VISION = "smart_vision_sampah.db"

LOGO_TIM_NAMES = [
    "logo tim.jpg", "logo tim", "logo_tim.jpg", "logo_tim.png", "logo_tim"
]

BG_AWAL_NAMES = [
    "BG AWAL.jpg", "BG AWAL", "bg awal.jpg", "bg awal", "bg_awal.jpg", "bg_awal"
]

BG_FITUR_NAMES = [
    "BG fitur.jpg", "BG fitur", "bg fitur.jpg", "bg fitur", "bg_fitur.jpg", "bg_fitur"
]

BG_CAMERA_NAMES = [
    "BG camera.jpg", "BG camera", "bg camera.jpg", "bg camera", "bg_camera.jpg", "bg_camera.png", "bg_camera"
]

INTRO_VIDEO_NAMES = [
    "To SIGHT TEAM.mp4", "To SIGHT TEAM", "to sight team.mp4", "to_sight_team.mp4"
]

CAM_FRAME_NAMES = [
    "24.png", "24.jpg", "24.jpeg", "24.webp", "24"
]

MENU_BANNER_NAMES = [
    "12.png", "12.jpg", "12.jpeg", "12.webp", "12"
]

BTN_VISION_NAMES = ["14.png", "14.jpg", "14.jpeg", "14.webp", "14"]
BTN_MONITOR_NAMES = ["15.png", "15.jpg", "15.jpeg", "15.webp", "15"]
BTN_GAME_NAMES = ["16.png", "16.jpg", "16.jpeg", "16.webp", "16"]
NAV_ASSET_NAMES = ["19.png", "19.jpg", "19.jpeg", "19.webp", "19"]
GAME_NAV_ASSET_NAMES = ["21.png", "21.jpg", "21.jpeg", "21.webp", "21"]

BOX_HUD_NAMES = [
    "BOX 1.png", "BOX 1", "box 1.png", "box 1", "box_1.png", "box_1"
]

START_BOX_NAMES = [
    "7.png", "7"
]

def format_username(raw_u):
    """Merapikan username ala Instagram: huruf kecil, tanpa spasi, diawali '@'."""
    if not raw_u:
        return ""
    bersih = str(raw_u).strip().lower().replace(" ", "")
    bersih = bersih.lstrip("@")
    return f"@{bersih}" if bersih else ""

def hash_password(raw_pw):
    """Menghasilkan hash SHA-256 untuk password warga."""
    if not raw_pw:
        return ""
    return hashlib.sha256(str(raw_pw).encode("utf-8")).hexdigest()

def build_qr_url(username):
    """Membuat URL unik untuk stiker QR tiap rumah warga."""
    uname_fmt = format_username(username)
    encoded = urllib.parse.quote(uname_fmt, safe="@")
    return f"{APP_BASE_URL}/?warga={encoded}"

def generate_qr_png_bytes(url):
    """Menghasilkan gambar QR code dalam format bytes PNG."""
    try:
        import qrcode
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=3
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0369a1", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except ImportError:
        return None

def find_asset_path(base_names):
    """Mencari path file aset di root repo maupun subfolder."""
    search_dirs = ["", "assets/", "images/", "gif/", "media/"]
    extensions = ["", ".mp4", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".webp"]

    for folder in search_dirs:
        for base in base_names:
            for ext in extensions:
                fname = base if (ext == "" or base.lower().endswith(ext)) else f"{base}{ext}"
                path = os.path.join(folder, fname)
                if os.path.exists(path):
                    return path
    return None

def get_base64_asset(base_names):
    path = find_asset_path(base_names)
    if path:
        with open(path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        file_ext = path.split(".")[-1].lower()
        if file_ext == "jpg":
            file_ext = "jpeg"
        return f"data:image/{file_ext};base64,{data}"
    return None

@st.cache_data(show_spinner=False)
def get_transparent_asset_b64(base_names, tol=42, pad=2, crop_right_pill=False, cache_ver="v34"):
    """Menghapus latar putih/abu-abu terang yang terhubung ke tepi aset (flood-fill) dan memotong ruang kosong."""
    _ = cache_ver
    path = find_asset_path(base_names)
    if not path or not os.path.exists(path):
        return None

    img = Image.open(path).convert("RGBA")
    arr = np.array(img, dtype=np.uint8)
    h, w, _ = arr.shape

    rgb = arr[:, :, :3].astype(np.float32)
    is_bg = (rgb[:, :, 0] > 220) & (rgb[:, :, 1] > 220) & (rgb[:, :, 2] > 220)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0
    clean = Image.fromarray(arr, mode="RGBA")

    if crop_right_pill:
        sub = clean.crop((int(w * 0.63), int(h * 0.10), w, int(h * 0.35)))
        sub_bbox = sub.getbbox()
        if sub_bbox:
            clean = sub.crop((
                max(0, sub_bbox[0] - pad),
                max(0, sub_bbox[1] - pad),
                min(sub.width, sub_bbox[2] + pad),
                min(sub.height, sub_bbox[3] + pad)
            ))
    else:
        bbox = clean.getbbox()
        if bbox:
            min_x = max(0, bbox[0] - pad)
            min_y = max(0, bbox[1] - pad)
            max_x = min(w, bbox[2] + pad)
            max_y = min(h, bbox[3] + pad)
            clean = clean.crop((min_x, min_y, max_x, max_y))

    buf = io.BytesIO()
    clean.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"

@st.cache_data(show_spinner=False)
def get_cropped_logo_b64(path):
    """Memotong ruang putih berlebih di sekeliling logo agar tampil proporsional."""
    if not path or not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    arr = np.array(img)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    white_mask = (r > 245) & (g > 245) & (b > 245)
    arr[white_mask, 3] = 0
    clean = Image.fromarray(arr, mode="RGBA")
    bbox = clean.getbbox()
    if bbox:
        pad = 12
        min_x = max(0, bbox[0] - pad)
        min_y = max(0, bbox[1] - pad)
        max_x = min(clean.width, bbox[2] + pad)
        max_y = min(clean.height, bbox[3] + pad)
        clean = clean.crop((min_x, min_y, max_x, max_y))
    buf = io.BytesIO()
    clean.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"

@st.cache_data(show_spinner=False)
def get_cropped_start_b64(path):
    """Memotong kanvas kosong pada aset 7.png dan membuat latar putih/terang transparan."""
    if not path or not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    arr = np.array(img)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    bg_mask = (r > 235) & (g > 235) & (b > 235)
    arr[bg_mask, 3] = 0
    clean = Image.fromarray(arr, mode="RGBA")
    bbox = clean.getbbox()
    if bbox:
        pad = 3
        min_x = max(0, bbox[0] - pad)
        min_y = max(0, bbox[1] - pad)
        max_x = min(clean.width, bbox[2] + pad)
        max_y = min(clean.height, bbox[3] + pad)
        clean = clean.crop((min_x, min_y, max_x, max_y))
    buf = io.BytesIO()
    clean.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"

def format_lama_urai_suara(teks):
    """Ubah simbol ± dan tanda -/– agar dibaca natural oleh gTTS."""
    if not teks or teks.strip() == "-":
        return ""
    bersih = teks.replace("±", "").strip()
    bersih = re.sub(r"\s*[–—-]\s*", " hingga ", bersih)
    bersih = re.sub(r"\s+", " ", bersih)
    return f"kurang lebih {bersih}"

@st.cache_data(show_spinner=False)
def generate_suara_bytes(teks):
    """Membuat audio MP3 bahasa Indonesia dengan gTTS (di-cache agar cepat)."""
    from gtts import gTTS
    tts = gTTS(text=teks, lang="id")
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()

def putar_panduan_suara_browser(teks, key_id="cam_guide"):
    """Membacakan panduan singkat via Web Speech API (prioritas) dengan fallback gTTS."""
    if not st.session_state.get("suara_aktif", True):
        return
    teks_clean = re.sub(r"\s+", " ", (teks or "")).strip()
    if not teks_clean:
        return
    teks_js = json.dumps(teks_clean)
    try:
        audio_bytes = generate_suara_bytes(teks_clean)
        b64_mp3 = base64.b64encode(audio_bytes).decode()
    except Exception:
        b64_mp3 = ""

    components.html(
        f"""
        <audio id="fb_{key_id}" preload="none">
            {"<source src='data:audio/mp3;base64," + b64_mp3 + "' type='audio/mp3'>" if b64_mp3 else ""}
        </audio>
        <script>
            (function() {{
                const msg = {teks_js};
                if ('speechSynthesis' in window) {{
                    window.speechSynthesis.cancel();
                    const u = new SpeechSynthesisUtterance(msg);
                    u.lang = 'id-ID';
                    u.rate = 1.0;
                    window.speechSynthesis.speak(u);
                }} else {{
                    const a = document.getElementById('fb_{key_id}');
                    if (a && a.querySelector('source')) {{ a.play().catch(() => {{}}); }}
                }}
            }})();
        </script>
        """,
        height=0,
        scrolling=False,
    )

def putar_suara_hasil(teks, fallback_mp3=None):
    """Memutar suara hasil analisis jika aktif, lengkap dengan tombol hentikan/putar ulang suara."""
    if not st.session_state.get("suara_aktif", True):
        return

    try:
        audio_bytes = None
        if fallback_mp3:
            mp3_path = find_asset_path([fallback_mp3])
            if mp3_path and mp3_path.lower().endswith(".mp3"):
                with open(mp3_path, "rb") as f:
                    audio_bytes = f.read()

        if audio_bytes is None:
            audio_bytes = generate_suara_bytes(teks)

        b64 = base64.b64encode(audio_bytes).decode()
        components.html(
            f"""
            <div style="display:flex;align-items:center;gap:10px;font-family:'Plus Jakarta Sans',sans-serif;padding:2px 0;">
                <audio id="sightVoice" autoplay>
                    <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
                </audio>
                <button id="btnStopVoice" onclick="toggleVoice()" style="
                    background: linear-gradient(90deg, #ef4444, #f97316);
                    color: #ffffff;
                    border: none;
                    border-radius: 10px;
                    padding: 8px 16px;
                    font-size: 13.5px;
                    font-weight: 700;
                    cursor: pointer;
                    box-shadow: 0 3px 8px rgba(239,68,68,0.28);
                ">🔇 Hentikan Suara</button>
            </div>
            <script>
                const audioEl = document.getElementById('sightVoice');
                const btnEl = document.getElementById('btnStopVoice');
                function toggleVoice() {{
                    if (!audioEl.paused) {{
                        audioEl.pause();
                        audioEl.currentTime = 0;
                        btnEl.innerText = '🔊 Putar Ulang Suara';
                        btnEl.style.background = 'linear-gradient(90deg, #10b981, #0284c7)';
                    }} else {{
                        audioEl.play();
                        btnEl.innerText = '🔇 Hentikan Suara';
                        btnEl.style.background = 'linear-gradient(90deg, #ef4444, #f97316)';
                    }}
                }}
                audioEl.onended = () => {{
                    btnEl.innerText = '🔊 Putar Ulang Suara';
                    btnEl.style.background = 'linear-gradient(90deg, #10b981, #0284c7)';
                }};
            </script>
            """,
            height=48,
            scrolling=False
        )
    except Exception:
        pass

@st.cache_data(show_spinner=False)
def get_transparent_chibi_b64(path):
    """Menghapus background hitam pada setiap frame GIF/gambar menjadi transparan."""
    if not path or not os.path.exists(path):
        return None

    img = Image.open(path)
    frames = []
    durations = []
    bboxes = []

    for frame in ImageSequence.Iterator(img):
        rgba = frame.convert("RGBA")
        arr = np.array(rgba)
        r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
        black_mask = (r < 18) & (g < 18) & (b < 18)
        arr[black_mask, 3] = 0

        clean_frame = Image.fromarray(arr, mode="RGBA")
        bbox = clean_frame.getbbox()
        if bbox:
            bboxes.append(bbox)
        frames.append(clean_frame)
        durations.append(frame.info.get("duration", 90))

    if bboxes:
        min_x = max(0, min(b[0] for b in bboxes) - 4)
        min_y = max(0, min(b[1] for b in bboxes) - 4)
        max_x = min(frames[0].width, max(b[2] for b in bboxes) + 4)
        max_y = min(frames[0].height, max(b[3] for b in bboxes) + 4)
        frames = [f.crop((min_x, min_y, max_x, max_y)) for f in frames]

    buf = io.BytesIO()
    if len(frames) > 1:
        frames[0].save(
            buf,
            format="GIF",
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            disposal=2,
            transparency=0
        )
        mime = "image/gif"
    else:
        frames[0].save(buf, format="PNG")
        mime = "image/png"

    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:{mime};base64,{b64}"

def render_chibi_gif(role="ready", height_px=135):
    mapping = {
        "ready": (
            ["miku 3_Think (Serious)_2026-12-03-13-41-18", "miku_think", "think"],
            "chibi-float",
            "🤔"
        ),
        "noted": (
            ["miku 3_Noted 1_2026-12-03-13-45-04", "miku_noted", "noted"],
            "chibi-bounce",
            "📝"
        ),
        "tea": (
            ["miku 2_Tea 1_2026-12-03-14-25-19", "miku_tea", "tea"],
            "chibi-float",
            "🍵"
        ),
        "loading": (
            ["miku 2_Loading (Mug)_2026-12-03-14-22-31", "miku_loading", "loading", "linneaus"],
            "chibi-pulse",
            "☕"
        )
    }

    candidates, anim_cls, fallback = mapping[role]
    path = find_asset_path(candidates)
    src = get_transparent_chibi_b64(path) if path else None

    if src:
        return (
            f'<img src="{src}" class="{anim_cls}" '
            f'style="height:{height_px}px;width:auto;background:transparent;border:none;box-shadow:none;display:inline-block;">'
        )
    return f'<div class="{anim_cls}" style="font-size:76px;line-height:1.1;">{fallback}</div>'

def apply_global_css(mode="app"):
    font_import = (
        "@import url('https://fonts.googleapis.com/css2?"
        "family=Fredoka:wght@600;700&"
        "family=Nunito:wght@700;800;900&"
        "family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');"
    )

    if mode == "loading":
        st.markdown(f"""
            <style>
                {font_import}
                header[data-testid="stHeader"],
                footer,
                #MainMenu,
                div[data-testid="stStatusWidget"],
                .stDeployButton,
                div[class*="viewerBadge"] {{
                    display: none !important;
                    visibility: hidden !important;
                }}
                html, body, .stApp {{
                    margin: 0 !important;
                    padding: 0 !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    overflow: hidden !important;
                    font-family: 'Plus Jakarta Sans', sans-serif !important;
                    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 45%, #dcfce7 100%) !important;
                }}
            </style>
        """, unsafe_allow_html=True)
    elif mode == "video":
        st.markdown(f"""
            <style>
                {font_import}
                header[data-testid="stHeader"],
                footer,
                #MainMenu,
                div[data-testid="stStatusWidget"],
                .stDeployButton,
                div[class*="viewerBadge"] {{
                    display: none !important;
                    visibility: hidden !important;
                }}
                html, body, .stApp, [data-testid="stAppViewContainer"] {{
                    margin: 0 !important;
                    padding: 0 !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    overflow: hidden !important;
                    background: #020617 !important;
                }}
                section.main, .main .block-container {{
                    margin: 0 !important;
                    padding: 0 !important;
                    max-width: 100vw !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    overflow: hidden !important;
                }}
                /* Sembunyikan tombol pemicu internal di pojok tanpa display:none agar bisa di-klik JS */
                div.stButton {{
                    position: fixed !important;
                    bottom: 0 !important;
                    right: 0 !important;
                    width: 2px !important;
                    height: 2px !important;
                    opacity: 0.01 !important;
                    z-index: 1 !important;
                    overflow: hidden !important;
                }}
                iframe {{
                    position: fixed !important;
                    inset: 0 !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    border: none !important;
                    margin: 0 !important;
                    padding: 0 !important;
                    z-index: 999999 !important;
                }}
            </style>
        """, unsafe_allow_html=True)
    elif mode == "intro":
        bg_awal_b64 = get_base64_asset(BG_AWAL_NAMES)
        start_path = find_asset_path(START_BOX_NAMES)
        start_b64 = get_cropped_start_b64(start_path) if start_path else None

        intro_bg = (
            f"background: url('{bg_awal_b64}') center/cover no-repeat !important;"
            if bg_awal_b64
            else "background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 45%, #dcfce7 100%) !important;"
        )
        start_btn_bg = (
            f"background: url('{start_b64}') center / 100% 100% no-repeat !important; border: none !important; box-shadow: none !important;"
            if start_b64
            else "background: linear-gradient(90deg, #10b981, #0284c7) !important; border: 2.5px solid #ffffff !important; box-shadow: 0 4px 0 #0f172a, 0 8px 18px rgba(2, 132, 199, 0.35) !important;"
        )
        fog_css = """
            @keyframes sightFogReveal {
                0% {
                    opacity: 1;
                    backdrop-filter: blur(22px);
                    -webkit-backdrop-filter: blur(22px);
                }
                100% {
                    opacity: 0;
                    backdrop-filter: blur(0px);
                    -webkit-backdrop-filter: blur(0px);
                    pointer-events: none;
                }
            }
            .sight-fog-transition {
                position: fixed;
                inset: 0;
                z-index: 999999;
                pointer-events: none;
                background:
                    radial-gradient(circle at 22% 28%, rgba(255, 255, 255, 0.94) 0%, rgba(226, 232, 240, 0.88) 46%, rgba(15, 23, 42, 0.92) 100%);
                animation: sightFogReveal 1.25s cubic-bezier(0.22, 1, 0.36, 1) forwards;
            }
        """ if st.session_state.get("video_fog_transition") else ""
        st.markdown(f"""
            <style>
                {font_import}
                {fog_css}
                header[data-testid="stHeader"],
                footer,
                #MainMenu,
                div[data-testid="stStatusWidget"],
                .stDeployButton,
                div[class*="viewerBadge"] {{
                    display: none !important;
                    visibility: hidden !important;
                }}
                html, body, .stApp, [data-testid="stAppViewContainer"] {{
                    margin: 0 !important;
                    padding: 0 !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    overflow: hidden !important;
                    font-family: 'Plus Jakarta Sans', sans-serif !important;
                    {intro_bg}
                }}
                section.main, .main .block-container {{
                    margin: 0 !important;
                    padding: 0 !important;
                    max-width: 100vw !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    overflow: hidden !important;
                }}
                iframe {{
                    position: fixed !important;
                    top: 0 !important;
                    left: 0 !important;
                    width: 100vw !important;
                    height: 100svh !important;
                    height: 100dvh !important;
                    border: none !important;
                    margin: 0 !important;
                    padding: 0 !important;
                    z-index: 1 !important;
                }}

                div.stButton {{
                    position: fixed !important;
                    top: 12px !important;
                    right: 14px !important;
                    z-index: 99999 !important;
                    width: auto !important;
                    margin: 0 !important;
                }}
                div.stButton > button {{
                    font-family: 'Fredoka', 'Nunito', sans-serif !important;
                    {start_btn_bg}
                    color: #ffffff !important;
                    font-weight: 700 !important;
                    font-size: 20px !important;
                    letter-spacing: 1.4px !important;
                    min-width: 182px !important;
                    height: 66px !important;
                    border-radius: 999px !important;
                    padding: 0 32px !important;
                    text-shadow: 0 2px 3px rgba(15, 23, 42, 0.55) !important;
                    white-space: nowrap !important;
                    transition: transform 0.15s ease, filter 0.15s ease !important;
                }}
                div.stButton > button:hover {{
                    transform: scale(1.04) !important;
                    filter: brightness(1.06) !important;
                }}
                div.stButton > button:active {{
                    transform: scale(0.97) !important;
                }}

                @media (max-width: 768px) {{
                    div.stButton {{
                        top: 66px !important;
                        right: 10px !important;
                    }}
                    div.stButton > button {{
                        font-size: 14px !important;
                        letter-spacing: 0.9px !important;
                        min-width: 118px !important;
                        height: 42px !important;
                        padding: 0 16px !important;
                    }}
                }}
            </style>
        """, unsafe_allow_html=True)
        if st.session_state.get("video_fog_transition"):
            st.markdown('<div class="sight-fog-transition"></div>', unsafe_allow_html=True)
            st.session_state["video_fog_transition"] = False
    elif mode == "menu":
        bg_fitur_b64 = get_base64_asset(BG_FITUR_NAMES) or get_base64_asset(BG_AWAL_NAMES)
        menu_bg = (
            f"background: url('{bg_fitur_b64}') center/cover no-repeat !important;"
            if bg_fitur_b64
            else "background: linear-gradient(135deg, #e0f2fe 0%, #f0f9ff 50%, #dcfce7 100%) !important;"
        )

        st.markdown(f"""
            <style>
                {font_import}
                header[data-testid="stHeader"], footer, #MainMenu, .stDeployButton {{
                    display: none !important;
                }}
                html, body, .stApp, [data-testid="stAppViewContainer"] {{
                    font-family: 'Plus Jakarta Sans', sans-serif !important;
                    {menu_bg}
                }}
                .main .block-container {{
                    display: block !important;
                    max-width: 680px !important;
                    margin: 0 auto !important;
                    padding-top: 1rem !important;
                    padding-bottom: 2rem !important;
                }}
                .menu-banner-wrap {{
                    width: min(640px, 94vw);
                    margin: 0 auto 10px auto;
                    text-align: center;
                }}
                .menu-banner-img {{
                    width: 100%;
                    height: auto;
                    max-height: 360px;
                    object-fit: contain;
                    display: block;
                    margin: 0 auto;
                    filter: drop-shadow(0 10px 20px rgba(15, 23, 42, 0.25));
                }}
                .pill-img-holder {{
                    width: min(640px, 94vw);
                    height: 112px;
                    margin: 0 auto;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    pointer-events: none;
                    position: relative;
                    z-index: 1;
                }}
                .pill-img-holder img {{
                    width: 100%;
                    height: 100%;
                    object-fit: contain;
                    display: block;
                }}
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] {{
                    width: min(640px, 94vw) !important;
                    margin: -112px auto 14px auto !important;
                    position: relative !important;
                    z-index: 10 !important;
                }}
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button,
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button * {{
                    color: #ffffff !important;
                    -webkit-text-fill-color: #ffffff !important;
                    font-family: 'Fredoka', 'Nunito', sans-serif !important;
                    font-weight: 700 !important;
                    line-height: 1.05 !important;
                    letter-spacing: 1.2px !important;
                    text-shadow: 0 2px 3px rgba(15, 23, 42, 0.55) !important;
                    -webkit-text-stroke: 0 !important;
                }}
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button {{
                    width: 100% !important;
                    height: 112px !important;
                    min-height: 112px !important;
                    background: transparent !important;
                    background-color: transparent !important;
                    border: none !important;
                    box-shadow: none !important;
                    font-size: 20px !important;
                    justify-content: flex-start !important;
                    align-items: center !important;
                    padding: 0 24px 0 148px !important;
                    text-align: left !important;
                }}
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button [data-testid="stMarkdownContainer"],
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button [data-testid="stMarkdownContainer"] p {{
                    font-size: 20px !important;
                    margin: 0 !important;
                    white-space: nowrap !important;
                }}
                div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button:hover {{
                    transform: scale(1.015);
                }}
                .menu-watermark {{
                    width: fit-content;
                    margin: 18px auto 0 auto;
                    text-align: center;
                    font-size: 12px;
                    font-weight: 800;
                    color: #0f172a;
                    background: rgba(255, 255, 255, 0.85);
                    padding: 4px 14px;
                    border-radius: 999px;
                }}
                @media (max-width: 600px) {{
                    .menu-banner-wrap {{
                        width: 92vw;
                    }}
                    .menu-banner-img {{
                        max-height: 220px;
                    }}
                    .pill-img-holder {{
                        width: 92vw;
                        height: 76px;
                    }}
                    div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] {{
                        width: 92vw !important;
                        margin: -76px auto 8px auto !important;
                    }}
                    div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button {{
                        height: 76px !important;
                        min-height: 76px !important;
                        font-size: 14.5px !important;
                        letter-spacing: 0.6px !important;
                        padding: 0 12px 0 84px !important;
                    }}
                    div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button [data-testid="stMarkdownContainer"],
                    div[data-testid="stElementContainer"]:has(.pill-img-holder) + div[data-testid="stElementContainer"] button [data-testid="stMarkdownContainer"] p {{
                        font-size: 14.5px !important;
                    }}
                }}
            </style>
        """, unsafe_allow_html=True)
    else:
        nav_b64 = get_transparent_asset_b64(NAV_ASSET_NAMES, tol=32, pad=4, cache_ver="v34")
        game_nav_b64 = get_transparent_asset_b64(
            GAME_NAV_ASSET_NAMES, tol=32, pad=4, crop_right_pill=True, cache_ver="v34"
        ) or nav_b64
        bg_camera_b64 = get_base64_asset(BG_CAMERA_NAMES)
        app_bg_css = (
            f"""
            background:
                linear-gradient(180deg, rgba(255, 255, 255, 0.72) 0%, rgba(255, 255, 255, 0.55) 55%, rgba(255, 255, 255, 0.35) 100%),
                url('{bg_camera_b64}') center / cover fixed no-repeat !important;
            """
            if bg_camera_b64
            else "background: #ffffff !important;"
        )
        nav_btn_css = (
            f"""
            .nav-pill-holder {{
                width: 100%;
                height: 62px;
                display: flex;
                align-items: center;
                justify-content: center;
                pointer-events: none;
                position: relative;
                z-index: 1;
            }}
            .nav-pill-holder img {{
                width: 100%;
                height: 62px;
                object-fit: contain;
                display: block;
                filter: drop-shadow(0 5px 12px rgba(15, 23, 42, 0.18));
            }}
            div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] {{
                margin-top: -62px !important;
                position: relative !important;
                z-index: 10 !important;
                width: 100% !important;
            }}
            div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button {{
                width: 100% !important;
                height: 62px !important;
                min-height: 62px !important;
                background: transparent !important;
                background-color: transparent !important;
                border: none !important;
                box-shadow: none !important;
                padding: 0 28px 2px 28px !important;
                justify-content: center !important;
                align-items: center !important;
            }}
            div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button,
            div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button * {{
                color: #ffffff !important;
                -webkit-text-fill-color: #ffffff !important;
                font-family: 'Fredoka', 'Nunito', sans-serif !important;
                font-weight: 700 !important;
                font-size: clamp(11.5px, 1.05vw, 14px) !important;
                letter-spacing: 0.15px !important;
                text-shadow: 0 2px 3px rgba(15, 23, 42, 0.55) !important;
                white-space: nowrap !important;
            }}
            div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button:hover {{
                transform: scale(1.015);
            }}
            .nav-pill-holder.nav-pill-game img {{
                filter: drop-shadow(0 5px 12px rgba(22, 163, 74, 0.24));
            }}
            """
            if (nav_b64 or game_nav_b64)
            else ""
        )

        st.markdown(f"""
            <style>
                {font_import}
                html, body, .stApp, [data-testid="stAppViewContainer"], [class*="css"] {{
                    font-family: 'Plus Jakarta Sans', sans-serif !important;
                    {app_bg_css}
                }}
                p, li, label, span, div {{
                    line-height: 1.5;
                }}
                h1, h2, h3, h4, .eco-banner h3, .result-duo-caption, .sight-brand-title {{
                    font-family: 'Fredoka', 'Nunito', sans-serif !important;
                }}
                .main .block-container {{
                    max-width: 960px;
                    padding-top: 1.5rem;
                    padding-bottom: 5.5rem;
                }}
                button[data-baseweb="tab"] p {{
                    font-family: 'Nunito', 'Plus Jakarta Sans', sans-serif !important;
                    font-size: 18px !important;
                    font-weight: 800 !important;
                    letter-spacing: 0.2px;
                }}
                button[data-baseweb="tab"] {{
                    padding: 12px 22px !important;
                }}
                div[data-testid="stRadio"] > label p {{
                    font-size: 16px !important;
                    font-weight: 700 !important;
                    margin-bottom: 6px !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] {{
                    display: flex !important;
                    flex-wrap: wrap !important;
                    gap: 12px !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] label {{
                    background: rgba(255, 255, 255, 0.86) !important;
                    border: 2px solid #38bdf8 !important;
                    border-radius: 14px !important;
                    padding: 12px 20px !important;
                    cursor: pointer !important;
                    transition: all 0.2s ease !important;
                    margin: 0 !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] label:hover {{
                    border-color: #10b981 !important;
                    transform: translateY(-2px);
                    box-shadow: 0 6px 14px rgba(16, 185, 129, 0.2) !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {{
                    display: none !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] label p {{
                    font-family: 'Nunito', 'Plus Jakarta Sans', sans-serif !important;
                    font-size: 16px !important;
                    font-weight: 800 !important;
                    margin: 0 !important;
                    color: #0f172a !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {{
                    background: linear-gradient(90deg, #10b981, #0284c7) !important;
                    border-color: #0ea5e9 !important;
                    box-shadow: 0 6px 16px rgba(2, 132, 199, 0.35) !important;
                }}
                div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p {{
                    color: #ffffff !important;
                }}
                div[data-testid="stFileUploader"] > label p {{
                    font-size: 16px !important;
                    font-weight: 700 !important;
                }}
                section[data-testid="stFileUploaderDropzone"] {{
                    min-height: 145px !important;
                    padding: 24px 20px !important;
                    border: 2px dashed #38bdf8 !important;
                    border-radius: 16px !important;
                    background: rgba(255, 255, 255, 0.90) !important;
                    display: flex !important;
                    align-items: center !important;
                    justify-content: center !important;
                }}
                section[data-testid="stFileUploaderDropzone"] * {{
                    color: #0f172a !important;
                }}
                div.stButton > button {{
                    font-family: 'Nunito', 'Plus Jakarta Sans', sans-serif !important;
                    background: linear-gradient(90deg, #10b981, #0284c7);
                    color: white !important;
                    -webkit-text-fill-color: #ffffff !important;
                    font-size: 16px !important;
                    font-weight: 800;
                    letter-spacing: 0.2px;
                    border-radius: 12px;
                    border: none;
                    padding: 0.72rem 1.3rem;
                    box-shadow: 0 4px 10px rgba(2, 132, 199, 0.25);
                }}
                {nav_btn_css}
                .eco-banner {{
                    background: linear-gradient(135deg, rgba(224, 242, 254, 0.94) 0%, rgba(220, 252, 231, 0.94) 100%);
                    border: 1.5px solid #38bdf8;
                    border-radius: 16px;
                    padding: 18px 24px;
                    margin-bottom: 18px;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    gap: 16px;
                }}
                .eco-banner h3 {{
                    margin: 0;
                    color: #0369a1;
                    font-size: 26px;
                    font-weight: 900;
                    line-height: 1.2;
                }}
                .eco-banner p {{
                    margin: 6px 0 0 0;
                    color: #15803d;
                    font-size: 15.5px;
                    font-weight: 700;
                }}

                /* Alas 24.png di belakang, kamera simetris di tengah */
                .cam-stage-wrap {{
                    position: relative;
                    width: min(560px, 95vw);
                    height: 0;
                    margin: 18px auto 0 auto;
                    z-index: 1;
                    pointer-events: none;
                }}
                .cam-24-alas {{
                    position: relative;
                    width: 100%;
                    left: 0;
                    height: 460px;
                    margin: 0 auto;
                    background-color: transparent;
                    background-repeat: no-repeat;
                    background-position: center;
                    background-size: 100% 100%;
                    z-index: 1;
                    pointer-events: none;
                    filter: drop-shadow(0 10px 20px rgba(15, 23, 42, 0.18));
                }}
                .cam-24-alas.fallback {{
                    background: rgba(22, 163, 74, 0.14);
                    border: 3px solid #16a34a;
                    border-radius: 28px;
                }}
                div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] {{
                    position: relative !important;
                    z-index: 40 !important;
                    width: min(490px, 90vw) !important;
                    margin: 152px auto 48px auto !important;
                    display: flex !important;
                    justify-content: center !important;
                }}
                div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] [data-testid="stCameraInput"] {{
                    width: 100% !important;
                    margin: 0 auto !important;
                }}
                div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] [data-testid="stCameraInput"] > label {{
                    display: none !important;
                }}
                div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] [data-testid="stCameraInput"] > div,
                div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] video,
                div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] img {{
                    border-radius: 16px !important;
                    width: 100% !important;
                    min-height: 270px !important;
                    max-height: 310px !important;
                    object-fit: cover !important;
                }}

                .owner-card {{
                    background: linear-gradient(135deg, #0284c7 0%, #0ea5e9 55%, #10b981 100%);
                    color: #ffffff;
                    border-radius: 18px;
                    padding: 20px 22px;
                    margin-bottom: 16px;
                    box-shadow: 0 8px 20px rgba(2, 132, 199, 0.25);
                }}
                .owner-card .owner-label {{
                    font-size: 12px;
                    font-weight: 700;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                    opacity: 0.9;
                }}
                .owner-card .owner-name {{
                    font-family: 'Nunito', sans-serif;
                    font-size: 26px;
                    font-weight: 900;
                    margin: 4px 0 2px 0;
                    line-height: 1.2;
                }}
                .owner-card .owner-meta {{
                    font-size: 14px;
                    font-weight: 600;
                    opacity: 0.95;
                }}
                .owner-info-box {{
                    background: rgba(255, 255, 255, 0.16);
                    border: 1px solid rgba(255, 255, 255, 0.3);
                    border-radius: 12px;
                    padding: 10px 14px;
                    margin-top: 12px;
                    font-size: 13.5px;
                    font-weight: 600;
                }}
                .chibi-clean-wrap {{
                    text-align: center;
                    padding: 6px 0;
                    background: transparent;
                }}
                .chibi-prompt-text {{
                    font-family: 'Nunito', 'Plus Jakarta Sans', sans-serif !important;
                    font-size: 16.5px;
                    font-weight: 800;
                    color: #0284c7;
                    margin-top: 6px;
                    margin-bottom: 10px;
                    line-height: 1.35;
                }}
                .tips-card {{
                    margin-top: 14px;
                    background: linear-gradient(135deg, rgba(255, 255, 255, 0.88) 0%, rgba(220, 252, 231, 0.88) 100%);
                    border: 1.5px solid rgba(56, 189, 248, 0.65);
                    border-radius: 14px;
                    padding: 14px 16px;
                }}
                .tips-title {{
                    font-family: 'Nunito', 'Plus Jakarta Sans', sans-serif !important;
                    font-size: 15px;
                    font-weight: 900;
                    color: #0369a1;
                    margin-bottom: 8px;
                }}
                .tips-badges {{
                    display: flex;
                    flex-wrap: wrap;
                    gap: 6px;
                    margin-bottom: 8px;
                }}
                .tips-badge {{
                    font-size: 12px;
                    font-weight: 800;
                    padding: 4px 10px;
                    border-radius: 8px;
                    color: #ffffff;
                }}
                .tb-org {{ background: #16a34a; }}
                .tb-anorg {{ background: #0284c7; }}
                .tb-b3 {{ background: #dc2626; }}
                .tips-list {{
                    margin: 0;
                    padding-left: 18px;
                    font-size: 13px;
                    color: #0f172a;
                }}
                .tips-list li {{
                    margin-bottom: 3px;
                }}
                .result-duo-row {{
                    display: flex;
                    justify-content: center;
                    align-items: flex-end;
                    gap: 24px;
                    flex-wrap: wrap;
                    margin: 10px 0 14px 0;
                    background: transparent;
                }}
                .result-duo-item {{
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    background: transparent;
                }}
                .result-duo-caption {{
                    font-size: 13.5px;
                    font-weight: 800;
                    color: #0284c7;
                    margin-top: 4px;
                }}
                @keyframes chibiFloat {{
                    0%, 100% {{ transform: translateY(0px); }}
                    50% {{ transform: translateY(-6px); }}
                }}
                @keyframes chibiBounce {{
                    0%, 100% {{ transform: scale(1); }}
                    50% {{ transform: scale(1.05); }}
                }}
                @keyframes chibiPulse {{
                    0%, 100% {{ transform: scale(1); }}
                    50% {{ transform: scale(1.05); }}
                }}
                .chibi-float {{ animation: chibiFloat 2.2s infinite ease-in-out; }}
                .chibi-bounce {{ animation: chibiBounce 1.8s infinite ease-in-out; }}
                .chibi-pulse {{ animation: chibiPulse 1.5s infinite ease-in-out; }}
                @media (max-width: 600px) {{
                    .cam-stage-wrap {{
                        width: 94vw;
                        margin: 14px auto 0 auto;
                    }}
                    .cam-24-alas {{
                        width: 100%;
                        left: 0;
                        height: 410px;
                        margin: 0 auto;
                    }}
                    div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] {{
                        width: 86vw !important;
                        margin: 122px auto 34px auto !important;
                        display: flex !important;
                        justify-content: center !important;
                    }}
                    div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] [data-testid="stCameraInput"] > div,
                    div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] video,
                    div[data-testid="stElementContainer"]:has(.cam-stage-wrap) + div[data-testid="stElementContainer"] img {{
                        width: 100% !important;
                        min-height: 230px !important;
                        max-height: 260px !important;
                        object-fit: cover !important;
                    }}
                    button[data-baseweb="tab"] p {{
                        font-size: 14px !important;
                    }}
                    .eco-banner h3 {{
                        font-size: 20px;
                    }}
                    .eco-banner p {{
                        font-size: 13.5px;
                    }}
                    .owner-card .owner-name {{
                        font-size: 22px;
                    }}
                    .nav-pill-holder,
                    .nav-pill-holder img,
                    div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"],
                    div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button {{
                        height: 54px !important;
                        min-height: 54px !important;
                    }}
                    div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] {{
                        margin-top: -54px !important;
                    }}
                    div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button,
                    div[data-testid="stElementContainer"]:has(.nav-pill-holder) + div[data-testid="stElementContainer"] button * {{
                        font-size: 11.5px !important;
                        padding: 0 18px !important;
                    }}
                }}
            </style>
        """, unsafe_allow_html=True)

# ==========================================
# 2. LOADING SCREEN & VIDEO INTRO
# ==========================================
def tampilkan_loading_screen():
    logo_path = find_asset_path(LOGO_TIM_NAMES)
    logo_b64 = get_cropped_logo_b64(logo_path) if logo_path else None
    logo_img_html = (
        f'<img src="{logo_b64}" class="loader-logo" alt="SIGHT Logo">'
        if logo_b64
        else '<div class="loader-fallback">🌱📸 SIGHT</div>'
    )

    st.markdown(f"""
        <style>
            .sight-loader-overlay {{
                position: fixed;
                inset: 0;
                z-index: 999999;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                background: radial-gradient(circle at 30% 25%, #ffffff 0%, #e0f2fe 55%, #dcfce7 100%);
                font-family: 'Plus Jakarta Sans', sans-serif;
                padding: 20px;
                text-align: center;
            }}
            .loader-logo {{
                width: min(340px, 76vw);
                height: auto;
                object-fit: contain;
                animation: logoPop 1.6s ease-in-out infinite;
                filter: drop-shadow(0 10px 22px rgba(2, 132, 199, 0.16));
            }}
            .loader-fallback {{
                font-family: 'Nunito', sans-serif;
                font-size: 46px;
                font-weight: 900;
                color: #0369a1;
                letter-spacing: 3px;
                animation: logoPop 1.6s ease-in-out infinite;
            }}
            .loader-brand {{
                font-family: 'Nunito', sans-serif;
                margin-top: 14px;
                font-size: 34px;
                font-weight: 900;
                letter-spacing: 6px;
                background: linear-gradient(90deg, #10b981, #0284c7);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}
            .loader-sub {{
                margin-top: 4px;
                font-size: 14px;
                font-weight: 700;
                color: #0f766e;
            }}
            .loader-bar-wrap {{
                width: min(280px, 72vw);
                height: 8px;
                background: rgba(2, 132, 199, 0.16);
                border-radius: 999px;
                overflow: hidden;
                margin-top: 22px;
                box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.08);
            }}
            .loader-bar-fill {{
                height: 100%;
                width: 0%;
                border-radius: 999px;
                background: linear-gradient(90deg, #22c55e, #0ea5e9, #10b981);
                animation: fillProgress 2.6s ease-out forwards;
            }}
            .loader-status {{
                margin-top: 10px;
                font-size: 12.5px;
                font-weight: 600;
                color: #334155;
            }}
            @keyframes logoPop {{
                0%, 100% {{ transform: translateY(0px) scale(1); opacity: 0.96; }}
                50% {{ transform: translateY(-6px) scale(1.03); opacity: 1; }}
            }}
            @keyframes fillProgress {{
                0% {{ width: 0%; }}
                40% {{ width: 48%; }}
                75% {{ width: 82%; }}
                100% {{ width: 100%; }}
            }}
        </style>
        <div class="sight-loader-overlay">
            {logo_img_html}
            <div class="loader-brand">SIGHT</div>
            <div class="loader-sub">Edukasi & Monitoring Sampah Cerdas</div>
            <div class="loader-bar-wrap">
                <div class="loader-bar-fill"></div>
            </div>
            <div class="loader-status">Memuat aplikasi...</div>
        </div>
    """, unsafe_allow_html=True)

    time.sleep(2.8)
    st.session_state["loading_selesai"] = True
    st.rerun()

def tampilkan_intro_video():
    video_path = find_asset_path(INTRO_VIDEO_NAMES)
    if not video_path:
        st.session_state["video_selesai"] = True
        st.session_state["intro_selesai"] = False
        st.session_state["tampil_menu_tengah"] = False
        st.session_state["video_fog_transition"] = True
        st.rerun()
        return

    # Tombol Streamlit internal yang diklik otomatis oleh JS di iframe saat video selesai
    if st.button("SIGHT_VIDEO_DONE", key="btn_internal_video_done"):
        st.session_state["video_selesai"] = True
        st.session_state["intro_selesai"] = False
        st.session_state["tampil_menu_tengah"] = False
        st.session_state["video_fog_transition"] = True
        st.rerun()
        return

    with open(video_path, "rb") as f:
        b64_vid = base64.b64encode(f.read()).decode()

    ext = video_path.split(".")[-1].lower()
    mime = "video/webm" if ext == "webm" else "video/mp4"

    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <style>
            html, body {{
                margin: 0;
                padding: 0;
                width: 100vw;
                height: 100svh;
                height: 100dvh;
                overflow: hidden;
                background: #020617;
                display: flex;
                align-items: center;
                justify-content: center;
            }}
            #sightIntroVid {{
                position: fixed;
                inset: 0;
                width: 100vw;
                height: 100svh;
                height: 100dvh;
                object-fit: cover;
                background: #020617;
                transition: filter 0.9s ease, opacity 0.9s ease, transform 0.9s ease;
            }}
            @media (max-width: 768px) {{
                #sightIntroVid {{
                    object-fit: contain;
                }}
            }}
            #sightIntroVid.fog-exit {{
                filter: blur(20px) brightness(1.15);
                opacity: 0;
                transform: scale(1.03);
            }}
            #fogLayer {{
                position: fixed;
                inset: 0;
                pointer-events: none;
                opacity: 0;
                backdrop-filter: blur(0px);
                -webkit-backdrop-filter: blur(0px);
                background:
                    radial-gradient(circle at 30% 35%, rgba(255, 255, 255, 0.92) 0%, rgba(226, 232, 240, 0.85) 50%, rgba(15, 23, 42, 0.92) 100%);
                transition: opacity 0.9s cubic-bezier(0.22, 1, 0.36, 1), backdrop-filter 0.9s ease;
                z-index: 20;
            }}
            #fogLayer.active {{
                opacity: 1;
                backdrop-filter: blur(20px);
                -webkit-backdrop-filter: blur(20px);
            }}
        </style>
        </head>
        <body>
            <video id="sightIntroVid" src="data:{mime};base64,{b64_vid}" autoplay playsinline></video>
            <div id="fogLayer"></div>
            <script>
                (function() {{
                    const v = document.getElementById('sightIntroVid');
                    const fog = document.getElementById('fogLayer');
                    let done = false;

                    function triggerStreamlitNext() {{
                        try {{
                            const pDoc = window.parent.document;
                            const btns = pDoc.querySelectorAll('button');
                            for (const b of btns) {{
                                if ((b.innerText || '').includes('SIGHT_VIDEO_DONE')) {{
                                    b.click();
                                    return true;
                                }}
                            }}
                        }} catch (e) {{}}
                        return false;
                    }}

                    function finishWithFog() {{
                        if (done) return;
                        done = true;
                        v.classList.add('fog-exit');
                        fog.classList.add('active');
                        setTimeout(() => {{
                            triggerStreamlitNext();
                        }}, 850);
                    }}

                    if (v) {{
                        v.addEventListener('ended', finishWithFog);
                        v.addEventListener('timeupdate', () => {{
                            if (v.duration && v.duration > 0 && (v.duration - v.currentTime) <= 0.15) {{
                                finishWithFog();
                            }}
                        }});
                        v.play().catch(() => {{
                            v.muted = true;
                            v.play().catch(() => {{
                                setTimeout(finishWithFog, 1200);
                            }});
                        }});
                    }} else {{
                        finishWithFog();
                    }}
                }})();
            </script>
        </body>
        </html>
        """,
        height=900,
        scrolling=False,
    )

# ==========================================
# 3. INISIALISASI & MIGRASI DATABASE SQLITE
# ==========================================
def init_databases():
    conn_w = sqlite3.connect(DB_WARGA)
    cw = conn_w.cursor()

    cw.execute("""
        CREATE TABLE IF NOT EXISTS warga (
            username TEXT PRIMARY KEY,
            password_hash TEXT DEFAULT '',
            nama_lengkap TEXT NOT NULL,
            rw TEXT NOT NULL DEFAULT '06',
            rt TEXT NOT NULL DEFAULT '01',
            rt_rw TEXT NOT NULL DEFAULT 'RW 06 / RT 01',
            poin INTEGER DEFAULT 0,
            status_edukasi TEXT DEFAULT 'Belum Teredukasi',
            info_pemilik TEXT DEFAULT 'Terima kasih sudah berpartisipasi memilah sampah dari rumah!'
        )
    """)

    cw.execute("PRAGMA table_info(warga)")
    kolom_warga = [row[1] for row in cw.fetchall()]

    if "username" not in kolom_warga:
        cw.execute("ALTER TABLE warga RENAME TO warga_lama")
        cw.execute("""
            CREATE TABLE warga (
                username TEXT PRIMARY KEY,
                password_hash TEXT DEFAULT '',
                nama_lengkap TEXT NOT NULL,
                rw TEXT NOT NULL DEFAULT '06',
                rt TEXT NOT NULL DEFAULT '01',
                rt_rw TEXT NOT NULL DEFAULT 'RW 06 / RT 01',
                poin INTEGER DEFAULT 0,
                status_edukasi TEXT DEFAULT 'Belum Teredukasi',
                info_pemilik TEXT DEFAULT 'Terima kasih sudah berpartisipasi memilah sampah dari rumah!'
            )
        """)
        try:
            cw.execute("SELECT * FROM warga_lama")
            old_rows = cw.fetchall()
            for idx, r in enumerate(old_rows, start=1):
                nama_val = str(r[1]) if len(r) > 1 and r[1] else f"Warga {idx}"
                uname_val = format_username(nama_val[:10] + f"{idx:02d}")
                rt_val = str(r[2]) if len(r) > 2 and r[2] else "RW 06 / RT 01"
                poin_val = int(r[3]) if len(r) > 3 and isinstance(r[3], (int, float)) else 0
                edu_val = str(r[4]) if len(r) > 4 and r[4] else "Belum Teredukasi"
                cw.execute(
                    "INSERT OR IGNORE INTO warga (username, password_hash, nama_lengkap, rw, rt, rt_rw, poin, status_edukasi, info_pemilik) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (uname_val, hash_password("1234"), nama_val, "06", "01", rt_val, poin_val, edu_val, "Terima kasih sudah berpartisipasi memilah sampah dari rumah!")
                )
        except Exception:
            pass
        cw.execute("DROP TABLE IF EXISTS warga_lama")
    else:
        for col_name, col_def in [
            ("password_hash", "TEXT DEFAULT ''"),
            ("nama_lengkap", "TEXT DEFAULT 'Warga'"),
            ("rw", "TEXT DEFAULT '06'"),
            ("rt", "TEXT DEFAULT '01'"),
            ("rt_rw", "TEXT DEFAULT 'RW 06 / RT 01'"),
            ("poin", "INTEGER DEFAULT 0"),
            ("status_edukasi", "TEXT DEFAULT 'Belum Teredukasi'"),
            ("info_pemilik", "TEXT DEFAULT 'Terima kasih sudah berpartisipasi memilah sampah dari rumah!'")
        ]:
            if col_name not in kolom_warga:
                cw.execute(f"ALTER TABLE warga ADD COLUMN {col_name} {col_def}")

    cw.execute("""
        CREATE TABLE IF NOT EXISTS setoran (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            jenis_sampah TEXT,
            berat_kg REAL,
            poin_didapat INTEGER,
            waktu TEXT,
            petugas TEXT
        )
    """)
    cw.execute("PRAGMA table_info(setoran)")
    kolom_setoran = [row[1] for row in cw.fetchall()]
    for col_name, col_def in [
        ("username", "TEXT"),
        ("jenis_sampah", "TEXT"),
        ("berat_kg", "REAL DEFAULT 0"),
        ("poin_didapat", "INTEGER DEFAULT 0"),
        ("waktu", "TEXT"),
        ("petugas", "TEXT")
    ]:
        if col_name not in kolom_setoran:
            cw.execute(f"ALTER TABLE setoran ADD COLUMN {col_name} {col_def}")

    cw.execute("SELECT username, rt_rw FROM warga")
    for old_u, old_rtrw in cw.fetchall():
        new_u = format_username(old_u)
        if new_u and old_u != new_u:
            try:
                cw.execute("UPDATE warga SET username = ? WHERE username = ?", (new_u, old_u))
                cw.execute("UPDATE setoran SET username = ? WHERE username = ?", (new_u, old_u))
            except sqlite3.IntegrityError:
                pass

    default_pw_hash = hash_password("1234")
    cw.executemany(
        """INSERT OR IGNORE INTO warga
           (username, password_hash, nama_lengkap, rw, rt, rt_rw, poin, status_edukasi, info_pemilik)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [
            ("@budi01", default_pw_hash, "Budi Santoso", "06", "01", "RW 06 / RT 01", 120, "Sudah Teredukasi", "Terima kasih sudah rutin memilah sampah organik dan anorganik dari rumah!"),
            ("@siti02", default_pw_hash, "Siti Aminah", "06", "02", "RW 06 / RT 02", 85, "Sudah Teredukasi", "Pertahankan kebiasaan baik memilah sampah setiap hari!"),
            ("@dedi03", default_pw_hash, "Dedi Kurniawan", "09", "03", "RW 09 / RT 03", 10, "Perlu Pendampingan", "Yuk mulai pisahkan sampah organik, anorganik, dan B3 agar poin bertambah.")
        ]
    )
    conn_w.commit()
    conn_w.close()

    conn_v = sqlite3.connect(DB_VISION)
    cv = conn_v.cursor()
    cv.execute("""
        CREATE TABLE IF NOT EXISTS riwayat_vision (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            waktu TEXT,
            kategori TEXT,
            confidence REAL,
            saran_olah TEXT
        )
    """)
    cv.execute("PRAGMA table_info(riwayat_vision)")
    kolom_vision = [row[1] for row in cv.fetchall()]
    for col_name, col_def in [
        ("waktu", "TEXT"),
        ("kategori", "TEXT"),
        ("confidence", "REAL DEFAULT 0"),
        ("saran_olah", "TEXT")
    ]:
        if col_name not in kolom_vision:
            cv.execute(f"ALTER TABLE riwayat_vision ADD COLUMN {col_name} {col_def}")

    conn_v.commit()
    conn_v.close()

# ==========================================
# 4. HALAMAN PEMBUKA & MENU TENGAH
# ==========================================
def tampilkan_intro_fullscreen():
    bg_b64 = get_base64_asset(BG_AWAL_NAMES) or get_base64_asset(["BG 1", "bg1", "bg"])
    box_b64 = get_base64_asset(BOX_HUD_NAMES)
    chibi_path = find_asset_path([
        "miku 3_Think (Serious)_2026-12-03-13-41-18",
        "linneaus", "Linneaus"
    ])
    linneaus_b64 = get_transparent_chibi_b64(chibi_path) if chibi_path else None

    bg_css = f"url('{bg_b64}') center/cover no-repeat" if bg_b64 else "linear-gradient(135deg, #bae6fd 0%, #e0f2fe 45%, #bbf7d0 100%)"
    mascot_img = f'<img src="{linneaus_b64}" class="hud-mascot">' if linneaus_b64 else '<span class="hud-emoji">🤖🌱</span>'

    hud_bg_css = (
        f"background: url('{box_b64}') center / 100% 100% no-repeat;"
        if box_b64
        else "background: rgba(255, 255, 255, 0.93); border: 2px solid #38bdf8;"
    )

    html_fullscreen = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Nunito:wght@700;800;900&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
    <style>
      *, *::before, *::after {{
        box-sizing: border-box;
        user-select: none;
        -webkit-user-select: none;
      }}
      html, body {{
        margin: 0;
        padding: 0;
        width: 100%;
        height: 100%;
        overflow: hidden;
        font-family: 'Plus Jakarta Sans', sans-serif;
        background: {bg_css};
        touch-action: none;
      }}
      #arena {{
        position: relative;
        width: 100%;
        height: 100%;
        overflow: hidden;
      }}

      .hud-top-left {{
        position: absolute;
        top: 12px;
        left: 14px;
        z-index: 50;
        display: flex;
        align-items: center;
        gap: 10px;
        {hud_bg_css}
        padding: 12px 26px 14px 20px;
        min-height: 66px;
        border-radius: 18px;
        box-shadow: 0 6px 16px rgba(15, 23, 42, 0.18);
      }}
      .hud-text-group {{
        display: flex;
        flex-direction: column;
      }}
      .hud-mascot {{
        width: 38px;
        height: 38px;
        object-fit: contain;
        background: transparent;
        filter: drop-shadow(0 2px 3px rgba(15, 23, 42, 0.35));
      }}
      .hud-emoji {{ font-size: 30px; }}
      .hud-title {{
        font-family: 'Nunito', sans-serif;
        font-size: 18px;
        font-weight: 900;
        color: #ffffff;
        text-shadow: 0 2px 0 rgba(15, 23, 42, 0.45);
        line-height: 1.1;
        letter-spacing: 1px;
      }}
      .hud-sub {{
        font-size: 12px;
        font-weight: 800;
        color: #fff7ed;
        text-shadow: 0 1px 2px rgba(15, 23, 42, 0.4);
      }}
      .score-badge {{
        font-family: 'Nunito', sans-serif;
        background: rgba(255, 255, 255, 0.94);
        border: 2px solid #0f172a;
        color: #065f46;
        font-weight: 900;
        font-size: 13.5px;
        padding: 4px 10px;
        border-radius: 12px;
        white-space: nowrap;
      }}

      .hint-pill {{
        position: absolute;
        top: 90px;
        left: 50%;
        transform: translateX(-50%);
        z-index: 45;
        background: rgba(255, 255, 255, 0.98);
        border: 3px solid #0284c7;
        color: #0f172a;
        font-family: 'Nunito', sans-serif;
        font-size: 17px;
        font-weight: 900;
        line-height: 1.38;
        padding: 14px 30px;
        border-radius: 24px;
        text-align: center;
        width: min(760px, 92vw);
        white-space: normal;
        box-shadow: 0 8px 20px rgba(2, 132, 199, 0.22);
        transition: all 0.28s ease;
      }}
      .hint-pill.celebrate {{
        top: 42%;
        white-space: normal;
        transform: translate(-50%, -50%) scale(1.06);
        background: linear-gradient(135deg, #dcfce7, #fef9c3);
        border: 3.5px solid #10b981;
        color: #065f46;
        font-size: 20px;
        font-weight: 900;
        padding: 20px 30px;
        border-radius: 24px;
        z-index: 300;
        box-shadow: 0 14px 30px rgba(16, 185, 129, 0.35);
      }}

      .floating-trash {{
        position: absolute;
        width: 88px;
        height: 96px;
        background: rgba(255, 255, 255, 0.95);
        border: 2.5px solid #bae6fd;
        border-radius: 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        cursor: grab;
        box-shadow: 0 8px 18px rgba(2, 132, 199, 0.16);
        z-index: 30;
        touch-action: none;
        will-change: transform, left, top;
      }}
      .floating-trash.dragging {{
        cursor: grabbing;
        z-index: 250;
        transform: scale(1.16) !important;
        border-color: #0284c7;
        box-shadow: 0 16px 28px rgba(0,0,0,0.26);
      }}
      .floating-trash .emoji {{
        font-size: 46px;
        line-height: 1.05;
        pointer-events: none;
      }}
      .floating-trash .lbl {{
        font-family: 'Nunito', sans-serif;
        font-size: 11px;
        font-weight: 800;
        color: #334155;
        margin-top: 3px;
        pointer-events: none;
        text-align: center;
        padding: 0 4px;
        max-width: 100%;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }}

      .bins-drawer {{
        position: fixed;
        bottom: 34px;
        left: 50%;
        width: min(560px, 94vw);
        display: flex;
        justify-content: space-between;
        gap: 10px;
        z-index: 150;
        transform: translate(-50%, 150%);
        opacity: 0;
        transition: transform 0.32s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.22s ease;
        pointer-events: none;
      }}
      .bins-drawer.active {{
        transform: translate(-50%, 0%);
        opacity: 1;
        pointer-events: auto;
      }}
      .bin-box {{
        flex: 1;
        height: 88px;
        border-radius: 14px 14px 10px 10px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: #ffffff;
        border-top: 7px solid rgba(0,0,0,0.2);
        box-shadow: 0 8px 18px rgba(0,0,0,0.22);
        transition: transform 0.16s ease, box-shadow 0.16s ease;
        padding: 4px;
      }}
      .bin-box.hovered {{
        transform: scale(1.09) translateY(-6px);
        box-shadow: 0 0 0 4px #fde047, 0 12px 24px rgba(0,0,0,0.3);
      }}
      .bin-organik {{ background: linear-gradient(180deg, #22c55e, #15803d); }}
      .bin-anorganik {{ background: linear-gradient(180deg, #0ea5e9, #0369a1); }}
      .bin-b3 {{ background: linear-gradient(180deg, #ef4444, #b91c1c); }}

      .bin-ico {{ font-size: 24px; }}
      .bin-name {{
        font-family: 'Nunito', sans-serif;
        font-size: 11.5px;
        font-weight: 900;
        text-transform: uppercase;
        margin-top: 2px;
      }}
      .bin-desc {{ font-size: 9.5px; opacity: 0.94; text-align: center; }}

      .sight-watermark {{
        position: fixed;
        bottom: 8px;
        left: 50%;
        transform: translateX(-50%);
        z-index: 60;
        font-family: 'Nunito', 'Plus Jakarta Sans', sans-serif;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 0.6px;
        color: rgba(15, 23, 42, 0.72);
        background: rgba(255, 255, 255, 0.62);
        padding: 3px 12px;
        border-radius: 999px;
        pointer-events: none;
        white-space: nowrap;
      }}

      @media (max-width: 768px) {{
        .hud-top-left {{
          top: 8px;
          left: 8px;
          right: 8px;
          width: auto;
          max-width: none;
          justify-content: space-between;
          padding: 7px 14px 8px 12px;
          min-height: 50px;
          gap: 6px;
          border-radius: 13px;
        }}
        .hud-text-group {{
          flex: 1;
          min-width: 0;
        }}
        .hud-mascot {{ width: 26px; height: 26px; flex-shrink: 0; }}
        .hud-emoji {{ font-size: 20px; }}
        .hud-title {{ font-size: 14px; }}
        .hud-sub {{
          font-size: 10px;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }}
        .score-badge {{
          font-size: 11px;
          padding: 2px 8px;
          flex-shrink: 0;
        }}

        .hint-pill {{
          top: 114px;
          font-size: 12.5px;
          line-height: 1.32;
          padding: 9px 14px;
          border-radius: 16px;
          border-width: 2.5px;
          width: 93vw;
        }}
        .hint-pill.celebrate {{
          top: 46%;
          font-size: 15px;
          padding: 14px 18px;
          width: 88vw;
        }}

        .floating-trash {{
          width: 56px;
          height: 62px;
          border-radius: 13px;
          border-width: 2px;
        }}
        .floating-trash .emoji {{ font-size: 26px; }}
        .floating-trash .lbl {{ font-size: 8.5px; margin-top: 1px; }}

        .bins-drawer {{
          bottom: calc(36px + env(safe-area-inset-bottom));
          gap: 6px;
          width: 95vw;
        }}
        .bin-box {{
          height: 66px;
          border-top-width: 5px;
        }}
        .bin-ico {{ font-size: 18px; }}
        .bin-name {{ font-size: 10px; }}
        .bin-desc {{ font-size: 8px; }}

        .sight-watermark {{
          bottom: calc(8px + env(safe-area-inset-bottom));
          font-size: 10px;
          padding: 2px 10px;
        }}
      }}

      .sad-modal {{
        position: fixed;
        inset: 0;
        background: rgba(15, 23, 42, 0.68);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        z-index: 500;
        opacity: 0;
        pointer-events: none;
        transition: opacity 0.2s ease;
      }}
      .sad-modal.show {{ opacity: 1; }}
      .sad-emoji {{
        font-size: 88px;
        animation: wobble 0.45s infinite alternate ease-in-out;
      }}
      @keyframes wobble {{
        from {{ transform: rotate(-10deg) scale(0.95); }}
        to {{ transform: rotate(10deg) scale(1.06); }}
      }}
      .sad-card {{
        font-family: 'Nunito', sans-serif;
        background: #ffffff;
        color: #b91c1c;
        border: 2.5px solid #ef4444;
        border-radius: 16px;
        padding: 12px 18px;
        font-weight: 800;
        font-size: 14.5px;
        margin-top: 10px;
        text-align: center;
        max-width: 85vw;
        box-shadow: 0 10px 25px rgba(0,0,0,0.25);
      }}

      #confetti-layer {{
        position: fixed;
        inset: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        z-index: 450;
      }}
    </style>
    </head>
    <body>
      <div id="arena">
        <canvas id="confetti-layer"></canvas>

        <div class="hud-top-left">
          {mascot_img}
          <div class="hud-text-group">
            <div class="hud-title">SIGHT</div>
            <div class="hud-sub">Tangkap & Pilah Sampah Melayang!</div>
          </div>
          <div class="score-badge" id="score-badge">0 / 12</div>
        </div>

        <div class="hint-pill" id="hint-pill">
          👆 Seret ikon sampah yang melayang — tong sampah muncul dari bawah!
        </div>

        <div class="bins-drawer" id="bins-drawer">
          <div class="bin-box bin-organik" data-bin="organik">
            <div class="bin-ico">🗑️</div>
            <div class="bin-name">Organik</div>
            <div class="bin-desc">Makanan & Daun</div>
          </div>
          <div class="bin-box bin-anorganik" data-bin="anorganik">
            <div class="bin-ico">♻️</div>
            <div class="bin-name">Anorganik</div>
            <div class="bin-desc">Plastik & Kaleng</div>
          </div>
          <div class="bin-box bin-b3" data-bin="b3">
            <div class="bin-ico">☣️</div>
            <div class="bin-name">Sampah B3</div>
            <div class="bin-desc">Baterai & Lampu</div>
          </div>
        </div>

        <div class="sad-modal" id="sad-modal">
          <div class="sad-emoji">😢</div>
          <div class="sad-card" id="sad-text">Yah, salah tong sampah! Coba lagi ya!</div>
        </div>

        <div class="sight-watermark">by SIGHT Team UNBAN</div>
      </div>

      <script>
        const arena = document.getElementById('arena');
        const binsDrawer = document.getElementById('bins-drawer');
        const bins = document.querySelectorAll('.bin-box');
        const scoreBadge = document.getElementById('score-badge');
        const hintPill = document.getElementById('hint-pill');
        const sadModal = document.getElementById('sad-modal');
        const sadText = document.getElementById('sad-text');

        const daftarSampah = [
          {{ emoji: '🍌', label: 'Kulit Pisang', type: 'organik' }},
          {{ emoji: '🍎', label: 'Sisa Apel', type: 'organik' }},
          {{ emoji: '🍂', label: 'Daun Kering', type: 'organik' }},
          {{ emoji: '🦴', label: 'Sisa Makanan', type: 'organik' }},
          {{ emoji: '🧴', label: 'Botol Plastik', type: 'anorganik' }},
          {{ emoji: '🥫', label: 'Kaleng Bekas', type: 'anorganik' }},
          {{ emoji: '📦', label: 'Kardus', type: 'anorganik' }},
          {{ emoji: '🛍️', label: 'Kantong Plastik', type: 'anorganik' }},
          {{ emoji: '🔋', label: 'Baterai Bekas', type: 'b3' }},
          {{ emoji: '💡', label: 'Lampu Rusak', type: 'b3' }},
          {{ emoji: '🧪', label: 'Cairan Kimia', type: 'b3' }},
          {{ emoji: '📱', label: 'Limbah Elektronik', type: 'b3' }}
        ];

        let terkumpul = 0;
        const totalSampah = daftarSampah.length;
        const itemsState = [];

        function isMobileView() {{
          return window.innerWidth <= 768;
        }}

        function playFx(kind) {{
          try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            if (kind === 'ok' || kind === 'winall') {{
              osc.type = 'triangle';
              osc.frequency.setValueAtTime(523.25, ctx.currentTime);
              osc.frequency.setValueAtTime(659.25, ctx.currentTime + 0.08);
              osc.frequency.setValueAtTime(783.99, ctx.currentTime + 0.16);
              osc.frequency.setValueAtTime(1046.5, ctx.currentTime + 0.24);
              gain.gain.setValueAtTime(0.16, ctx.currentTime);
              gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.42);
              osc.connect(gain);
              gain.connect(ctx.destination);
              osc.start();
              osc.stop(ctx.currentTime + 0.42);
            }} else {{
              osc.type = 'sawtooth';
              osc.frequency.setValueAtTime(210, ctx.currentTime);
              osc.frequency.linearRampToValueAtTime(105, ctx.currentTime + 0.32);
              gain.gain.setValueAtTime(0.15, ctx.currentTime);
              gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.35);
              osc.connect(gain);
              gain.connect(ctx.destination);
              osc.start();
              osc.stop(ctx.currentTime + 0.35);
            }}
          }} catch(e) {{}}
        }}

        const cCanvas = document.getElementById('confetti-layer');
        const cCtx = cCanvas.getContext('2d');
        let confettis = [];

        function syncCanvas() {{
          cCanvas.width = window.innerWidth;
          cCanvas.height = window.innerHeight;
        }}
        window.addEventListener('resize', syncCanvas);
        syncCanvas();

        function burstConfetti(cx, cy, count = 65) {{
          const palette = ['#22c55e', '#0ea5e9', '#facc15', '#f97316', '#a855f7', '#ec4899'];
          for (let i = 0; i < count; i++) {{
            confettis.push({{
              x: cx,
              y: cy,
              vx: (Math.random() - 0.5) * 14,
              vy: (Math.random() - 0.85) * 14 - 2,
              size: Math.random() * 7 + 4,
              color: palette[Math.floor(Math.random() * palette.length)],
              alpha: 1,
              rot: Math.random() * 360
            }});
          }}
        }}

        function randomizePosition(state) {{
          const w = window.innerWidth;
          const h = window.innerHeight;
          const mobile = isMobileView();
          const itemW = mobile ? 58 : 92;
          const itemH = mobile ? 64 : 100;
          const minTop = mobile ? 174 : 168;
          const maxTop = Math.max(minTop + 40, h - itemH - (mobile ? 48 : 42));
          const maxLeft = Math.max(24, w - itemW - 10);

          state.x = 10 + Math.random() * maxLeft;
          state.y = minTop + Math.random() * (maxTop - minTop);

          const baseSpeed = mobile ? 0.22 : 0.35;
          const extraSpeed = mobile ? 0.16 : 0.25;
          state.vx = (Math.random() < 0.5 ? -1 : 1) * (baseSpeed + Math.random() * extraSpeed);
          state.vy = (Math.random() < 0.5 ? -1 : 1) * (baseSpeed + Math.random() * extraSpeed);
          state.angle = (Math.random() - 0.5) * 10;
          state.solved = false;
          state.isDragging = false;
          state.el.style.display = 'flex';
          state.el.style.left = state.x + 'px';
          state.el.style.top = state.y + 'px';
        }}

        function respawnAllIcons() {{
          terkumpul = 0;
          scoreBadge.innerText = `0 / ${{totalSampah}}`;
          hintPill.classList.remove('celebrate');
          hintPill.innerHTML = '👆 Seret ikon sampah yang melayang — tong sampah muncul dari bawah!';
          itemsState.forEach(s => randomizePosition(s));
        }}

        daftarSampah.forEach((data) => {{
          const el = document.createElement('div');
          el.className = 'floating-trash';
          el.innerHTML = `<div class="emoji">${{data.emoji}}</div><div class="lbl">${{data.label}}</div>`;
          arena.appendChild(el);

          const state = {{
            el: el,
            type: data.type,
            label: data.label,
            x: 0, y: 0, vx: 0.3, vy: 0.3,
            angle: 0,
            vAngle: (Math.random() - 0.5) * 0.15,
            isDragging: false,
            solved: false
          }};
          randomizePosition(state);
          itemsState.push(state);

          let offsetX = 0, offsetY = 0;

          el.addEventListener('pointerdown', (e) => {{
            if (state.solved) return;
            state.isDragging = true;
            el.setPointerCapture(e.pointerId);
            el.classList.add('dragging');
            offsetX = e.clientX - state.x;
            offsetY = e.clientY - state.y;
            binsDrawer.classList.add('active');
          }});

          el.addEventListener('pointermove', (e) => {{
            if (!state.isDragging) return;
            state.x = e.clientX - offsetX;
            state.y = e.clientY - offsetY;
            el.style.left = state.x + 'px';
            el.style.top = state.y + 'px';

            const rect = el.getBoundingClientRect();
            const cx = rect.left + rect.width / 2;
            const cy = rect.top + rect.height / 2;

            bins.forEach(b => {{
              const br = b.getBoundingClientRect();
              if (cx >= br.left && cx <= br.right && cy >= br.top && cy <= br.bottom) {{
                b.classList.add('hovered');
              }} else {{
                b.classList.remove('hovered');
              }}
            }});
          }});

          el.addEventListener('pointerup', (e) => {{
            if (!state.isDragging) return;
            state.isDragging = false;
            el.releasePointerCapture(e.pointerId);
            el.classList.remove('dragging');

            const rect = el.getBoundingClientRect();
            const cx = rect.left + rect.width / 2;
            const cy = rect.top + rect.height / 2;

            let targetBin = null;
            bins.forEach(b => {{
              b.classList.remove('hovered');
              const br = b.getBoundingClientRect();
              if (cx >= br.left && cx <= br.right && cy >= br.top && cy <= br.bottom) {{
                targetBin = b;
              }}
            }});

            binsDrawer.classList.remove('active');

            if (targetBin) {{
              const binType = targetBin.getAttribute('data-bin');
              if (binType === state.type) {{
                playFx('ok');
                state.solved = true;
                el.style.display = 'none';
                terkumpul++;
                scoreBadge.innerText = `${{terkumpul}} / ${{totalSampah}}`;
                burstConfetti(cx, cy, 65);

                if (terkumpul === totalSampah) {{
                  playFx('winall');
                  burstConfetti(window.innerWidth * 0.3, window.innerHeight * 0.4, 70);
                  burstConfetti(window.innerWidth * 0.7, window.innerHeight * 0.4, 70);
                  hintPill.classList.add('celebrate');
                  hintPill.innerHTML = '🎉 Yeay sudah selesai & benar semua! Sampah baru segera muncul lagi...';
                  setTimeout(() => {{
                    respawnAllIcons();
                  }}, 2600);
                }} else {{
                  hintPill.innerHTML = `🎉 Benar! ${{state.label}} masuk tong ${{binType.toUpperCase()}}!`;
                }}
              }} else {{
                playFx('err');
                sadText.innerText = `😢 Yah salah tong! "${{state.label}}" adalah sampah ${{state.type.toUpperCase()}}, bukan ${{binType.toUpperCase()}}!`;
                sadModal.classList.add('show');
                state.y = Math.min(state.y, window.innerHeight * 0.45);
                setTimeout(() => {{
                  sadModal.classList.remove('show');
                }}, 1400);
              }}
            }}
          }});
        }});

        function animateLoop() {{
          const mobile = isMobileView();
          const itemW = mobile ? 58 : 92;
          const itemH = mobile ? 64 : 100;
          const maxW = window.innerWidth - itemW - 6;
          const minTop = mobile ? 170 : 164;
          const maxH = window.innerHeight - itemH - (mobile ? 44 : 34);

          itemsState.forEach(s => {{
            if (s.solved || s.isDragging) return;

            s.x += s.vx;
            s.y += s.vy;
            s.angle += s.vAngle;

            if (s.x <= 6) {{ s.x = 6; s.vx *= -1; }}
            if (s.x >= maxW) {{ s.x = maxW; s.vx *= -1; }}
            if (s.y <= minTop) {{ s.y = minTop; s.vy *= -1; }}
            if (s.y >= maxH) {{ s.y = maxH; s.vy *= -1; }}
            if (s.angle > 8 || s.angle < -8) {{ s.vAngle *= -1; }}

            s.el.style.left = s.x + 'px';
            s.el.style.top = s.y + 'px';
            s.el.style.transform = `rotate(${{s.angle}}deg)`;
          }});

          cCtx.clearRect(0, 0, cCanvas.width, cCanvas.height);
          for (let i = confettis.length - 1; i >= 0; i--) {{
            const p = confettis[i];
            p.x += p.vx;
            p.y += p.vy;
            p.vy += 0.38;
            p.alpha -= 0.015;
            p.rot += 7;
            if (p.alpha <= 0) {{
              confettis.splice(i, 1);
            }} else {{
              cCtx.save();
              cCtx.globalAlpha = p.alpha;
              cCtx.translate(p.x, p.y);
              cCtx.rotate(p.rot * Math.PI / 180);
              cCtx.fillStyle = p.color;
              cCtx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
              cCtx.restore();
            }}
          }}

          requestAnimationFrame(animateLoop);
        }}
        requestAnimationFrame(animateLoop);
      </script>
    </body>
    </html>
    """

    if st.button("MASUK"):
        st.session_state["tampil_menu_tengah"] = True
        st.rerun()

    components.html(html_fullscreen, height=900, scrolling=False)

def render_pill_menu_item(asset_names, label, key, on_click_fn, fallback_bg):
    b64 = get_transparent_asset_b64(asset_names, tol=32, pad=4, cache_ver="v34")
    if b64:
        st.markdown(
            f'<div class="pill-img-holder"><img src="{b64}" alt="{label}"></div>',
            unsafe_allow_html=True
        )
        if st.button(label, key=key, use_container_width=True):
            on_click_fn()
    else:
        st.markdown(
            f"""
            <style>
            div[data-testid="stElementContainer"]:has(#fb_{key}) + div[data-testid="stElementContainer"] button {{
                background: {fallback_bg} !important;
                color: #ffffff !important;
                border: 3px solid #0f172a !important;
                box-shadow: 0 5px 0 #0f172a !important;
                border-radius: 999px !important;
                height: 68px !important;
                font-size: 20px !important;
                font-weight: 700 !important;
            }}
            </style>
            <div id="fb_{key}"></div>
            """,
            unsafe_allow_html=True
        )
        if st.button(label, key=key, use_container_width=True):
            on_click_fn()

def render_nav_asset_button(label, key, on_click_fn, is_active=False, asset_variant="nav"):
    if asset_variant == "game":
        asset_b64 = get_transparent_asset_b64(
            GAME_NAV_ASSET_NAMES, tol=32, pad=4, crop_right_pill=True, cache_ver="v34"
        ) or get_transparent_asset_b64(NAV_ASSET_NAMES, tol=32, pad=4, cache_ver="v34")
    else:
        asset_b64 = get_transparent_asset_b64(NAV_ASSET_NAMES, tol=32, pad=4, cache_ver="v34")

    if asset_b64:
        active_cls = " nav-pill-active" if is_active else ""
        variant_cls = " nav-pill-game" if asset_variant == "game" else ""
        st.markdown(
            f'<div class="nav-pill-holder{active_cls}{variant_cls}"><img src="{asset_b64}" alt="{label}"></div>',
            unsafe_allow_html=True
        )
        if st.button(label, key=key, use_container_width=True):
            on_click_fn()
    else:
        if st.button(
            label,
            key=key,
            use_container_width=True,
            type="primary" if is_active else "secondary"
        ):
            on_click_fn()

def tampilkan_menu_tengah():
    banner_b64 = get_transparent_asset_b64(MENU_BANNER_NAMES, cache_ver="v34") or get_cropped_logo_b64(find_asset_path(LOGO_TIM_NAMES))
    if banner_b64:
        st.markdown(
            f'<div class="menu-banner-wrap"><img src="{banner_b64}" class="menu-banner-img" alt="SIGHT Menu"></div>',
            unsafe_allow_html=True
        )

    def buka_vision():
        st.session_state["tampil_menu_tengah"] = False
        st.session_state["intro_selesai"] = True
        st.session_state["halaman_aktif"] = "vision"
        st.rerun()

    def buka_monitor():
        st.session_state["tampil_menu_tengah"] = False
        st.session_state["intro_selesai"] = True
        st.session_state["halaman_aktif"] = "monitor"
        st.rerun()

    def buka_game():
        st.session_state["tampil_menu_tengah"] = False
        st.rerun()

    render_pill_menu_item(BTN_VISION_NAMES, "AI Camera Vision", "menu_btn_vision", buka_vision, "#84cc16")
    render_pill_menu_item(BTN_MONITOR_NAMES, "Smart Monitoring Warga", "menu_btn_monitor", buka_monitor, "#f472b6")
    render_pill_menu_item(BTN_GAME_NAMES, "Kembali ke Game Pilah", "menu_btn_game", buka_game, "#facc15")

    st.markdown(
        '<div class="menu-watermark">by SIGHT Team UNBAN</div>',
        unsafe_allow_html=True
    )

# ==========================================
# 5. COMPUTER SMART VISION SAMPAH (GEMINI AI)
# ==========================================
def analisis_dengan_gemini(img):
    """Mengirim foto ke Gemini Vision API beserta estimasi lama terurai dan poin pengolahan dinamis."""
    try:
        from google import genai
        from google.genai import types

        api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return None

        client = genai.Client(api_key=api_key)

        prompt = (
            "Periksa benda utama pada foto ini. Tentukan apakah ini SAMPAH atau BUKAN SAMPAH.\n"
            "Pilih kategori HANYA salah satu dari: Organik, Anorganik, B3, atau Bukan Sampah.\n"
            "- Organik: sisa makanan, buah, sayur, daun kering, tulang, ampas kopi/teh.\n"
            "- Anorganik: sampah gelas/botol plastik, kaleng bekas, kardus, kertas, karet, kantong plastik.\n"
            "- B3: baterai bekas, lampu rusak, limbah elektronik rusak, bahan kimia, cat, obat kedaluwarsa.\n"
            "- Bukan Sampah: hewan, manusia/wajah, gedung, rumah, pohon hidup, kendaraan, "
            "pemandangan, makanan/minuman yang masih layak, atau benda normal lainnya yang bukan sampah.\n"
            "Berikan estimasi kasar lama waktu terurai alami (contoh: '±2 minggu – 6 bulan', '±450 tahun'). "
            "Jika Bukan Sampah, isi lama_terurai dengan '-'.\n"
            "Berikan 2 poin pengolahan/pemanfaatan yang SPESIFIK, INFORMATIF, dan BERVARIASI sesuai bendanya.\n"
            "Jawab HANYA dalam format JSON valid tanpa markdown:\n"
            '{"kategori": "Organik|Anorganik|B3|Bukan Sampah", '
            '"nama_benda": "nama benda singkat dalam bahasa Indonesia", '
            '"confidence": 95, '
            '"saran_singkat": "1 kalimat penjelasan singkat", '
            '"kreasi_upcycle": "1 kalimat ide pemanfaatan ulang jika Anorganik, atau kosongkan jika Bukan Sampah", '
            '"lama_terurai": "contoh: ±2 minggu – 6 bulan", '
            '"poin_olah": ["Judul Metode 1: Penjelasan singkat padat.", "Judul Metode 2: Penjelasan singkat padat."]}'
        )

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=[prompt, img],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.7
            )
        )

        hasil = json.loads(response.text.strip())
        kategori = hasil.get("kategori", "Bukan Sampah")
        if kategori not in ["Organik", "Anorganik", "B3", "Bukan Sampah"]:
            kategori = "Bukan Sampah"

        nama_benda = hasil.get("nama_benda", "Objek tidak dikenal")
        conf = float(hasil.get("confidence", 90.0))
        saran_singkat = hasil.get("saran_singkat", "")
        kreasi_upcycle = hasil.get("kreasi_upcycle", "")
        lama_urai = hasil.get("lama_terurai", "-")
        poin_olah = hasil.get("poin_olah", [])
        if not isinstance(poin_olah, list):
            poin_olah = []
        return kategori, nama_benda, conf, saran_singkat, kreasi_upcycle, lama_urai, poin_olah
    except Exception:
        return None

def generate_pesan_warga_ai(nama_pemilik, sudah_memilah, total_poin):
    """Membuat kata-kata singkat & acak untuk pemilik rumah menggunakan Gemini AI."""
    fallback_pilah = [
        f"Keren, {nama_pemilik}! Sampahmu rapi terpilah, lingkungan makin asri!",
        f"Mantap! Konsistensi {nama_pemilik} memilah sampah bantu bumi lebih sehat.",
        f"Terima kasih, {nama_pemilik}! Terus pilah sampah & kumpulkan lebih banyak poin!",
        f"Hebat! Rumah {nama_pemilik} jadi contoh baik pengelolaan sampah di lingkungan.",
        f"Top banget! Poinmu sekarang {total_poin} berkat rajin memilah sampah."
    ]
    fallback_tidak = [
        f"Yuk {nama_pemilik}, mulai pilah sampah dari rumah hari ini!",
        f"Belum sempat memilah? Pisahkan organik & anorganik biar poinmu naik!",
        f"Langkah kecil {nama_pemilik} memilah sampah sangat berarti bagi lingkungan.",
        f"Ayo coba pilah sampah minggu ini dan kumpulkan poin pertamamu!",
        f"Sampah terpilah = lingkungan bersih + poin bertambah. Yuk mulai, {nama_pemilik}!"
    ]

    try:
        from google import genai
        from google.genai import types

        api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            return random.choice(fallback_pilah if sudah_memilah else fallback_tidak)

        client = genai.Client(api_key=api_key)
        kondisi = (
            "SUDAH rajin memilah sampah (beri apresiasi singkat & penyemangat)"
            if sudah_memilah
            else "BELUM/TIDAK memilah sampah (beri ajakan ramah & motivasi tanpa menyalahkan)"
        )
        variasi = random.choice(["ceria", "hangat", "singkat padat", "santun"])

        prompt = (
            f"Buat 1 kalimat pesan singkat (maksimal 15 kata) berbahasa Indonesia dengan gaya {variasi} "
            f"untuk pemilik rumah bernama {nama_pemilik} yang {kondisi}. "
            f"Total poin saat ini: {total_poin}. Langsung tulis kalimatnya saja tanpa tanda kutip."
        )

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.9)
        )
        pesan = (response.text or "").strip().strip('"')
        return pesan if pesan else random.choice(fallback_pilah if sudah_memilah else fallback_tidak)
    except Exception:
        return random.choice(fallback_pilah if sudah_memilah else fallback_tidak)

def get_logo_tim_html(height_px=54):
    logo_path = find_asset_path(LOGO_TIM_NAMES)
    logo_b64 = get_cropped_logo_b64(logo_path) if logo_path else None
    if logo_b64:
        return f'<img src="{logo_b64}" style="height:{height_px}px;width:auto;object-fit:contain;">'
    return '<span style="font-size:40px;">🌱</span>'

def fitur_smart_vision():
    logo_html = get_logo_tim_html(height_px=54)
    cam_frame_b64 = get_transparent_asset_b64(CAM_FRAME_NAMES, tol=28, pad=2, cache_ver="v34")

    st.markdown(f"""
        <div class="eco-banner">
            <div>
                <h3>📸 Computer Smart Vision Sampah</h3>
                <p>Deteksi cerdas kategori sampah & panduan pemanfaatan ulang berbasis AI</p>
            </div>
            <div>{logo_html}</div>
        </div>
    """, unsafe_allow_html=True)

    c_tog1, c_tog2 = st.columns(2)
    with c_tog1:
        st.toggle("🔊 Aktifkan Suara Hasil Analisis", value=True, key="suara_aktif")
    with c_tog2:
        st.toggle("🎙️ Panduan Suara Arah Kamera", value=True, key="voice_guidance_aktif")

    metode = st.radio(
        "Pilih Sumber Gambar Sampah:",
        ["📷 Ambil Foto Kamera", "🖼️ Unggah Gambar dari Galeri"],
        horizontal=True
    )

    if "Kamera" in metode:
        alas_cls = "cam-24-alas" if cam_frame_b64 else "cam-24-alas fallback"
        alas_style = f'style="background-image: url(\'{cam_frame_b64}\');"' if cam_frame_b64 else ""

        st.markdown(
            f'<div class="cam-stage-wrap"><div class="{alas_cls}" {alas_style}></div></div>',
            unsafe_allow_html=True
        )

        jepretan = st.camera_input(
            "Kamera Sampah",
            label_visibility="collapsed",
            key="cam_vision_input"
        )

        if st.session_state.get("voice_guidance_aktif", True) and st.session_state.get("suara_aktif", True):
            components.html(
                """
                <script>
                    (function() {
                        let lastSpoken = '';
                        let lastTime = 0;

                        function speak(text) {
                            const now = Date.now();
                            if (text === lastSpoken && now - lastTime < 6000) return;
                            if (now - lastTime < 3500) return;
                            lastSpoken = text;
                            lastTime = now;
                            if ('speechSynthesis' in window) {
                                window.speechSynthesis.cancel();
                                const u = new SpeechSynthesisUtterance(text);
                                u.lang = 'id-ID';
                                window.speechSynthesis.speak(u);
                            }
                        }

                        const canvas = document.createElement('canvas');
                        canvas.width = 64;
                        canvas.height = 48;
                        const ctx = canvas.getContext('2d');

                        setInterval(() => {
                            try {
                                const parentDoc = window.parent.document;
                                const video = parentDoc.querySelector('[data-testid="stCameraInput"] video');
                                if (!video || video.readyState < 2) return;
                                ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
                                const data = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
                                let sum = 0, count = 0;
                                for (let i = 0; i < data.length; i += 4) {
                                    sum += 0.299 * data[i] + 0.587 * data[i+1] + 0.114 * data[i+2];
                                    count++;
                                }
                                const avgLuma = sum / Math.max(count, 1);
                                if (avgLuma < 45) {
                                    speak('Terlalu gelap, nyalakan lampu atau pindah ke tempat terang.');
                                } else if (avgLuma > 235) {
                                    speak('Terlalu terang, kurangi silau pada kamera.');
                                } else {
                                    speak('Cahaya pas. Arahkan sampah ke tengah frame lalu ambil foto.');
                                }
                            } catch (e) {}
                        }, 2500);
                    })();
                </script>
                """,
                height=0,
                scrolling=False,
            )

        if jepretan is not None:
            if st.session_state.get("last_cam_capture_id") != jepretan.file_id:
                st.session_state["last_cam_capture_id"] = jepretan.file_id
                putar_panduan_suara_browser("Foto tertangkap, sedang dianalisis.", key_id="captured")
            st.session_state["vision_img_bytes"] = jepretan.getvalue()
            st.session_state["vision_img_caption"] = "Foto dari Kamera"

        with st.expander("🔍 Opsional: unggah gambar dari galeri"):
            upload_opt = st.file_uploader(
                "Unggah foto sampah (JPG/PNG)",
                type=["jpg", "jpeg", "png"],
                key="upload_vision_optional"
            )
            if upload_opt is not None:
                st.session_state["vision_img_bytes"] = upload_opt.getvalue()
                st.session_state["vision_img_caption"] = upload_opt.name
    else:
        upload_galeri = st.file_uploader(
            "Unggah foto sampah (JPG/PNG)",
            type=["jpg", "jpeg", "png"],
            key="upload_vision_main"
        )
        if upload_galeri is not None:
            st.session_state["vision_img_bytes"] = upload_galeri.getvalue()
            st.session_state["vision_img_caption"] = upload_galeri.name

    img_bytes = st.session_state.get("vision_img_bytes")
    if img_bytes is not None:
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        col_img, col_act = st.columns([1, 1.25])
        with col_img:
            st.image(
                img,
                caption=st.session_state.get("vision_img_caption", "Sampah yang Dipindai"),
                use_container_width=True
            )
            if st.button("🔄 Ganti / Hapus Foto", key="btn_reset_vision_img"):
                st.session_state.pop("vision_img_bytes", None)
                st.session_state.pop("vision_img_caption", None)
                st.rerun()

        with col_act:
            gif_gambar_1 = render_chibi_gif(role="ready", height_px=190)
            st.markdown(f"""
                <div class="chibi-clean-wrap">
                    {gif_gambar_1}
                    <div class="chibi-prompt-text">
                        Hmm... sampah apa ya ini? Klik tombol di bawah untuk analisis!
                    </div>
                </div>
            """, unsafe_allow_html=True)
            mulai_scan = st.button("🔍 Analisis Sampah Sekarang", use_container_width=True)

            st.markdown("""
                <div class="tips-card">
                    <div class="tips-title">💡 Panduan Cepat & Tips Scan</div>
                    <div class="tips-badges">
                        <span class="tips-badge tb-org">🌿 Organik · Tong Hijau</span>
                        <span class="tips-badge tb-anorg">♻️ Anorganik · Tong Biru</span>
                        <span class="tips-badge tb-b3">☣️ B3 · Tong Merah</span>
                    </div>
                    <ul class="tips-list">
                        <li>Pastikan sampah terlihat jelas & cukup cahaya.</li>
                        <li>Arahkan kamera dekat ke satu jenis benda utama.</li>
                        <li>Aktifkan volume perangkat agar panduan suara terdengar.</li>
                    </ul>
                </div>
            """, unsafe_allow_html=True)

        if mulai_scan:
            nama_benda = None
            saran_ai = ""
            kreasi_ai = ""
            lama_urai = "-"
            poin_olah_ai = []

            placeholder_load = st.empty()
            gif_gambar_4 = render_chibi_gif(role="loading", height_px=165)

            with placeholder_load.container():
                st.markdown(f"""
                    <div class="chibi-clean-wrap">
                        {gif_gambar_4}
                        <h4 style="color:#0284c7;margin:8px 0 4px 0;font-weight:800;">
                            ☕ Sebentar ya, sedang menganalisis gambarmu...
                        </h4>
                    </div>
                """, unsafe_allow_html=True)
                prog = st.progress(0)

                hasil_ai = analisis_dengan_gemini(img)
                if hasil_ai is not None:
                    kategori, nama_benda, conf, saran_ai, kreasi_ai, lama_urai, poin_olah_ai = hasil_ai
                else:
                    img_small = img.resize((60, 60))
                    px = list(img_small.getdata())
                    r = sum(p[0] for p in px) / len(px)
                    g = sum(p[1] for p in px) / len(px)
                    b = sum(p[2] for p in px) / len(px)
                    if g >= r and g >= b:
                        kategori, conf, lama_urai = "Organik", 70.0, "±2 minggu – 6 bulan"
                    elif b >= r:
                        kategori, conf, lama_urai = "Anorganik", 70.0, "±50 – 450 tahun"
                    else:
                        kategori, conf, lama_urai = "B3", 70.0, "±100 – 1.000 tahun"

                for step_i in range(1, 11):
                    time.sleep(0.25)
                    prog.progress(step_i * 10)

            placeholder_load.empty()

            gif_gambar_2 = render_chibi_gif(role="noted", height_px=145)
            gif_gambar_3 = render_chibi_gif(role="tea", height_px=145)

            st.markdown(f"""
                <div class="result-duo-row">
                    <div class="result-duo-item">
                        {gif_gambar_2}
                        <span class="result-duo-caption">📝 Catatan Klasifikasi</span>
                    </div>
                    <div class="result-duo-item">
                        {gif_gambar_3}
                        <span class="result-duo-caption">🍵 Saran Pengolahan</span>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            lama_urai_suara = format_lama_urai_suara(lama_urai)
            info_urai = f"Estimasi lama terurai secara alami: {lama_urai_suara}. " if lama_urai_suara else ""

            if kategori == "Organik":
                saran_judul = "🌿 Sampah ORGANIK (Tong Hijau)"
                if poin_olah_ai:
                    daftar_poin = poin_olah_ai
                else:
                    pool_organik = [
                        "Eco-Enzyme: Fermentasikan dengan gula merah dan air selama 3 bulan untuk cairan pembersih serbaguna.",
                        "Pupuk Bokashi: Campur dengan dedak dan EM4 di wadah kedap udara menjadi pupuk padat bernutrisi.",
                        "Vermikompos (Cacing Tanah): Jadikan pakan cacing tanah untuk menghasilkan kascing berkualitas tinggi.",
                        "Kompos Takakura: Olah di keranjang berlubang dengan bantalan sekam agar cepat menjadi humus.",
                        "Biokonversi Maggot BSF: Cocok dijadikan pakan maggot untuk menghasilkan kasgot (pupuk padat).",
                        "Komposter Ember Tumpuk: Bisa diolah menjadi Pupuk Organik Cair (POC) untuk tanaman pekarangan."
                    ]
                    daftar_poin = random.sample(pool_organik, 2)

                saran_detail = "\n".join(
                    f"- **{p.split(':', 1)[0].strip()}:** {p.split(':', 1)[1].strip()}" if ":" in p else f"- {p}"
                    for p in daftar_poin
                )
                st.success(f"### {saran_judul} (Akurasi: {conf:.1f}%)\n{saran_detail}")
                teks_poin = " ".join(daftar_poin)
                info_objek = f"Ini terdeteksi sebagai {nama_benda}, termasuk sampah organik. " if nama_benda else "Hasil analisis menunjukkan sampah organik. "
                putar_suara_hasil(f"{info_objek}Buang ke tong hijau. {info_urai}{teks_poin}")

            elif kategori == "Anorganik":
                saran_judul = "♻️ Sampah ANORGANIK (Tong Biru)"
                if poin_olah_ai:
                    saran_detail = "\n".join(
                        f"- **{p.split(':', 1)[0].strip()}:** {p.split(':', 1)[1].strip()}" if ":" in p else f"- {p}"
                        for p in poin_olah_ai
                    )
                    teks_kreasi = " ".join(poin_olah_ai)
                else:
                    teks_kreasi = (
                        kreasi_ai
                        if kreasi_ai
                        else "Bersihkan benda ini lalu manfaatkan kembali sesuai bentuk dan fungsinya."
                    )
                    saran_detail = f"- **Kreasi Upcycle:** {teks_kreasi}"
                st.info(f"### {saran_judul} (Akurasi: {conf:.1f}%)\n{saran_detail}")
                info_objek = f"Ini terdeteksi sebagai {nama_benda}, termasuk sampah anorganik. " if nama_benda else "Hasil analisis menunjukkan sampah anorganik. "
                putar_suara_hasil(f"{info_objek}Buang ke tong biru. {info_urai}{teks_kreasi}")

            elif kategori == "Bukan Sampah":
                nama_tampil = nama_benda if nama_benda else "objek lain"
                saran_judul = f"🚫 Bukan Sampah — Ini adalah {nama_tampil}"
                saran_detail = (
                    f"{saran_ai}"
                    if saran_ai
                    else f"Objek yang dipindai adalah **{nama_tampil}**, bukan termasuk kategori sampah."
                )
                st.warning(f"### {saran_judul} (Keyakinan: {conf:.1f}%)\n{saran_detail}")
                putar_suara_hasil(
                    f"Ini bukan sampah. Ini adalah {nama_tampil}. Silakan arahkan kamera ke foto sampah."
                )

            else:
                saran_judul = "☣️ Sampah B3 / Berbahaya (Tong Merah)"
                if poin_olah_ai:
                    daftar_poin = poin_olah_ai
                else:
                    daftar_poin = [
                        "Isolasi Khusus: Simpan baterai atau lampu rusak di kotak kering terpisah agar logam berat tidak mencemari air tanah.",
                        "Drop-Box RW: Serahkan ke titik kumpul khusus limbah elektronik kelurahan."
                    ]
                saran_detail = "\n".join(
                    f"- **{p.split(':', 1)[0].strip()}:** {p.split(':', 1)[1].strip()}" if ":" in p else f"- {p}"
                    for p in daftar_poin
                )
                st.warning(f"### {saran_judul} (Akurasi: {conf:.1f}%)\n{saran_detail}")
                teks_poin = " ".join(daftar_poin)
                info_objek = f"Perhatian, ini terdeteksi sebagai {nama_benda}, termasuk sampah B3 berbahaya. " if nama_benda else "Perhatian, ini termasuk sampah B3 berbahaya. "
                putar_suara_hasil(f"{info_objek}Pisahkan ke tong merah. {info_urai}{teks_poin}")

            if kategori != "Bukan Sampah":
                st.markdown(f"""
                    <div style="
                        background: rgba(255, 255, 255, 0.88);
                        border: 1.5px solid rgba(56, 189, 248, 0.55);
                        border-radius: 14px;
                        padding: 12px 16px;
                        margin-top: 8px;
                        margin-bottom: 6px;
                        display: flex;
                        align-items: center;
                        justify-content: space-between;
                        gap: 12px;
                    ">
                        <div>
                            <div style="font-size:12.5px;font-weight:700;color:#334155;">⏳ Estimasi Lama Terurai Alami (AI)</div>
                            <div style="font-family:'Nunito',sans-serif;font-size:20px;font-weight:900;color:#0284c7;">{lama_urai}</div>
                        </div>
                        <div style="font-size:11.5px;color:#475569;text-align:right;">Perkiraan edukatif<br>berdasarkan jenis material</div>
                    </div>
                """, unsafe_allow_html=True)

            if nama_benda:
                st.caption(f"🔎 Objek terdeteksi: **{nama_benda}** — {saran_ai}")

            conn_v = sqlite3.connect(DB_VISION)
            cv = conn_v.cursor()
            cv.execute(
                "INSERT INTO riwayat_vision (waktu, kategori, confidence, saran_olah) VALUES (?, ?, ?, ?)",
                (datetime.now().strftime("%Y-%m-%d %H:%M"), kategori, round(conf, 1), saran_judul)
            )
            conn_v.commit()
            conn_v.close()

    with st.expander("🕒 Riwayat Pemindaian Smart Vision"):
        conn_v = sqlite3.connect(DB_VISION)
        df_v = pd.read_sql_query(
            "SELECT waktu AS Waktu, kategori AS Kategori, confidence AS 'Keyakinan (%)', saran_olah AS Rekomendasi FROM riwayat_vision ORDER BY id DESC LIMIT 10",
            conn_v
        )
        conn_v.close()
        if not df_v.empty:
            st.dataframe(df_v, use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada riwayat pemindaian kamera.")

# ==========================================
# 6. TAMPILAN KHUSUS WARGA (SCAN QR / LOGIN)
# ==========================================
def tampilkan_profil_warga(uname):
    conn = sqlite3.connect(DB_WARGA)
    c = conn.cursor()
    c.execute(
        "SELECT username, nama_lengkap, rw, rt, rt_rw, poin, status_edukasi, info_pemilik FROM warga WHERE username = ?",
        (uname,)
    )
    w_data = c.fetchone()
    df_hist = pd.read_sql_query(
        "SELECT waktu AS Waktu, jenis_sampah AS 'Jenis Sampah', berat_kg AS 'Berat (Kg)', poin_didapat AS 'Poin' FROM setoran WHERE username = ? ORDER BY id ASC",
        conn, params=(uname,)
    )
    conn.close()

    if not w_data:
        st.error(f"Data warga `{uname}` tidak ditemukan.")
        return

    u_name, nama_pemilik, rw_val, rt_val, rt_rw_val, total_poin, status_edu, _ = w_data
    wilayah_str = f"RW {rw_val} / RT {rt_val}" if rw_val and rt_val else rt_rw_val

    if not df_hist.empty:
        mask_tidak_pilah = df_hist["Jenis Sampah"].str.contains("Belum Terpilah|Tidak Memilah", case=False, na=False)
        sudah_memilah = bool((~mask_tidak_pilah).any()) and (status_edu == "Sudah Teredukasi")
    else:
        sudah_memilah = (status_edu == "Sudah Teredukasi")

    session_msg_key = f"ai_msg_{u_name}_{sudah_memilah}_{total_poin}"
    if session_msg_key not in st.session_state:
        st.session_state[session_msg_key] = generate_pesan_warga_ai(
            nama_pemilik, sudah_memilah, total_poin
        )
    info_teks = st.session_state[session_msg_key]

    st.markdown(f"""
        <div class="owner-card">
            <div class="owner-label">🏠 Kartu Digital Pemilik Rumah</div>
            <div class="owner-name">{nama_pemilik}</div>
            <div class="owner-meta">{u_name} &nbsp;•&nbsp; {wilayah_str} &nbsp;•&nbsp; {status_edu}</div>
            <div class="owner-info-box">
                💬 {info_teks}
            </div>
        </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    col1.metric("💰 Total Poin Terkumpul", f"{total_poin} Poin")
    col2.metric("📋 Status Edukasi Pilah", status_edu)

    st.subheader("📊 Perbandingan Poin")
    if not df_hist.empty:
        mask_tidak = df_hist["Jenis Sampah"].str.contains("Belum Terpilah|Tidak Memilah", case=False, na=False)
        poin_pilah = int(df_hist.loc[~mask_tidak, "Poin"].fillna(0).sum())
        poin_tidak_pilah = int(df_hist.loc[mask_tidak, "Poin"].fillna(0).sum())
        kali_pilah = int((~mask_tidak).sum())
        kali_tidak_pilah = int(mask_tidak.sum())
    else:
        poin_pilah = int(total_poin) if sudah_memilah else 0
        poin_tidak_pilah = 0
        kali_pilah = 0
        kali_tidak_pilah = 0

    total_bar = max(poin_pilah + poin_tidak_pilah, 1)
    pct_pilah = (poin_pilah / total_bar) * 100
    pct_tidak = (poin_tidak_pilah / total_bar) * 100

    st.markdown(f"""
        <div style="background:rgba(255,255,255,0.86);border:1px solid rgba(56,189,248,0.55);border-radius:14px;padding:14px 16px;margin-bottom:14px;">
            <div style="margin-bottom:12px;">
                <div style="display:flex;justify-content:space-between;font-size:13.5px;font-weight:700;margin-bottom:5px;">
                    <span>✅ Sudah Memilah ({kali_pilah}x)</span>
                    <span style="color:#10b981;">{poin_pilah} Poin</span>
                </div>
                <div style="width:100%;height:14px;background:rgba(15,23,42,0.12);border-radius:999px;overflow:hidden;">
                    <div style="width:{pct_pilah:.1f}%;height:100%;background:linear-gradient(90deg,#10b981,#22c55e);border-radius:999px;"></div>
                </div>
            </div>
            <div>
                <div style="display:flex;justify-content:space-between;font-size:13.5px;font-weight:700;margin-bottom:5px;">
                    <span>⚠️ Tidak Memilah ({kali_tidak_pilah}x)</span>
                    <span style="color:#ef4444;">{poin_tidak_pilah} Poin</span>
                </div>
                <div style="width:100%;height:14px;background:rgba(15,23,42,0.12);border-radius:999px;overflow:hidden;">
                    <div style="width:{pct_tidak:.1f}%;height:100%;background:linear-gradient(90deg,#ef4444,#f97316);border-radius:999px;"></div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.subheader("🎁 Penukaran Poin ke Produk Olahan")
    pilihan_tukar = st.selectbox("Pilih Hasil Komposter / Maggot BSF:", [
        "Pupuk Kasgot 1 Kg (50 Poin)",
        "Pupuk Organik Cair / POC 500 ml (40 Poin)",
        "Bibit Sayuran Hidroponik (30 Poin)"
    ])
    biaya = 50 if "50" in pilihan_tukar else (40 if "40" in pilihan_tukar else 30)

    if st.button("Tukar Poin Sekarang"):
        if total_poin >= biaya:
            conn = sqlite3.connect(DB_WARGA)
            c = conn.cursor()
            c.execute("UPDATE warga SET poin = poin - ? WHERE username = ?", (biaya, u_name))
            conn.commit()
            conn.close()
            st.success(f"Penukaran **{pilihan_tukar}** berhasil! Tunjukkan layar ini ke petugas pos RW.")
            st.rerun()
        else:
            st.warning("Poin belum mencukupi. Terus pilah sampah dari rumah ya!")

    st.subheader("📜 Riwayat Setoran Terakhir")
    if not df_hist.empty:
        st.dataframe(df_hist.iloc[::-1], use_container_width=True, hide_index=True)
    else:
        st.caption("Belum ada riwayat setoran tercatat.")

# ==========================================
# 7. SMART MONITORING SAMPAH WARGA
# ==========================================
def fitur_monitoring_warga():
    logo_html = get_logo_tim_html(height_px=54)

    st.markdown(f"""
        <div class="eco-banner">
            <div>
                <h3>📊 Smart Monitoring Sampah Warga</h3>
                <p>Digital Green Ledger — Pantau Poin Pilah Sampah & Status Edukasi Kelurahan</p>
            </div>
            <div>{logo_html}</div>
        </div>
    """, unsafe_allow_html=True)

    query_warga = st.query_params.get("warga", None)
    if query_warga and not st.session_state.get("logged_in"):
        q_fmt = format_username(query_warga)
        conn = sqlite3.connect(DB_WARGA)
        c = conn.cursor()
        c.execute(
            "SELECT username, nama_lengkap, rt_rw, poin, status_edukasi FROM warga WHERE username = ?",
            (q_fmt,)
        )
        user_qr = c.fetchone()
        conn.close()
        if user_qr:
            st.session_state["logged_in"] = True
            st.session_state["role"] = "warga"
            st.session_state["user_data"] = user_qr

    if not st.session_state.get("logged_in"):
        mode_login = st.radio(
            "Pilih Akses Masuk:",
            [
                "📝 Daftar / Registrasi Warga",
                "🔑 Login Warga",
                "🛡️ Petugas / Kader Lingkungan"
            ],
            horizontal=True
        )

        if "Daftar" in mode_login or "Registrasi" in mode_login:
            st.subheader("Tambah Warga Baru")
            with st.form("reg_warga_awal_form", clear_on_submit=True):
                r_u_raw = st.text_input("Username Warga (otomatis diawali '@', contoh: @budi01):")
                r_pw = st.text_input("Password Warga (minimal 4 karakter):", type="password")
                r_n = st.text_input("Nama Lengkap Pemilik Rumah:")
                c_rw, c_rt = st.columns(2)
                with c_rw:
                    r_rw = st.text_input("RW (contoh: 06):")
                with c_rt:
                    r_rt = st.text_input("RT (contoh: 04):")
                submit_reg = st.form_submit_button("Simpan Warga Baru")

            if submit_reg:
                r_u = format_username(r_u_raw)
                pw_clean = (r_pw or "").strip()
                rw_clean = r_rw.strip()
                rt_clean = r_rt.strip()
                if r_u and len(pw_clean) >= 4 and r_n.strip() and rw_clean and rt_clean:
                    gabung_rtrw = f"RW {rw_clean} / RT {rt_clean}"
                    try:
                        conn = sqlite3.connect(DB_WARGA)
                        c = conn.cursor()
                        c.execute(
                            """INSERT INTO warga
                               (username, password_hash, nama_lengkap, rw, rt, rt_rw, poin, status_edukasi, info_pemilik)
                               VALUES (?, ?, ?, ?, ?, ?, 0, 'Belum Teredukasi', 'Terima kasih sudah berpartisipasi memilah sampah dari rumah!')""",
                            (r_u, hash_password(pw_clean), r_n.strip(), rw_clean, rt_clean, gabung_rtrw)
                        )
                        conn.commit()
                        conn.close()
                        st.session_state["last_registered_warga"] = r_u
                        st.success(f"Registrasi berhasil! **{r_n.strip()}** (`{r_u}`) — {gabung_rtrw} sudah terdaftar.")
                    except sqlite3.IntegrityError:
                        st.error(f"Username `{r_u}` sudah terdaftar.")
                elif r_u and r_n.strip() and rw_clean and rt_clean and len(pw_clean) < 4:
                    st.warning("Password minimal 4 karakter.")
                else:
                    st.warning("Isi Username, Password, Nama Lengkap, RW, dan RT terlebih dahulu.")

            last_u = st.session_state.get("last_registered_warga")
            if last_u:
                conn = sqlite3.connect(DB_WARGA)
                c = conn.cursor()
                c.execute(
                    "SELECT username, nama_lengkap, rt_rw, poin, status_edukasi FROM warga WHERE username = ?",
                    (last_u,)
                )
                reg_user = c.fetchone()
                conn.close()

                if reg_user:
                    qr_url = build_qr_url(last_u)
                    qr_bytes = generate_qr_png_bytes(qr_url)
                    st.divider()
                    st.subheader("🏷️ Stiker Kode QR Rumah Warga")
                    cq1, cq2 = st.columns([1, 1.8])
                    with cq1:
                        if qr_bytes:
                            st.image(qr_bytes, caption=f"QR {last_u}", use_container_width=True)
                            safe_fname = last_u.lstrip("@")
                            st.download_button(
                                label="⬇️ Download QR Stiker (PNG)",
                                data=qr_bytes,
                                file_name=f"QR_SIGHT_{safe_fname}.png",
                                mime="image/png",
                                use_container_width=True
                            )
                    with cq2:
                        st.markdown(
                            f"**Nama Pemilik:** {reg_user[1]}  \n"
                            f"**Username:** `{reg_user[0]}`  \n"
                            f"**Wilayah:** {reg_user[2]}  \n"
                            f"**Link Scan:** `{qr_url}`"
                        )
                        if st.button("Masuk ke Profil Warga Ini", use_container_width=True):
                            st.session_state["logged_in"] = True
                            st.session_state["role"] = "warga"
                            st.session_state["user_data"] = reg_user
                            st.rerun()

        elif "Login Warga" in mode_login:
            st.subheader("Login Warga")
            st.caption("Akun bawaan contoh: `@budi01`, `@siti02`, `@dedi03` (Password: `1234`)")
            u_warga_raw = st.text_input("Username Warga (contoh: `@budi01`):", key="login_warga_user")
            p_warga = st.text_input("Password Warga:", type="password", key="login_warga_pw")

            if st.button("Masuk ke Profil Warga", use_container_width=True):
                u_warga = format_username(u_warga_raw)
                pw_hash_input = hash_password(p_warga.strip())
                conn = sqlite3.connect(DB_WARGA)
                c = conn.cursor()
                c.execute(
                    "SELECT username, password_hash, nama_lengkap, rt_rw, poin, status_edukasi FROM warga WHERE username = ?",
                    (u_warga,)
                )
                row_w = c.fetchone()

                if row_w:
                    stored_hash = (row_w[1] or "").strip()
                    valid = False
                    if stored_hash:
                        valid = (pw_hash_input == stored_hash)
                    else:
                        if p_warga.strip() == "1234":
                            valid = True
                            c.execute(
                                "UPDATE warga SET password_hash = ? WHERE username = ?",
                                (hash_password("1234"), u_warga)
                            )
                            conn.commit()
                    conn.close()

                    if valid:
                        st.session_state["logged_in"] = True
                        st.session_state["role"] = "warga"
                        st.session_state["user_data"] = (
                            row_w[0], row_w[2], row_w[3], row_w[4], row_w[5]
                        )
                        st.rerun()
                    else:
                        st.error("Password warga salah.")
                else:
                    conn.close()
                    st.error(f"Username `{u_warga}` tidak ditemukan.")

        else:
            st.caption("Login Petugas default: Username `agus` | Password `1234`")
            u_staff = st.text_input("Username Petugas:").strip().lower()
            p_staff = st.text_input("Password Petugas:", type="password").strip()
            if st.button("Masuk Dashboard Petugas", use_container_width=True):
                if u_staff == "agus" and p_staff == "1234":
                    st.session_state["logged_in"] = True
                    st.session_state["role"] = "petugas"
                    st.session_state["staff_name"] = "Agus (Kader Lingkungan)"
                    st.rerun()
                else:
                    st.error("Username atau password petugas tidak sesuai.")
        return

    c_info, c_out = st.columns([3.5, 1])
    with c_info:
        if st.session_state["role"] == "warga":
            st.write(f"👤 Warga: **{st.session_state['user_data'][1]}** (`{st.session_state['user_data'][0]}`)")
        else:
            st.write(f"🛡️ Petugas Aktif: **{st.session_state['staff_name']}**")
    with c_out:
        if st.button("Keluar"):
            st.session_state["logged_in"] = False
            st.query_params.clear()
            st.rerun()

    st.divider()

    if st.session_state["role"] == "warga":
        tampilkan_profil_warga(st.session_state["user_data"][0])

    else:
        tab1, tab2, tab3 = st.tabs(["➕ Input Setoran", "✏️ Kelola Data Warga", "📈 Dasbor Analitik"])

        with tab1:
            conn = sqlite3.connect(DB_WARGA)
            df_w = pd.read_sql_query("SELECT username, nama_lengkap, rw, rt, rt_rw FROM warga", conn)
            conn.close()

            if df_w.empty:
                st.warning("Belum ada data warga. Tambahkan warga terlebih dahulu di tab Kelola Data Warga.")
            else:
                map_w = {
                    f"{r['nama_lengkap']} ({r['username']}) - RW {r['rw']} / RT {r['rt']}": r['username']
                    for _, r in df_w.iterrows()
                }
                sel_w = st.selectbox("Pilih Nama Warga:", list(map_w.keys()))
                jenis_sampah = st.selectbox("jenis sampah:", [
                    "Organik Terpilah (Kompos / Maggot BSF)",
                    "Anorganik Terpilah (Plastik / Kertas / Logam)",
                    "B3 Terpilah (Baterai / Elektronik)",
                    "Belum Terpilah (0 Poin)"
                ])
                berat_kg = st.number_input("Berat Sampah (Kg):", min_value=0.1, max_value=200.0, value=1.0, step=0.1)

                if st.button("Simpan Setoran Warga", use_container_width=True):
                    if "Belum Terpilah" in jenis_sampah:
                        poin_add = 0
                        edu_stat = "Perlu Pendampingan"
                    elif "Anorganik" in jenis_sampah:
                        poin_add = int(berat_kg * 20)
                        edu_stat = "Sudah Teredukasi"
                    else:
                        poin_add = int(berat_kg * 15)
                        edu_stat = "Sudah Teredukasi"

                    u_target = map_w[sel_w]
                    conn = sqlite3.connect(DB_WARGA)
                    c = conn.cursor()
                    c.execute(
                        "INSERT INTO setoran (username, jenis_sampah, berat_kg, poin_didapat, waktu, petugas) VALUES (?, ?, ?, ?, ?, ?)",
                        (u_target, jenis_sampah, berat_kg, poin_add, datetime.now().strftime("%Y-%m-%d %H:%M"), st.session_state["staff_name"])
                    )
                    c.execute(
                        "UPDATE warga SET poin = poin + ?, status_edukasi = ? WHERE username = ?",
                        (poin_add, edu_stat, u_target)
                    )
                    conn.commit()
                    conn.close()
                    st.success(f"Data tersimpan! Warga memperoleh **+{poin_add} Poin** ({edu_stat}).")

        with tab2:
            st.subheader("Tambah Warga Baru")
            with st.form("add_warga_form", clear_on_submit=True):
                f_u_raw = st.text_input("Username Warga (otomatis diawali '@', contoh: @budi01):")
                f_pw = st.text_input("Password Warga (minimal 4 karakter):", type="password")
                f_n = st.text_input("Nama Lengkap Pemilik Rumah:")
                c_rw, c_rt = st.columns(2)
                with c_rw:
                    f_rw = st.text_input("RW (contoh: 06):")
                with c_rt:
                    f_rt = st.text_input("RT (contoh: 04):")
                if st.form_submit_button("Simpan Warga Baru"):
                    f_u = format_username(f_u_raw)
                    pw_clean = (f_pw or "").strip()
                    rw_clean = f_rw.strip()
                    rt_clean = f_rt.strip()
                    if f_u and len(pw_clean) >= 4 and f_n.strip() and rw_clean and rt_clean:
                        gabung_rtrw = f"RW {rw_clean} / RT {rt_clean}"
                        try:
                            conn = sqlite3.connect(DB_WARGA)
                            c = conn.cursor()
                            c.execute(
                                """INSERT INTO warga
                                   (username, password_hash, nama_lengkap, rw, rt, rt_rw, poin, status_edukasi, info_pemilik)
                                   VALUES (?, ?, ?, ?, ?, ?, 0, 'Belum Teredukasi', '')""",
                                (f_u, hash_password(pw_clean), f_n.strip(), rw_clean, rt_clean, gabung_rtrw)
                            )
                            conn.commit()
                            conn.close()
                            st.success(f"Warga **{f_n.strip()}** (`{f_u}`) di **{gabung_rtrw}** berhasil ditambahkan! QR Code stiker rumah sudah siap di bawah.")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error(f"Username `{f_u}` sudah terdaftar.")
                    elif f_u and f_n.strip() and rw_clean and rt_clean and len(pw_clean) < 4:
                        st.warning("Password minimal 4 karakter.")
                    else:
                        st.warning("Isi Username, Password, Nama Lengkap, RW, dan RT terlebih dahulu.")

            st.subheader("🏷️ Stiker Kode QR Rumah Warga")
            conn = sqlite3.connect(DB_WARGA)
            df_all = pd.read_sql_query(
                "SELECT username, nama_lengkap, rw, rt, rt_rw, poin, status_edukasi, info_pemilik FROM warga",
                conn
            )
            conn.close()

            if not df_all.empty:
                target_qr = st.selectbox(
                    "Pilih Warga untuk Lihat / Unduh QR Stiker Rumah:",
                    df_all["username"].tolist(),
                    key="pilih_qr_warga"
                )
                row_qr = df_all[df_all["username"] == target_qr].iloc[0]
                qr_url = build_qr_url(target_qr)
                qr_bytes = generate_qr_png_bytes(qr_url)

                cq1, cq2 = st.columns([1, 1.8])
                with cq1:
                    if qr_bytes:
                        st.image(qr_bytes, caption=f"QR {row_qr['username']}", use_container_width=True)
                        safe_fname = row_qr['username'].lstrip('@')
                        st.download_button(
                            label="⬇️ Download QR Stiker (PNG)",
                            data=qr_bytes,
                            file_name=f"QR_SIGHT_{safe_fname}.png",
                            mime="image/png",
                            use_container_width=True
                        )
                    else:
                        st.warning("Tambahkan `qrcode` ke `requirements.txt` agar gambar QR muncul otomatis.")
                with cq2:
                    st.markdown(f"""
                        **Nama Pemilik:** {row_qr['nama_lengkap']}  
                        **Username:** `{row_qr['username']}`  
                        **Wilayah:** RW {row_qr['rw']} / RT {row_qr['rt']}  
                        **Link Scan:** `{qr_url}`
                    """)
                    st.caption("Saat warga scan QR ini dari HP, tampilan profil pemilik rumah, pesan singkat acak dari AI, total poin, dan grafik perbandingan poin akan langsung terbuka.")

            st.divider()
            st.subheader("Edit / Hapus Data Warga")
            st.dataframe(
                df_all[["username", "nama_lengkap", "rw", "rt", "poin", "status_edukasi"]],
                use_container_width=True,
                hide_index=True
            )

            if not df_all.empty:
                target_edit = st.selectbox("Pilih Username Warga untuk Diedit:", df_all["username"].tolist())
                row_cur = df_all[df_all["username"] == target_edit].iloc[0]

                c_ed1, c_ed2 = st.columns(2)
                with c_ed1:
                    edit_nama = st.text_input("Ubah Nama:", value=str(row_cur["nama_lengkap"]))
                    edit_rw = st.text_input("Ubah RW:", value=str(row_cur["rw"]))
                    edit_rt = st.text_input("Ubah RT:", value=str(row_cur["rt"]))
                with c_ed2:
                    edit_poin = st.number_input("Ubah Poin:", value=int(row_cur["poin"] or 0), step=5)
                    opsi_edu = ["Sudah Teredukasi", "Belum Teredukasi", "Perlu Pendampingan"]
                    cur_edu = str(row_cur["status_edukasi"])
                    edit_edu = st.selectbox(
                        "Status Edukasi:",
                        opsi_edu,
                        index=opsi_edu.index(cur_edu) if cur_edu in opsi_edu else 0
                    )

                b_upd, b_del = st.columns(2)
                with b_upd:
                    if st.button("💾 Simpan Perubahan", use_container_width=True):
                        gabung_baru = f"RW {edit_rw.strip()} / RT {edit_rt.strip()}"
                        conn = sqlite3.connect(DB_WARGA)
                        c = conn.cursor()
                        c.execute(
                            """UPDATE warga
                               SET nama_lengkap=?, rw=?, rt=?, rt_rw=?, poin=?, status_edukasi=?
                               WHERE username=?""",
                            (edit_nama.strip(), edit_rw.strip(), edit_rt.strip(), gabung_baru, edit_poin, edit_edu, target_edit)
                        )
                        conn.commit()
                        conn.close()
                        st.success("Data warga diperbarui!")
                        st.rerun()
                with b_del:
                    if st.button("🗑️ Hapus Warga", use_container_width=True):
                        conn = sqlite3.connect(DB_WARGA)
                        c = conn.cursor()
                        c.execute("DELETE FROM warga WHERE username=?", (target_edit,))
                        c.execute("DELETE FROM setoran WHERE username=?", (target_edit,))
                        conn.commit()
                        conn.close()
                        st.warning(f"Warga `{target_edit}` dihapus.")
                        st.rerun()

        with tab3:
            conn = sqlite3.connect(DB_WARGA)
            df_setor = pd.read_sql_query(
                "SELECT id, username, jenis_sampah, berat_kg, poin_didapat, waktu, petugas FROM setoran ORDER BY id DESC",
                conn
            )
            df_wstat = pd.read_sql_query(
                "SELECT username, nama_lengkap, rw, rt, poin, status_edukasi FROM warga",
                conn
            )
            conn.close()

            tot_kg = df_setor["berat_kg"].sum() if not df_setor.empty else 0.0
            tot_kk = len(df_wstat)
            tot_edu = len(df_wstat[df_wstat["status_edukasi"] == "Sudah Teredukasi"])

            k1, k2, k3 = st.columns(3)
            k1.metric("Total Sampah Terkelola", f"{tot_kg:.1f} Kg")
            k2.metric("Partisipasi Warga", f"{tot_kk} KK")
            k3.metric("Kepatuhan Pilah", f"{tot_edu}/{tot_kk} KK")

            if not df_setor.empty:
                st.subheader("Rekapitulasi per Jenis Sampah")
                rekap_jenis = df_setor.groupby("jenis_sampah")["berat_kg"].sum().reset_index()
                st.bar_chart(rekap_jenis.set_index("jenis_sampah"))
                st.dataframe(df_setor, use_container_width=True, hide_index=True)

# ==========================================
# 8. MAIN ROUTER
# ==========================================
def main():
    init_databases()

    query_warga = st.query_params.get("warga", None)
    if query_warga:
        st.session_state["loading_selesai"] = True
        st.session_state["video_selesai"] = True
        st.session_state["intro_selesai"] = True
        st.session_state["tampil_menu_tengah"] = False
        st.session_state["halaman_aktif"] = "monitor"
        apply_global_css(mode="app")
        fitur_monitoring_warga()
        return

    if "loading_selesai" not in st.session_state:
        st.session_state["loading_selesai"] = False
    if "video_selesai" not in st.session_state:
        st.session_state["video_selesai"] = False
    if "video_fog_transition" not in st.session_state:
        st.session_state["video_fog_transition"] = False
    if "intro_selesai" not in st.session_state:
        st.session_state["intro_selesai"] = False
    if "tampil_menu_tengah" not in st.session_state:
        st.session_state["tampil_menu_tengah"] = False
    if "halaman_aktif" not in st.session_state:
        st.session_state["halaman_aktif"] = "vision"

    if not st.session_state["loading_selesai"]:
        apply_global_css(mode="loading")
        tampilkan_loading_screen()
        st.stop()

    if not st.session_state["video_selesai"]:
        apply_global_css(mode="video")
        tampilkan_intro_video()
        st.stop()

    if st.session_state["tampil_menu_tengah"]:
        apply_global_css(mode="menu")
        tampilkan_menu_tengah()
        st.stop()

    if not st.session_state["intro_selesai"]:
        apply_global_css(mode="intro")
        tampilkan_intro_fullscreen()
        st.stop()

    apply_global_css(mode="app")

    col_title, col_back = st.columns([3.0, 1.4])
    with col_title:
        logo_path = find_asset_path(LOGO_TIM_NAMES)
        logo_b64 = get_cropped_logo_b64(logo_path) if logo_path else None
        if logo_b64:
            st.markdown(
                f'<div style="display:flex;align-items:center;gap:12px;">'
                f'<img src="{logo_b64}" style="height:46px;width:auto;">'
                f'<h2 class="sight-brand-title" style="margin:0;color:#0369a1;font-weight:900;letter-spacing:2px;">SIGHT</h2>'
                f'</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown('<h2 class="sight-brand-title" style="margin:0;color:#0369a1;font-weight:900;">🌱 SIGHT</h2>', unsafe_allow_html=True)
    with col_back:
        def kembali_ke_game():
            st.session_state["intro_selesai"] = False
            st.session_state["tampil_menu_tengah"] = False
            st.rerun()

        render_nav_asset_button(
            "🎮 Main Game Pilah",
            "nav_btn_game",
            kembali_ke_game,
            is_active=False,
            asset_variant="game"
        )

    nav1, nav2, _ = st.columns([1.0, 1.45, 1.45])
    with nav1:
        def pilih_vision():
            st.session_state["halaman_aktif"] = "vision"
            st.rerun()

        render_nav_asset_button(
            "📸 AI Camera Vision",
            "nav_btn_vision",
            pilih_vision,
            is_active=(st.session_state["halaman_aktif"] == "vision"),
            asset_variant="nav"
        )
    with nav2:
        def pilih_monitor():
            st.session_state["halaman_aktif"] = "monitor"
            st.rerun()

        render_nav_asset_button(
            "📊 Smart Monitoring Warga",
            "nav_btn_monitor",
            pilih_monitor,
            is_active=(st.session_state["halaman_aktif"] == "monitor"),
            asset_variant="nav"
        )

    st.divider()

    if st.session_state["halaman_aktif"] == "vision":
        fitur_smart_vision()
    else:
        fitur_monitoring_warga()

    st.markdown(
        '<div style="text-align:center;margin-top:28px;font-size:12px;font-weight:700;opacity:0.65;">by SIGHT Team UNBAN</div>',
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()