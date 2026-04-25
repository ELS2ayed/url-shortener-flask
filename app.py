from flask import Flask, request, jsonify, redirect, render_template, abort
from database import get_db, init_db
from utils import is_valid_url, unique_short_code

app = Flask(__name__)


# Routes

@app.route("/")
def index():
    """Show the HTML form."""
    return render_template("index.html")


@app.route("/shorten", methods=["POST"])
def shorten():
    """Accept a JSON body with a 'url' field and return a short code."""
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
    """Redirect to the original URL, or return an error."""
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
