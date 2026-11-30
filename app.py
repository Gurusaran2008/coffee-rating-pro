"""Coffee Rating Application - Flask + SQLite backend."""
import os
import sqlite3
from contextlib import closing
from flask import Flask, g, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__, instance_relative_config=True)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-this-secret")
os.makedirs(app.instance_path, exist_ok=True)
DB_PATH = os.path.join(app.instance_path, "coffee.db")
UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

# (name, description, image, category, starting votes) - inserted only into an empty database
SEED = [
    ("Ethiopian Yirgacheffe", "Bright and floral with jasmine, bergamot and a lemony finish.", "ethiopian-yirgacheffe.svg", "Single Origin", 14),
    ("Sumatra Mandheling", "Full-bodied and earthy with notes of dark chocolate and cedar.", "sumatra-mandheling.svg", "Single Origin", 9),
    ("Cold Brew Nitro", "Steeped for 18 hours, infused with nitrogen for a creamy, velvety pour.", "cold-brew-nitro.svg", "Cold", 17),
    ("Vanilla Latte", "Smooth espresso with steamed milk and a touch of Madagascar vanilla.", "vanilla-latte.svg", "Milk-Based", 21),
    ("Mexican Chiapas", "Balanced and sweet with toasted nuts, cocoa and brown sugar.", "mexican-chiapas.svg", "Single Origin", 6),
    ("Cold Brew", "Slow-steeped and served over ice: low acidity, naturally sweet.", "cold-brew.svg", "Cold", 12),
    ("Pava Ator", "The house specialty blend with caramel sweetness and a warm spice finish.", "pava-ator.svg", "Specialty", 8),
]


def init_db():
    """Create the coffees table and insert sample records if it is empty."""
    with closing(sqlite3.connect(DB_PATH)) as con, con:
        con.execute(
            """CREATE TABLE IF NOT EXISTS coffees (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   name TEXT NOT NULL UNIQUE,
                   description TEXT NOT NULL,
                   image TEXT NOT NULL,
                   category TEXT NOT NULL DEFAULT 'Specialty',
                   votes INTEGER NOT NULL DEFAULT 0 CHECK (votes >= 0))"""
        )
        if con.execute("SELECT COUNT(*) FROM coffees").fetchone()[0] == 0:
            con.executemany(
                "INSERT INTO coffees (name, description, image, category, votes) VALUES (?, ?, ?, ?, ?)", SEED
            )
        con.execute(
            """CREATE TABLE IF NOT EXISTS users (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   username TEXT NOT NULL UNIQUE,
                   password_hash TEXT NOT NULL,
                   is_admin INTEGER NOT NULL DEFAULT 0,
                   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS favorites (
                   user_id INTEGER NOT NULL,
                   coffee_id INTEGER NOT NULL,
                   PRIMARY KEY (user_id, coffee_id),
                   FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                   FOREIGN KEY (coffee_id) REFERENCES coffees(id) ON DELETE CASCADE)"""
        )
        con.execute(
            """CREATE TABLE IF NOT EXISTS reviews (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   user_id INTEGER NOT NULL,
                   coffee_id INTEGER NOT NULL,
                   rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                   comment TEXT NOT NULL,
                   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                   UNIQUE(user_id, coffee_id),
                   FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                   FOREIGN KEY (coffee_id) REFERENCES coffees(id) ON DELETE CASCADE)"""
        )
        admin_username = os.environ.get("BEAN_BALLOT_ADMIN", "admin")
        admin_password = os.environ.get("BEAN_BALLOT_ADMIN_PASSWORD", "admin123")
        if not con.execute("SELECT 1 FROM users WHERE is_admin = 1").fetchone():
            con.execute(
                "INSERT OR IGNORE INTO users (username, password_hash, is_admin) VALUES (?, ?, 1)",
                (admin_username, generate_password_hash(admin_password)),
            )


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def fetch_coffees():
    db = get_db()
    rows = db.execute(
        """SELECT c.id, c.name, c.description, c.image, c.category, c.votes,
                  COALESCE(AVG(r.rating), 0) AS average_rating,
                  COUNT(r.id) AS review_count
           FROM coffees c
           LEFT JOIN reviews r ON r.coffee_id = c.id
           GROUP BY c.id
           ORDER BY c.id"""
    ).fetchall()
    result = [dict(r) for r in rows]
    if "user_id" in session:
        favorite_ids = {
            r["coffee_id"] for r in db.execute(
                "SELECT coffee_id FROM favorites WHERE user_id = ?", (session["user_id"],)
            ).fetchall()
        }
        for coffee in result:
            coffee["favorite"] = coffee["id"] in favorite_ids
    else:
        for coffee in result:
            coffee["favorite"] = False
    return result


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/coffees")
def api_coffees():
    try:
        coffees = fetch_coffees()
    except sqlite3.Error:
        app.logger.exception("Failed to read coffees")
        return jsonify(success=False, error="Could not read coffee data."), 500
    return jsonify(success=True, coffees=coffees, total_votes=sum(c["votes"] for c in coffees))


@app.get("/api/leaderboard")
def api_leaderboard():
    try:
        rows = get_db().execute(
            "SELECT id, name, image, votes FROM coffees ORDER BY votes DESC, name ASC LIMIT 3"
        ).fetchall()
    except sqlite3.Error:
        app.logger.exception("Failed to read leaderboard")
        return jsonify(success=False, error="Could not read leaderboard."), 500
    board = [{"rank": i + 1, **dict(r)} for i, r in enumerate(rows)]
    return jsonify(success=True, leaderboard=board)


@app.post("/vote/<int:coffee_id>")
def vote(coffee_id):
    """Validate the ID, atomically increment the vote count and return the new value."""
    db = get_db()
    try:
        with db:  # one transaction: commits on success, rolls back on error
            cur = db.execute("UPDATE coffees SET votes = votes + 1 WHERE id = ?", (coffee_id,))
            if cur.rowcount == 0:
                return jsonify(success=False, error="Coffee not found."), 404
            row = db.execute("SELECT id, name, votes FROM coffees WHERE id = ?", (coffee_id,)).fetchone()
            total = db.execute("SELECT COALESCE(SUM(votes), 0) FROM coffees").fetchone()[0]
    except sqlite3.Error:
        app.logger.exception("Vote failed for coffee %s", coffee_id)
        return jsonify(success=False, error="Database error. Please try again."), 500
    return jsonify(success=True, id=row["id"], name=row["name"], votes=row["votes"], total_votes=total)


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return get_db().execute(
        "SELECT id, username, is_admin FROM users WHERE id = ?", (user_id,)
    ).fetchone()


def require_admin():
    user = current_user()
    if not user or not user["is_admin"]:
        return None
    return user


@app.post("/api/auth/register")
def register():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    if len(username) < 3 or len(username) > 30:
        return jsonify(success=False, error="Username must be 3-30 characters."), 400
    if len(password) < 6:
        return jsonify(success=False, error="Password must be at least 6 characters."), 400
    try:
        db = get_db()
        cur = db.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, generate_password_hash(password)),
        )
        db.commit()
        session["user_id"] = cur.lastrowid
        return jsonify(success=True, user={"id": cur.lastrowid, "username": username, "is_admin": False})
    except sqlite3.IntegrityError:
        return jsonify(success=False, error="That username is already taken."), 409


@app.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    user = get_db().execute(
        "SELECT id, username, password_hash, is_admin FROM users WHERE username = ?", (username,)
    ).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify(success=False, error="Invalid username or password."), 401
    session["user_id"] = user["id"]
    return jsonify(success=True, user={"id": user["id"], "username": user["username"], "is_admin": bool(user["is_admin"])})


@app.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify(success=True)


@app.get("/api/auth/me")
def me():
    user = current_user()
    if not user:
        return jsonify(success=True, user=None)
    return jsonify(success=True, user={"id": user["id"], "username": user["username"], "is_admin": bool(user["is_admin"])})


@app.post("/api/coffees/<int:coffee_id>/favorite")
def toggle_favorite(coffee_id):
    user = current_user()
    if not user:
        return jsonify(success=False, error="Sign in to save favorites."), 401
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM favorites WHERE user_id = ? AND coffee_id = ?", (user["id"], coffee_id)
    ).fetchone()
    if exists:
        db.execute("DELETE FROM favorites WHERE user_id = ? AND coffee_id = ?", (user["id"], coffee_id))
        favorite = False
    else:
        if not db.execute("SELECT 1 FROM coffees WHERE id = ?", (coffee_id,)).fetchone():
            return jsonify(success=False, error="Coffee not found."), 404
        db.execute("INSERT INTO favorites (user_id, coffee_id) VALUES (?, ?)", (user["id"], coffee_id))
        favorite = True
    db.commit()
    return jsonify(success=True, favorite=favorite)


@app.get("/api/coffees/<int:coffee_id>/reviews")
def reviews(coffee_id):
    rows = get_db().execute(
        """SELECT r.id, r.rating, r.comment, r.created_at, u.username
           FROM reviews r JOIN users u ON u.id = r.user_id
           WHERE r.coffee_id = ? ORDER BY r.created_at DESC, r.id DESC""",
        (coffee_id,),
    ).fetchall()
    return jsonify(success=True, reviews=[dict(row) for row in rows])


@app.post("/api/coffees/<int:coffee_id>/reviews")
def save_review(coffee_id):
    user = current_user()
    if not user:
        return jsonify(success=False, error="Sign in to leave a review."), 401
    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    comment = str(data.get("comment", "")).strip()
    if not isinstance(rating, int) or rating < 1 or rating > 5:
        return jsonify(success=False, error="Choose a rating from 1 to 5."), 400
    if len(comment) < 3 or len(comment) > 500:
        return jsonify(success=False, error="Review must be 3-500 characters."), 400
    db = get_db()
    if not db.execute("SELECT 1 FROM coffees WHERE id = ?", (coffee_id,)).fetchone():
        return jsonify(success=False, error="Coffee not found."), 404
    db.execute(
        """INSERT INTO reviews (user_id, coffee_id, rating, comment)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(user_id, coffee_id) DO UPDATE SET rating = excluded.rating,
           comment = excluded.comment, created_at = CURRENT_TIMESTAMP""",
        (user["id"], coffee_id, rating, comment),
    )
    db.commit()
    return jsonify(success=True)


@app.get("/api/admin/analytics")
def analytics():
    if not require_admin():
        return jsonify(success=False, error="Admin access required."), 403
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_reviews = db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    categories = [dict(r) for r in db.execute(
        "SELECT category, COUNT(*) AS coffees, SUM(votes) AS votes FROM coffees GROUP BY category"
    ).fetchall()]
    top = [dict(r) for r in db.execute(
        "SELECT id, name, votes FROM coffees ORDER BY votes DESC, name ASC LIMIT 10"
    ).fetchall()]
    return jsonify(success=True, analytics={
        "total_users": total_users,
        "total_reviews": total_reviews,
        "categories": categories,
        "top": top,
    })


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/api/admin/coffees", methods=["POST", "PUT"])
def manage_coffee():
    if not require_admin():
        return jsonify(success=False, error="Admin access required."), 403
    data = request.form
    coffee_id = data.get("id")
    name = str(data.get("name", "")).strip()
    description = str(data.get("description", "")).strip()
    category = str(data.get("category", "")).strip()
    if len(name) < 2 or len(description) < 3 or len(category) < 2:
        return jsonify(success=False, error="Name, description and category are required."), 400
    image = str(data.get("image", "")).strip()
    upload = request.files.get("image_file")
    if upload and upload.filename:
        if not allowed_file(upload.filename):
            return jsonify(success=False, error="Unsupported image type."), 400
        filename = secure_filename(upload.filename)
        filename = f"{os.urandom(8).hex()}-{filename}"
        upload.save(os.path.join(UPLOAD_FOLDER, filename))
        image = f"uploads/{filename}"
    db = get_db()
    try:
        if request.method == "PUT":
            if not coffee_id:
                return jsonify(success=False, error="Coffee ID is required."), 400
            if image:
                db.execute(
                    "UPDATE coffees SET name=?, description=?, category=?, image=? WHERE id=?",
                    (name, description, category, image, coffee_id),
                )
            else:
                db.execute(
                    "UPDATE coffees SET name=?, description=?, category=? WHERE id=?",
                    (name, description, category, coffee_id),
                )
        else:
            db.execute(
                "INSERT INTO coffees (name, description, image, category, votes) VALUES (?, ?, ?, ?, 0)",
                (name, description, image or "cold-brew.svg", category),
            )
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify(success=False, error="A coffee with that name already exists."), 409
    return jsonify(success=True)


@app.delete("/api/admin/coffees/<int:coffee_id>")
def delete_coffee(coffee_id):
    if not require_admin():
        return jsonify(success=False, error="Admin access required."), 403
    db = get_db()
    cur = db.execute("DELETE FROM coffees WHERE id = ?", (coffee_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(success=False, error="Coffee not found."), 404
    return jsonify(success=True)


@app.errorhandler(404)
@app.errorhandler(405)
def handle_http_error(err):
    if request.path.startswith(("/vote", "/api")):
        return jsonify(success=False, error=err.name), err.code
    return err


init_db()

if __name__ == "__main__":
    app.run(debug=True)
