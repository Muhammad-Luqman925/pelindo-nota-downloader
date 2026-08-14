import os
import urllib.parse
import requests
import base64
import fitz  # PyMuPDF
from playwright.sync_api import sync_playwright

def ensure_playwright_browsers():
    """Ensure playwright browsers are installed (useful for cloud hosting)"""
    # Pada Streamlit Cloud, kita harus memastikan Chromium terinstal
    os.system("playwright install chromium")

def download_notas_from_links(links, download_dir="hasil_nota_pelindo", progress_callback=None):
    """
    Downloads PDFs from a list of links.
    progress_callback is a function that takes (message, index, total).
    Returns a list of downloaded file paths.
    """
    os.makedirs(download_dir, exist_ok=True)
    downloaded_files = []
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for index, url in enumerate(links, 1):
            if not url.strip():
                continue
                
            parsed_url = urllib.parse.urlparse(url)
            query_params = urllib.parse.parse_qs(parsed_url.query)
            ze_number = query_params.get("ze", [f"nota_{index}"])[0]
            filename = f"Nota_{ze_number}.pdf"
            filepath = os.path.join(download_dir, filename)

            if os.path.exists(filepath):
                try:
                    with open(filepath, 'rb') as f:
                        if f.read(4) == b'%PDF':
                            downloaded_files.append({"filename": filename, "filepath": filepath})
                            if progress_callback:
                                progress_callback(f"⏩ Melewati {filename} (Sudah ada)", index, len(links))
                            continue
                except:
                    pass

            if progress_callback:
                progress_callback(f"Memproses {filename}...", index, len(links))

            try:
                page.goto(url, timeout=60000, wait_until="domcontentloaded")
                # Tunggu elemen PDF muncul (embed, iframe, atau object), tidak harus visible
                element = page.wait_for_selector("embed, iframe, object", state="attached", timeout=60000)
                src = element.get_attribute("src")

                if src:
                    if src.startswith("data:application/pdf;base64,"):
                        b64_data = src.split(",", 1)[1]
                        pdf_bytes = base64.b64decode(b64_data)
                        with open(filepath, "wb") as f:
                            f.write(pdf_bytes)
                        downloaded_files.append({"filename": filename, "filepath": filepath})
                        if progress_callback:
                            progress_callback(f"✅ Sukses: {filename}", index, len(links))
                    else:
                        response = requests.get(src, stream=True)
                        response.raise_for_status()
                        with open(filepath, "wb") as f:
                            for chunk in response.iter_content(chunk_size=8192):
                                f.write(chunk)
                        downloaded_files.append({"filename": filename, "filepath": filepath})
                        if progress_callback:
                            progress_callback(f"✅ Sukses: {filename}", index, len(links))
                else:
                    if progress_callback:
                        progress_callback(f"❌ Gagal: {filename} (Tag embed tidak valid)", index, len(links))

            except Exception as e:
                try:
                    page.screenshot(path=f"error_screenshot_{ze_number}.png")
                    screenshot_msg = f" (Screenshot disimpan sbg error_screenshot_{ze_number}.png)"
                except:
                    screenshot_msg = ""
                if progress_callback:
                    progress_callback(f"❌ Error {filename}: {e}{screenshot_msg}", index, len(links))

        browser.close()
        
    return downloaded_files

def merge_pdfs(pdf_list, output_filename="Gabungan_Nota.pdf"):
    """
    Merges a list of PDF file paths into one file and compresses it.
    Returns the path to the merged PDF.
    """
    if not pdf_list:
        return None
        
    merged_doc = fitz.open()
    for pdf_path in pdf_list:
        try:
            doc = fitz.open(pdf_path)
            merged_doc.insert_pdf(doc)
            doc.close()
        except Exception as e:
            print(f"Error merging {pdf_path}: {e}")
            
    # Save with compression options
    # garbage=3 (eliminate unreferenced objects, compress streams)
    # deflate=True (deflate uncompressed streams)
    merged_doc.save(output_filename, garbage=3, deflate=True)
    merged_doc.close()
    
    return output_filename

if __name__ == "__main__":
    # Fallback CLI jika masih mau dijalankan via terminal
    print("Script ini sekarang berjalan sebagai modul untuk app.py.")
    print("Gunakan perintah 'streamlit run app.py' untuk antarmuka web.")