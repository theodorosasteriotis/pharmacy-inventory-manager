# Pharmacy Inventory Manager (Python CLI)

A tiny, dependency‑free **command‑line tool** to track pharmacy stock: add items, dispense, restock, see low‑stock alerts, and export reports.

## Features
- Add items with name, strength, form, pack size, quantity, threshold, expiry, and location.
- Dispense (decrease) or restock (increase) quantities.
- See **low‑stock** items (quantity ≤ threshold).
- Search items by name.
- Export inventory to CSV for Excel.
- Pure Python standard library — no installs needed beyond Python 3.

## Quick start
```bash
python inventory.py add --name "Amoxicillin" --strength "500 mg" --form "capsule" --pack 20 --qty 120 --threshold 40 --expiry 2026-05-01 --location "Shelf A"
python inventory.py list
python inventory.py dispense --name "Amoxicillin" --qty 30
python inventory.py restock --name "Amoxicillin" --qty 100
python inventory.py low
python inventory.py export --csv "inventory_export.csv"
```

> Data is saved to `inventory.json` in the same folder.

## Fields
- **name**: e.g., "Amoxicillin"
- **strength**: e.g., "500 mg"
- **form**: e.g., "capsule", "tablet", "syrup"
- **pack**: integer (units per pack)
- **qty**: integer (total **units** on hand)
- **threshold**: integer; when `qty ≤ threshold`, item is low
- **expiry** (optional): `YYYY-MM-DD`
- **location** (optional): shelf/bin description

## Tips
- Use precise **units**. If pack = 20 caps and you have 6 packs, `qty=120`.
- For partial packs, just enter the actual units you count on the shelf.

## License
MIT
