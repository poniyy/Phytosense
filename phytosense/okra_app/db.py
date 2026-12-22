"""Database layer for the Okra Harvest Checker.

Two backends with the same functions:
- SQLite (default): a file `okra.db` next to the app. Nothing to set up. Good for running on your laptop.
- Firebase Firestore: used automatically when Firebase credentials are in `.streamlit/secrets.toml`
  (or the Streamlit Cloud secrets box). Data survives app restarts and redeploys.

Passwords are never stored. Each one is hashed with PBKDF2-SHA256 and a random salt.
"""
import base64
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import uuid
from datetime import datetime, timezone

from PIL import Image

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 6


# ---------- passwords ----------
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()
    return digest, salt


def check_password(password, digest, salt):
    return hmac.compare_digest(hash_password(password, salt)[0], digest)


def validate_signup(name, email, password, confirm):
    """Return an error message, or None when the details are fine."""
    if not name.strip():
        return "Please enter your name."
    if not EMAIL_RE.match(email.strip()):
        return "Please enter a valid email address."
    if len(password) < MIN_PASSWORD:
        return f"Password must be at least {MIN_PASSWORD} characters."
    if password != confirm:
        return "The two passwords don't match."
    return None


# ---------- images ----------
def compress_image(img, max_side=900, quality=78, max_bytes=700_000):
    """Shrink a result photo to a JPEG small enough to store in the database."""
    img = img.copy()
    img.thumbnail((max_side, max_side))
    while True:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=quality)
        data = buf.getvalue()
        if len(data) <= max_bytes or quality <= 40:
            return data
        quality -= 10


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


# ---------- SQLite ----------
class SQLiteDB:
    name = "SQLite (local file)"

    def __init__(self, path):
        self.path = path
        with self._conn() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL, salt TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS checks (
                    id TEXT PRIMARY KEY, user_id TEXT NOT NULL, created_at TEXT NOT NULL,
                    filename TEXT, total INTEGER, under_mature INTEGER, mature INTEGER, over_mature INTEGER,
                    pods_json TEXT, image BLOB,
                    FOREIGN KEY(user_id) REFERENCES users(id));
                CREATE INDEX IF NOT EXISTS idx_checks_user ON checks(user_id, created_at);
            """)

    def _conn(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def create_user(self, name, email, password):
        email = email.strip().lower()
        digest, salt = hash_password(password)
        user = {"id": uuid.uuid4().hex, "name": name.strip(), "email": email}
        try:
            with self._conn() as c:
                c.execute("INSERT INTO users VALUES (?,?,?,?,?,?)",
                          (user["id"], user["name"], email, digest, salt, now_iso()))
        except sqlite3.IntegrityError:
            return None, "An account with this email already exists. Please log in."
        return user, None

    def verify_user(self, email, password):
        with self._conn() as c:
            row = c.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
        if row and check_password(password, row["password_hash"], row["salt"]):
            return {"id": row["id"], "name": row["name"], "email": row["email"]}
        return None

    def save_check(self, user_id, filename, counts, pods, image_bytes):
        cid = uuid.uuid4().hex
        with self._conn() as c:
            c.execute("INSERT INTO checks VALUES (?,?,?,?,?,?,?,?,?,?)",
                      (cid, user_id, now_iso(), filename, sum(counts.values()),
                       counts.get("Under-mature", 0), counts.get("Mature", 0), counts.get("Over-mature", 0),
                       json.dumps(pods), image_bytes))
        return cid

    def list_checks(self, user_id):
        with self._conn() as c:
            rows = c.execute("""SELECT id, created_at, filename, total, under_mature, mature, over_mature, pods_json
                                FROM checks WHERE user_id = ? ORDER BY created_at DESC""", (user_id,)).fetchall()
        return [_row_to_check(dict(r)) for r in rows]

    def get_image(self, user_id, check_id):
        with self._conn() as c:
            row = c.execute("SELECT image FROM checks WHERE id = ? AND user_id = ?", (check_id, user_id)).fetchone()
        return row["image"] if row else None

    def delete_check(self, user_id, check_id):
        with self._conn() as c:
            c.execute("DELETE FROM checks WHERE id = ? AND user_id = ?", (check_id, user_id))


# ---------- Firebase Firestore ----------
class FirestoreDB:
    name = "Firebase Firestore"

    def __init__(self, service_account):
        import firebase_admin
        from firebase_admin import credentials, firestore
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(dict(service_account)))
        self.db = firestore.client()

    def _where(self, query, field, value):
        try:
            from google.cloud.firestore_v1.base_query import FieldFilter
            return query.where(filter=FieldFilter(field, "==", value))
        except ImportError:
            return query.where(field, "==", value)

    def create_user(self, name, email, password):
        email = email.strip().lower()
        ref = self.db.collection("users").document(email)   # email as the document id keeps emails unique
        if ref.get().exists:
            return None, "An account with this email already exists. Please log in."
        digest, salt = hash_password(password)
        user = {"id": uuid.uuid4().hex, "name": name.strip(), "email": email}
        ref.set({**user, "password_hash": digest, "salt": salt, "created_at": now_iso()})
        return user, None

    def verify_user(self, email, password):
        snap = self.db.collection("users").document(email.strip().lower()).get()
        if snap.exists:
            d = snap.to_dict()
            if check_password(password, d["password_hash"], d["salt"]):
                return {"id": d["id"], "name": d["name"], "email": d["email"]}
        return None

    def save_check(self, user_id, filename, counts, pods, image_bytes):
        ref = self.db.collection("checks").document()
        ref.set({"user_id": user_id, "created_at": now_iso(), "filename": filename,
                 "total": sum(counts.values()), "under_mature": counts.get("Under-mature", 0),
                 "mature": counts.get("Mature", 0), "over_mature": counts.get("Over-mature", 0),
                 "pods_json": json.dumps(pods), "image_b64": base64.b64encode(image_bytes).decode()})
        return ref.id

    def list_checks(self, user_id):
        # sorted here rather than in the query, so Firestore needs no extra index
        docs = self._where(self.db.collection("checks"), "user_id", user_id).stream()
        rows = []
        for d in docs:
            r = d.to_dict()
            r.pop("image_b64", None)
            r["id"] = d.id
            rows.append(_row_to_check(r))
        return sorted(rows, key=lambda r: r["created_at"], reverse=True)

    def get_image(self, user_id, check_id):
        snap = self.db.collection("checks").document(check_id).get()
        if snap.exists and snap.to_dict().get("user_id") == user_id:
            return base64.b64decode(snap.to_dict()["image_b64"])
        return None

    def delete_check(self, user_id, check_id):
        ref = self.db.collection("checks").document(check_id)
        snap = ref.get()
        if snap.exists and snap.to_dict().get("user_id") == user_id:
            ref.delete()


def _row_to_check(r):
    return {"id": r["id"], "created_at": r["created_at"], "filename": r.get("filename") or "",
            "total": r.get("total", 0), "Under-mature": r.get("under_mature", 0),
            "Mature": r.get("mature", 0), "Over-mature": r.get("over_mature", 0),
            "pods": json.loads(r.get("pods_json") or "[]")}


def get_db(secrets_obj=None, sqlite_path=None):
    """Firestore when Firebase credentials are given in secrets, otherwise SQLite."""
    try:
        has_firebase = secrets_obj is not None and "firebase" in secrets_obj
    except Exception:               # no secrets file at all: use SQLite
        has_firebase = False
    if has_firebase:
        try:
            return FirestoreDB(secrets_obj["firebase"])
        except Exception as e:      # bad credentials, or firebase-admin not installed
            print("Firebase settings found but could not connect, using SQLite instead:", e)
    return SQLiteDB(sqlite_path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "okra.db"))
