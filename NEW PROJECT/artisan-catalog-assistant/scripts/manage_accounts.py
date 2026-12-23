"""List and safely remove accounts from this local Karigar demo."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend import db  # noqa: E402

UPLOADS = ROOT / "data" / "uploads"


def main() -> None:
    db.initialize()
    with db.connect() as connection:
        users = connection.execute(
            "SELECT id, name, business_name, email, role FROM users ORDER BY id"
        ).fetchall()
    if not users:
        print("There are no accounts to manage.")
        return
    print("Karigar local accounts")
    for user in users:
        label = user["business_name"] or user["name"]
        print(f"  {user['email']}  |  {user['role']}  |  {label}")
    email = input("\nEnter the exact email of the account to remove (blank cancels): ").strip().lower()
    if not email:
        print("Cancelled; no data was changed.")
        return
    selected = next((user for user in users if user["email"].lower() == email), None)
    if not selected:
        print("No account matched that email.")
        return
    user_id = selected["id"]
    with db.connect() as connection:
        product_rows = connection.execute(
            "SELECT image_name FROM products WHERE owner_id = ?", (user_id,)
        ).fetchall()
        order_count = connection.execute(
            "SELECT COUNT(*) FROM orders WHERE buyer_id = ? OR artisan_id = ?", (user_id, user_id)
        ).fetchone()[0]
    print(f"\nRemoving {selected['email']} will also remove {len(product_rows)} product(s) and {order_count} order(s).")
    confirm = input(f"Type DELETE {selected['email']} to confirm: ").strip()
    if confirm != f"DELETE {selected['email']}":
        print("Cancelled; no data was changed.")
        return
    with db.connect() as connection:
        connection.execute("DELETE FROM orders WHERE buyer_id = ? OR artisan_id = ?", (user_id, user_id))
        connection.execute("DELETE FROM products WHERE owner_id = ?", (user_id,))
        connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
    for row in product_rows:
        filename = row["image_name"] or ""
        if re.fullmatch(r"[a-f0-9]{32}\.(?:jpg|png|webp)", filename):
            image = (UPLOADS / filename).resolve()
            if image.parent == UPLOADS.resolve():
                image.unlink(missing_ok=True)
    print("Account and its linked demo data were removed.")


if __name__ == "__main__":
    main()
