"""Reads the web app's data (site/data) and gives every agency a stable id."""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
DATA = SITE / "data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].strip("-")


def rows():
    """[(ref, id, row)] for every agency: a = on the cRc list, n = not on it."""
    app = load("agencies.json")
    out, used = [], set()
    listed = [("a%d" % i, r["name"], r) for i, r in enumerate(app["agencies"])]
    other = [("n%d" % i, r["symbol"], r) for i, r in enumerate(app["notOnCrcList"])]
    counts = {}
    for _, name, _ in listed + other:
        counts[slug(name)] = counts.get(slug(name), 0) + 1
    for ref, name, row in listed + other:
        base = slug(name) or "seal"
        if counts.get(base, 0) > 1:
            base = slug(name + " " + " ".join(re.findall(r"[A-Za-z]+", row.get("agency", ""))[:4])) or base
        key, n = base, 2
        while key in used:
            key, n = "%s-%d" % (base, n), n + 1
        used.add(key)
        out.append((ref, key, row))
    return out


def pictures(row):
    """The row's seal pictures that ship with the app, best first. (Its one .svg is a drawing; a photo follows it.)"""
    listed = [row.get("symbolImage"), row.get("referenceImage"), *(row.get("symbolImages") or []),
              row.get("torahIndexCleanedImage"), *(row.get("torahIndexImages") or []), row.get("torahIndexImage")]
    return [p for p in dict.fromkeys(listed)
            if isinstance(p, str) and not p.startswith("http") and not p.endswith(".svg") and (SITE / p).is_file()]
