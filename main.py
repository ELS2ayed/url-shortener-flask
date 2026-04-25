import sqlite3
import random
import string
import re
from flask import Flask, request, jsonify, redirect, render_template_string, abort

app = Flask(__name__)
DB_NAME = "urls.db"

HTML = """
<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>URL Shortener</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&display=swap');

    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg: #0a0a0f;
      --surface: #13131a;
      --border: #2a2a3a;
      --accent: #6c63ff;
      --accent2: #ff6584;
      --text: #e8e8f0;
      --muted: #7070a0;
      --success: #4ade80;
      --error: #f87171;
    }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Cairo', sans-serif;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 2rem;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 24px;
      padding: 3rem 2.5rem;
      width: 100%;
      max-width: 520px;
    }

    h1 { text-align: center; margin-bottom: 10px; }
    .subtitle { text-align: center; margin-bottom: 20px; color: var(--muted); }

    input {
      width: 100%;
      padding: 10px;
      border-radius: 10px;
      border: 1px solid var(--border);
      margin-top: 10px;
    }

    button {
      margin-top: 15px;
      width: 100%;
      padding: 10px;
      border-radius: 10px;
      border: none;
      background: var(--accent);
      color: white;
      cursor: pointer;
    }

    .result-box {
      margin-top: 15px;
      padding: 10px;
      border-radius: 10px;
    }

    .success { color: #4ade80; }
    .error { color: #f87171; }
  </style>
</head>

<body>

<div class="card">
  <h1>URL Shortener</h1>
  <p class="subtitle">Shorten your long links instantly</p>

  <input type="url" id="longUrl" placeholder="https://example.com" />
  <button onclick="shorten()">Shorten URL</button>

  <div id="result" class="result-box"></div>
</div>

<script>
async function shorten() {
  const url = document.getElementById('longUrl').value.trim();
  const box = document.getElementById('result');

  box.innerHTML = "";
  box.className = "result-box";

  if (!url) {
    box.classList.add("error");
    box.innerText = "Please enter a URL";
    return;
  }

  try {
    const res = await fetch('/shorten', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ url })
    });

    const data = await res.json();

    if (!res.ok) {
      box.classList.add("error");
      box.innerText = data.error || "Something went wrong";
      return;
    }

    const short = window.location.origin + '/' + data.short_code;

    box.classList.add("success");
    box.innerHTML = `
      <div>Short URL created successfully</div>
      <a href="${short}" target="_blank">${short}</a>
      <br><br>
      <button onclick="copyLink('${short}')">Copy</button>
    `;
  } catch {
    box.classList.add("error");
    box.innerText = "Server connection failed";
  }
}

function copyLink(text) {
  navigator.clipboard.writeText(text);
  alert("Copied");
}
</script>

</body>
</html>
"""

# Database
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


# Helpers
URL_REGEX = re.compile(r'^(https?://)')

def is_valid_url(url):
    return bool(URL_REGEX.match(url))


def generate_short_code(length=6):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))


def unique_short_code():
    with get_db() as conn:
        for _ in range(10):
            code = generate_short_code()
            exists = conn.execute(
                "SELECT 1 FROM urls WHERE short_code = ?", (code,)
            ).fetchone()
            if not exists:
                return code
    raise RuntimeError("Could not generate unique code")


# Routes
@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/shorten", methods=["POST"])
def shorten():
    data = request.get_json(silent=True)

    if not data or "url" not in data:
        return jsonify({"error": "URL field is required"}), 400

    original_url = data["url"].strip()

    if not original_url:
        return jsonify({"error": "URL cannot be empty"}), 400

    if not is_valid_url(original_url):
        return jsonify({"error": "Invalid URL. Must start with http:// or https://"}), 400

    try:
        short_code = unique_short_code()
        with get_db() as conn:
            conn.execute(
                "INSERT INTO urls (short_code, original_url) VALUES (?, ?)",
                (short_code, original_url),
            )
            conn.commit()
    except Exception as e:
        return jsonify({"error": f"Database error: {str(e)}"}), 500

    short_url = request.host_url.rstrip("/") + "/" + short_code
    return jsonify({"short_code": short_code, "short_url": short_url}), 201


@app.route("/<string:short_code>")
def redirect_to_original(short_code):
    if len(short_code) != 6 or not short_code.isalnum():
        abort(400)

    with get_db() as conn:
        row = conn.execute(
            "SELECT original_url FROM urls WHERE short_code = ?", (short_code,)
        ).fetchone()

    if row is None:
        return jsonify({"error": "Short code not found"}), 404

    return redirect(row["original_url"], code=302)


if __name__ == "__main__":
    init_db()
    print("Database ready")
    print("Server running at http://127.0.0.1:5000")
    app.run(debug=True)