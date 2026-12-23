CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    image_name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
