# Stars, Strings & Cards — readings shop
#
# Melanie Kennon's own readings business: pendulum yes/no readings,
# tarot card readings, and in-depth astrology charts, sold in packages
# at set prices.
#
# Readings are spiritual guidance and for entertainment. They are not
# guaranteed predictions, and nothing here claims 100% accuracy.
#
# **Payments:** no real money moves inside this app and there are no
# card fields anywhere. The payment step is ready for Melanie's own
# Stripe account: she pastes her Stripe Payment Link into config.py
# and the Pay button sends buyers to Stripe to pay her.

import os
import re
import secrets
from io import BytesIO

from flask import (
    Flask, g, render_template, request, redirect, url_for,
    session, flash, send_file, abort, Response,
)
from werkzeug.security import generate_password_hash, check_password_hash

import config
import db as dbmod

app = Flask(__name__)
# The key that signs login sessions. It comes from the SECRET_KEY setting
# on the host, so it is never written in this file. The fallback is only
# for running it on Melanie's own computer.
# No known fallback: without SECRET_KEY each process gets a random key,
# so nobody can forge a login session from reading this repo. (Logins
# then reset on restart, which is why Render should have SECRET_KEY set.)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_urlsafe(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True
# Render serves HTTPS through a proxy; trust its forwarded proto/host so
# sitemap and robots links come out as https.
from werkzeug.middleware.proxy_fix import ProxyFix
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(BASE_DIR, "stars_strings_and_cards.db")

BRAND_NAME = config.BRAND_NAME
ADMIN_EMAIL = "admin@starsstringsandcards.com"
DEMO_CLIENT_EMAIL = "client@starsstringsandcards.com"
EXTRA_QUESTION_PRICE = 4
WORD_DOC_PRICE = 10

# One place for every package. Prices approved by Melanie.
PACKAGES = {
    "christmas-stocking-stuffer": {
        "id": "christmas-stocking-stuffer", "kind": "christmas",
        "name": "Stocking Stuffer", "price": 19,
        "desc": "3 pendulum questions + a single-card tarot reading. Regular price $22.",
        "questions": 4,
    },
    "christmas-cards": {
        "id": "christmas-cards", "kind": "christmas",
        "name": "Christmas Cards", "price": 38,
        "desc": "5 pendulum questions + a 3-card tarot spread. Regular price $43.",
        "questions": 6,
    },
    "christmas-new-year-stars": {
        "id": "christmas-new-year-stars", "kind": "christmas",
        "name": "New Year Stars", "price": 69,
        "desc": "A Year-Ahead chart + a 3-card tarot spread + 3 pendulum questions. Regular price $82.",
        "questions": 4, "needs_birth": True,
    },
    "pendulum-1": {
        "id": "pendulum-1", "kind": "pendulum",
        "name": "Pendulum — 1 Question", "price": 5,
        "desc": "One yes or no question, answered with the pendulum.",
        "questions": 1,
    },
    "pendulum-3": {
        "id": "pendulum-3", "kind": "pendulum",
        "name": "Pendulum — 3 Questions", "price": 12,
        "desc": "Three yes or no questions, answered with the pendulum.",
        "questions": 3,
    },
    "pendulum-5": {
        "id": "pendulum-5", "kind": "pendulum",
        "name": "Pendulum — 5 Questions", "price": 18,
        "desc": "Five yes or no questions, answered with the pendulum.",
        "questions": 5,
    },
    "tarot-single": {
        "id": "tarot-single", "kind": "tarot",
        "name": "Tarot — Single Card", "price": 10,
        "desc": "One card pulled for your question, with a full write-up of what it means.",
        "questions": 1,
    },
    "tarot-3": {
        "id": "tarot-3", "kind": "tarot",
        "name": "Tarot — 3-Card Spread", "price": 25,
        "desc": "Past, present, and future — three cards with a full write-up.",
        "questions": 1,
    },
    "tarot-full": {
        "id": "tarot-full", "kind": "tarot",
        "name": "Tarot — Full Spread (Celtic Cross)", "price": 45,
        "desc": "The full Celtic Cross spread — ten cards covering your whole question, with a full write-up.",
        "questions": 1,
    },
    "astro-chart": {
        "id": "astro-chart", "kind": "astrology",
        "name": "Astrology — Natal Chart", "price": 35,
        "desc": "Your birth chart, read in full — your sun, moon, and rising signs and what they mean for you.",
        "questions": 0,
    },
    "astro-deep": {
        "id": "astro-deep", "kind": "astrology",
        "name": "Astrology — In-Depth Chart + Word Doc + Chart Image", "price": 60,
        "desc": "The full in-depth birth chart, with a detailed Word document and an image of your chart to keep.",
        "questions": 0, "includes_word": True,
    },
    "astro-compat": {
        "id": "astro-compat", "kind": "astrology",
        "name": "Astrology — Compatibility Chart (Two People)", "price": 50,
        "desc": "Your chart and their chart, read together — how you get along, where you click, and where you clash.",
        "questions": 0,
    },
    "astro-year": {
        "id": "astro-year", "kind": "astrology",
        "name": "Astrology — Year-Ahead Chart (Solar Return)", "price": 45,
        "desc": "Your chart for your next birthday year — the big themes and the months to watch.",
        "questions": 0,
    },
    "astro-love": {
        "id": "astro-love", "kind": "astrology",
        "name": "Astrology — Love & Relationships Chart", "price": 40,
        "desc": "Your love chart — what you need in love, your patterns, and who you attract.",
        "questions": 0,
    },
    "astro-career": {
        "id": "astro-career", "kind": "astrology",
        "name": "Astrology — Career & Life Purpose Chart", "price": 40,
        "desc": "Your work chart — what you're built for, read from your Midheaven and your chart.",
        "questions": 0,
    },
    "astro-saturn": {
        "id": "astro-saturn", "kind": "astrology",
        "name": "Astrology — Saturn Return Chart", "price": 45,
        "desc": "Your Saturn return — the big turning-point reading for the years around age 29, when life shifts.",
        "questions": 0,
    },
}

KINDS = {
    "christmas": "Christmas Bundles",
    "pendulum": "Pendulum Readings",
    "tarot": "Tarot Readings",
    "astrology": "Astrology Charts",
}

HONEST_NOTE = (
    "Readings are spiritual guidance and for entertainment. "
    "They are not guaranteed predictions."
)


# ---------------------------------------------------------------- db ----
def get_db_path():
    return app.config.get("DATABASE", DEFAULT_DB)


_db_ready = False


def get_db():
    if "db" not in g:
        # Turso when TURSO_DATABASE_URL and TURSO_AUTH_TOKEN are set,
        # otherwise the local SQLite file. See db.py. First use in this
        # process makes sure the tables exist -- never at import time,
        # because the Turso client must not be created before gunicorn
        # forks its workers (it can deadlock in the child).
        g.db = dbmod.connect(get_db_path())
        global _db_ready
        if not _db_ready:
            _db_ready = True
            try:
                init_db()
            except Exception as exc:  # keep serving; retry next request
                _db_ready = False
                print("warning: could not set up the database: %s" % (exc,))
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the tables if they are missing. Never drops anything,
    so orders, accounts, and reviews survive restarts and redeploys."""
    db = get_db()
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'client'
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            package_id TEXT NOT NULL,
            package_name TEXT NOT NULL,
            kind TEXT NOT NULL,
            price INTEGER NOT NULL,
            extra_questions INTEGER NOT NULL DEFAULT 0,
            word_doc INTEGER NOT NULL DEFAULT 0,
            total INTEGER NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            questions_text TEXT,
            birth_date TEXT,
            birth_time TEXT,
            birth_place TEXT,
            partner_name TEXT,
            partner_birth_date TEXT,
            partner_birth_time TEXT,
            partner_birth_place TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            stars INTEGER NOT NULL,
            words TEXT NOT NULL,
            approved INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """)
    ensure_admin_access(db)
    db.commit()


def ensure_admin_access(db=None):
    """Lock the shop to Melanie only. Runs when the database is set up.

    If ADMIN_PASSWORD is set, the admin account uses that password, even
    when the database already exists, so changing the password never
    needs the orders wiped. Without it, a missing admin gets a random
    password nobody knows. The demo client only exists when demo logins
    are turned on for local testing.
    """
    if db is None:
        db = get_db()
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password and os.environ.get("ALLOW_DEMO_LOGINS") == "1":
        admin_password = "admin123"
    if admin_password:
        db.execute(
            """INSERT INTO users (name, email, password_hash, role)
               VALUES (?, ?, ?, 'admin')
               ON CONFLICT(email) DO UPDATE SET
                   password_hash = excluded.password_hash, role = 'admin'""",
            ("Melanie Kennon", ADMIN_EMAIL,
             generate_password_hash(admin_password)),
        )
    else:
        db.execute(
            "INSERT OR IGNORE INTO users (name, email, password_hash, role)"
            " VALUES (?, ?, ?, 'admin')",
            ("Melanie Kennon", ADMIN_EMAIL,
             generate_password_hash(secrets.token_urlsafe(32))),
        )
    if os.environ.get("ALLOW_DEMO_LOGINS") == "1":
        db.execute(
            "INSERT OR IGNORE INTO users (name, email, password_hash, role)"
            " VALUES (?, ?, ?, 'client')",
            ("Demo Client", DEMO_CLIENT_EMAIL,
             generate_password_hash("client123")),
        )
    else:
        db.execute("DELETE FROM users WHERE email = ?", (DEMO_CLIENT_EMAIL,))
    db.commit()


# ------------------------------------------------------------- helpers ----
@app.context_processor
def inject_brand():
    return {"brand": BRAND_NAME, "honest_note": HONEST_NOTE}


def current_user():
    if "user_id" not in session:
        return None
    db = get_db()
    return db.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()


def login_required(f):
    from functools import wraps

    @wraps(f)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return wrapped


def admin_required(f):
    from functools import wraps

    @wraps(f)
    def wrapped(*args, **kwargs):
        user = current_user()
        if user is None or user["role"] != "admin":
            flash("Admins only.")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return wrapped


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_email(value):
    return (value or "").strip().lower()


def calc_total(package, extra_questions=0, word_doc=False):
    total = package["price"]
    if package["kind"] == "pendulum":
        total += extra_questions * EXTRA_QUESTION_PRICE
    if word_doc and not package.get("includes_word"):
        total += WORD_DOC_PRICE
    return total


# -------------------------------------------------------------- routes ----
@app.route("/googled9f5c351498206b7.html")
def google_site_verification():
    # Google Search Console ownership file. Must stay in place.
    return Response(
        "google-site-verification: googled9f5c351498206b7.html",
        mimetype="text/html")


@app.route("/robots.txt")
def robots_txt():
    # Lets search engines crawl the whole shop, and points them
    # at the sitemap so they can find every readings page.
    text = (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {request.url_root}sitemap.xml\n"
    )
    return Response(text, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap_xml():
    # Every public page: the home page, one page per reading kind,
    # the reviews page, and the sign-up and log-in pages.
    paths = ["/", "/reviews", "/register", "/login"]
    for kind in KINDS:
        paths.append(f"/readings/{kind}")
    root = request.url_root.rstrip("/")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path in paths:
        lines.append("  <url>")
        lines.append(f"    <loc>{root}{path}</loc>")
        lines.append("    <changefreq>weekly</changefreq>")
        lines.append("    <priority>0.8</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return Response("\n".join(lines), mimetype="application/xml")


@app.route("/favicon.ico")
def favicon():
    return redirect(url_for("static",
                            filename="images/stars-strings-and-cards-logo.png"))


@app.route("/")
def home():
    db = get_db()
    reviews = db.execute(
        "SELECT * FROM reviews WHERE approved = 1 ORDER BY id DESC"
    ).fetchall()
    groups = {}
    for kind in KINDS:
        groups[kind] = [p for p in PACKAGES.values() if p["kind"] == kind]
    return render_template(
        "index.html", user=current_user(), groups=groups,
        kinds=KINDS, reviews=reviews,
    )


@app.route("/readings/<kind>")
def readings(kind):
    if kind not in KINDS:
        abort(404)
    packages = [p for p in PACKAGES.values() if p["kind"] == kind]
    return render_template(
        "readings.html", user=current_user(), kind=kind,
        kind_name=KINDS[kind], packages=packages,
    )


@app.route("/order/<package_id>", methods=["GET", "POST"])
@login_required
def order(package_id):
    package = PACKAGES.get(package_id)
    if package is None:
        abort(404)
    user = current_user()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = clean_email(request.form.get("email", ""))
        questions_text = request.form.get("questions_text", "").strip()
        birth_date = request.form.get("birth_date", "").strip()
        birth_time = request.form.get("birth_time", "").strip()
        birth_place = request.form.get("birth_place", "").strip()
        partner_name = request.form.get("partner_name", "").strip()
        partner_birth_date = request.form.get("partner_birth_date", "").strip()
        partner_birth_time = request.form.get("partner_birth_time", "").strip()
        partner_birth_place = request.form.get("partner_birth_place", "").strip()
        try:
            extra_questions = int(request.form.get("extra_questions", 0) or 0)
        except ValueError:
            extra_questions = 0
        extra_questions = max(0, extra_questions)
        if package["kind"] != "pendulum":
            extra_questions = 0
        word_doc = 1 if request.form.get("word_doc") == "yes" else 0
        if package.get("includes_word"):
            word_doc = 0  # already included; never show or charge it twice
        if not name or not EMAIL_RE.match(email):
            flash("Please fill in your name and a real email address.")
            return redirect(url_for("order", package_id=package_id))
        if (package["kind"] == "astrology" or package.get("needs_birth")) and not (
            birth_date and birth_place
        ):
            flash("For an astrology chart I need your birth date and birth place.")
            return redirect(url_for("order", package_id=package_id))
        if package["id"] == "astro-compat" and not (
            partner_name and partner_birth_date and partner_birth_place
        ):
            flash("For a compatibility chart I also need the other person's name, birth date, and birth place.")
            return redirect(url_for("order", package_id=package_id))
        if package["kind"] != "astrology" and not questions_text:
            flash("Please write your question or questions.")
            return redirect(url_for("order", package_id=package_id))
        total = calc_total(package, extra_questions, bool(word_doc))
        if total > 200:
            # The Stripe Payment Link takes at most $200.00.
            flash("That order is over $200, which is the most the payment page takes. Please take off some extra questions or place two orders.")
            return redirect(url_for("order", package_id=package_id))
        db = get_db()
        cur = db.execute(
            """INSERT INTO orders
               (user_id, package_id, package_name, kind, price,
                extra_questions, word_doc, total, name, email,
                questions_text, birth_date, birth_time, birth_place,
                partner_name, partner_birth_date, partner_birth_time,
                partner_birth_place)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user["id"], package["id"], package["name"], package["kind"],
             package["price"], extra_questions, word_doc, total,
             name, email, questions_text, birth_date, birth_time,
             birth_place, partner_name, partner_birth_date,
             partner_birth_time, partner_birth_place),
        )
        db.commit()
        return redirect(url_for("pay", order_id=cur.lastrowid))
    return render_template(
        "order.html", user=user, package=package,
        extra_price=EXTRA_QUESTION_PRICE, word_price=WORD_DOC_PRICE,
    )


@app.route("/pay/<int:order_id>")
@login_required
def pay(order_id):
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ?", (order_id,)
    ).fetchone()
    if order is None:
        abort(404)
    user = current_user()
    if user["role"] != "admin" and order["user_id"] != user["id"]:
        abort(403)
    return render_template(
        "pay.html", user=user, order=order,
        stripe_link=config.STRIPE_PAYMENT_LINK,
    )


@app.route("/my-orders")
@login_required
def my_orders():
    user = current_user()
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC",
        (user["id"],),
    ).fetchall()
    return render_template("my_orders.html", user=user, orders=orders)


@app.route("/reviews", methods=["GET", "POST"])
def reviews():
    db = get_db()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        words = request.form.get("words", "").strip()
        try:
            stars = int(request.form.get("stars", 0))
        except ValueError:
            stars = 0
        if not name or not words or stars < 1 or stars > 5:
            flash("Please fill in your name, pick 1 to 5 stars, and write a few words.")
            return redirect(url_for("reviews"))
        db.execute(
            "INSERT INTO reviews (name, stars, words) VALUES (?, ?, ?)",
            (name, stars, words),
        )
        db.commit()
        flash("Thank you! Your review is saved and will show once Melanie approves it.")
        return redirect(url_for("reviews"))
    approved = db.execute(
        "SELECT * FROM reviews WHERE approved = 1 ORDER BY id DESC"
    ).fetchall()
    return render_template(
        "reviews.html", user=current_user(), reviews=approved,
    )


@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders ORDER BY id DESC"
    ).fetchall()
    pending_reviews = db.execute(
        "SELECT * FROM reviews WHERE approved = 0 ORDER BY id DESC"
    ).fetchall()
    approved_reviews = db.execute(
        "SELECT * FROM reviews WHERE approved = 1 ORDER BY id DESC"
    ).fetchall()
    return render_template(
        "admin.html", user=current_user(), orders=orders,
        pending_reviews=pending_reviews,
        approved_reviews=approved_reviews,
    )


@app.route("/admin/order/<int:order_id>/status", methods=["POST"])
@admin_required
def order_status(order_id):
    status = request.form.get("status", "")
    if status not in ("pending", "paid", "complete"):
        abort(400)
    db = get_db()
    if db.execute("SELECT id FROM orders WHERE id = ?",
                  (order_id,)).fetchone() is None:
        abort(404)
    db.execute(
        "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
    )
    db.commit()
    flash("Order updated.")
    return redirect(url_for("admin"))


@app.route("/admin/order/<int:order_id>/document")
@admin_required
def order_document(order_id):
    from docx import Document

    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ?", (order_id,)
    ).fetchone()
    if order is None:
        abort(404)
    doc = Document()
    doc.add_heading(f"{BRAND_NAME} — Reading for {order['name']}", level=1)
    doc.add_paragraph(f"Reading: {order['package_name']}")
    doc.add_paragraph(f"Price: ${order['total']}")
    doc.add_paragraph(f"Email: {order['email']}")
    if order["questions_text"]:
        doc.add_heading("Their question(s)", level=2)
        doc.add_paragraph(order["questions_text"])
    if order["birth_date"] or order["birth_place"]:
        doc.add_heading("Birth details", level=2)
        doc.add_paragraph(f"Birth date: {order['birth_date'] or '-'}")
        doc.add_paragraph(f"Birth time: {order['birth_time'] or '-'}")
        doc.add_paragraph(f"Birth place: {order['birth_place'] or '-'}")
    if order["partner_name"]:
        doc.add_heading("The other person", level=2)
        doc.add_paragraph(f"Name: {order['partner_name']}")
        doc.add_paragraph(f"Birth date: {order['partner_birth_date'] or '-'}")
        doc.add_paragraph(f"Birth time: {order['partner_birth_time'] or '-'}")
        doc.add_paragraph(f"Birth place: {order['partner_birth_place'] or '-'}")
    if order["word_doc"]:
        doc.add_paragraph("Includes a detailed Word document report.")
    doc.add_heading("Your reading", level=2)
    doc.add_paragraph("Write the reading here.")
    doc.add_paragraph("")
    doc.add_paragraph("")
    doc.add_paragraph("")
    doc.add_paragraph(HONEST_NOTE)
    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"reading-order-{order['id']}.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.route("/admin/review/<int:review_id>/approve", methods=["POST"])
@admin_required
def review_approve(review_id):
    db = get_db()
    if db.execute("SELECT id FROM reviews WHERE id = ?",
                  (review_id,)).fetchone() is None:
        abort(404)
    db.execute(
        "UPDATE reviews SET approved = 1 WHERE id = ?", (review_id,)
    )
    db.commit()
    flash("Review approved — it now shows on the site.")
    return redirect(url_for("admin"))


@app.route("/admin/review/<int:review_id>/reject", methods=["POST"])
@admin_required
def review_reject(review_id):
    db = get_db()
    if db.execute("SELECT id FROM reviews WHERE id = ?",
                  (review_id,)).fetchone() is None:
        abort(404)
    db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    db.commit()
    flash("Review removed.")
    return redirect(url_for("admin"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = clean_email(request.form.get("email", ""))
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE lower(email) = ?", (email,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            flash("Logged in.")
            return redirect(url_for("home"))
        flash("Wrong email or password.")
    return render_template("login.html", user=current_user())


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = clean_email(request.form.get("email", ""))
        password = request.form.get("password", "")
        if not name or not EMAIL_RE.match(email) or not password:
            flash("Please fill in everything, with a real email address.")
            return redirect(url_for("register"))
        if len(password) < 6:
            flash("Please pick a password of at least 6 characters.")
            return redirect(url_for("register"))
        db = get_db()
        # Check first (case-insensitive) so duplicates behave the same on
        # SQLite and Turso, whose clients raise different error types.
        if db.execute("SELECT id FROM users WHERE lower(email) = ?",
                      (email,)).fetchone() is not None:
            flash("That email is already signed up. Try logging in.")
            return redirect(url_for("register"))
        try:
            db.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (name, email, generate_password_hash(password)),
            )
            db.commit()
        except Exception as exc:
            if "unique" not in str(exc).lower():
                raise
            flash("That email is already signed up. Try logging in.")
            return redirect(url_for("register"))
        flash("Signed up! Now log in.")
        return redirect(url_for("login"))
    return render_template("register.html", user=current_user())


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.")
    return redirect(url_for("home"))




if __name__ == "__main__":
    # Tables are made on the first request (see get_db).
    app.run(debug=True)
