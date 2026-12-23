"""SQLite persistence for accounts, public products, sessions, and demo orders."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "catalog.sqlite3"


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize() -> None:
    with connect() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                business_name TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('artisan', 'buyer')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        user_columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        if "business_name" not in user_columns:
            connection.execute("ALTER TABLE users ADD COLUMN business_name TEXT NOT NULL DEFAULT ''")
        for column in ("location", "phone", "bio"):
            if column not in user_columns:
                connection.execute(f"ALTER TABLE users ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                name TEXT NOT NULL,
                artisan TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT '',
                material TEXT NOT NULL DEFAULT '',
                technique TEXT NOT NULL DEFAULT '',
                intended_use TEXT NOT NULL DEFAULT '',
                details TEXT NOT NULL DEFAULT '',
                description_en TEXT NOT NULL DEFAULT '',
                description_hi TEXT NOT NULL DEFAULT '',
                material_cost REAL NOT NULL DEFAULT 0,
                labor_cost REAL NOT NULL DEFAULT 0,
                margin_percent REAL NOT NULL DEFAULT 0,
                price_estimate REAL NOT NULL DEFAULT 0,
                listing_price REAL NOT NULL DEFAULT 0,
                image_name TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        existing = {row[1] for row in connection.execute("PRAGMA table_info(products)")}
        if "owner_id" not in existing:
            connection.execute("ALTER TABLE products ADD COLUMN owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL")
        if "listing_price" not in existing:
            connection.execute("ALTER TABLE products ADD COLUMN listing_price REAL NOT NULL DEFAULT 0")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_products_owner ON products(owner_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_products_created ON products(created_at DESC)")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS password_reset_tokens (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                buyer_id INTEGER NOT NULL REFERENCES users(id),
                artisan_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                total REAL NOT NULL,
                buyer_name TEXT NOT NULL,
                billing_email TEXT NOT NULL,
                shipping_address TEXT NOT NULL,
                city TEXT NOT NULL,
                postal_code TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                payment_status TEXT NOT NULL,
                order_status TEXT NOT NULL DEFAULT 'New',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        order_columns = {row[1] for row in connection.execute("PRAGMA table_info(orders)")}
        if "buyer_phone" not in order_columns:
            connection.execute("ALTER TABLE orders ADD COLUMN buyer_phone TEXT NOT NULL DEFAULT ''")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id, created_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_orders_artisan ON orders(artisan_id, created_at DESC)")


def create_user(name: str, business_name: str, email: str, salt: str, password_hash: str, role: str) -> dict[str, Any]:
    with connect() as connection:
        cursor = connection.execute(
            "INSERT INTO users(name, business_name, email, password_salt, password_hash, role) VALUES (?, ?, ?, ?, ?, ?)",
            (name, business_name, email, salt, password_hash, role),
        )
        return public_user(connection.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone())


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute("SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone()
        return dict(row) if row else None


def get_user(user_id: int) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return public_user(row) if row else None


def public_user(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    user = dict(row)
    return {key: user.get(key, "") for key in ("id", "name", "business_name", "email", "role", "location", "phone", "bio")}


def update_artisan_profile(user_id: int, name: str, business_name: str, location: str, phone: str, bio: str) -> dict[str, Any] | None:
    with connect() as connection:
        connection.execute(
            "UPDATE users SET name = ?, business_name = ?, location = ?, phone = ?, bio = ? WHERE id = ? AND role = 'artisan'",
            (name, business_name, location, phone, bio, user_id),
        )
        row = connection.execute("SELECT * FROM users WHERE id = ? AND role = 'artisan'", (user_id,)).fetchone()
        return public_user(row) if row else None


def create_session(token_hash: str, user_id: int, expires_at: str) -> None:
    with connect() as connection:
        connection.execute("INSERT INTO sessions(token_hash, user_id, expires_at) VALUES (?, ?, ?)", (token_hash, user_id, expires_at))


def user_for_session(token_hash: str, now: str) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute(
            """SELECT u.* FROM sessions s
               JOIN users u ON u.id = s.user_id
               WHERE s.token_hash = ? AND s.expires_at > ?""",
            (token_hash, now),
        ).fetchone()
        return public_user(row) if row else None


def delete_session(token_hash: str) -> None:
    with connect() as connection:
        connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def create_password_reset(token_hash: str, user_id: int, expires_at: str) -> None:
    with connect() as connection:
        connection.execute("DELETE FROM password_reset_tokens WHERE user_id = ?", (user_id,))
        connection.execute(
            "INSERT INTO password_reset_tokens(token_hash,user_id,expires_at) VALUES(?,?,?)",
            (token_hash, user_id, expires_at),
        )


def reset_password(token_hash: str, now: str, salt: str, password_hash: str) -> bool:
    with connect() as connection:
        row = connection.execute(
            "SELECT user_id FROM password_reset_tokens WHERE token_hash = ? AND expires_at > ?",
            (token_hash, now),
        ).fetchone()
        if not row:
            return False
        user_id = row["user_id"]
        connection.execute(
            "UPDATE users SET password_salt = ?, password_hash = ? WHERE id = ?",
            (salt, password_hash, user_id),
        )
        connection.execute("DELETE FROM password_reset_tokens WHERE user_id = ?", (user_id,))
        connection.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        return True


def list_products(owner_id: int | None = None) -> list[dict[str, Any]]:
    query = """SELECT p.*, COALESCE(NULLIF(p.artisan, ''), NULLIF(u.business_name, ''), u.name, 'Independent artisan') AS artisan_name
               FROM products p LEFT JOIN users u ON u.id = p.owner_id"""
    params: tuple[Any, ...] = ()
    if owner_id is not None:
        query += " WHERE p.owner_id = ?"
        params = (owner_id,)
    query += " ORDER BY p.id DESC"
    with connect() as connection:
        return [dict(row) for row in connection.execute(query, params).fetchall()]


def get_product(product_id: int) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        return dict(row) if row else None


def add_product(product: dict[str, Any]) -> dict[str, Any]:
    columns = (
        "owner_id", "name", "artisan", "category", "material", "technique", "intended_use",
        "details", "description_en", "description_hi", "material_cost", "labor_cost",
        "margin_percent", "price_estimate", "listing_price", "image_name",
    )
    with connect() as connection:
        cursor = connection.execute(
            f"INSERT INTO products ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            tuple(product.get(column, "") for column in columns),
        )
        row = connection.execute(
            """SELECT p.*, COALESCE(NULLIF(p.artisan, ''), NULLIF(u.business_name, ''), u.name, 'Independent artisan') AS artisan_name
               FROM products p LEFT JOIN users u ON u.id = p.owner_id WHERE p.id = ?""",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def remove_product(product_id: int, owner_id: int) -> dict[str, Any] | None:
    with connect() as connection:
        row = connection.execute("SELECT * FROM products WHERE id = ? AND owner_id = ?", (product_id, owner_id)).fetchone()
        if row is None:
            return None
        connection.execute("DELETE FROM products WHERE id = ? AND owner_id = ?", (product_id, owner_id))
        return dict(row)


def create_order(order: dict[str, Any]) -> dict[str, Any]:
    columns = (
        "buyer_id", "artisan_id", "product_id", "product_name", "quantity", "unit_price", "total",
        "buyer_name", "billing_email", "buyer_phone", "shipping_address", "city", "postal_code", "payment_method", "payment_status",
    )
    with connect() as connection:
        cursor = connection.execute(
            f"INSERT INTO orders ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            tuple(order.get(column, "") for column in columns),
        )
        row = connection.execute("SELECT * FROM orders WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


def list_orders(user_id: int, role: str) -> list[dict[str, Any]]:
    condition = "o.buyer_id = ?" if role == "buyer" else "o.artisan_id = ?"
    with connect() as connection:
        rows = connection.execute(
            f"""SELECT o.*, COALESCE(u.name, 'Artisan') AS artisan_name
                FROM orders o LEFT JOIN users u ON u.id = o.artisan_id
                WHERE {condition} ORDER BY o.id DESC""",
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]
