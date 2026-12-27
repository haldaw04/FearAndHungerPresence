"""Audit RPG Maker enemy records against the local portrait mapping."""
import argparse
import json
from collections import Counter
from pathlib import Path

from enemy_assets import enemy_asset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("enemies", type=Path, help="Path to www/data/Enemies.json")
    parser.add_argument("--keys", type=Path, help="Optional JSON array of uploaded Discord asset keys")
    args = parser.parse_args()
    records = json.loads(args.enemies.read_text(encoding="utf-8"))
    available = set(json.loads(args.keys.read_text(encoding="utf-8"))) if args.keys else None
    counts = Counter()
    missing = []
    for index, record in enumerate(records):
        if not record or not record.get("name"):
            continue
        name = record["name"].split(" [", 1)[0].strip()
        key = enemy_asset(name, [record.get("battlerName", "")])
        if not key:
            missing.append((index, name, record.get("battlerName", "")))
        else:
            counts[key] += 1
    print("Named records:", sum(counts.values()) + len(missing))
    print("Mapped records:", sum(counts.values()))
    print("Unmapped records:", len(missing))
    for row in missing:
        print("Unmapped:", *row)
    print("Required keys:", ", ".join(sorted(counts)))
    if available is None:
        print("Discord uploads: not checked (provide --keys to compare).")
    else:
        absent = sorted(set(counts) - available)
        print("Missing uploaded keys:", ", ".join(absent) or "none")
        if absent:
            return 1
    return bool(missing)


if __name__ == "__main__":
    raise SystemExit(main())
