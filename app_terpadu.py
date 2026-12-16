import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import pandas as pd
from datetime import datetime
import base64
import os
from PIL import Image

# ==========================================
# 1. KONFIGURASI HALAMAN & TEMA BIRU-HIJAU
# ==========================================
st.set_page_config(
    page_title="SmartEcoSight - Edukasi & Monitoring Sampah",
    page_icon="🌱",
    layout="centered",
    initial_sidebar_state="collapsed"
)

DB_NAME = "smartecosight.db"

def apply_custom_css():
    st.markdown("""
        <style>
            .block-container {
                padding-top: 1rem;
                padding-bottom: 2rem;
                max-width: 720px;
            }
            div.stButton > button {
                background: linear-gradient(90deg, #10b981, #0284c7);
                color: white !important;
                font-weight: 700;
                border-radius: 12px;
                border: none;
                padding: 0.65rem 1.2rem;
                box-shadow: 0 4px 10px rgba(2, 132, 199, 0.25);
                transition: all 0.2s ease;
            }
            div.stButton > button:hover {
                opacity: 0.92;
                transform: translateY(-1px);
            }
            .eco-card {
                background: linear-gradient(135deg, #f0f9ff 0%, #ecfdf5 100%);
                border: 1.5px solid #7dd3fc;
                border-radius: 14px;
                padding: 16px;
                margin-bottom: 14px;
            }
            .eco-title {
                color: #0369a1;
                font-weight: 800;
                font-size: 18px;
                margin-bottom: 4px;
            }
            .eco-sub {
                color: #15803d;
                font-size: 13.5px;
                font-weight: 600;
            }
        </style>
    """, unsafe_allow_html=True)

# ==========================================
# 2. INISIALISASI DATABASE SQLITE
# ==========================================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    c.execute("""
        CREATE TABLE IF NOT EXISTS warga (
            username TEXT PRIMARY KEY,
            nama_lengkap TEXT NOT NULL,
            rt_rw TEXT NOT NULL,
            poin INTEGER DEFAULT 0,
            status_edukasi TEXT DEFAULT 'Belum Teredukasi'
        )
    """)
    
    c.execute("""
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
    
    c.execute("SELECT COUNT(*) FROM warga")
    if c.fetchone()[0] == 0:
        data_awal = [
            ("budi01", "Budi Santoso", "RW 06 / RT 01", 120, "Sudah Teredukasi"),
            ("siti02", "Siti Aminah", "RW 06 / RT 02", 85, "Sudah Teredukasi"),
            ("dedi03", "Dedi Kurniawan", "RW 09 / RT 03", 10, "Perlu Pendampingan")
        ]
        c.executemany("INSERT INTO warga VALUES (?, ?, ?, ?, ?)", data_awal)
        
    conn.commit()
    conn.close()

# ==========================================
# 3. HALAMAN PEMBUKA INTERAKTIF: DRAG KE TONG SAMPAH
# ==========================================
def tampilkan_intro_drag_tong():
    html_drag_game = """
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <style>
      * {
        box-sizing: border-box;
        user-select: none;
        -webkit-user-select: none;
      }
      body {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        margin: 0;
        padding: 4px;
        background: transparent;
        overflow: hidden;
      }
      .arena {
        position: relative;
        width: 100%;
        height: 445px;
        background: linear-gradient(180deg, #e0f2fe 0%, #f0fdf4 65%, #dcfce7 100%);
        border: 2.5px solid #38bdf8;
        border-radius: 20px;
        padding: 12px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        box-shadow: 0 8px 20px rgba(2, 132, 199, 0.14);
        overflow: hidden;
        touch-action: none; /* Penting agar layar HP tidak ikut ter-scroll saat drag */
      }
      .header-bar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        z-index: 2;
      }
      .brand {
        font-size: 15px;
        font-weight: 800;
        color: #0369a1;
      }
      .score-pill {
        background: #ffffff;
        border: 2px solid #10b981;
        color: #059669;
        font-weight: 800;
        font-size: 13px;
        padding: 4px 12px;
        border-radius: 20px;
      }
      .guide-banner {
        background: rgba(255, 255, 255, 0.92);
        border: 2px solid #7dd3fc;
        border-radius: 14px;
        padding: 8px 10px;
        text-align: center;
        font-size: 13px;
        font-weight: 700;
        color: #1e293b;
        margin-top: 6px;
        z-index: 2;
        box-shadow: 0 3px 8px rgba(0,0,0,0.04);
      }

      /* AREA IKON SAMPAH BESAR MELAYANG */
      .floating-zone {
        position: relative;
        flex: 1;
        display: flex;
        justify-content: space-around;
        align-items: center;
        padding: 10px 4px;
        z-index: 10;
      }
      .trash-item {
        width: 96px;
        height: 108px;
        background: #ffffff;
        border: 3px solid #bae6fd;
        border-radius: 22px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        cursor: grab;
        box-shadow: 0 10px 18px rgba(2, 132, 199, 0.16);
        animation: floatBob 2.8s ease-in-out infinite;
        transition: box-shadow 0.2s, border-color 0.2s;
        position: relative;
        touch-action: none;
      }
      .trash-item:nth-child(2) { animation-delay: 0.5s; }
      .trash-item:nth-child(3) { animation-delay: 1s; }

      @keyframes floatBob {
        0%, 100% { transform: translateY(0px) rotate(-1.5deg); }
        50% { transform: translateY(-10px) rotate(1.5deg); }
      }
      .trash-item.dragging {
        animation: none !important;
        cursor: grabbing;
        z-index: 999;
        transform: scale(1.14) !important;
        box-shadow: 0 16px 28px rgba(0,0,0,0.25);
        border-color: #0284c7;
      }
      .trash-item.hidden-item {
        visibility: hidden;
        pointer-events: none;
      }
      .big-emoji {
        font-size: 52px;
        line-height: 1.05;
        pointer-events: none;
      }
      .item-label {
        font-size: 11.5px;
        font-weight: 800;
        color: #334155;
        margin-top: 4px;
        pointer-events: none;
      }

      /* AREA 3 TONG SAMPAH DI BAWAH */
      .bins-row {
        display: flex;
        justify-content: space-between;
        gap: 8px;
        z-index: 5;
      }
      .bin {
        flex: 1;
        height: 122px;
        border-radius: 16px 16px 12px 12px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 6px;
        color: white;
        position: relative;
        transition: transform 0.2s, box-shadow 0.2s;
        border-top: 10px solid rgba(0,0,0,0.18);
        box-shadow: 0 6px 14px rgba(0,0,0,0.14);
      }
      .bin.hover-target {
        transform: scale(1.07);
        box-shadow: 0 0 0 4px #fde047, 0 10px 20px rgba(0,0,0,0.2);
      }
      .bin-organik {
        background: linear-gradient(180deg, #22c55e, #15803d);
      }
      .bin-anorganik {
        background: linear-gradient(180deg, #0ea5e9, #0369a1);
      }
      .bin-b3 {
        background: linear-gradient(180deg, #ef4444, #b91c1c);
      }
      .bin-icon {
        font-size: 34px;
        margin-bottom: 2px;
      }
      .bin-title {
        font-size: 12px;
        font-weight: 900;
        letter-spacing: 0.3px;
        text-transform: uppercase;
      }
      .bin-sub {
        font-size: 9.5px;
        opacity: 0.92;
        text-align: center;
        line-height: 1.15;
        margin-top: 2px;
      }

      /* OVERLAY MUKA SEDIH SAAT SALAH */
      .sad-overlay {
        position: absolute;
        inset: 0;
        background: rgba(15, 23, 42, 0.72);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        z-index: 1000;
        opacity: 0;
        pointer-events: none;
        transition: opacity 0.25s ease;
        padding: 20px;
        text-align: center;
      }
      .sad-overlay.show {
        opacity: 1;
        pointer-events: auto;
      }
      .sad-face {
        font-size: 86px;
        animation: sadWobble 0.6s ease-in-out infinite alternate;
      }
      @keyframes sadWobble {
        from { transform: rotate(-8deg) scale(0.95); }
        to { transform: rotate(8deg) scale(1.05); }
      }
      .sad-text {
        background: #ffffff;
        color: #b91c1c;
        font-weight: 800;
        font-size: 14px;
        padding: 10px 16px;
        border-radius: 14px;
        margin-top: 10px;
        border: 2px solid #ef4444;
        max-width: 290px;
      }

      /* CANVAS CONFETTI */
      #confetti-canvas {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        z-index: 900;
      }
    </style>
    </head>
    <body>
      <div class="arena" id="arena">
        <canvas id="confetti-canvas"></canvas>

        <!-- Pop-up Muka Sedih kalau salah tong -->
        <div class="sad-overlay" id="sad-overlay">
          <div class="sad-face">😢</div>
          <div class="sad-text" id="sad-msg">Yah, salah tong sampah! Coba masukin ke tong yang sesuai warnanya ya!</div>
        </div>

        <div>
          <div class="header-bar">
            <span class="brand">🌱 SmartEcoSight</span>
            <span class="score-pill" id="score-pill">Terkumpul: 0 / 3</span>
          </div>
          <div class="guide-banner" id="guide-text">
            👆 Seret (drag) ikon sampah besar di atas ke tong sampah yang tepat di bawah!
          </div>
        </div>

        <!-- 3 Ikon Sampah Besar Melayang -->
        <div class="floating-zone">
          <div class="trash-item" data-type="organik" id="item-1">
            <div class="big-emoji">🍌</div>
            <div class="item-label">Kulit Pisang</div>
          </div>

          <div class="trash-item" data-type="anorganik" id="item-2">
            <div class="big-emoji">🧴</div>
            <div class="item-label">Botol Plastik</div>
          </div>

          <div class="trash-item" data-type="b3" id="item-3">
            <div class="big-emoji">🔋</div>
            <div class="item-label">Baterai Bekas</div>
          </div>
        </div>

        <!-- 3 Tong Sampah di Bawah -->
        <div class="bins-row">
          <div class="bin bin-organik" data-bin="organik">
            <div class="bin-icon">🗑️</div>
            <div class="bin-title">Organik</div>
            <div class="bin-sub">Sisa Makanan & Daun</div>
          </div>

          <div class="bin bin-anorganik" data-bin="anorganik">
            <div class="bin-icon">♻️</div>
            <div class="bin-title">Anorganik</div>
            <div class="bin-sub">Plastik, Kaleng & Kertas</div>
          </div>

          <div class="bin bin-b3" data-bin="b3">
            <div class="bin-icon">☣️</div>
            <div class="bin-title">Sampah B3</div>
            <div class="bin-sub">Baterai & Elektronik</div>
          </div>
        </div>
      </div>

      <script>
        let score = 0;
        const totalItems = 3;
        const guideText = document.getElementById('guide-text');
        const scorePill = document.getElementById('score-pill');
        const sadOverlay = document.getElementById('sad-overlay');
        const sadMsg = document.getElementById('sad-msg');
        const bins = document.querySelectorAll('.bin');

        // --- EFEK SUARA WEB AUDIO (TANPA FILE MP3) ---
        function playSound(type) {
          try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            if (type === 'win') {
              osc.type = 'triangle';
              osc.frequency.setValueAtTime(523.25, ctx.currentTime);
              osc.frequency.setValueAtTime(659.25, ctx.currentTime + 0.08);
              osc.frequency.setValueAtTime(783.99, ctx.currentTime + 0.16);
              osc.frequency.setValueAtTime(1046.5, ctx.currentTime + 0.24);
              gain.gain.setValueAtTime(0.18, ctx.currentTime);
              gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.4);
              osc.connect(gain);
              gain.connect(ctx.destination);
              osc.start();
              osc.stop(ctx.currentTime + 0.4);
            } else {
              osc.type = 'sawtooth';
              osc.frequency.setValueAtTime(220, ctx.currentTime);
              osc.frequency.linearRampToValueAtTime(110, ctx.currentTime + 0.35);
              gain.gain.setValueAtTime(0.16, ctx.currentTime);
              gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.38);
              osc.connect(gain);
              gain.connect(ctx.destination);
              osc.start();
              osc.stop(ctx.currentTime + 0.38);
            }
          } catch(e) {}
        }

        // --- SISTEM CONFETTI RINGAN ---
        const canvas = document.getElementById('confetti-canvas');
        const ctx2d = canvas.getContext('2d');
        let particles = [];

        function resizeCanvas() {
          canvas.width = canvas.offsetWidth;
          canvas.height = canvas.offsetHeight;
        }
        resizeCanvas();

        function launchConfetti(x, y) {
          const colors = ['#22c55e', '#0ea5e9', '#facc15', '#f97316', '#a855f7', '#ec4899'];
          for (let i = 0; i < 65; i++) {
            particles.push({
              x: x,
              y: y,
              vx: (Math.random() - 0.5) * 11,
              vy: (Math.random() - 0.8) * 11 - 2,
              size: Math.random() * 7 + 4,
              color: colors[Math.floor(Math.random() * colors.length)],
              alpha: 1,
              rot: Math.random() * 360
            });
          }
          requestAnimationFrame(updateConfetti);
        }

        function updateConfetti() {
          ctx2d.clearRect(0, 0, canvas.width, canvas.height);
          particles.forEach((p, idx) => {
            p.x += p.vx;
            p.y += p.vy;
            p.vy += 0.35; // gravitasi
            p.alpha -= 0.016;
            p.rot += 6;
            if (p.alpha <= 0) {
              particles.splice(idx, 1);
            } else {
              ctx2d.save();
              ctx2d.globalAlpha = p.alpha;
              ctx2d.translate(p.x, p.y);
              ctx2d.rotate(p.rot * Math.PI / 180);
              ctx2d.fillStyle = p.color;
              ctx2d.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 0.6);
              ctx2d.restore();
            }
          });
          if (particles.length > 0) {
            requestAnimationFrame(updateConfetti);
          }
        }

        // --- LOGIKA POINTER DRAG-AND-DROP (HP & LAPTOP) ---
        document.querySelectorAll('.trash-item').forEach(item => {
          let startX = 0, startY = 0;
          let isDragging = false;

          item.addEventListener('pointerdown', (e) => {
            isDragging = true;
            item.setPointerCapture(e.pointerId);
            item.classList.add('dragging');
            startX = e.clientX;
            startY = e.clientY;
          });

          item.addEventListener('pointermove', (e) => {
            if (!isDragging) return;
            const dx = e.clientX - startX;
            const dy = e.clientY - startY;
            item.style.transform = `translate(${dx}px, ${dy}px) scale(1.14)`;

            // Highlight tong sampah jika ikon berada di atasnya
            const itemRect = item.getBoundingClientRect();
            const centerX = itemRect.left + itemRect.width / 2;
            const centerY = itemRect.top + itemRect.height / 2;

            bins.forEach(bin => {
              const bRect = bin.getBoundingClientRect();
              if (centerX >= bRect.left && centerX <= bRect.right &&
                  centerY >= bRect.top && centerY <= bRect.bottom) {
                bin.classList.add('hover-target');
              } else {
                bin.classList.remove('hover-target');
              }
            });
          });

          item.addEventListener('pointerup', (e) => {
            if (!isDragging) return;
            isDragging = false;
            item.releasePointerCapture(e.pointerId);
            item.classList.remove('dragging');

            const itemRect = item.getBoundingClientRect();
            const centerX = itemRect.left + itemRect.width / 2;
            const centerY = itemRect.top + itemRect.height / 2;

            let droppedBin = null;
            bins.forEach(bin => {
              bin.classList.remove('hover-target');
              const bRect = bin.getBoundingClientRect();
              if (centerX >= bRect.left && centerX <= bRect.right &&
                  centerY >= bRect.top && centerY <= bRect.bottom) {
                droppedBin = bin;
              }
            });

            if (droppedBin) {
              const itemType = item.getAttribute('data-type');
              const binType = droppedBin.getAttribute('data-bin');

              if (itemType === binType) {
                // BENAR -> CONFETTI & SEMBUNYIKAN ITEM
                playSound('win');
                item.classList.add('hidden-item');
                score++;
                scorePill.innerText = `Terkumpul: ${score} / ${totalItems}`;

                const arenaRect = document.getElementById('arena').getBoundingClientRect();
                launchConfetti(centerX - arenaRect.left, centerY - arenaRect.top);

                if (score === totalItems) {
                  guideText.innerHTML = '🏆 <b>HEBAT!</b> Semua sampah sudah masuk tong yang benar! Klik tombol masuk di bawah!';
                  guideText.style.borderColor = '#10b981';
                  guideText.style.background = '#dcfce7';
                } else {
                  guideText.innerHTML = `🎉 <b>BENAR!</b> Sampah ${itemType.toUpperCase()} masuk ke tong ${binType.toUpperCase()}!`;
                }
              } else {
                // SALAH -> MUNCUL MUKA SEDIH & KEMBALIKAN ITEM KE ATAS
                playSound('wrong');
                item.style.transform = '';
                sadMsg.innerText = `😢 Yah, salah tong! Itu sampah ${itemType.toUpperCase()}, bukan untuk tong ${binType.toUpperCase()}!`;
                sadOverlay.classList.add('show');
                setTimeout(() => {
                  sadOverlay.classList.remove('show');
                }, 1500);
              }
            } else {
              // Dilepas di area kosong -> kembali melayang ke posisi awal
              item.style.transform = '';
            }
          });
        });
      </script>
    </body>
    </html>
    """

    components.html(html_drag_game, height=460, scrolling=False)

    if st.button("🚀 Masuk ke SmartEcoSight (Vision & Monitoring)", use_container_width=True):
        st.session_state["intro_selesai"] = True
        st.rerun()

# ==========================================
# 4. FITUR AI SMART VISION SCANNER
# ==========================================
def fitur_smart_vision():
    st.markdown("""
        <div class="eco-card">
            <div class="eco-title">📸 Computer Smart Vision Sampah</div>
            <div class="eco-sub">Arahkan kamera atau unggah foto sampah untuk deteksi kategori & cara olahnya.</div>
        </div>
    """, unsafe_allow_html=True)

    metode = st.radio("Pilih Metode Input Gambar:", ["Unggah Foto Sampah", "Gunakan Kamera HP/Laptop"], horizontal=True)
    gambar_input = None

    if metode == "Gunakan Kamera HP/Laptop":
        gambar_input = st.camera_input("Ambil foto sampah di depan kamera")
    else:
        gambar_input = st.file_uploader("Pilih file gambar (JPG/PNG)", type=["jpg", "jpeg", "png"])

    if gambar_input is not None:
        img = Image.open(gambar_input)
        st.image(img, caption="Citra Sampah Terdeteksi", width=260)

        img_small = img.resize((50, 50)).convert("RGB")
        pixels = list(img_small.getdata())
        avg_r = sum(p[0] for p in pixels) / len(pixels)
        avg_g = sum(p[1] for p in pixels) / len(pixels)
        avg_b = sum(p[2] for p in pixels) / len(pixels)

        if avg_g > avg_r and avg_g > avg_b:
            kategori = "ORGANIK (Tong Hijau)"
            rekomendasi = "Masukkan ke Komposter atau biokonversi Maggot BSF untuk menghasilkan Kasgot & POC."
            poin_est = "+15 Poin / kg"
            warna_box = "success"
        elif avg_b > avg_r:
            kategori = "ANORGANIK (Tong Biru)"
            rekomendasi = "Bersihkan dan setorkan ke Bank Sampah untuk didaur ulang bernilai ekonomi."
            poin_est = "+20 Poin / kg"
            warna_box = "info"
        else:
            kategori = "SAMPAH B3 / RESIDU (Tong Merah)"
            rekomendasi = "Pisahkan dalam wadah tertutup agar tidak mencemari tanah dan air lingkungan."
            poin_est = "+10 Poin (Penanganan Aman)"
            warna_box = "warning"

        st.markdown(f"### Hasil Klasifikasi: **{kategori}**")
        if warna_box == "success":
            st.success(f"**Saran Pengolahan:** {rekomendasi}\n\n**Estimasi Reward:** {poin_est}")
        elif warna_box == "info":
            st.info(f"**Saran Pengolahan:** {rekomendasi}\n\n**Estimasi Reward:** {poin_est}")
        else:
            st.warning(f"**Saran Pengolahan:** {rekomendasi}\n\n**Estimasi Reward:** {poin_est}")

# ==========================================
# 5. PORTAL MONITORING WARGA & PETUGAS
# ==========================================
def fitur_monitoring_warga():
    st.markdown("""
        <div class="eco-card">
            <div class="eco-title">📊 Smart Monitoring & Digital Green Ledger</div>
            <div class="eco-sub">Pencatatan pilah sampah warga, poin kompos/maggot, dan status edukasi.</div>
        </div>
    """, unsafe_allow_html=True)

    if not st.session_state.get("logged_in"):
        peran = st.selectbox("Masuk Sebagai:", ["Warga (Cek Poin & Status Edukasi)", "Petugas / Kader Lingkungan"])

        if peran == "Warga (Cek Poin & Status Edukasi)":
            st.info("💡 Contoh username warga terdaftar: `budi01`, `siti02`, atau `dedi03`")
            uname = st.text_input("Masukkan Username Warga:").strip().lower()
            if st.button("Masuk Portal Warga", use_container_width=True):
                conn = sqlite3.connect(DB_NAME)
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
                    st.error("Username warga tidak ditemukan. Hubungi petugas RT/RW setempat.")
        else:
            st.info("💡 Login Petugas default — Username: `agus` | Password: `1234`")
            staff_u = st.text_input("Username Petugas:").strip().lower()
            staff_p = st.text_input("Password:", type="password").strip()
            if st.button("Masuk Portal Petugas", use_container_width=True):
                if staff_u == "agus" and staff_p == "1234":
                    st.session_state["logged_in"] = True
                    st.session_state["role"] = "petugas"
                    st.session_state["staff_name"] = "Agus (Kader Lingkungan)"
                    st.rerun()
                else:
                    st.error("Username atau password petugas salah.")
        return

    col_head1, col_head2 = st.columns([3, 1])
    with col_head1:
        if st.session_state["role"] == "warga":
            st.write(f"Halo, **{st.session_state['user_data'][1]}** ({st.session_state['user_data'][2]})")
        else:
            st.write(f"Mode Petugas: **{st.session_state['staff_name']}**")
    with col_head2:
        if st.button("Keluar Akun"):
            st.session_state["logged_in"] = False
            st.rerun()

    st.divider()

    # --- TAMPILAN KHUSUS WARGA ---
    if st.session_state["role"] == "warga":
        uname = st.session_state["user_data"][0]
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT * FROM warga WHERE username = ?", (uname,))
        warga_now = c.fetchone()
        df_riwayat = pd.read_sql_query(
            "SELECT waktu AS Waktu, jenis_sampah AS 'Jenis Sampah', berat_kg AS 'Berat (Kg)', poin_didapat AS 'Poin' FROM setoran WHERE username = ? ORDER BY id DESC",
            conn, params=(uname,)
        )
        conn.close()

        c1, c2 = st.columns(2)
        c1.metric("Saldo Green Poin", f"{warga_now[3]} Poin")
        c2.metric("Status Edukasi", warga_now[4])

        st.subheader("🎁 Tukar Poin ke Produk Olahan")
        tukar_item = st.selectbox("Pilih Produk Hasil Komposter / Maggot BSF:", [
            "Pupuk Kasgot 1 Kg (50 Poin)",
            "Pupuk Organik Cair / POC 500 ml (40 Poin)",
            "Bibit Tanaman Sayur (30 Poin)"
        ])
        harga_poin = 50 if "50" in tukar_item else (40 if "40" in tukar_item else 30)

        if st.button("Tukar Poin Sekarang"):
            if warga_now[3] >= harga_poin:
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("UPDATE warga SET poin = poin - ? WHERE username = ?", (harga_poin, uname))
                conn.commit()
                conn.close()
                st.success(f"Berhasil menukar **{tukar_item}**! Silakan ambil di pos komposter RW.")
                st.rerun()
            else:
                st.warning("Poin kamu belum mencukupi untuk penukaran ini. Yuk pilah sampah lagi!")

        st.subheader("📜 Riwayat Setoran Sampah")
        if not df_riwayat.empty:
            st.dataframe(df_riwayat, use_container_width=True, hide_index=True)
        else:
            st.caption("Belum ada catatan setoran sampah.")

    # --- TAMPILAN KHUSUS PETUGAS ---
    else:
        tab_input, tab_kelola, tab_rekap = st.tabs(["➕ Input Setoran", "✏️ Kelola Data Warga", "📈 Dasbor Lingkungan"])

        with tab_input:
            conn = sqlite3.connect(DB_NAME)
            df_warga = pd.read_sql_query("SELECT username, nama_lengkap, rt_rw FROM warga", conn)
            conn.close()

            opsi_warga = {f"{row['nama_lengkap']} ({row['username']}) - {row['rt_rw']}": row['username'] for _, row in df_warga.iterrows()}
            pilih_w = st.selectbox("Pilih Warga:", list(opsi_warga.keys()))
            jenis_s = st.selectbox("Jenis Sampah:", [
                "Organik Terpilah (Kompos/Maggot)",
                "Anorganik Terpilah (Plastik/Kertas/Logam)",
                "B3 Terpilah (Baterai/Elektronik)",
                "Belum Terpilah (0 Poin)"
            ])
            berat = st.number_input("Berat Sampah (Kg):", min_value=0.1, max_value=100.0, value=1.0, step=0.1)

            if st.button("Simpan Catatan Setoran", use_container_width=True):
                if "Belum Terpilah" in jenis_s:
                    poin_baru = 0
                    status_edu = "Perlu Pendampingan"
                elif "Anorganik" in jenis_s:
                    poin_baru = int(berat * 20)
                    status_edu = "Sudah Teredukasi"
                else:
                    poin_baru = int(berat * 15)
                    status_edu = "Sudah Teredukasi"

                target_u = opsi_warga[pilih_w]
                waktu_skrg = datetime.now().strftime("%Y-%m-%d %H:%M")

                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute(
                    "INSERT INTO setoran (username, jenis_sampah, berat_kg, poin_didapat, waktu, petugas) VALUES (?, ?, ?, ?, ?, ?)",
                    (target_u, jenis_s, berat, poin_baru, waktu_skrg, st.session_state["staff_name"])
                )
                c.execute(
                    "UPDATE warga SET poin = poin + ?, status_edukasi = ? WHERE username = ?",
                    (poin_baru, status_edu, target_u)
                )
                conn.commit()
                conn.close()
                st.success(f"Setoran tercatat! Warga mendapatkan **+{poin_baru} Poin** ({status_edu}).")

        with tab_kelola:
            st.subheader("Tambah Warga Baru")
            with st.form("form_tambah_warga", clear_on_submit=True):
                new_u = st.text_input("Username Baru (huruf kecil tanpa spasi):").strip().lower()
                new_nama = st.text_input("Nama Lengkap Warga:")
                new_rt = st.text_input("Wilayah (contoh: RW 06 / RT 04):")
                if st.form_submit_button("Daftarkan Warga"):
                    if new_u and new_nama and new_rt:
                        try:
                            conn = sqlite3.connect(DB_NAME)
                            c = conn.cursor()
                            c.execute("INSERT INTO warga VALUES (?, ?, ?, 0, 'Belum Teredukasi')", (new_u, new_nama, new_rt))
                            conn.commit()
                            conn.close()
                            st.success(f"Warga **{new_nama}** berhasil ditambahkan!")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("Username sudah dipakai, gunakan username lain.")
                    else:
                        st.warning("Lengkapi semua kolom terlebih dahulu.")

            st.subheader("Edit / Hapus Data Warga")
            conn = sqlite3.connect(DB_NAME)
            df_all = pd.read_sql_query("SELECT * FROM warga", conn)
            conn.close()
            st.dataframe(df_all, use_container_width=True, hide_index=True)

            del_u = st.selectbox("Pilih Username untuk Dihapus:", df_all["username"].tolist())
            if st.button("🗑️ Hapus Warga Terpilih"):
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("DELETE FROM warga WHERE username = ?", (del_u,))
                c.execute("DELETE FROM setoran WHERE username = ?", (del_u,))
                conn.commit()
                conn.close()
                st.warning(f"Data warga `{del_u}` telah dihapus.")
                st.rerun()

        with tab_rekap:
            conn = sqlite3.connect(DB_NAME)
            df_setoran = pd.read_sql_query("SELECT * FROM setoran ORDER BY id DESC", conn)
            df_warga_stat = pd.read_sql_query("SELECT * FROM warga", conn)
            conn.close()

            total_kg = df_setoran["berat_kg"].sum() if not df_setoran.empty else 0.0
            total_warga = len(df_warga_stat)
            teredukasi = len(df_warga_stat[df_warga_stat["status_edukasi"] == "Sudah Teredukasi"])

            m1, m2, m3 = st.columns(3)
            m1.metric("Total Sampah Terkumpul", f"{total_kg:.1f} Kg")
            m2.metric("Total Warga Terdaftar", f"{total_warga} KK")
            m3.metric("Warga Teredukasi", f"{teredukasi} / {total_warga}")

            if not df_setoran.empty:
                st.subheader("Log Setoran Terbaru")
                st.dataframe(df_setoran, use_container_width=True, hide_index=True)

# ==========================================
# 6. ALUR EKSEKUSI UTAMA APLIKASI
# ==========================================
def main():
    apply_custom_css()
    init_db()

    if "intro_selesai" not in st.session_state:
        st.session_state["intro_selesai"] = False

    if not st.session_state["intro_selesai"]:
        tampilkan_intro_drag_tong()
        st.stop()

    col_logo, col_btn = st.columns([4, 1])
    with col_logo:
        st.markdown("## 🌱 SmartEcoSight")
    with col_btn:
        if st.button("🎮 Main Intro"):
            st.session_state["intro_selesai"] = False
            st.rerun()

    menu_utama = st.tabs(["📸 AI Smart Vision Sampah", "📊 Smart Monitoring Warga"])

    with menu_utama[0]:
        fitur_smart_vision()

    with menu_utama[1]:
        fitur_monitoring_warga()

if __name__ == "__main__":
    main()