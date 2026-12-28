"""Every drink row, asked by its own name, against what the list itself says about it. The app plays no part here.

    python3 tests/plugin/test_drinks.py
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "claude-plugin/skills/is-it-kosher/scripts"))
import kosher  # noqa: E402
from kosherlib import drinks  # noqa: E402
from kosherlib.catalog import Catalog  # noqa: E402

CAT = Catalog()
TODAY = "2026-12-28"                # inside every list's dates
ODD = "Zanzibar Wobble"


def plain(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def rows(files):
    return [e for f in files for e in drinks.expand(CAT.load(f))]


def key(e):
    return plain(e.get("brand")), plain(e.get("version") or e.get("flavor"))


def says_yes(e):
    """The row alone, read plainly: does the list approve this drink, and does it want a symbol on it?"""
    rec = str(e.get("recommendation") or "").strip().lower()
    return rec in ("recommended", "acceptable (not certified)", "certified"), bool(e.get("symbolRequired"))


class Rows(unittest.TestCase):
    def go(self, files):
        every, same = rows(files), {}
        for e in every:
            same.setdefault(key(e), []).append(e)
        self.assertGreater(len(every), 300)
        lost, over, under = [], [], []
        for k, group in same.items():
            first = group[0]
            brand, version = first.get("brand") or "", first.get("version") or first.get("flavor") or ""
            for seen in {"", *(str(e.get("hashgacha") or "") for e in group)}:
                out = drinks.match(every, {"brand": brand, "version": version, "symbolSeen": seen, "today": TODAY})
                green = out["headline"].lower().startswith(("recommended", "acceptable"))
                said = {id(m["entry"]) for m in out.get("matches", [])}
                line = (brand, version, seen, out["headline"], [(e.get("recommendation"), e.get("hashgacha"), e.get("note")) for e in group][:3])
                if not said & {id(e) for e in group}:
                    lost.append(line)
                if green and not all(says_yes(e)[0] and (seen or not says_yes(e)[1]) for e in group):
                    over.append(line)
                if not green and all(says_yes(e) == (True, False) and not e.get("conditional") and not e.get("note") for e in group):
                    under.append(line)
        return every, lost, over, under

    def check(self, files):
        every, lost, over, under = self.go(files)
        for name, bad in (("not found by its own name", lost), ("a yes that the list does not give", over), ("a yes held back", under)):
            with self.subTest(name):
                self.assertEqual(len(bad), 0, "\n".join(map(str, bad[:25])))

    def test_alcohol(self):
        self.check(kosher.LIQUOR)

    def test_slurpee(self):
        self.check(kosher.SLURPEE)

    def test_a_version_nobody_lists(self):
        """A flavor that is on no list gets no yes, unless the list approves the whole brand."""
        for files in (kosher.LIQUOR, kosher.SLURPEE):
            every, whole = rows(files), set()
            for e in every:
                if not key(e)[1] or re.search(r"\b(all|any|assorted)\b", str(e.get("version") or e.get("flavor")), re.I):
                    whole.add(plain(e.get("brand")))
            bad = []
            for brand in {e.get("brand") for e in every if plain(e.get("brand")) not in whole}:
                out = drinks.match(every, {"brand": brand, "version": ODD, "today": TODAY})
                if out["headline"].lower().startswith(("recommended", "acceptable")):
                    bad.append((brand, out["headline"], [m["entry"].get("version") for m in out["matches"]][:3]))
            self.assertEqual(len(bad), 0, "\n".join(map(str, bad[:25])))


if __name__ == "__main__":
    unittest.main()
