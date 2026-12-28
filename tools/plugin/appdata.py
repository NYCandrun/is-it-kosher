"""Reads the web app's data (site/data) and gives every agency a stable id.

    python3 appdata.py     prints agencies.json with list-additions.json and list-corrections.json applied (the app runner serves this)
"""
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


def agencies():
    """agencies.json, plus what list-additions.json adds, less the mistaken marks that list-corrections.json names."""
    app = load("agencies.json")
    more = json.loads((Path(__file__).resolve().parent / "list-additions.json").read_text("utf-8"))
    table = {"a": app["agencies"], "n": app["notOnCrcList"]}
    for entry in more["marks"]:
        for ref, (name, _) in entry["rows"].items():
            row = table[ref[0]][int(ref[1:])]
            approval = entry.get("approval")
            if (row.get("name") or row["symbol"]) != name:
                raise SystemExit("list-additions.json: %s is not %s" % (ref, name))
            if any(k in row for k in entry.get("set", {})) or approval and any(
                    a["source"] == approval["source"] for a in row.get("sourceApprovals") or []):
                raise SystemExit("list-additions.json: the app already marks %s for %s" % (name, entry["list"]))
            row.update(entry.get("set", {}))
            if approval:
                row["sourceApprovals"] = (row.get("sourceApprovals") or []) + [approval]
    for entry in json.loads((Path(__file__).resolve().parent / "list-corrections.json").read_text("utf-8"))["marks"]:
        for ref, (name, _) in entry["rows"].items():
            row = table[ref[0]][int(ref[1:])]
            wrong = [a for a in row.get("sourceApprovals") or [] if a["source"] == entry.get("source")]
            if (row.get("name") or row["symbol"]) != name or not (wrong or row.get(entry.get("mark")) is True):
                raise SystemExit("list-corrections.json: %s is not %s, or has no such mark" % (ref, name))
            if wrong:
                row["sourceApprovals"] = [a for a in row["sourceApprovals"] if a not in wrong]
                continue
            for k in (entry["mark"], entry["mark"] + "Note", entry["mark"] + "Source"):
                row.pop(k, None)
    app["notOnCrcList"] += more["new"]
    return app


def rows():
    """[(ref, id, row)] for every agency: a = on the cRc list, n = not on it."""
    app = agencies()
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


if __name__ == "__main__":
    print(json.dumps(agencies(), ensure_ascii=False))
