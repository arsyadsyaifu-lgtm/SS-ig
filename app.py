import io, os, tempfile, zipfile
from urllib.parse import urlparse

import yt_dlp
from flask import Flask, jsonify, request, send_file

app = Flask(__name__)


def valid(url):
    p = urlparse(url)
    return (p.scheme == "https"
            and p.netloc in ("instagram.com", "www.instagram.com")
            and p.path.startswith(("/reel/", "/reels/", "/p/", "/tv/")))


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.post("/api/download")
def download():
    url = (request.get_json(silent=True) or {}).get("url", "").strip()
    if not valid(url):
        return jsonify(error="Tempel tautan Reels atau postingan Instagram yang benar."), 400

    with tempfile.TemporaryDirectory() as tmp:
        opts = {
            "outtmpl": os.path.join(tmp, "%(id)s.%(ext)s"),
            "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
            "merge_output_format": "mp4",
            "max_filesize": 200 * 1024 * 1024,
            "playlistend": 10,
            "quiet": True,
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
        except Exception as e:
            app.logger.warning(e)
            return jsonify(error="Gagal mengambil video. Pastikan akunnya publik dan isinya video, lalu coba lagi nanti."), 502

        files = sorted(f for f in os.listdir(tmp) if not f.endswith(".part"))
        if not files:
            return jsonify(error="Tidak ada video yang bisa disimpan (foto belum didukung)."), 404

        if len(files) == 1:
            name = files[0]
            with open(os.path.join(tmp, name), "rb") as f:
                data = io.BytesIO(f.read())
        else:
            name = "instagram.zip"
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as z:
                for f in files:
                    z.write(os.path.join(tmp, f), f)
            data.seek(0)

    return send_file(data, as_attachment=True, download_name=name)


if __name__ == "__main__":
    app.run(port=5000)
