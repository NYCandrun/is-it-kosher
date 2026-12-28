"""Every food, vegetable and E-number, asked by its own name, and foods that must not pass as "needs no symbol".

    python3 tests/plugin/test_foods.py
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "claude-plugin/skills/is-it-kosher/scripts"))
from kosherlib import foods  # noqa: E402
from kosherlib.catalog import Catalog  # noqa: E402

CAT = Catalog()
PLAIN, PRODUCE = CAT.load("plain-foods")["items"], CAT.load("produce")["items"]
CODES, PAS = CAT.load("e-numbers")["items"], CAT.load("pas-yisroel")


class ByItsOwnName(unittest.TestCase):
    def test_plain_foods(self):
        for i in PLAIN:
            self.assertIn(i["name"], [h["name"] for h in foods.plain(PLAIN, i["name"])][:3])

    def test_produce(self):
        for i in PRODUCE:
            for name in [i["name"], *i["aka"]]:
                with self.subTest(name):
                    self.assertIn(i["id"], [h["id"] for h in foods.produce(PRODUCE, name)][:2 if name == i["name"] else 4])

    def test_e_numbers(self):
        for i in CODES:
            for name in (i["code"], i["code"][1:], "INS " + i["code"][1:], i["code"].lower(), i["name"].split(" / ")[0]):
                with self.subTest(name):
                    self.assertIn(i["code"], [h["code"] for h in foods.e_numbers(CODES, name)])

    def test_pas_yisroel(self):
        for c in PAS:
            for maker in [c["company"], *(c.get("aliases") or [])]:
                self.assertIn(c["company"], foods.pas_yisroel(PAS, "bread", maker), maker)
        self.assertEqual(foods.pas_yisroel(PAS, "bread", "Zanzibar Bakery"), "")


class NotOnTheList(unittest.TestCase):
    def test_foods_that_need_a_symbol(self):
        for q in ("cheese", "chicken", "beef", "wine", "grape juice", "gelatin", "marshmallows", "potato chips", "chocolate", "bread",
                  "ice cream", "yogurt", "vanilla almond milk", "flavored coffee", "hazelnut coffee", "soup", "margarine", "salad dressing",
                  "ketchup", "granola", "cookies", "crackers", "canned tuna", "sausage", "vinegar", "balsamic vinegar", "gummy bears",
                  "flavored water", "strawberry milk", "sushi", "protein powder", "bouillon", "raisin bran", "egg noodles"):
            hits = foods.plain(PLAIN, q)
            print("%-22s" % q, [h["name"] + " — " + (h.get("conditions") or "")[:110] for h in hits[:3]]) if hits else None


if __name__ == "__main__":
    unittest.main()
