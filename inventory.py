#!/usr/bin/env python3
import argparse
import csv
import json
import os
import sys
from datetime import datetime
from typing import List, Dict, Any, Optional

DATA_FILE = os.path.join(os.path.dirname(__file__), "inventory.json")

def load_db() -> List[Dict[str, Any]]:
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            print("Warning: inventory.json is corrupted; starting with empty DB.", file=sys.stderr)
            return []

def save_db(data: List[Dict[str, Any]]) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def parse_date(s: Optional[str]) -> Optional[str]:
    if not s:
        return None
    try:
        d = datetime.strptime(s, "%Y-%m-%d")
        return d.strftime("%Y-%m-%d")
    except ValueError:
        print("Invalid date format; use YYYY-MM-DD.", file=sys.stderr)
        sys.exit(1)

def find_index(data: List[Dict[str, Any]], name: str, strength: Optional[str], form: Optional[str]) -> Optional[int]:
    name = name.strip().lower()
    for i, item in enumerate(data):
        if item["name"].strip().lower() == name:
            if strength and item.get("strength","").lower() != strength.strip().lower():
                continue
            if form and item.get("form","").lower() != form.strip().lower():
                continue
            return i
    return None

def add_item(args):
    data = load_db()
    expiry = parse_date(args.expiry) if args.expiry else None

    idx = find_index(data, args.name, args.strength, args.form)
    if idx is not None:
        print("Item already exists. Use 'restock' to add quantity or 'find' to inspect.", file=sys.stderr)
        sys.exit(1)

    item = {
        "name": args.name.strip(),
        "strength": (args.strength or "").strip(),
        "form": (args.form or "").strip(),
        "pack": int(args.pack) if args.pack is not None else None,
        "qty": int(args.qty),
        "threshold": int(args.threshold) if args.threshold is not None else 0,
        "expiry": expiry,
        "location": (args.location or "").strip(),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    data.append(item)
    save_db(data)
    print(f"Added: {item['name']} ({item.get('strength','')}) {item.get('form','')} — qty={item['qty']}")

def list_items(args):
    data = load_db()
    if args.sort == "name":
        data.sort(key=lambda x: (x.get("name","").lower(), x.get("strength","").lower(), x.get("form","").lower()))
    elif args.sort == "qty":
        data.sort(key=lambda x: int(x.get("qty",0)))
    elif args.sort == "expiry":
        def exp_key(x):
            v = x.get("expiry")
            return v or "9999-12-31"
        data.sort(key=exp_key)

    if not data:
        print("No items yet. Use 'add' to add your first medicine.")
        return
    for it in data:
        print(format_item(it))

def format_item(it: Dict[str, Any]) -> str:
    parts = [it.get("name","")]
    if it.get("strength"): parts.append(f"({it['strength']})")
    if it.get("form"): parts.append(it["form"])
    core = " ".join(p for p in parts if p).strip()
    extra = []
    if it.get("pack"): extra.append(f"pack={it['pack']}")
    extra.append(f"qty={it.get('qty',0)}")
    extra.append(f"threshold={it.get('threshold',0)}")
    if it.get("expiry"): extra.append(f"expiry={it['expiry']}")
    if it.get("location"): extra.append(f"loc={it['location']}")
    return f"- {core} — " + ", ".join(extra)

def dispense(args):
    data = load_db()
    idx = find_index(data, args.name, args.strength, args.form)
    if idx is None:
        print("Item not found.", file=sys.stderr)
        sys.exit(1)
    qty = int(args.qty)
    if qty <= 0:
        print("Quantity must be positive.", file=sys.stderr); sys.exit(1)
    if data[idx]["qty"] < qty:
        print(f"Not enough stock. On hand: {data[idx]['qty']}", file=sys.stderr); sys.exit(1)
    data[idx]["qty"] -= qty
    save_db(data)
    print(f"Dispensed {qty}. New qty={data[idx]['qty']} for {data[idx]['name']}.")

def restock(args):
    data = load_db()
    idx = find_index(data, args.name, args.strength, args.form)
    if idx is None:
        print("Item not found.", file=sys.stderr)
        sys.exit(1)
    qty = int(args.qty)
    if qty <= 0:
        print("Quantity must be positive.", file=sys.stderr); sys.exit(1)
    data[idx]["qty"] += qty
    save_db(data)
    print(f"Restocked {qty}. New qty={data[idx]['qty']} for {data[idx]['name']}.")

def set_threshold(args):
    data = load_db()
    idx = find_index(data, args.name, args.strength, args.form)
    if idx is None:
        print("Item not found.", file=sys.stderr)
        sys.exit(1)
    th = int(args.threshold)
    if th < 0:
        print("Threshold cannot be negative.", file=sys.stderr); sys.exit(1)
    data[idx]["threshold"] = th
    save_db(data)
    print(f"Threshold set to {th} for {data[idx]['name']}.")

def remove_item(args):
    data = load_db()
    idx = find_index(data, args.name, args.strength, args.form)
    if idx is None:
        print("Item not found.", file=sys.stderr)
        sys.exit(1)
    item = data.pop(idx)
    save_db(data)
    print(f"Removed: {item['name']} ({item.get('strength','')}) {item.get('form','')}")

def low_stock(args):
    data = load_db()
    lows = []
    today = datetime.today().strftime("%Y-%m-%d")
    for it in data:
        qty = int(it.get("qty",0))
        th = int(it.get("threshold",0))
        exp = it.get("expiry")
        if qty <= th or (exp and exp < today):
            lows.append(it)
    if not lows:
        print("No low-stock items 🎉")
        return
    print("Low-stock or expired items:")
    for it in lows:
        print(format_item(it))

def find_item(args):
    data = load_db()
    q = args.query.strip().lower()
    results = [it for it in data if q in it.get("name","").lower()]
    if not results:
        print("No matches.")
        return
    for it in results:
        print(format_item(it))

def export_csv(args):
    data = load_db()
    path = args.csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["name","strength","form","pack","qty","threshold","expiry","location","created_at"])
        w.writeheader()
        for it in data:
            w.writerow({k: it.get(k,"") for k in w.fieldnames})
    print(f"Exported {len(data)} items to {path}")

def main():
    p = argparse.ArgumentParser(description="Pharmacy Inventory Manager (simple, JSON-backed).")
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("add", help="Add a new item")
    pa.add_argument("--name", required=True)
    pa.add_argument("--strength", default="")
    pa.add_argument("--form", default="")
    pa.add_argument("--pack", type=int, default=None, help="Units per pack (optional)")
    pa.add_argument("--qty", type=int, required=True, help="Total units on hand")
    pa.add_argument("--threshold", type=int, default=0, help="Low-stock threshold (qty ≤ threshold triggers alert)")
    pa.add_argument("--expiry", help="YYYY-MM-DD", default=None)
    pa.add_argument("--location", default="")
    pa.set_defaults(func=add_item)

    pl = sub.add_parser("list", help="List all items")
    pl.add_argument("--sort", choices=["name","qty","expiry"], default="name")
    pl.set_defaults(func=list_items)

    pd = sub.add_parser("dispense", help="Dispense (decrease qty)")
    pd.add_argument("--name", required=True)
    pd.add_argument("--strength", default=None)
    pd.add_argument("--form", default=None)
    pd.add_argument("--qty", type=int, required=True)
    pd.set_defaults(func=dispense)

    pr = sub.add_parser("restock", help="Restock (increase qty)")
    pr.add_argument("--name", required=True)
    pr.add_argument("--strength", default=None)
    pr.add_argument("--form", default=None)
    pr.add_argument("--qty", type=int, required=True)
    pr.set_defaults(func=restock)

    pt = sub.add_parser("set-threshold", help="Set low-stock threshold")
    pt.add_argument("--name", required=True)
    pt.add_argument("--strength", default=None)
    pt.add_argument("--form", default=None)
    pt.add_argument("--threshold", type=int, required=True)
    pt.set_defaults(func=set_threshold)

    prmv = sub.add_parser("remove", help="Remove an item")
    prmv.add_argument("--name", required=True)
    prmv.add_argument("--strength", default=None)
    prmv.add_argument("--form", default=None)
    prmv.set_defaults(func=remove_item)

    plow = sub.add_parser("low", help="List low-stock or expired items")
    plow.set_defaults(func=low_stock)

    pf = sub.add_parser("find", help="Search by name")
    pf.add_argument("--query", required=True)
    pf.set_defaults(func=find_item)

    pexp = sub.add_parser("export", help="Export inventory to CSV")
    pexp.add_argument("--csv", required=True, help="Path to CSV file")
    pexp.set_defaults(func=export_csv)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
