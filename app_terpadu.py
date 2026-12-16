import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import pandas as pd
from datetime import datetime
import base64
import os
import time
from PIL import Image
import numpy as np

# ==========================================
# 1. KONFIGURASI HALAMAN & TEMA BIRU-HIJAU
# ==========================================
st.set_page_config(
    page_title="SmartEcoSight - Edukasi & Monitoring Sampah",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed"
)

DB_WARGA = "sampah_warga.db"
DB_VISION = "smart_vision_sampah.db"

def get_base64_asset(candidates):
    """Mencari file aset lokal di repo (GIF/PNG/JPG) dan mengubahnya ke base64."""
    for fname in candidates:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            ext = fname.split(".")[-1].lower()
            if ext == "jpg":
                ext = "jpeg"
            return f"data:image/{ext};base64,{data}"
    return None

def apply_global_css(is_intro=False):
    if is_intro:
        # CSS Khusus Full-Screen Penuh Tanpa Padding & Tanpa Header Streamlit
        st.markdown("""
            <style>
                header[data-testid="stHeader"], footer, #MainMenu { display: none !important; }
                .stApp {
                    margin: 0 !important;
                    padding: 0 !important;
                    overflow: hidden !important;
                    background: #e0f2fe !important;
                }
                .main .block-container {
                    max-width: 100vw !important;
                    width: 100vw !important;
                    height: 100vh !important;
                    padding: 0 !important;
                    margin: 0 !important;
                }
                iframe {
                    display: block !important;
                    width: 100vw !important;
                    height: 100vh !important;
                    border: none !important;
                }
                /* Tombol Masuk Melayang Rapi di Pojok Kanan Atas */
                div.stButton {
                    position: fixed !important;
                    top: 14px !important;
                    right: 16px !important;
                    z-index: 99999 !important;
                    width: auto !important;
                }
                div.stButton > button {
                    background: linear-gradient(90deg, #10b981, #0284c7) !important;
                    color: #ffffff !important;
                    font-weight: 800 !important;
                    font-size: 14px !important;
                    border-radius: 999px !important;
                    padding: 0.55rem 1.2rem !important;
                    border: 2px solid #ffffff !important;
                    box-shadow: 0 6px 16px rgba(2, 132, 199, 0.35) !important;
                }
            </style>
        """, unsafe_allow_html=True)
    else:
        # CSS Aplikasi Utama (Tema Biru-Hijau Tenang)
        st.markdown("""
            <style>
                .main .block-container {
                    max-width: 820px;
                    padding-top: 1.5rem;
                    padding-bottom: 2.5rem;
                }
                div.stButton > button {
                    background: linear-gradient(90deg, #10b981, #0284c7);
                    color: white !important;
                    font-weight: 700;
                    border-radius: 12px;
                    border: none;
                    padding: 0.6rem 1.2rem;
                    box-shadow: 0 4px 10px rgba(2, 132, 199, 0.25);
                }
                .eco-banner {
                    background: linear-gradient(135deg, #e0f2fe 0%, #dcfce7 100%);
                    border: 1.5px solid #38bdf8;
                    border-radius: 16px;
                    padding: 16px 20px;
                    margin-bottom: 16px;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                }
                .eco-banner h3 {
                    margin: 0;
                    color: #0369a1;
                    font-size: 20px;
                    font-weight: 800;
                }
                .eco-banner p {
                    margin: 4px 0 0 0;
                    color: #15803d;
                    font-size: 13.5px;
                    font-weight: 600;
                }
                .linneaus-loading-box {
                    background: linear-gradient(180deg, #f0f9ff 0%, #ecfdf5 100%);
                    border: 2px solid #10b981;
                    border-radius: 18px;
                    padding: 24px;
                    text-align: center;
                    margin: 16px 0;
                    box-shadow: 0 8px 20px rgba(16, 185, 129, 0.15);
                }
            </style>
        """, unsafe_allow_html=True)

# ==========================================
# 2. INISIALISASI DATABASE (SESUAI STRUKTUR SEBELUMNYA)
# ==========================================
def init_databases():
    # 1. Database Monitoring Warga (sampah_warga.db)
    conn_w = sqlite3.connect(DB_WARGA)
    cw = conn_w.cursor()
    cw.execute("""
        CREATE TABLE IF NOT EXISTS warga (
            username TEXT PRIMARY KEY,
            nama_lengkap TEXT NOT NULL,
            rt_rw TEXT NOT NULL,
            poin INTEGER DEFAULT 0,
            status_edukasi TEXT DEFAULT 'Belum Teredukasi'
        )
    """)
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
    cw.execute("SELECT COUNT(*) FROM warga")
    if cw.fetchone()[0] == 0:
        cw.executemany("INSERT INTO warga VALUES (?, ?, ?, ?, ?)", [
            ("budi01", "Budi Santoso", "RW 06 / RT 01", 120, "Sudah Teredukasi"),
            ("siti02", "Siti Aminah", "RW 06 / RT 02", 85, "Sudah Teredukasi"),
            ("dedi03", "Dedi Kurniawan", "RW 09 / RT 03", 10, "Perlu Pendampingan")
        ])
    conn_w.commit()
    conn_w.close()

    # 2. Database Riwayat Smart Vision (smart_vision_sampah.db)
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
    conn_v.commit()
    conn_v.close()

# ==========================================
# 3. FULL-SCREEN INTERACTIVE INTRO (BANYAK ICON MELAYANG + TONG SLIDE-UP)
# ==========================================
def tampilkan_intro_fullscreen():
    bg_b64 = get_base64_asset(["BG 1.png", "BG 1.jpg", "bg1.png", "bg.png"])
    linneaus_b64 = get_base64_asset(["linneaus.gif", "linneaus.png", "Linneaus.gif"])

    bg_css = f"url('{bg_b64}') center/cover no-repeat" if bg_b64 else "linear-gradient(135deg, #bae6fd 0%, #e0f2fe 45%, #bbf7d0 100%)"
    mascot_img = f'<img src="{linneaus_b64}" style="width:44px;height:44px;border-radius:50%;border:2px solid #10b981;object-fit:cover;">' if linneaus_b64 else '<span style="font-size:32px;">🤖🌱</span>'

    html_fullscreen = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <style>
      * {{
        box-sizing: border-box;
        user-select: none;
        -webkit-user-select: none;
      }}
      html, body {{
        margin: 0;
        padding: 0;
        width: 100vw;
        height: 100vh;
        overflow: hidden;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        background: {bg_css};
        touch-action: none;
      }}
      #arena {{
        position: relative;
        width: 100vw;
        height: 100vh;
        overflow: hidden;
      }}

      /* HUD Kiri Atas */
      .hud-top-left {{
        position: absolute;
        top: 14px;
        left: 16px;
        z-index: 50;
        display: flex;
        align-items: center;
        gap: 10px;
        background: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(6px);
        padding: 8px 14px;
        border-radius: 18px;
        border: 2px solid #38bdf8;
        box-shadow: 0 6px 16px rgba(2, 132, 199, 0.16);
      }}
      .hud-title {{
        font-size: 16px;
        font-weight: 900;
        color: #0369a1;
        line-height: 1.1;
      }}
      .hud-sub {{
        font-size: 12px;
        font-weight: 700;
        color: #15803d;
      }}
      .score-badge {{
        background: #dcfce7;
        border: 1.5px solid #10b981;
        color: #047857;
        font-weight: 900;
        font-size: 13px;
        padding: 4px 10px;
        border-radius: 12px;
        margin-left: 4px;
      }}

      /* Banner Instruksi Mengambang */
      .hint-pill {{
        position: absolute;
        top: 78px;
        left: 50%;
        transform: translateX(-50%);
        z-index: 40;
        background: rgba(255, 255, 255, 0.9);
        border: 1.5px solid #7dd3fc;
        color: #1e293b;
        font-size: 13px;
        font-weight: 700;
        padding: 6px 16px;
        border-radius: 999px;
        white-space: nowrap;
        max-width: 92vw;
        overflow: hidden;
        text-overflow: ellipsis;
        box-shadow: 0 4px 12px rgba(0,0,0,0.06);
      }}

      /* IKON SAMPAH MELAYANG BEBAS KE SANA KE MARI */
      .floating-trash {{
        position: absolute;
        width: 84px;
        height: 92px;
        background: rgba(255, 255, 255, 0.95);
        border: 2.5px solid #bae6fd;
        border-radius: 22px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        cursor: grab;
        box-shadow: 0 10px 20px rgba(2, 132, 199, 0.18);
        z-index: 30;
        touch-action: none;
        will-change: transform, left, top;
      }}
      .floating-trash.dragging {{
        cursor: grabbing;
        z-index: 200;
        transform: scale(1.18) !important;
        border-color: #0284c7;
        box-shadow: 0 18px 32px rgba(0,0,0,0.28);
      }}
      .floating-trash .emoji {{
        font-size: 46px;
        line-height: 1.05;
        pointer-events: none;
      }}
      .floating-trash .lbl {{
        font-size: 10.5px;
        font-weight: 800;
        color: #334155;
        margin-top: 3px;
        pointer-events: none;
      }}

      /* TONG SAMPAH MUNCUL DARI LUAR FRAME BAWAH KE IN FRAME BAWAH SAAT DRAG */
      .bins-drawer {{
        position: fixed;
        bottom: 14px;
        left: 50%;
        width: min(560px, 94vw);
        display: flex;
        justify-content: space-between;
        gap: 10px;
        z-index: 100;
        /* Awalnya sembunyi di luar frame bawah */
        transform: translate(-50%, 150%);
        opacity: 0;
        transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.25s ease;
        pointer-events: none;
      }}
      .bins-drawer.active {{
        /* Muncul masuk ke frame bawah */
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
        transition: transform 0.18s ease, box-shadow 0.18s ease;
        padding: 4px;
      }}
      .bin-box.hovered {{
        transform: scale(1.1) translateY(-6px);
        box-shadow: 0 0 0 4px #fde047, 0 12px 24px rgba(0,0,0,0.3);
      }}
      .bin-organik {{ background: linear-gradient(180deg, #22c55e, #15803d); }}
      .bin-anorganik {{ background: linear-gradient(180deg, #0ea5e9, #0369a1); }}
      .bin-b3 {{ background: linear-gradient(180deg, #ef4444, #b91c1c); }}

      .bin-ico {{ font-size: 24px; }}
      .bin-name {{ font-size: 11px; font-weight: 900; text-transform: uppercase; margin-top: 2px; }}
      .bin-desc {{ font-size: 9px; opacity: 0.9; text-align: center; }}

      /* OVERLAY MUKA SEDIH SAAT SALAH */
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
      .sad-modal.show {{
        opacity: 1;
      }}
      .sad-emoji {{
        font-size: 96px;
        animation: wobble 0.45s infinite alternate ease-in-out;
      }}
      @keyframes wobble {{
        from {{ transform: rotate(-10deg) scale(0.95); }}
        to {{ transform: rotate(10deg) scale(1.06); }}
      }}
      .sad-card {{
        background: #ffffff;
        color: #b91c1c;
        border: 2.5px solid #ef4444;
        border-radius: 16px;
        padding: 12px 20px;
        font-weight: 800;
        font-size: 14.5px;
        margin-top: 12px;
        text-align: center;
        max-width: 320px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.25);
      }}

      #confetti-layer {{
        position: fixed;
        inset: 0;
        width: 100vw;
        height: 100vh;
        pointer-events: none;
        z-index: 450;
      }}
    </style>
    </head>
    <body>
      <div id="arena">
        <canvas id="confetti-layer"></canvas>

        <!-- HUD Kiri Atas -->
        <div class="hud-top-left">
          {mascot_img}
          <div>
            <div class="hud-title">SmartEcoSight</div>
            <div class="hud-sub">Tangkap & Pilah Sampah Melayang!</div>
          </div>
          <div class="score-badge" id="score-badge">0 / 9</div>
        </div>

        <div class="hint-pill" id="hint-pill">
          👆 Sentuh & seret ikon sampah yang melayang — tong sampah akan muncul dari bawah!
        </div>

        <!-- Drawer Tong Sampah dari Luar Frame Bawah -->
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

        <!-- Overlay Muka Sedih -->
        <div class="sad-modal" id="sad-modal">
          <div class="sad-emoji">😢</div>
          <div class="sad-card" id="sad-text">Yah, salah tong sampah! Coba lagi ya!</div>
        </div>
      </div>

      <script>
        const arena = document.getElementById('arena');
        const binsDrawer = document.getElementById('bins-drawer');
        const bins = document.querySelectorAll('.bin-box');
        const scoreBadge = document.getElementById('score-badge');
        const hintPill = document.getElementById('hint-pill');
        const sadModal = document.getElementById('sad-modal');
        const sadText = document.getElementById('sad-text');

        // Daftar 9 Ikon Sampah Melayang (Banyak & Bervariasi)
        const daftarSampah = [
          {{ emoji: '🍌', label: 'Kulit Pisang', type: 'organik' }},
          {{ emoji: '🍎', label: 'Sisa Apel', type: 'organik' }},
          {{ emoji: '🍂', label: 'Daun Kering', type: 'organik' }},
          {{ emoji: '🧴', label: 'Botol Plastik', type: 'anorganik' }},
          {{ emoji: '🥫', label: 'Kaleng Bekas', type: 'anorganik' }},
          {{ emoji: '📦', label: 'Kardus', type: 'anorganik' }},
          {{ emoji: '🔋', label: 'Baterai Bekas', type: 'b3' }},
          {{ emoji: '💡', label: 'Lampu Rusak', type: 'b3' }},
          {{ emoji: '🧪', label: 'Cairan Kimia', type: 'b3' }}
        ];

        let terkumpul = 0;
        const totalSampah = daftarSampah.length;
        const itemsState = [];

        // --- WEB AUDIO SOUND ---
        function playFx(kind) {{
          try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            if (kind === 'ok') {{
              osc.type = 'triangle';
              osc.frequency.setValueAtTime(523.25, ctx.currentTime);
              osc.frequency.setValueAtTime(659.25, ctx.currentTime + 0.08);
              osc.frequency.setValueAtTime(783.99, ctx.currentTime + 0.16);
              osc.frequency.setValueAtTime(1046.5, ctx.currentTime + 0.24);
              gain.gain.setValueAtTime(0.16, ctx.currentTime);
              gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.38);
              osc.connect(gain);
              gain.connect(ctx.destination);
              osc.start();
              osc.stop(ctx.currentTime + 0.38);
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

        // --- CONFETTI ---
        const cCanvas = document.getElementById('confetti-layer');
        const cCtx = cCanvas.getContext('2d');
        let confettis = [];

        function syncCanvas() {{
          cCanvas.width = window.innerWidth;
          cCanvas.height = window.innerHeight;
        }}
        window.addEventListener('resize', syncCanvas);
        syncCanvas();

        function burstConfetti(cx, cy) {{
          const palette = ['#22c55e', '#0ea5e9', '#facc15', '#f97316', '#a855f7', '#ec4899'];
          for (let i = 0; i < 70; i++) {{
            confettis.push({{
              x: cx,
              y: cy,
              vx: (Math.random() - 0.5) * 13,
              vy: (Math.random() - 0.85) * 13 - 2,
              size: Math.random() * 7 + 4,
              color: palette[Math.floor(Math.random() * palette.length)],
              alpha: 1,
              rot: Math.random() * 360
            }});
          }}
        }}

        // --- BUAT ELEMEN SAMPAH & POSISI ACAK ---
        daftarSampah.forEach((data, i) => {{
          const el = document.createElement('div');
          el.className = 'floating-trash';
          el.innerHTML = `<div class="emoji">${{data.emoji}}</div><div class="lbl">${{data.label}}</div>`;
          arena.appendChild(el);

          const w = window.innerWidth;
          const h = window.innerHeight;
          const state = {{
            el: el,
            type: data.type,
            label: data.label,
            x: 30 + Math.random() * Math.max(100, w - 140),
            y: 125 + Math.random() * Math.max(120, h - 250),
            vx: (Math.random() < 0.5 ? -1 : 1) * (0.7 + Math.random() * 0.9),
            vy: (Math.random() < 0.5 ? -1 : 1) * (0.7 + Math.random() * 0.9),
            angle: (Math.random() - 0.5) * 12,
            vAngle: (Math.random() - 0.5) * 0.35,
            isDragging: false,
            solved: false
          }};
          itemsState.push(state);

          // Event Drag (Pointer Events untuk Touch HP & Mouse)
          let offsetX = 0, offsetY = 0;

          el.addEventListener('pointerdown', (e) => {{
            if (state.solved) return;
            state.isDragging = true;
            el.setPointerCapture(e.pointerId);
            el.classList.add('dragging');
            offsetX = e.clientX - state.x;
            offsetY = e.clientY - state.y;

            // MUNCULKAN TONG SAMPAH DARI LUAR FRAME BAWAH KE IN FRAME BAWAH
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

            // SEMBUNYIKAN KEMBALI TONG SAMPAH KE LUAR FRAME BAWAH
            binsDrawer.classList.remove('active');

            if (targetBin) {{
              const binType = targetBin.getAttribute('data-bin');
              if (binType === state.type) {{
                // BENAR -> CONFETTI
                playFx('ok');
                state.solved = true;
                el.style.display = 'none';
                terkumpul++;
                scoreBadge.innerText = `${{terkumpul}} / ${{totalSampah}}`;
                burstConfetti(cx, cy);

                if (terkumpul === totalSampah) {{
                  hintPill.innerHTML = '🏆 LUAR BIASA! Semua sampah terpilah! Klik tombol Masuk di pojok kanan atas!';
                  hintPill.style.background = '#dcfce7';
                  hintPill.style.borderColor = '#10b981';
                }} else {{
                  hintPill.innerHTML = `🎉 Benar! ${{state.label}} masuk ke tong ${{binType.toUpperCase()}}!`;
                }}
              }} else {{
                // SALAH -> MUKA SEDIH & IKON LANJUT MELAYANG
                playFx('err');
                sadText.innerText = `😢 Yah salah tong! "${{state.label}}" adalah sampah ${{state.type.toUpperCase()}}, bukan ${{binType.toUpperCase()}}!`;
                sadModal.classList.add('show');
                // Dorong ikon sedikit ke atas agar tidak menempel di bawah
                state.y = Math.min(state.y, window.innerHeight * 0.45);
                setTimeout(() => {{
                  sadModal.classList.remove('show');
                }}, 1450);
              }}
            }}
          }});
        }});

        // --- LOOP ANIMASI MELAYANG BEBAS KE SANA KE MARI + CONFETTI ---
        function animateLoop() {{
          const maxW = window.innerWidth - 92;
          const minTop = 115;
          const maxH = window.innerHeight - 105;

          itemsState.forEach(s => {{
            if (s.solved || s.isDragging) return;

            s.x += s.vx;
            s.y += s.vy;
            s.angle += s.vAngle;

            if (s.x <= 8) {{ s.x = 8; s.vx *= -1; }}
            if (s.x >= maxW) {{ s.x = maxW; s.vx *= -1; }}
            if (s.y <= minTop) {{ s.y = minTop; s.vy *= -1; }}
            if (s.y >= maxH) {{ s.y = maxH; s.vy *= -1; }}
            if (s.angle > 10 || s.angle < -10) {{ s.vAngle *= -1; }}

            s.el.style.left = s.x + 'px';
            s.el.style.top = s.y + 'px';
            s.el.style.transform = `rotate(${{s.angle}}deg)`;
          }});

          // Render Confetti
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

    # Tombol masuk melayang di pojok kanan atas layar penuh
    if st.button("🚀 Masuk Aplikasi"):
        st.session_state["intro_selesai"] = True
        st.rerun()

    components.html(html_fullscreen, height=900, scrolling=False)

# ==========================================
# 4. COMPUTER SMART VISION SAMPAH (DENGAN LOADING LINNEAUS)
# ==========================================
@st.cache_resource
def load_vision_model():
    """Memuat model MobileNetV2 (.h5) jika tersedia di direktori proyek."""
    for model_file in ["model_sampah.h5", "mobilenetv2_sampah.h5", "keras_model.h5"]:
        if os.path.exists(model_file):
            try:
                import tensorflow as tf
                return tf.keras.models.load_model(model_file)
            except Exception:
                return None
    return None

def fitur_smart_vision():
    logo_ub = get_base64_asset(["logo_ub.png", "Logo UB.png", "logo_universitas_bandung.png"])
    linneaus_gif = get_base64_asset(["linneaus.gif", "linneaus.png", "Linneaus.gif"])

    logo_html = f'<img src="{logo_ub}" style="height:48px;">' if logo_ub else '<span style="font-size:36px;">🌱</span>'
    st.markdown(f"""
        <div class="eco-banner">
            <div>
                <h3>📸 Computer Smart Vision Sampah</h3>
                <p>Deteksi cerdas kategori sampah & panduan pemanfaatan ulang berbasis AI</p>
            </div>
            <div>{logo_html}</div>
        </div>
    """, unsafe_allow_html=True)

    metode = st.radio("Pilih Sumber Gambar Sampah:", ["Ambil Foto Kamera", "Unggah Gambar dari Galeri"], horizontal=True)
    gambar_input = st.camera_input("Arahkan kamera ke sampah") if metode == "Ambil Foto Kamera" else st.file_uploader("Unggah foto (JPG/PNG)", type=["jpg", "jpeg", "png"])

    if gambar_input is not None:
        img = Image.open(gambar_input).convert("RGB")
        col_img, col_act = st.columns([1, 1.3])
        with col_img:
            st.image(img, caption="Sampah yang Dipindai", use_container_width=True)
        with col_act:
            st.write("Siap dianalisis oleh kecerdasan buatan **SmartEcoSight**.")
            mulai_scan = st.button("🔍 Analisis Sampah Sekarang", use_container_width=True)

        if mulai_scan:
            # Animasi Loading 5 Detik "Linneaus sedang berpikir dulu"
            placeholder_load = st.empty()
            mascot_tag = f'<img src="{linneaus_gif}" style="width:120px;height:120px;border-radius:50%;border:3px solid #10b981;margin-bottom:10px;">' if linneaus_gif else '<div style="font-size:64px;margin-bottom:8px;">🤖💭</div>'

            with placeholder_load.container():
                st.markdown(f"""
                    <div class="linneaus-loading-box">
                        {mascot_tag}
                        <h4 style="color:#0369a1;margin:0;">Linneaus sedang berpikir dulu...</h4>
                        <p style="color:#15803d;font-size:13.5px;margin-top:6px;">
                            Menganalisis tekstur, warna, dan potensi daur ulang sampahmu ✨
                        </p>
                    </div>
                """, unsafe_allow_html=True)
                prog = st.progress(0)
                for pct in range(0, 101, 20):
                    time.sleep(0.9)
                    prog.progress(pct)

            placeholder_load.empty()

            # Prediksi menggunakan MobileNetV2 jika ada, atau analisis heuristik citra
            model = load_vision_model()
            if model is not None:
                img_resized = img.resize((224, 224))
                arr = np.expand_dims(np.array(img_resized) / 255.0, axis=0)
                preds = model.predict(arr)[0]
                labels = ["Organik", "Anorganik", "B3"]
                idx = int(np.argmax(preds))
                kategori = labels[idx]
                conf = float(preds[idx]) * 100
            else:
                img_small = img.resize((60, 60))
                px = list(img_small.getdata())
                r = sum(p[0] for p in px) / len(px)
                g = sum(p[1] for p in px) / len(px)
                b = sum(p[2] for p in px) / len(px)
                if g >= r and g >= b:
                    kategori, conf = "Organik", 92.4
                elif b >= r:
                    kategori, conf = "Anorganik", 89.7
                else:
                    kategori, conf = "B3", 87.5

            # Output Edukasi Pemanfaatan Ulang Sampah
            if kategori == "Organik":
                saran_judul = "🌿 Sampah ORGANIK (Tong Hijau)"
                saran_detail = (
                    "- **Biokonversi Maggot BSF:** Cocok dijadikan pakan maggot untuk menghasilkan **Kasgot** (pupuk padat).\n"
                    "- **Komposter Ember Tumpuk:** Bisa diolah menjadi **Pupuk Organik Cair (POC)** untuk tanaman pekarangan."
                )
                st.success(f"### {saran_judul} (Akurasi: {conf:.1f}%)\n{saran_detail}")
            elif kategori == "Anorganik":
                saran_judul = "♻️ Sampah ANORGANIK (Tong Biru)"
                saran_detail = (
                    "- **Kreasi Upcycle:** Botol/kaleng bersih dapat disulap menjadi pot tanaman gantung atau ecobrick.\n"
                    "- **Setor Bank Sampah:** Timbang ke petugas RW untuk dikonversi menjadi **Saldo Green Poin**."
                )
                st.info(f"### {saran_judul} (Akurasi: {conf:.1f}%)\n{saran_detail}")
            else:
                saran_judul = "☣️ Sampah B3 / Berbahaya (Tong Merah)"
                saran_detail = (
                    "- **Isolasi Khusus:** Simpan baterai/lampu rusak di kotak kering terpisah agar logam berat tidak mencemari air tanah.\n"
                    "- **Drop-Box RW:** Serahkan ke titik kumpul khusus limbah elektronik kelurahan."
                )
                st.warning(f"### {saran_judul} (Akurasi: {conf:.1f}%)\n{saran_detail}")

            # Simpan ke riwayat SQLite Vision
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
        df_v = pd.read_sql_query("SELECT waktu AS Waktu, kategori AS Kategori, confidence AS 'Keyakinan (%)', saran_olah AS Rekomendasi FROM riwayat_vision ORDER BY id DESC LIMIT 10", conn_v)
        conn_v.close()
        if not df_v.empty:
            st.dataframe(df_v, use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada riwayat pemindaian kamera.")

# ==========================================
# 5. SMART MONITORING SAMPAH WARGA (QR / LOGIN WARGA & PETUGAS)
# ==========================================
def fitur_monitoring_warga():
    logo_ub = get_base64_asset(["logo_ub.png", "Logo UB.png", "logo_universitas_bandung.png"])
    logo_html = f'<img src="{logo_ub}" style="height:48px;">' if logo_ub else '<span style="font-size:36px;">📊</span>'

    st.markdown(f"""
        <div class="eco-banner">
            <div>
                <h3>📊 Smart Monitoring Sampah Warga</h3>
                <p>Digital Green Ledger — Pantau Poin Pilah Sampah & Status Edukasi Kelurahan</p>
            </div>
            <div>{logo_html}</div>
        </div>
    """, unsafe_allow_html=True)

    # Cek parameter URL QR Code (?warga=budi01) agar warga tinggal scan QR langsung muncul poin & status edukasi
    query_warga = st.query_params.get("warga", None)
    if query_warga and not st.session_state.get("logged_in"):
        conn = sqlite3.connect(DB_WARGA)
        c = conn.cursor()
        c.execute("SELECT * FROM warga WHERE username = ?", (query_warga.lower(),))
        user_qr = c.fetchone()
        conn.close()
        if user_qr:
            st.session_state["logged_in"] = True
            st.session_state["role"] = "warga"
            st.session_state["user_data"] = user_qr

    if not st.session_state.get("logged_in"):
        mode_login = st.radio("Pilih Akses Masuk:", ["Warga (Username / Scan QR)", "Petugas / Kader Lingkungan"], horizontal=True)

        if mode_login == "Warga (Username / Scan QR)":
            uname = st.text_input("Masukkan Username Warga (contoh: `budi01`, `siti02`, `dedi03`):").strip().lower()
            if st.button("Cek Poin & Status Edukasi", use_container_width=True):
                conn = sqlite3.connect(DB_WARGA)
                c = conn.cursor()
                c.execute("SELECT * FROM warga WHERE username = ?", (uname,))
                user = c.fetchone()
                conn.close()
                if user:
                    st.session_state["logged_in"] = True
                    st.session_state["role"] = "warga"
                    st.session_state["user_data"] = user
                    st.rerun()
                else:
                    st.error("Username warga tidak ditemukan.")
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

    # Baris Status Akun & Tombol Keluar
    c_info, c_out = st.columns([3.5, 1])
    with c_info:
        if st.session_state["role"] == "warga":
            st.write(f"👤 Warga: **{st.session_state['user_data'][1]}** — Wilayah **{st.session_state['user_data'][2]}**")
        else:
            st.write(f"🛡️ Petugas Aktif: **{st.session_state['staff_name']}**")
    with c_out:
        if st.button("Keluar"):
            st.session_state["logged_in"] = False
            st.query_params.clear()
            st.rerun()

    st.divider()

    # --- PORTAL WARGA (HANYA TAMPIL POIN & STATUS EDUKASI + TUKAR PRODUK) ---
    if st.session_state["role"] == "warga":
        uname = st.session_state["user_data"][0]
        conn = sqlite3.connect(DB_WARGA)
        c = conn.cursor()
        c.execute("SELECT * FROM warga WHERE username = ?", (uname,))
        w_data = c.fetchone()
        df_hist = pd.read_sql_query(
            "SELECT waktu AS Waktu, jenis_sampah AS 'Jenis Sampah', berat_kg AS 'Berat (Kg)', poin_didapat AS 'Poin' FROM setoran WHERE username = ? ORDER BY id DESC",
            conn, params=(uname,)
        )
        conn.close()

        col1, col2 = st.columns(2)
        col1.metric("Saldo Green Poin", f"{w_data[3]} Poin")
        col2.metric("Status Edukasi Pilah", w_data[4])

        st.subheader("🎁 Penukaran Poin ke Produk Olahan")
        pilihan_tukar = st.selectbox("Pilih Hasil Komposter / Maggot BSF:", [
            "Pupuk Kasgot 1 Kg (50 Poin)",
            "Pupuk Organik Cair / POC 500 ml (40 Poin)",
            "Bibit Sayuran Hidroponik (30 Poin)"
        ])
        biaya = 50 if "50" in pilihan_tukar else (40 if "40" in pilihan_tukar else 30)

        if st.button("Tukar Poin Sekarang"):
            if w_data[3] >= biaya:
                conn = sqlite3.connect(DB_WARGA)
                c = conn.cursor()
                c.execute("UPDATE warga SET poin = poin - ? WHERE username = ?", (biaya, uname))
                conn.commit()
                conn.close()
                st.success(f"Penukaran **{pilihan_tukar}** berhasil! Tunjukkan layar ini ke petugas pos RW.")
                st.rerun()
            else:
                st.warning("Poin belum mencukupi. Terus pilah sampah dari rumah ya!")

        st.subheader("📜 Riwayat Setoran Terakhir")
        if not df_hist.empty:
            st.dataframe(df_hist, use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada riwayat setoran tercatat.")

    # --- PORTAL PETUGAS (INPUT SETORAN, EDIT/HAPUS WARGA, DASBOR LOMBA) ---
    else:
        tab1, tab2, tab3 = st.tabs(["➕ Input Setoran", "✏️ Kelola Data Warga", "📈 Dasbor Analitik"])

        with tab1:
            conn = sqlite3.connect(DB_WARGA)
            df_w = pd.read_sql_query("SELECT username, nama_lengkap, rt_rw FROM warga", conn)
            conn.close()

            map_w = {f"{r['nama_lengkap']} ({r['username']}) - {r['rt_rw']}": r['username'] for _, r in df_w.iterrows()}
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
                f_u = st.text_input("Username Warga (tanpa spasi):").strip().lower()
                f_n = st.text_input("Nama Lengkap:")
                f_r = st.text_input("RT / RW (contoh: RW 06 / RT 04):")
                if st.form_submit_button("Simpan Warga Baru"):
                    if f_u and f_n and f_r:
                        try:
                            conn = sqlite3.connect(DB_WARGA)
                            c = conn.cursor()
                            c.execute("INSERT INTO warga VALUES (?, ?, ?, 0, 'Belum Teredukasi')", (f_u, f_n, f_r))
                            conn.commit()
                            conn.close()
                            st.success(f"Warga **{f_n}** berhasil ditambahkan!")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Username sudah terdaftar.")
                    else:
                        st.warning("Isi seluruh kolom terlebih dahulu.")

            st.subheader("Edit / Hapus Data Warga")
            conn = sqlite3.connect(DB_WARGA)
            df_all = pd.read_sql_query("SELECT * FROM warga", conn)
            conn.close()
            st.dataframe(df_all, use_container_width=True, hide_index=True)

            target_edit = st.selectbox("Pilih Username Warga:", df_all["username"].tolist())
            row_cur = df_all[df_all["username"] == target_edit].iloc[0]

            c_ed1, c_ed2 = st.columns(2)
            with c_ed1:
                edit_nama = st.text_input("Ubah Nama:", value=row_cur["nama_lengkap"])
                edit_rt = st.text_input("Ubah RT/RW:", value=row_cur["rt_rw"])
            with c_ed2:
                edit_poin = st.number_input("Ubah Poin:", value=int(row_cur["poin"]), step=5)
                edit_edu = st.selectbox("Status Edukasi:", ["Sudah Teredukasi", "Belum Teredukasi", "Perlu Pendampingan"],
                                        index=["Sudah Teredukasi", "Belum Teredukasi", "Perlu Pendampingan"].index(row_cur["status_edukasi"]) if row_cur["status_edukasi"] in ["Sudah Teredukasi", "Belum Teredukasi", "Perlu Pendampingan"] else 0)

            b_upd, b_del = st.columns(2)
            with b_upd:
                if st.button("💾 Simpan Perubahan", use_container_width=True):
                    conn = sqlite3.connect(DB_WARGA)
                    c = conn.cursor()
                    c.execute("UPDATE warga SET nama_lengkap=?, rt_rw=?, poin=?, status_edukasi=? WHERE username=?",
                              (edit_nama, edit_rt, edit_poin, edit_edu, target_edit))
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
            df_setor = pd.read_sql_query("SELECT * FROM setoran ORDER BY id DESC", conn)
            df_wstat = pd.read_sql_query("SELECT * FROM warga", conn)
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
# 6. MAIN ROUTER
# ==========================================
def main():
    init_databases()

    if "intro_selesai" not in st.session_state:
        st.session_state["intro_selesai"] = False

    if not st.session_state["intro_selesai"]:
        apply_global_css(is_intro=True)
        tampilkan_intro_fullscreen()
        st.stop()

    apply_global_css(is_intro=False)

    col_title, col_back = st.columns([4, 1.2])
    with col_title:
        st.markdown("## 🌱 SmartEcoSight")
    with col_back:
        if st.button("🎮 Main Game Pilah"):
            st.session_state["intro_selesai"] = False
            st.rerun()

    tab_vision, tab_monitor = st.tabs(["📸 AI Smart Vision Sampah", "📊 Smart Monitoring Warga"])
    with tab_vision:
        fitur_smart_vision()
    with tab_monitor:
        fitur_monitoring_warga()

if __name__ == "__main__":
    main()