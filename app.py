# pyrefly: ignore [missing-import]
import streamlit as st
import os
from download_nota import download_notas_from_links, merge_pdfs, ensure_playwright_browsers

# Konfigurasi Halaman Web
st.set_page_config(page_title="Pelindo Nota Downloader", page_icon="📄", layout="centered")

st.title("📄 Pelindo Nota Downloader & Merger")
st.markdown("Aplikasi web untuk mengunduh nota PDF dari e-billing Pelindo, lalu menggabungkannya.")

# Setup Playwright saat aplikasi pertama kali dijalankan
@st.cache_resource
def setup_playwright():
    ensure_playwright_browsers()

setup_playwright()

# State management untuk menyimpan data yang sudah di-download
if "downloaded_files" not in st.session_state:
    st.session_state.downloaded_files = []

# Input area
st.subheader("1. Masukkan Link Nota")
links_input = st.text_area("Tempel (paste) link nota Anda di sini. Satu baris untuk satu link.", height=200, placeholder="https://eservice.pelindo.co.id/cetak-nota?ze=123...\nhttps://eservice.pelindo.co.id/cetak-nota?ze=456...")

# Tombol download
if st.button("Mulai Download 🚀"):
    links = [line.strip() for line in links_input.split('\n') if line.strip()]
    
    if not links:
        st.warning("⚠️ Harap masukkan setidaknya satu link!")
    else:
        st.info(f"🔄 Memulai proses unduh {len(links)} nota...")
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Tambahkan penyimpan error
        errors_log = []
        
        def update_progress(message, current, total):
            status_text.text(f"[{current}/{total}] {message}")
            progress_bar.progress(current / total)
            if "❌" in message:
                errors_log.append(message)
            
        with st.spinner("Sedang memproses... Harap tunggu, proses ini butuh waktu beberapa saat."):
            import subprocess
            import json
            import sys
            
            downloaded = []
            
            # Kita jalankan Playwright di proses terpisah agar tidak bentrok dengan thread Streamlit!
            process = subprocess.Popen(
                [sys.executable, "runner.py", json.dumps(links)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace"
            )
            
            for line in process.stdout:
                line = line.strip()
                if not line: continue
                
                try:
                    data = json.loads(line)
                    if "status" in data and data["status"] == "done":
                        downloaded = data.get("files", [])
                    elif "message" in data:
                        update_progress(data["message"], data["current"], data["total"])
                except:
                    # Abaikan jika bukan JSON (mungkin log biasa)
                    pass
            
            process.wait()
            st.session_state.downloaded_files = downloaded
            
        status_text.text("Selesai diproses!")
        progress_bar.empty()
        
        if downloaded:
            st.success(f"✅ Berhasil mengunduh {len(downloaded)} dari {len(links)} nota.")
        else:
            st.error("❌ Tidak ada nota yang berhasil diunduh. Silakan cek link Anda atau lihat log error di bawah.")
            
        if errors_log:
            with st.expander("Lihat Detail Error", expanded=True):
                for err in errors_log:
                    st.write(err)

# Fitur Merge
if st.session_state.downloaded_files:
    st.divider()
    st.subheader("2. Gabungkan PDF (Merge)")
    
    st.write("Pilih file mana saja yang ingin digabungkan:")
    
    selected_files = []
    
    # Menampilkan daftar checkbox
    for file_info in st.session_state.downloaded_files:
        # Default tercentang semua
        if st.checkbox(file_info['filename'], value=True):
            selected_files.append(file_info['filepath'])
            
    st.write(f"*(Terpilih: {len(selected_files)} file dari total {len(st.session_state.downloaded_files)} file)*")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        merge_name = st.text_input("Nama File Gabungan:", value="Gabungan_Nota.pdf")
            
    with col2:
        st.write("") # spacer
        st.write("") # spacer
        if st.button("Gabung PDF Terpilih 🔗", use_container_width=True):
            if not selected_files:
                st.warning("⚠️ Pilih setidaknya satu file untuk digabung.")
            else:
                with st.spinner("Sedang menggabungkan dan mengompres PDF..."):
                    # Pastikan nama file berakhiran .pdf
                    if not merge_name.lower().endswith(".pdf"):
                        merge_name += ".pdf"
                        
                    merged_path = merge_pdfs(selected_files, merge_name)
                    
                if merged_path and os.path.exists(merged_path):
                    st.success("✅ File berhasil digabungkan!")
                    
                    # Tampilkan tombol download
                    with open(merged_path, "rb") as f:
                        pdf_bytes = f.read()
                        
                    st.download_button(
                        label="⬇️ Unduh PDF Gabungan Sekarang",
                        data=pdf_bytes,
                        file_name=merge_name,
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True
                    )
                else:
                    st.error("❌ Gagal menggabungkan file.")
