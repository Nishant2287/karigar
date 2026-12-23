"""Dependency-free local web server for Karigar Marketplace Studio."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import smtplib
import sys
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend import db  # noqa: E402
from ml.description_generator import generate_descriptions  # noqa: E402
from ml.pricing import price_estimate  # noqa: E402

FRONTEND = ROOT / "frontend"
UPLOADS = ROOT / "data" / "uploads"
MAX_REQUEST_BYTES = 12 * 1024 * 1024
MAX_IMAGE_BYTES = 8 * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
SESSION_COOKIE = "karigar_session"
SESSION_LIFETIME = timedelta(days=7)
PASSWORD_ROUNDS = 240_000
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def clean_text(value: object, limit: int = 1800) -> str:
    return str(value or "").strip()[:limit]


def number(value: object, default: float = 0.0) -> float:
    try:
        result = float(value or 0)
    except (TypeError, ValueError):
        return default
    return result if result >= 0 else default


def password_digest(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ROUNDS).hex()


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class AppHandler(BaseHTTPRequestHandler):
    server_version = "KarigarLocal/1.1"

    def log_message(self, format: str, *args: object) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")

    def send_json(self, payload: object, status: int = 200, cookie: str = "") -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid request size.") from None
        if length < 0 or length > MAX_REQUEST_BYTES:
            raise ValueError("Request is too large. Keep images under 8 MB.")
        try:
            value = json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError("Request body must be valid JSON.") from None
        if not isinstance(value, dict):
            raise ValueError("Request body must be a JSON object.")
        return value

    def session_token(self) -> str:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except Exception:
            return ""
        morsel = cookie.get(SESSION_COOKIE)
        return morsel.value if morsel else ""

    def current_user(self) -> dict | None:
        token = self.session_token()
        if not token:
            return None
        now = datetime.now(timezone.utc).isoformat()
        return db.user_for_session(token_digest(token), now)

    def require_user(self, role: str | None = None) -> dict | None:
        user = self.current_user()
        if not user:
            self.send_json({"error": "Please sign in to continue.", "code": "auth_required"}, 401)
            return None
        if role and user["role"] != role:
            self.send_json({"error": f"Sign in with a {role} account to continue.", "code": "wrong_role"}, 403)
            return None
        return user

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        if path == "/api/health":
            return self.send_json({"ok": True, "app": "Karigar Marketplace Studio"})
        if path == "/api/auth/me":
            return self.send_json({"user": self.current_user()})
        if path == "/api/products":
            query = parse_qs(parsed.query)
            owner_id = None
            if query.get("mine", ["0"])[0] == "1":
                user = self.require_user("artisan")
                if not user:
                    return
                owner_id = user["id"]
            return self.send_json([self.present_product(item) for item in db.list_products(owner_id)])
        if path == "/api/orders":
            user = self.require_user()
            if not user:
                return
            return self.send_json(db.list_orders(user["id"], user["role"]))
        if path.startswith("/uploads/"):
            return self.serve_upload(path.removeprefix("/uploads/"))
        requested = "index.html" if path in {"", "/"} else path.lstrip("/")
        target = (FRONTEND / requested).resolve()
        try:
            target.relative_to(FRONTEND.resolve())
        except ValueError:
            return self.send_json({"error": "Not found."}, 404)
        if not target.is_file():
            return self.send_json({"error": "Not found."}, 404)
        content = target.read_bytes()
        mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if mime.startswith("text/") or mime in {"application/javascript", "application/json"}:
            mime += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        try:
            payload = self.read_json()
            if path == "/api/auth/register":
                return self.register(payload)
            if path == "/api/auth/login":
                return self.login(payload)
            if path == "/api/auth/logout":
                return self.logout()
            if path == "/api/auth/forgot-password":
                return self.request_password_reset(payload)
            if path == "/api/auth/reset-password":
                return self.finish_password_reset(payload)
            if path == "/api/account/profile":
                return self.update_artisan_profile(payload)
            if path == "/api/generate":
                return self.send_json(generate_descriptions(payload))
            if path == "/api/products":
                return self.create_product(payload)
            if path == "/api/orders":
                return self.create_order(payload)
            return self.send_json({"error": "Not found."}, 404)
        except ValueError as error:
            return self.send_json({"error": str(error)}, 400)
        except Exception as error:
            print(f"Request failed: {error}")
            return self.send_json({"error": "The local server could not complete that request."}, 500)

    def do_DELETE(self) -> None:  # noqa: N802
        match = re.fullmatch(r"/api/products/(\d+)", urlsplit(self.path).path)
        if not match:
            return self.send_json({"error": "Not found."}, 404)
        user = self.require_user("artisan")
        if not user:
            return
        removed = db.remove_product(int(match.group(1)), user["id"])
        if removed is None:
            return self.send_json({"error": "Product was not found in your catalog."}, 404)
        if removed.get("image_name"):
            image_path = (UPLOADS / removed["image_name"]).resolve()
            if image_path.parent == UPLOADS.resolve() and image_path.exists():
                image_path.unlink(missing_ok=True)
        return self.send_json({"deleted": True})

    def register(self, payload: dict) -> None:
        name = clean_text(payload.get("name"), 100)
        business_name = clean_text(payload.get("business_name"), 100)
        email = clean_text(payload.get("email"), 254).lower()
        password = str(payload.get("password") or "")
        role = clean_text(payload.get("role"), 20).lower()
        if len(name) < 2:
            return self.send_json({"error": "Enter your name (at least 2 characters)."}, 400)
        if not EMAIL_PATTERN.fullmatch(email):
            return self.send_json({"error": "Enter a valid email address."}, 400)
        if len(password) < 8:
            return self.send_json({"error": "Use a password with at least 8 characters."}, 400)
        if role not in {"artisan", "buyer"}:
            return self.send_json({"error": "Choose an artisan or buyer account."}, 400)
        salt = secrets.token_bytes(16)
        try:
            user = db.create_user(name, business_name, email, salt.hex(), password_digest(password, salt), role)
        except Exception as error:
            if "UNIQUE constraint failed" in str(error):
                return self.send_json({"error": "An account with this email already exists. Sign in instead."}, 409)
            raise
        return self.issue_session(user)

    def login(self, payload: dict) -> None:
        email = clean_text(payload.get("email"), 254).lower()
        password = str(payload.get("password") or "")
        row = db.get_user_by_email(email)
        if not row:
            return self.send_json({"error": "Email or password is not correct."}, 401)
        try:
            salt = bytes.fromhex(row["password_salt"])
        except (ValueError, TypeError):
            return self.send_json({"error": "This account needs to be reset."}, 500)
        if not hmac.compare_digest(password_digest(password, salt), row["password_hash"]):
            return self.send_json({"error": "Email or password is not correct."}, 401)
        return self.issue_session({"id": row["id"], "name": row["name"], "business_name": row.get("business_name", ""), "email": row["email"], "role": row["role"]})

    def issue_session(self, user: dict) -> None:
        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + SESSION_LIFETIME
        db.create_session(token_digest(token), user["id"], expires.isoformat())
        cookie = f"{SESSION_COOKIE}={token}; Path=/; Max-Age={int(SESSION_LIFETIME.total_seconds())}; HttpOnly; SameSite=Lax"
        return self.send_json({"user": user}, 200, cookie)

    def logout(self) -> None:
        token = self.session_token()
        if token:
            db.delete_session(token_digest(token))
        cookie = f"{SESSION_COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
        return self.send_json({"logged_out": True}, cookie=cookie)

    def request_password_reset(self, payload: dict) -> None:
        email = clean_text(payload.get("email"), 254).lower()
        response = {"message": "If an account with that email exists, a password reset link has been sent."}
        if not EMAIL_PATTERN.fullmatch(email):
            return self.send_json(response)
        user = db.get_user_by_email(email)
        smtp_host = os.environ.get("KARIGAR_SMTP_HOST", "").strip()
        sender = os.environ.get("KARIGAR_SMTP_FROM", os.environ.get("KARIGAR_SMTP_USER", "")).strip()
        if not user or not smtp_host or not sender:
            if user and (not smtp_host or not sender):
                print("Password reset email not sent: configure KARIGAR_SMTP_HOST and KARIGAR_SMTP_FROM.")
            return self.send_json(response)
        token = secrets.token_urlsafe(32)
        db.create_password_reset(
            token_digest(token), user["id"],
            (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
        )
        public_url = os.environ.get("KARIGAR_PUBLIC_URL", "http://127.0.0.1:8000").rstrip("/")
        link = f"{public_url}/password-recovery.html?token={token}"
        message = EmailMessage()
        message["Subject"] = "Reset your Karigar password"
        message["From"] = sender
        message["To"] = user["email"]
        message.set_content(
            f"Hello {user['name']},\n\nUse this one-time link to reset your Karigar password. It expires in 30 minutes.\n\n{link}\n\nIf you did not request this, you can ignore this email."
        )
        try:
            port = int(os.environ.get("KARIGAR_SMTP_PORT", "587"))
            username = os.environ.get("KARIGAR_SMTP_USER", "")
            password = os.environ.get("KARIGAR_SMTP_PASSWORD", "")
            if os.environ.get("KARIGAR_SMTP_SSL", "").lower() in {"1", "true", "yes"}:
                with smtplib.SMTP_SSL(smtp_host, port, timeout=15) as client:
                    if username:
                        client.login(username, password)
                    client.send_message(message)
            else:
                with smtplib.SMTP(smtp_host, port, timeout=15) as client:
                    client.starttls()
                    if username:
                        client.login(username, password)
                    client.send_message(message)
        except Exception as error:
            print(f"Password reset email delivery failed: {error}")
        return self.send_json(response)

    def finish_password_reset(self, payload: dict) -> None:
        token = clean_text(payload.get("token"), 120)
        password = str(payload.get("password") or "")
        if len(password) < 8:
            return self.send_json({"error": "Use a password with at least 8 characters."}, 400)
        if not token:
            return self.send_json({"error": "This reset link is invalid or has expired. Request a new one."}, 400)
        salt = secrets.token_bytes(16)
        updated = db.reset_password(
            token_digest(token), datetime.now(timezone.utc).isoformat(), salt.hex(),
            password_digest(password, salt),
        )
        if not updated:
            return self.send_json({"error": "This reset link is invalid or has expired. Request a new one."}, 400)
        return self.send_json({"password_reset": True})

    def update_artisan_profile(self, payload: dict) -> None:
        user = self.require_user("artisan")
        if not user:
            return
        name = clean_text(payload.get("name"), 100)
        if len(name) < 2:
            return self.send_json({"error": "Enter your name (at least 2 characters)."}, 400)
        updated = db.update_artisan_profile(
            user["id"],
            name,
            clean_text(payload.get("business_name"), 100),
            clean_text(payload.get("location"), 100),
            clean_text(payload.get("phone"), 40),
            clean_text(payload.get("bio"), 600),
        )
        if not updated:
            return self.send_json({"error": "Your artisan account could not be found."}, 404)
        return self.send_json({"user": updated})

    def create_product(self, payload: dict) -> None:
        user = self.require_user("artisan")
        if not user:
            return
        name = clean_text(payload.get("name"), 100)
        if not name:
            return self.send_json({"error": "Product name is required."}, 400)
        material_cost = number(payload.get("material_cost"))
        labor_cost = number(payload.get("labor_cost"))
        margin = min(number(payload.get("margin_percent"), 20), 500)
        listing_price = number(payload.get("listing_price"))
        if listing_price <= 0:
            return self.send_json({"error": "Set a selling price so buyers know what the product costs."}, 400)
        image_name = self.save_image(payload.get("image_data_url"))
        fields = {
            "owner_id": user["id"],
            "name": name,
            "artisan": clean_text(payload.get("artisan"), 100) or user.get("business_name") or user["name"],
            "category": clean_text(payload.get("category"), 100),
            "material": clean_text(payload.get("material"), 120),
            "technique": clean_text(payload.get("technique"), 120),
            "intended_use": clean_text(payload.get("intended_use"), 120),
            "details": clean_text(payload.get("details"), 1200),
            "description_en": clean_text(payload.get("description_en")),
            "description_hi": clean_text(payload.get("description_hi")),
            "material_cost": material_cost,
            "labor_cost": labor_cost,
            "margin_percent": margin,
            "price_estimate": price_estimate(material_cost, labor_cost, margin),
            "listing_price": listing_price,
            "image_name": image_name,
        }
        return self.send_json(self.present_product(db.add_product(fields)), 201)

    def create_order(self, payload: dict) -> None:
        buyer = self.require_user("buyer")
        if not buyer:
            return
        try:
            product_id = int(payload.get("product_id"))
            quantity = int(payload.get("quantity", 1))
        except (ValueError, TypeError):
            return self.send_json({"error": "Choose a valid product and quantity."}, 400)
        if not 1 <= quantity <= 10:
            return self.send_json({"error": "Quantity must be between 1 and 10."}, 400)
        product = db.get_product(product_id)
        if not product or product["listing_price"] <= 0:
            return self.send_json({"error": "This product is not available to order yet."}, 404)
        method = clean_text(payload.get("payment_method"), 40)
        allowed_methods = {"Demo UPI (simulated)", "Pay on delivery (demo)"}
        if method not in allowed_methods:
            return self.send_json({"error": "Choose one of the demo payment options."}, 400)
        buyer_name = clean_text(payload.get("buyer_name"), 100)
        billing_email = clean_text(payload.get("billing_email"), 254).lower()
        buyer_phone = clean_text(payload.get("buyer_phone"), 40)
        address = clean_text(payload.get("shipping_address"), 300)
        city = clean_text(payload.get("city"), 100)
        postal_code = clean_text(payload.get("postal_code"), 20)
        if not buyer_name or not EMAIL_PATTERN.fullmatch(billing_email) or len(re.sub(r"\D", "", buyer_phone)) < 7 or not address or not city or not postal_code:
            return self.send_json({"error": "Complete the name, email, phone, delivery address, city, and postal code fields."}, 400)
        total = round(float(product["listing_price"]) * quantity, 2)
        order = db.create_order({
            "buyer_id": buyer["id"],
            "artisan_id": product.get("owner_id"),
            "product_id": product_id,
            "product_name": product["name"],
            "quantity": quantity,
            "unit_price": float(product["listing_price"]),
            "total": total,
            "buyer_name": buyer_name,
            "billing_email": billing_email,
            "buyer_phone": buyer_phone,
            "shipping_address": address,
            "city": city,
            "postal_code": postal_code,
            "payment_method": method,
            "payment_status": "Not processed - demo only",
        })
        order["artisan_name"] = product.get("artisan") or "Independent artisan"
        return self.send_json(order, 201)

    def save_image(self, value: object) -> str:
        if not value:
            return ""
        if not isinstance(value, str) or len(value) > (MAX_IMAGE_BYTES * 4 // 3) + 200:
            raise ValueError("Image is too large. Choose a photo under 8 MB.")
        match = re.fullmatch(r"data:(image/(?:jpeg|png|webp));base64,([A-Za-z0-9+/=]+)", value)
        if not match:
            raise ValueError("Use a JPG, PNG, or WebP product photo.")
        image_type, encoded = match.groups()
        try:
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, base64.binascii.Error):
            raise ValueError("The selected image could not be read.") from None
        if len(content) > MAX_IMAGE_BYTES:
            raise ValueError("Image is too large. Choose a photo under 8 MB.")
        UPLOADS.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}{ALLOWED_IMAGE_TYPES[image_type]}"
        (UPLOADS / filename).write_bytes(content)
        return filename

    def present_product(self, product: dict) -> dict:
        result = dict(product)
        result["image_url"] = f"/uploads/{product['image_name']}" if product.get("image_name") else ""
        return result

    def serve_upload(self, filename: str) -> None:
        if not re.fullmatch(r"[a-f0-9]{32}\.(?:jpg|png|webp)", filename):
            return self.send_json({"error": "Not found."}, 404)
        target = (UPLOADS / filename).resolve()
        if target.parent != UPLOADS.resolve() or not target.is_file():
            return self.send_json({"error": "Not found."}, 404)
        content = target.read_bytes()
        mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)


def main() -> None:
    UPLOADS.mkdir(parents=True, exist_ok=True)
    db.initialize()
    port = int(os.environ.get("KARIGAR_PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), AppHandler)
    print(f"Karigar is ready at http://127.0.0.1:{port}", flush=True)
    print("This hackathon demo stores accounts, orders, and photos locally; payment is simulated.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Karigar.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
