import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import pandas as pd
from datetime import datetime
import base64
import os
from PIL import Image
import random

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
                padding-top: 1.2rem;
                padding-bottom: 2rem;
                max-width: 720px;
            }
            /* Tombol Utama Biru-Hijau */
            div.stButton > button {
                background: linear-gradient(90deg, #10b981, #0284c7);
                color: white !important;
                font-weight: 700;
                border-radius: 12px;
                border: none;
                padding: 0.6rem 1.2rem;
                box-shadow: 0 4px 10px rgba(2, 132, 199, 0.25);
                transition: all 0.2s ease;
            }
            div.stButton > button:hover {
                opacity: 0.92;
                transform: translateY(-1px);
            }
            /* Kartu Ringkasan */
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
    
    # Tabel Warga
    c.execute("""
        CREATE TABLE IF NOT EXISTS warga (
            username TEXT PRIMARY KEY,
            nama_lengkap TEXT NOT NULL,
            rt_rw TEXT NOT NULL,
            poin INTEGER DEFAULT 0,
            status_edukasi TEXT DEFAULT 'Belum Teredukasi'
        )
    """)
    
    # Tabel Riwayat Setoran Sampah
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
    
    # Data Awal (Seed) jika database masih kosong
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
# 3. HELPER GAMBAR MASKOT LINNEAUS
# ==========================================
def get_linneaus_html_tag():
    """Otomatis memakai linneaus.gif / linneaus.png jika ada di folder, jika tidak pakai avatar animasi."""
    for fname in ["linneaus.gif", "linneaus.png", "linneaus.jpg"]:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            ext = fname.split(".")[-1]
            return f'<img src="data:image/{ext};base64,{b64}" style="width:82px; height:82px; border-radius:50%; object-fit:cover; border:3px solid #10b981; background:white;">'
    return '<div style="font-size:56px; line-height:1;">🤖🌱</div>'

# ==========================================
# 4. HALAMAN PEMBUKA INTERAKTIF (POIN 1)
# ==========================================
def tampilkan_intro_kasih_makan():
    mascot_visual = get_linneaus_html_tag()
    
    html_game = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
      body {{
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        margin: 0;
        padding: 6px;
        background: transparent;
        text-align: center;
        user-select: none;
      }}
      .stage {{
        background: linear-gradient(180deg, #e0f2fe 0%, #dcfce7 100%);
        border: 2px solid #38bdf8;
        border-radius: 18px;
        padding: 14px 12px;
        box-shadow: 0 6px 16px rgba(2, 132, 199, 0.12);
      }}
      .top-bar {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
        font-size: 13px;
        font-weight: 800;
        color: #0369a1;
      }}
      .badge-score {{
        background: #ffffff;
        padding: 4px 12px;
        border-radius: 12px;
        border: 1.5px solid #10b981;
        color: #059669;
      }}
      .speech-bubble {{
        background: #ffffff;
        border: 2px solid #10b981;
        border-radius: 14px;
        padding: 10px 12px;
        font-size: 13.5px;
        font-weight: 700;
        color: #1e293b;
        margin-bottom: 12px;
        min-height: 42px;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 3px 8px rgba(0,0,0,0.05);
      }}
      .mascot {{
        display: inline-block;
        animation: bounce 2s infinite ease-in-out;
        transition: transform 0.3s;
        margin: 2px 0 6px 0;
      }}
      .mascot.happy {{
        transform: scale(1.22) rotate(6deg);
      }}
      @keyframes bounce {{
        0%, 100% {{ transform: translateY(0); }}
        50% {{ transform: translateY(-7px); }}
      }}
      .items-row {{
        display: flex;
        justify-content: center;
        gap: 10px;
        margin-top: 10px;
      }}
      .trash-btn {{
        background: #ffffff;
        border: 2.5px solid #bae6fd;
        border-radius: 16px;
        width: 31%;
        max-width: 110px;
        padding: 10px 6px;
        cursor: pointer;
        box-shadow: 0 5px 10px rgba(0,0,0,0.08);
        animation: floatItem 2.6s infinite ease-in-out;
        transition: all 0.25s;
      }}
      .trash-btn:nth-child(2) {{ animation-delay: 0.4s; }}
      .trash-btn:nth-child(3) {{ animation-delay: 0.8s; }}
      .trash-btn:active {{ transform: scale(0.92); }}
      @keyframes floatItem {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-5px); }}
      }}
      .trash-icon {{ font-size: 32px; display: block; margin-bottom: 4px; }}
      .trash-name {{ font-size: 11px; font-weight: 800; color: #334155; }}

      .shake {{
        animation: shakeAnim 0.4s !important;
        border-color: #ef4444 !important;
        background: #fee2e2 !important;
      }}
      @keyframes shakeAnim {{
        0%, 100% {{ transform: translateX(0); }}
        25% {{ transform: translateX(-6px); }}
        75% {{ transform: translateX(6px); }}
      }}
      .solved {{
        opacity: 0.35;
        pointer-events: none;
        border-color: #10b981;
        background: #dcfce7;
      }}
    </style>
    </head>
    <body>
      <div class="stage">
        <div class="top-bar">
          <span>🌱 SmartEcoSight</span>
          <span class="badge-score" id="score-box">Misi Pilah: 0 / 3</span>
        </div>

        <div class="speech-bubble" id="dialog">
          🤖 Linneaus: "Halo! Bantuin aku pilah sampah yuk! Klik sampah ORGANIK (dari makanan/buah)!"
        </div>

        <div class="mascot" id="linneaus">{mascot_visual}</div>

        <div class="items-row">
          <div class="trash-btn" id="btn-organik" onclick="pilihSampah('organik', this)">
            <span class="trash-icon">🍌</span>
            <span class="trash-name">Kulit Pisang</span>
          </div>

          <div class="trash-btn" id="btn-anorganik" onclick="pilihSampah('anorganik', this)">
            <span class="trash-icon">🧴</span>
            <span class="trash-name">Botol Plastik</span>
          </div>

          <div class="trash-btn" id="btn-b3" onclick="pilihSampah('b3', this)">
            <span class="trash-icon">🔋</span>
            <span class="trash-name">Baterai Bekas</span>
          </div>
        </div>
      </div>

      <script>
        const misi = [
          {{
            target: 'organik',
            tanya: '🤖 Linneaus: "Halo! Bantuin aku pilah sampah yuk! Klik sampah ORGANIK (dari makanan/buah)!"',
            benar: '🎉 Nyam! Kulit pisang jadi kompos & pakan maggot! Sekarang cari sampah ANORGANIK!'
          }},
          {{
            target: 'anorganik',
            tanya: '🤖 Linneaus: "Sekarang pilih sampah ANORGANIK yang bisa didaur ulang!"',
            benar: '✨ Mantap! Botol plastik siap didaur ulang! Terakhir, amankan sampah B3!'
          }},
          {{
            target: 'b3',
            tanya: '🤖 Linneaus: "Terakhir! Pilih sampah B3 (berbahaya bagi tanah & air)!"',
            benar: '🏆 Hebat! Semua sampah beres dipilah! Yuk klik tombol masuk di bawah!'
          }}
        ];

        let step = 0;

        function playTone(isSuccess) {{
          try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            if (isSuccess) {{
              osc.type = 'triangle';
              osc.frequency.setValueAtTime(523.25, ctx.currentTime);
              osc.frequency.setValueAtTime(659.25, ctx.currentTime + 0.09);
              osc.frequency.setValueAtTime(783.99, ctx.currentTime + 0.18);
            }} else {{
              osc.type = 'sawtooth';
              osc.frequency.setValueAtTime(180, ctx.currentTime);
              osc.frequency.linearRampToValueAtTime(130, ctx.currentTime + 0.2);
            }}
            gain.gain.setValueAtTime(0.15, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.01, ctx.currentTime + 0.28);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.28);
          }} catch(e) {{}}
        }}

        function pilihSampah(jenis, el) {{
          if (step >= misi.length) return;

          const dialog = document.getElementById('dialog');
          const mascot = document.getElementById('linneaus');

          if (jenis === misi[step].target) {{
            playTone(true);
            el.classList.add('solved');
            mascot.classList.add('happy');
            setTimeout(() => mascot.classList.remove('happy'), 500);

            dialog.innerText = misi[step].benar;
            step++;
            document.getElementById('score-box').innerText = 'Misi Pilah: ' + step + ' / 3';

            if (step < misi.length) {{
              setTimeout(() => {{
                dialog.innerText = misi[step].tanya;
              }}, 1600);
            }}
          }} else {{
            playTone(false);
            el.classList.remove('shake');
            void el.offsetWidth;
            el.classList.add('shake');
            dialog.innerText = '😅 Ups, bukan yang itu! Coba baca petunjuk Linneaus lagi ya!';
          }}
        }}
      </script>
    </body>
    </html>
    """

    components.html(html_game, height=355, scrolling=False)

    if st.button("🚀 Masuk ke SmartEcoSight (Vision & Monitoring)", use_container_width=True):
        st.session_state["intro_selesai"] = True
        st.rerun()

# ==========================================
# 5. FITUR AI SMART VISION SCANNER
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

        # Analisis warna rata-rata sederhana sebagai fallback jika model .h5 belum dimuat
        img_small = img.resize((50, 50)).convert("RGB")
        pixels = list(img_small.getdata())
        avg_r = sum(p[0] for p in pixels) / len(pixels)
        avg_g = sum(p[1] for p in pixels) / len(pixels)
        avg_b = sum(p[2] for p in pixels) / len(pixels)

        # Logika klasifikasi (dapat dihubungkan langsung ke model Keras/MobileNetV2)
        if avg_g > avg_r and avg_g > avg_b:
            kategori = "ORGANIK (Hijau)"
            rekomendasi = "Masukkan ke Komposter atau biokonversi Maggot BSF untuk menghasilkan Kasgot & POC."
            poin_est = "+15 Poin / kg"
            warna_box = "success"
        elif avg_b > avg_r:
            kategori = "ANORGANIK (Biru)"
            rekomendasi = "Bersihkan dan setorkan ke Bank Sampah untuk didaur ulang bernilai ekonomi."
            poin_est = "+20 Poin / kg"
            warna_box = "info"
        else:
            kategori = "RESIDU / B3 (Kuning-Merah)"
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
# 6. PORTAL MONITORING WARGA & PETUGAS
# ==========================================
def fitur_monitoring_warga():
    st.markdown("""
        <div class="eco-card">
            <div class="eco-title">📊 Smart Monitoring & Digital Green Ledger</div>
            <div class="eco-sub">Pencatatan pilah sampah warga, poin kompos/maggot, dan status edukasi.</div>
        </div>
    """, unsafe_allow_html=True)

    # Jika belum login di portal monitoring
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

    # Tombol Logout Portal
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
# 7. ALUR EKSEKUSI UTAMA APLIKASI
# ==========================================
def main():
    apply_custom_css()
    init_db()

    if "intro_selesai" not in st.session_state:
        st.session_state["intro_selesai"] = False

    # Tampilkan halaman interaktif anak di awal
    if not st.session_state["intro_selesai"]:
        tampilkan_intro_kasih_makan()
        st.stop()

    # Header Aplikasi Utama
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