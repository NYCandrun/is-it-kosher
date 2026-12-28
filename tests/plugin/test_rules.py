"""Rules that must never break, and the seals people most often confuse.

    python3 tests/plugin/test_rules.py
"""
import json
import random
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "claude-plugin/skills/is-it-kosher"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SKILL / "scripts"))
from kosherlib import answers, drinks, seals  # noqa: E402
from kosherlib.catalog import MARKS, SHAPES, Catalog  # noqa: E402

CAT = Catalog()
PHOTO = {"width": 3000, "height": 4000, "quality": "good"}
BOX = [40, 40, 50, 48]


def seal(second=None, **first):
    return {"first": first, "second": dict(first) if second is None else second, "box": BOX}


def ask(*found, **more):
    return answers.package(CAT, {"photo": PHOTO, "product": "Crackers", "seals": list(found), **more})


def settle(*found, **more):
    """Runs the steps the way Claude does, with every picture of the right agency judged the same."""
    out = ask(*found, **more)
    for _ in range(3):
        if out["next"] != "compare":
            break
        for step in out["seals"]:
            s = found[step["seal"] - 1]
            key = CAT.by_picture[step["pictures"][0]]
            s["same"] = [c for c in step["pictures"] if CAT.by_picture[c] == key]
            s["different"] = [c for c in step["pictures"] if CAT.by_picture[c] != key]
        out = ask(*found, **more)
    return out


def headline(out):
    return out["answer"]["headline"] if out["next"] == "answer" else out["next"]


OU = dict(letters="U", shape="circle")
SEALS = {
    "circled U": (OU, "✅ Recommended — Orthodox Union"),
    "circled U, kosher for Passover": (dict(letters="U", shape="circle", hebrew="כשר לפסח"), "✅ Recommended — Orthodox Union"),
    "OU, kosher for Passover": (dict(letters="OU", shape="none", hebrew="כשר לפסח"), "✅ Recommended — Orthodox Union"),
    "circled K": (dict(letters="K", shape="circle"), "✅ Recommended — OK Kosher Certification"),
    "K in a five-point star": (dict(letters="K", shape="star", star_points=5), "✅ Recommended — Star-K Kosher Certification"),
    "K with flag blocks": (dict(letters="K", shape="none", marks=["flag-blocks"]), "✅ Recommended — KOF-K Kosher Supervision"),
    "cRc in a triangle": (dict(letters="CRC", shape="triangle"), "✅ Recommended — cRc Chicago Rabbinical Council"),
    "plain K": (dict(letters="K", shape="none"), "❌ Not recommended — Plain K"),
    "K in a triangle": (dict(letters="K", shape="triangle"), "❌ Not recommended — Triangle K"),
    "K in a six-point star": (dict(letters="K", shape="star", star_points=6), "ask"),        # Gesher K, or nobody we know
    "K in a star, points not counted": (dict(letters="K", shape="star", star_points=-1), "ask"),
    "MK": (dict(letters="MK", shape="circle"), "ask"),
    "KMD": (dict(letters="KMD", shape="none"), "ask"),
    "KMD, Mexico Kosher": (dict(letters="KMD", shape="oval", name="MEXICO KOSHER"),       # Miami's says KM or KDM
                           "✅ Recommended — approved/recognized for import by the Chief Rabbinate of Israel (Aug 2026 list) (KMD)"),
    "bare Badatz": (dict(hebrew="בד״ץ"), "⚠️ Check needed"),
    "bare Chatam Sofer": (dict(hebrew="חתם סופר"), "ask"),
    "registered sign": (dict(letters="U", shape="circle", registered=True), "ask"),
    "circled K with Hebrew": (dict(letters="K", shape="circle", hebrew="הרב כהן"), "ask"),
    "copyright-like C": (dict(letters="C", shape="circle"), "⚠️ Check needed"),
}


class Known(unittest.TestCase):
    def test_seals(self):
        for name, (reading, expected) in SEALS.items():
            with self.subTest(name):
                self.assertEqual(headline(settle(seal(**reading))), expected)

    def test_steps(self):
        s = {"first": OU, "box": BOX}
        self.assertEqual(ask(s)["next"], "read-again")
        s["second"] = OU
        out = ask(s)
        self.assertEqual(out["next"], "compare")
        own = [c for c in out["seals"][0]["pictures"] if c in CAT.agencies["orthodox-union"]["pictures"]]
        s.update(same=own, different=[c for c in out["seals"][0]["pictures"] if c not in own])
        self.assertTrue(headline(ask(s)).startswith("✅"))

    def test_plain_k_only_after_the_real_seals(self):
        """United Mehadrin prints a K in an oval: hold its picture against the photo before saying "plain K"."""
        s = seal(letters="K", shape="oval")
        out = ask(s)
        self.assertEqual(out["next"], "compare")
        shown = out["seals"][0]["pictures"]
        self.assertEqual({CAT.by_picture[c] for c in shown}, {"united-mehadrin-kosher"})
        self.assertEqual(headline(ask(dict(s, same=[], different=shown))), "❌ Not recommended — Plain K")
        same = ask(dict(s, same=shown, different=[]))
        self.assertEqual(same["next"], "ask")
        self.assertEqual(CAT.by_picture[same["seals"][0]["pictures"][0]] if same["seals"] else "", "united-mehadrin-kosher")

    def test_real_seals(self):
        """Every real seal is known: never another agency's answer, and its own picture is there whenever we ask."""
        sys.path.insert(0, str(ROOT / "tests/plugin"))
        import real_seals
        for key, r in real_seals.parse():
            with self.subTest(key, **{k: r[k] for k in ("letters", "shape", "name", "hebrew")}):
                self.assertRegex(real_seals.result(key, r), "^ok |^asks, shown$")

    def test_words_are_not_the_seal(self):
        s = seal(name="Orthodox Union")
        out = ask(s)
        self.assertEqual(out["next"], "compare")
        s["different"] = out["seals"][0]["pictures"]
        self.assertEqual(headline(ask(s)), "ask")

    def test_agencies_without_a_picture(self):
        full = dict(shape="circle", name="Riga Rabbinate")
        self.assertFalse(CAT.agencies["riga-rabbinate"]["pictures"])
        self.assertRegex(headline(ask(seal(**full))), "^✅ Recommended — .*Riga Rabbinate")
        self.assertEqual(headline(ask(seal(**full), photo=dict(PHOTO, quality="poor"))), "⚠️ Check needed — Riga Rabbinate")
        self.assertFalse(headline(ask(seal(dict(shape="circle", name="Rabbinate"), **full))).startswith("✅"))

    def test_no_seal_is_never_not_kosher(self):
        self.assertEqual(ask()["next"], "search")
        out = ask(searched=True)["answer"]
        self.assertEqual(out["headline"], "❌ No hechsher found on this photo")
        self.assertIn("does not mean it is not kosher", out["say"])

    def test_contradictions(self):
        for label, passover in (("Contains milk. DAIRY. Pareve", False), ("This product is not kosher", False), ("חלבי ובשרי", False),
                                ("Not for Passover", True), ("לאוכלי קטניות", False)):
            with self.subTest(label):
                self.assertTrue(headline(settle(seal(**OU), label=label, passover=passover)).startswith("⚠️ Check needed"))

    def test_the_outline_must_be_the_real_one(self):
        for letters, right, wrong in (("COR", "oval", ("heart", "triangle", "star", "scroll")), ("KSA", "box", ("heart", "triangle")),
                                      ("OU", "circle", ("triangle", "heart")), ("KF", "hexagon", ("star", "triangle"))):
            self.assertTrue(settle(seal(letters=letters, shape=right))["next"] == "answer", letters)
            for shape in wrong:
                points = {"star_points": 5} if shape == "star" else {}
                self.assertEqual(settle(seal(letters=letters, shape=shape, **points))["next"], "ask", (letters, shape))

    def test_a_picked_picture_says_what_the_lists_say(self):
        for key, a in CAT.agencies.items():
            for code in a["pictures"][:1]:
                out = ask(dict(seal(letters="", shape="other"), picked=code))["answer"]
                green = out["headline"].startswith("✅ Recommended")
                self.assertEqual(green, a["status"] == "recommended", key)
                self.assertFalse(green and "no ruling on record" in out["say"] + out["why"], key)

    def test_what_real_packages_print(self):
        cor = settle(seal(letters="COR", shape="oval", name="112", hebrew="כשר"))         # a plant number is no reason to ask
        self.assertEqual(headline(cor), "✅ Recommended — Kashruth Council of Canada COR")
        dairy = settle(seal(letters="K", shape="circle", beside="D"))
        self.assertEqual((headline(dairy), dairy["answer"]["on_the_label"]), ("✅ Recommended — OK Kosher Certification", "D"))
        tiny = settle(dict(seal(**OU), box=[50, 50, 50.5, 50.5]))
        self.assertEqual(headline(tiny), "⚠️ Check needed")
        self.assertIn("too small", tiny["answer"]["why"])
        weak = settle(seal(letters="K", shape="triangle"))["answer"]                      # on an import list, and not recommended
        self.assertTrue(weak["headline"].startswith("❌ Not recommended — Triangle K"))
        self.assertNotIn("source", weak)
        self.assertIn("Chief Rabbinate import list", weak["also_on"])

    def test_ou_kitniyot(self):
        label = "OU Kitniyot: Acceptable for those who consume kitniyot on Passover"
        self.assertEqual(headline(settle(seal(**OU), label=label, passover=True)), "⚠️ Check needed — kitniyot wording on the label")
        self.assertEqual(headline(settle(seal(**OU), label=label)), "✅ Recommended — Orthodox Union")
        out = settle(seal(**OU), label="OU-P Kosher for Passover", passover=True)
        self.assertEqual(headline(out), "✅ Recommended — Orthodox Union")
        self.assertIn("Kosher for Passover wording read on the label", out["answer"]["passover"])

    def test_scope(self):
        within = "✅ Recommended"
        for key, product, expected in (("rabbanut-tzfat", "Cookies", "⚠️"), ("rabbanut-tzfat", "Cookies מהדרין", within)):
            a = CAT.agencies[key]
            self.assertEqual(a["status"], "limited")
            words = answers.words_for(CAT, key, "recommended" if seals.covers(a, product, "") else "limited")
            self.assertTrue(words["head"].startswith(expected), words["head"])

    def test_two_seals(self):
        out = settle(seal(**OU), seal(letters="K", shape="triangle"))
        self.assertTrue(headline(out).startswith("✅"))
        self.assertIn("Triangle K (not recommended)", out["answer"]["say"])

    def test_no_symbol_needed(self):
        need = dict(needs_symbol="usually-not", searched=True)
        self.assertEqual(headline(ask(product="Table salt", **need)), "ℹ️ Usually no hechsher needed")
        for product, more in (("Grape juice", {}), ("Raw chicken breast", {}), ("Table salt", {"passover": True}),
                              ("Table salt", {"label": "Product of Israel"}), ("Table salt", {"label": "Certified Kosher"})):
            with self.subTest(product=product, **more):
                self.assertNotIn("Usually", headline(ask(product=product, **{**need, **more})))

    def test_every_agency_answers_as_in_the_app(self):
        starts = {"recommended": "✅ Recommended", "not-recommended": "❌ Not recommended", "conflicting": "❌ Not recommended",
                  "one-product": "⚠️ Check needed", "limited": "⚠️ Check needed", "no-ruling": "⚠️ Check needed"}
        for key, a in CAT.agencies.items():
            self.assertTrue(answers.words_for(CAT, key, a["status"])["head"].startswith(starts[a["status"]]), key)

    def test_dated_lists_run_out(self):
        for name in ("alcohol", "slurpee"):
            for day, some in (("2026-12-31", True), ("2027-01-01", False)):
                kinds = {drinks.verdict_for(e, {"today": day})["kind"] for e in drinks.expand(CAT.load(name))}
                self.assertEqual("recommended" in kinds, some, (name, day, kinds))


class NeverBreak(unittest.TestCase):
    def reading(self, rnd):
        rows = self.rows
        shape = rnd.choice(["circle", "circle", "triangle", "none", "star", "oval", rnd.choice(list(SHAPES))])
        r = {"letters": rnd.choice(["U", "K", "OU", "CRC", "MK", "COR", "", rnd.choice(self.codes)]), "shape": shape,
             "star_points": rnd.choice([5, 6, -1]) if shape == "star" else 0,
             "marks": rnd.sample(MARKS, 1) if rnd.random() < .2 else []}
        if rnd.random() < .3:
            r["name"] = rnd.choice(rnd.choice(rows)["names"] or ["x"])
        if rnd.random() < .1:
            r["hebrew"] = rnd.choice(["בד״ץ", "העדה החרדית", "כשר לפסח", "חתם סופר"])
        if rnd.random() < .1:
            r["beside"] = rnd.choice(["D", "P", "Pareve", "Dairy", "Meat"])
        return r

    def package(self, rnd):
        found = []
        for _ in range(rnd.choice([1, 1, 1, 2, 3])):
            first = self.reading(rnd)
            s = {"first": first, "second": dict(first) if rnd.random() < .8 else self.reading(rnd) if rnd.random() < .7 else None,
                 "box": rnd.choice([BOX, BOX, [40, 40, 41, 41], None, [90, 0, 10, 5], "x"])}
            ids = seals.identify(CAT, seals.clean(first))["ids"][:1]
            own = [c for k in ids for c in CAT.agencies[k]["pictures"]]
            near = [c for k in ids for c in seals.look_beside(CAT, k, seals.clean(first))[1]]
            s["same"] = own if rnd.random() < .8 else rnd.sample(self.pictures, 2)
            s["different"] = near if rnd.random() < .85 else near[1:]
            if rnd.random() < .05:
                s["picked"] = rnd.choice(own + ["none"])
            found.append(s)
        return {"photo": rnd.choice([PHOTO, PHOTO, {"width": 300, "height": 300, "quality": "good"}, {}, None]), "seals": found,
                "product": rnd.choice(["Cookies", "Bagged romaine lettuce", "Date spread", "Wine", "ממרח תמרים"]),
                "label": rnd.choice(["", "", "", "Pareve", "Dairy", "Not kosher", "Contains kitniyot", "Not for Passover", "Meat Dairy"]),
                "passover": rnd.random() < .2, "needs_symbol": rnd.choice(["yes", "usually-not", "not-food", ""])}

    def test_random_packages(self):
        with ProcessPoolExecutor(4) as pool:
            green = sum(pool.map(random_packages, range(4)))
        self.assertGreater(green, 400)          # the test must reach the answer it guards

    def random_packages(self, seed):
        self.codes, self.rows = list(CAT.lookalikes), list(CAT.agencies.values())
        self.pictures = list(CAT.by_picture)
        rnd, green = random.Random(seed), 0
        for _ in range(5000):
            p = self.package(rnd)
            out = answers.package(CAT, p)
            json.dumps(out)
            if not headline(out).startswith("✅"):
                continue
            green += 1
            text = " ".join([p["product"], p["label"]] + [str(v) for s in p["seals"] for v in s["first"].values()])
            self.assertNotRegex(p["label"], "Not kosher|kitniyot|Meat Dairy")
            self.assertFalse(p["passover"] and p["label"] == "Not for Passover")
            good = 0
            for s in p["seals"]:
                if s.get("picked"):             # the person chose a picture, or said that none matches
                    good += s["picked"] != "none" and CAT.agencies[CAT.by_picture[s["picked"]]]["status"] in ("recommended", "limited")
                    continue
                if not s["second"]:
                    self.fail("answered from one reading")
                a, b = (seals.identify(CAT, seals.clean(s[k])) for k in ("first", "second"))
                if not (a["sure"] and b["sure"] and a["ids"] == b["ids"]):
                    continue
                agency = CAT.agencies[a["ids"][0]]
                spelled = not agency["pictures"] and a.get("spelled") and b.get("spelled")
                matched = spelled or set(s["same"]) & set(agency["pictures"]) and not set(s["same"]) - set(agency["pictures"])
                big = s["box"] == BOX and p["photo"] == PHOTO
                fits = agency["status"] in ("recommended", "limited") and seals.covers(agency, text, "")
                good += bool(matched and big and fits)
            self.assertGreater(good, 0, json.dumps([out['answer'], p], ensure_ascii=False))
        return green

    def test_nonsense_is_refused(self):
        rnd = random.Random(4)
        junk = [None, 0, -1, "", "x", [], {}, [None], {"a": 1}, True, "✅ Recommended", "U" * 5000, [[[]]], 1e308]
        for _ in range(4000):
            s = {k: rnd.choice(junk) for k in ("first", "second", "box", "same", "different", "picked")}
            if rnd.random() < .5:
                s["first"] = {k: rnd.choice(junk) for k in ("letters", "shape", "marks", "star_points", "name", "hebrew", "beside")}
                s["second"] = {k: rnd.choice(junk) for k in ("letters", "shape", "marks", "star_points", "name", "hebrew", "beside")}
            p = {k: rnd.choice(junk) for k in ("photo", "product", "label", "passover", "needs_symbol", "searched", "view")}
            p["seals"] = rnd.choice([[s], [s, s], rnd.choice(junk)])
            out = answers.package(CAT, p)
            self.assertFalse(headline(out).startswith("✅"), json.dumps(p))


def random_packages(seed):
    return NeverBreak().random_packages(seed)


if __name__ == "__main__":
    unittest.main(verbosity=1)
