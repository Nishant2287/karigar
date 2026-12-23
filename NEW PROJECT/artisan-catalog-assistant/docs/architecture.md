# Architecture

```text
Browser
  ├─ frontend/index.html + app.js: artisan studio and seller orders
  ├─ frontend/shop.html + shop.js: public catalog, buyer accounts, demo checkout
  └─ frontend/account.html + account.js: artisan or buyer registration and sign-in
       │ same-origin JSON requests and local session cookie
       ▼
backend/server.py
  ├─ role checks: artisan-only product publishing; buyer-only checkout
  ├─ ml/description_generator.py: editable bilingual template drafts
  ├─ ml/pricing.py: transparent cost-plus estimate
  └─ backend/db.py: SQLite users, sessions, products, and orders
       └─ data/catalog.sqlite3 and data/uploads/
```

The server binds to loopback on the computer running it. No external marketplace or payment service is connected. Checkout creates a demo order and a printable demo receipt; it does not process or collect payment credentials.
