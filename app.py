# -------------------------------------------------
# app.py – Web‑Server und JSON‑API für das Frontend
# -------------------------------------------------

import os
import sys
from pathlib import Path

from flask import (
    Flask, render_template,
    request, jsonify, send_from_directory
)
from werkzeug.utils import secure_filename

# ----- Projekt‑Root zum Python‑Path hinzufügen -------------
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))          # macht core.py importierbar
# -----------------------------------------------------------

# ----- Import deiner bestehenden Logik ----------------------
try:
    from core import RAGChatbot            # Klasse aus core.py
except Exception as exc:
    raise ImportError("core.py muss die Klasse RAGChatbot exportieren") from exc
# -----------------------------------------------------------

app = Flask(
    __name__,
    static_folder="static",
    template_folder="templates"
)

# ---------- Konfiguration ----------------------------------
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024          # 50 MiB max. PDF‑Size
#app.config["UPLOAD_EXTENSIONS"]   = [".pdf"]
#app.config["UPLOAD_PATH"]         = str(BASE_DIR / "uploaded_pdfs")
# -----------------------------------------------------------

# ---------- Globale Bot‑Instanz (wie im CLI) -------------
bot = RAGChatbot()                     # öffnet/erstellt ./lancedb

DEFAULT_PDF_DIR = BASE_DIR / "pdfs"
if DEFAULT_PDF_DIR.is_dir():
    print(f"🔎  Durchsuche {DEFAULT_PDF_DIR} nach PDFs …")
    for pdf_path in sorted(DEFAULT_PDF_DIR.rglob("*.pdf")):
        bot.add_pdf(pdf_path)          # Indexieren wie im CLI
else:
    print(f"⚠️  Ordner '{DEFAULT_PDF_DIR}' nicht gefunden – starte ohne Vor‑Import.")
# -----------------------------------------------------------

# ---------- Routen -----------------------------------------
@app.route("/")
def index():
    """HTML‑Startseite ausliefern."""
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Erwartet JSON: {"message": "..."}
    Antwort   : {"reply": "..."}  (oder error)
    """
    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"error": "Keine Nachricht erhalten"}), 400

    user_msg = str(data["message"]).strip()
    if not user_msg:
        return jsonify({"reply": ""})

    # optionaler Modell‑Parameter (Standard aus CLI)
    model = request.args.get("model", "llama3.1:70b")

    try:
        answer = bot.ask(user_msg, model=model)   # exakt dieselbe Logik wie im CLI
    except Exception as exc:
        return jsonify({"error": f"Bot‑Fehler: {exc}"}), 500

    return jsonify({"reply": answer})


# ----- Optionaler PDF‑Upload (für das Frontend) ----------
#@app.route("/api/upload", methods=["POST"])
#def upload_pdf():
    """
    Erwartet ein multipart/form-data mit Feld "file".
    Speichert die Datei, fügt sie dem Bot hinzu und gibt
    {"status":"ok","filename": "..."} zurück.
    """
    uploaded_file = request.files.get("file")
    if not uploaded_file:
        return jsonify({"error": "Keine Datei empfangen"}), 400

    filename = secure_filename(uploaded_file.filename)
    ext = Path(filename).suffix.lower()
    if ext not in app.config["UPLOAD_EXTENSIONS"]:
        return jsonify(
            {"error": f"Erlaubte Endungen: {app.config['UPLOAD_EXTENSIONS']}"}
        ), 400

    os.makedirs(app.config["UPLOAD_PATH"], exist_ok=True)
    save_path = Path(app.config["UPLOAD_PATH"]) / filename
    uploaded_file.save(save_path)

    # ---- Indexiere das neue PDF ---------------------------
    try:
        bot.add_pdf(save_path, force=False)   # gleiche Methode wie im CLI
    except Exception as exc:
        return jsonify({"error": f"Konnte PDF nicht indexieren: {exc}"}), 500

    return jsonify({"status": "ok", "filename": filename})


# ----- Optionales Serving für heruntergeladene PDFs -----
#@app.route("/uploads/<path:filename>")
#def download_file(filename):
    return send_from_directory(app.config["UPLOAD_PATH"], filename, as_attachment=True)


# ---------------------------------------------------------
if __name__ == "__main__":
    # Im Entwicklungsmodus; in Produktion bitte gunicorn/uWSGI verwenden
    app.run(host="0.0.0.0", port=5000, debug=True)
