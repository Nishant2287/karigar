# Architecture

```text
Browser (frontend/)
  ├─ Product form, photo preview and local image adjustment
  ├─ Browser speech recognition when available
  └─ JSON requests to the local Python API
       ├─ backend/server.py: HTTP routes, validation and upload handling
       ├─ ml/description_generator.py: editable bilingual template drafts
       ├─ ml/pricing.py: transparent cost-plus estimate
       └─ backend/db.py: SQLite persistence
            └─ data/catalog.sqlite3 and data/uploads/
```

All catalog data stays on the computer running the server. The current description module is template-based, and the pricing module uses only costs entered by the artisan. Neither module connects to external market data or a trained AI model.
