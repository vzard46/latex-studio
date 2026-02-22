import os, subprocess, threading
from flask import Flask, request, jsonify, render_template, send_file, make_response

app = Flask(__name__)

BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
WORK_DIR    = os.path.join(BASE_DIR, "resumes")
TEX_FILE    = os.path.join(WORK_DIR, "temp.tex")
PDF_FILE    = os.path.join(WORK_DIR, "temp.pdf")
_lock       = threading.Lock()

os.makedirs(WORK_DIR, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/compile", methods=["POST"])
def compile_latex():
    code = request.json.get("code", "").strip()

    if not code:
        return jsonify({"success": False, "log": "Editor is empty."})
    if "\\begin{document}" not in code:
        return jsonify({"success": False, "log": "Missing \\begin{document}."})
    if not _lock.acquire(blocking=False):
        return jsonify({"success": False, "log": "Server busy — try again in a moment."})

    try:
        # Clean aux files + old PDF before every compile
        for ext in (".aux", ".log", ".out", ".toc"):
            try: os.remove(os.path.join(WORK_DIR, "temp" + ext))
            except FileNotFoundError: pass
        if os.path.exists(PDF_FILE):
            os.remove(PDF_FILE)

        with open(TEX_FILE, "w", encoding="utf-8") as f:
            f.write(code)

        cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
               "-output-directory", WORK_DIR, TEX_FILE]

        log = ""
        for _ in range(2):
            r   = subprocess.run(cmd, timeout=60, capture_output=True,
                                 text=True, encoding="utf-8", errors="replace")
            log = r.stdout + r.stderr

        if not os.path.exists(PDF_FILE):
            errors = [l for l in log.splitlines() if l.startswith("!") or "error" in l.lower()]
            return jsonify({"success": False, "log": "\n".join(errors[:60]) or log[-2000:]})

        return jsonify({"success": True})

    except FileNotFoundError:
        return jsonify({"success": False, "log": "pdflatex not found. Install TeX Live or MiKTeX."})
    except subprocess.TimeoutExpired:
        return jsonify({"success": False, "log": "Compilation timed out (60 s)."})
    except Exception as e:
        return jsonify({"success": False, "log": str(e)})
    finally:
        _lock.release()


@app.route("/pdf")
def get_pdf():
    if not os.path.exists(PDF_FILE):
        return "No PDF yet", 404
    r = make_response(send_file(PDF_FILE, mimetype="application/pdf"))
    r.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    r.headers["Pragma"]        = "no-cache"
    r.headers["Expires"]       = "0"
    return r


if __name__ == "__main__":
    port  = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV") != "production"
    app.run(host="0.0.0.0", port=port, debug=debug)
