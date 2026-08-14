import sys
import json
from download_nota import download_notas_from_links

# Pastikan output menggunakan UTF-8 agar tidak error saat print emoji
sys.stdout.reconfigure(encoding='utf-8')

try:
    links = json.loads(sys.argv[1])
except:
    sys.exit(1)

def callback(message, current, total):
    # Print JSON ke stdout agar bisa dibaca oleh app.py
    print(json.dumps({"message": message, "current": current, "total": total}))
    sys.stdout.flush()

downloaded_files = download_notas_from_links(links, progress_callback=callback)

# Kirim hasil akhir
print(json.dumps({"status": "done", "files": downloaded_files}))
sys.stdout.flush()
