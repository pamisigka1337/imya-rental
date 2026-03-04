#!/usr/bin/env python3
"""Simple backend for image uploads + static file hosting."""

from __future__ import annotations

import cgi
import json
import os
import re
import shutil
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
MAX_FILE_SIZE_MB = 10
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_MIME_PREFIX = "image/"

FALLBACK_INDEX_HTML = """<!doctype html>
<html lang="ru">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Загрузка фотографий</title>
    <link rel="stylesheet" href="/styles.css" />
  </head>
  <body>
    <main class="container">
      <h1>Добавление фотографий</h1>
      <p class="subtitle">Выберите изображения, чтобы они загрузились и отобразились в предпросмотре.</p>

      <label class="upload-zone" id="uploadZone" for="photoInput">
        <input id="photoInput" type="file" accept="image/*" multiple />
        <span>Перетащите фото сюда или нажмите для выбора</span>
      </label>

      <p id="status" class="status" role="status" aria-live="polite"></p>

      <section>
        <h2>Предпросмотр</h2>
        <div id="previewGrid" class="preview-grid" aria-label="Предпросмотр выбранных изображений"></div>
      </section>
    </main>

    <script src="/app.js"></script>
  </body>
</html>
"""

class UploadHTTPRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def end_json(self, status: HTTPStatus, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/upload":
            self.end_json(HTTPStatus.NOT_FOUND, {"error": "Маршрут не найден"})
            return

        content_type = self.headers.get("Content-Type", "")
        if not content_type.startswith("multipart/form-data"):
            self.end_json(HTTPStatus.BAD_REQUEST, {"error": "Ожидается multipart/form-data"})
            return

        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": content_type,
            },
        )

        files_field = form["photos"] if "photos" in form else []
        file_items = files_field if isinstance(files_field, list) else [files_field]

        if not file_items or file_items == [None]:
            self.end_json(HTTPStatus.BAD_REQUEST, {"error": "Не выбраны файлы для загрузки"})
            return

        UPLOAD_DIR.mkdir(exist_ok=True)
        uploaded = []

        for item in file_items:
            if not getattr(item, "filename", None):
                continue

            original_name = Path(item.filename).name
            safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", original_name)
            ext = Path(safe_name).suffix.lower()
            mime = item.type or ""

            if ext not in ALLOWED_EXTENSIONS or not mime.startswith(ALLOWED_MIME_PREFIX):
                self.end_json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "error": f"Файл {original_name} не поддерживается. Разрешены: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
                    },
                )
                return

            data = item.file.read()
            if len(data) > MAX_FILE_SIZE_BYTES:
                self.end_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": f"Файл {original_name} превышает лимит {MAX_FILE_SIZE_MB} MB"},
                )
                return

            destination = UPLOAD_DIR / safe_name
            suffix = 1
            while destination.exists():
                destination = UPLOAD_DIR / f"{Path(safe_name).stem}_{suffix}{ext}"
                suffix += 1

            with destination.open("wb") as out:
                out.write(data)

            uploaded.append(
                {
                    "name": destination.name,
                    "url": f"/uploads/{destination.name}",
                    "size": len(data),
                }
            )

        if not uploaded:
            self.end_json(HTTPStatus.BAD_REQUEST, {"error": "Файлы не получены"})
            return

        self.end_json(HTTPStatus.CREATED, {"uploaded": uploaded})

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path in {"/", "/index.html"} and not (BASE_DIR / "index.html").exists():
            body = FALLBACK_INDEX_HTML.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path.startswith("/uploads/"):
            requested = unquote(parsed.path.removeprefix("/uploads/"))
            candidate = (UPLOAD_DIR / requested).resolve()
            if not str(candidate).startswith(str(UPLOAD_DIR.resolve())) or not candidate.exists():
                self.send_error(HTTPStatus.NOT_FOUND, "Файл не найден")
                return

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", self.guess_type(str(candidate)))
            self.send_header("Content-Length", str(candidate.stat().st_size))
            self.end_headers()
            with candidate.open("rb") as f:
                shutil.copyfileobj(f, self.wfile)
            return

        return super().do_GET()


def run():
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "4173"))
    server = ThreadingHTTPServer((host, port), UploadHTTPRequestHandler)
    print(f"Server running on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
