import streamlit as st
import pandas as pd
import urllib.parse

# ==========================================
# KONFIGURASI WARUNG (Ubah sesuai kebutuhan)
# ==========================================
NAMA_WARUNG = "Warung Sembako Digital"
NOMOR_WA = "628126373120"  # Ganti dengan nomor WA admin (awali 62)
MIN_GRATIS_ONGKIR = 50000   # Gratis ongkir minimal belanja Rp50.000
BIAYA_ONGKIR = 5000         # Ongkir flat jika di bawah minimal belanja

# Link CSV otomatis dari Google Sheets kamu
SHEET_ID = "1yIL4ntNH2RSNHob3TK71xG-V4QCs2G1iyy7eKtizJBw"
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"

st.set_page_config(page_title=NAMA_WARUNG, page_icon="🛒", layout="centered")

# ==========================================
# MEMBACA DATA DARI GOOGLE SHEETS
# ==========================================
@st.cache_data(ttl=60)  # Data otomatis diperbarui setiap 60 detik
def load_data():
    try:
        df = pd.read_csv(CSV_URL)
        # Rapikan nama kolom (hapus spasi berlebih jika ada)
        df.columns = df.columns.str.strip()
        # Pastikan kolom Harga berupa angka
        df["Harga"] = pd.to_numeric(df["Harga"], errors="coerce").fillna(0).astype(int)
        # Tampilkan hanya barang yang tidak kosong namanya
        df = df.dropna(subset=["Nama_Barang"])
        return df
    except Exception as e:
        st.error(f"Gagal membaca Google Sheets: {e}")
        return pd.DataFrame()

df = load_data()

# ==========================================
# TAMPILAN UTAMA (MOBILE-FIRST)
# ==========================================
st.title(f"🛒 {NAMA_WARUNG}")
st.caption(f"Gratis ongkir minimal belanja Rp{MIN_GRATIS_ONGKIR:,.0f}".replace(",", "."))

if df.empty:
    st.warning("Data barang belum terbaca. Pastikan header tabel di Google Sheets ada di baris 1 (ID, Kategori, Nama_Barang, Satuan, Harga, Stok_Status).")
    st.stop()

# Filter hanya yang Tersedia (opsional: tetap tampilkan jika kolom Stok_Status ada)
if "Stok_Status" in df.columns:
    df_tersedia = df[df["Stok_Status"].astype(str).str.strip().str.lower() == "tersedia"].copy()
else:
    df_tersedia = df.copy()

# Pencarian & Filter Kategori
col_cari, col_kat = st.columns([2, 1])
with col_cari:
    cari = st.text_input("🔍 Cari barang...", placeholder="Contoh: beras, minyak, gas")
with col_kat:
    kategori_list = ["Semua"] + sorted(df_tersedia["Kategori"].dropna().astype(str).unique().tolist())
    kategori_pilih = st.selectbox("Kategori", kategori_list)

# Terapkan filter
if cari:
    df_tersedia = df_tersedia[df_tersedia["Nama_Barang"].astype(str).str.contains(cari, case=False, na=False)]
if kategori_pilih != "Semua":
    df_tersedia = df_tersedia[df_tersedia["Kategori"].astype(str) == kategori_pilih]

st.divider()

# ==========================================
# DAFTAR BARANG & KERANJANG
# ==========================================
keranjang = []
subtotal = 0

st.subheader("Daftar Barang")
for idx, row in df_tersedia.iterrows():
    nama = row["Nama_Barang"]
    satuan = row.get("Satuan", "pcs")
    harga = int(row["Harga"])
    id_barang = str(row.get("ID", idx))

    c1, c2 = st.columns([3, 1.2])
    with c1:
        st.markdown(f"**{nama}**")
        st.caption(f"Rp{harga:,.0f} / {satuan}".replace(",", "."))
    with c2:
        qty = st.number_input("Qty", min_value=0, max_value=50, step=1, key=f"qty_{id_barang}", label_visibility="collapsed")
    
    if qty > 0:
        item_total = qty * harga
        subtotal += item_total
        keranjang.append((nama, qty, satuan, item_total))

st.divider()

# ==========================================
# RINGKASAN BELANJA & CHECKOUT WHATSAPP
# ==========================================
st.subheader("🧾 Ringkasan Pesanan")

if len(keranjang) == 0:
    st.info("Belum ada barang yang dipilih. Ubah angka `0` menjadi jumlah yang ingin dibeli.")
else:
    for nama, qty, satuan, item_total in keranjang:
        st.write(f"• {nama} ({qty} {satuan}) — **Rp{item_total:,.0f}**".replace(",", "."))

    # Pilihan Pengiriman
    metode_kirim = st.radio("Metode Pengiriman:", ["Antar ke Rumah", "Ambil di Warung"], horizontal=True)
    if metode_kirim == "Ambil di Warung" or subtotal >= MIN_GRATIS_ONGKIR:
        ongkir = 0
    else:
        ongkir = BIAYA_ONGKIR

    total_akhir = subtotal + ongkir

    st.write(f"**Subtotal:** Rp{subtotal:,.0f}".replace(",", "."))
    if metode_kirim == "Antar ke Rumah":
        if ongkir == 0:
            st.success("🎉 Selamat! Pesanan Anda mendapat **GRATIS ONGKIR**.")
        else:
            kurang = MIN_GRATIS_ONGKIR - subtotal
            st.warning(f"Ongkir: Rp{ongkir:,.0f} (Tambah Rp{kurang:,.0f} lagi untuk Gratis Ongkir!)".replace(",", "."))
    st.markdown(f"### Total Bayar: Rp{total_akhir:,.0f}".replace(",", "."))

    # Form Pembeli
    with st.form("form_checkout"):
        nama_pembeli = st.text_input("Nama Pemesan")
        alamat = st.text_area("Alamat / Patokan Rumah", placeholder="Contoh: Blok C No. 12, pagar hitam")
        metode_bayar = st.selectbox("Metode Pembayaran", ["COD (Bayar di Tempat)", "Transfer / QRIS"])
        submit = st.form_submit_button("✅ Lanjut Pesan via WhatsApp", type="primary")

    if submit:
        if not nama_pembeli or (metode_kirim == "Antar ke Rumah" and not alamat):
            st.error("Mohon isi **Nama Pemesan** dan **Alamat** terlebih dahulu.")
        else:
            # Susun teks pesan WhatsApp
            pesan_lines = [f"Halo {NAMA_WARUNG}! Saya mau pesan:"]
            pesan_lines.append("")
            for nama, qty, satuan, item_total in keranjang:
                pesan_lines.append(f"• {nama} ({qty} {satuan}) = Rp{item_total:,.0f}".replace(",", "."))
            pesan_lines.append("")
            pesan_lines.append(f"Subtotal: Rp{subtotal:,.0f}".replace(",", "."))
            pesan_lines.append(f"Pengiriman: {metode_kirim}")
            pesan_lines.append(f"Ongkir: Rp{ongkir:,.0f}".replace(",", "."))
            pesan_lines.append(f"*Total Bayar: Rp{total_akhir:,.0f}*".replace(",", "."))
            pesan_lines.append(f"Pembayaran: {metode_bayar}")
            pesan_lines.append("")
            pesan_lines.append(f"Nama: {nama_pembeli}")
            if metode_kirim == "Antar ke Rumah":
                pesan_lines.append(f"Alamat: {alamat}")

            pesan_teks = "\n".join(pesan_lines)
            link_wa = f"https://wa.me/{NOMOR_WA}?text={urllib.parse.quote(pesan_teks)}"

            st.success("Pesanan siap dikirim! Klik tombol di bawah ini untuk membuka WhatsApp:")
            st.link_button("📲 Kirim Pesanan ke WhatsApp Sekarang", link_wa, type="primary")
