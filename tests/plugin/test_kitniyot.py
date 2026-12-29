"""Who may eat a product on Passover, as the label says it.

    python3 tests/plugin/test_kitniyot.py
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "claude-plugin/skills/is-it-kosher/scripts"), str(ROOT / "tests/plugin")]
from kosherlib import dates, kitniyot  # noqa: E402
from test_answers import ask  # noqa: E402

rows = lambda text: [x.strip() for x in text.replace("\n", "|").split("|") if x.strip()]

FOR = rows("""כשר לפסח קטניות|כשר לפסח לאוכלי קטניות|כשר לפסח. מכיל קטניות|קטניות. כשר לפסח תשפ״ז|Kosher for Passover - Kitniyot|Kosher for Passover for kitniyot eaters|Kosher for Passover. Contains kitniyos
כשר לפסח לאוכלי קטניות ולפתית|כשר לפסח קטניות פרווה|כשר לפסח פרווה. קטניות|כשר לפסח לאוכלי קטניות בלבד|כשר לפסח רק לאוכלי קטניות|כשר לפסח פרווה, לאוכלי קטניות|לכל ימות השנה כולל פסח לאוכלי קיטניות|כשר לפסח חלבי קטניות
Casher Le Pessach kitniot|Casher pour Pessa'h, pour les consommateurs de kitniot|CACHER POUR PESSAH. Mechil Kitniyot|KOSHER FOR PASSOVER PARVE – Lehorley Kitniot|Kosher for Passover le'ochlei kitniyos|Kosher para Pesaj para quienes comen kitniot
Kosher for Passover for those who eat kitniyot|Kosher for Passover for those who consume legumes|OU Kitniyot|O.U. Kitniyot|OU-Kitniyot Dairy|OU Kitniyot: Acceptable for those who consume kitniyot on Passover|Kosher for Passover, contains kitniyot|Kosher for Passover (kitniyot)
Kosher for Passover. Not for those who do not eat kitniyot|Kosher for Passover. Those who do not eat kitniyot should not use this product|כשר לפסח לאוכלי קטניות. יש לברור את הקטניות|כשר לפסח לספרדים האוכלים קטניות|כשר לפסח לאוכלי שמן קטניות|כשר לפסח מכיל חשש קטניות
כשר לפסח ללא חשש קטניות. כשר לפסח תשפ״ג לאוכלי קטניות""")
CANOLA = rows("כשר לפסח לאוכלי לפתית|כשר לפסח מכיל לפתית, פרווה|כשר לפסח לאוכלי קנולה|כשר לפסח לאוכלי שמן קנולה")
NONE = rows("""כשר לפסח ללא קטניות|כשר לפסח ללא חשש קטניות|כשר לפסח ללא כל חשש קטניות|נקי מקטניות|נקי מחשש קטניות|ללא תערובת קטניות|ללא שמן קטניות|ללא קמח קטניות|ללא רכיבי קטניות|בלי חשש של קטניות|לא מכיל קטניות|אינו מכיל קטניות|אין בו קטניות|ללא שרויה וללא קטניות
ללא שרויה וקטניות|גם לנמנעים מאכילת קטניות|ללא חשש kitniyot|כשר לפסח ללא kitniyot|Kosher for Passover without קטניות|Kosher for Passover no קטניות|Cacher pour Pessah sans kitniyot|Cacher pour Pessah, ne contient pas de kitniyot|Cacher pour Pessah sans kitniot ni chrouya
Cacher pour Pessah pour ceux qui ne consomment pas de kitniyot|Kosher lePesaj sin kitniot|Kosher lePesaj libre de kitniot|Kosher for Passover. No kitniyot|Kosher for Passover, kitniyot free|Kosher for Passover. No corn, soy or kitniyot|Free from all kitniyot|contains no kitniyot|non-kitniyot
Does not contain any legumes or kitniyot|Zero kitniyot|Kosher for Passover, kitniyot: none|Kosher for Passover also for those who refrain from kitniyot|No chametz or kitniyot|No gebrokts or kitniyos|For those who do not eat kitniyot""")
UNSAID = rows("""כשר לפסח|כשר לפסח. מכיל סויה|מארז קטניות|תבשיל קטניות|לא מתאים לאוכלי קטניות|Not acceptable for those who eat kitniyot on Passover|Unsuitable for those who eat kitniyot on Passover|May not be used by those who eat kitniyot on Passover|Not OU Kitniyot
If you eat kitniyot on Passover, consult your rabbi|Many Sephardim eat kitniyot on Passover|During Passover, kitniyot are not eaten by Ashkenazim|Only when bearing the OU Kitniyot symbol|Look for the OU Kitniyot symbol|OU Kitniyot only when marked|Our hummus is also available with OU Kitniyot certification
Kosher for Passover for those who eat kitniyot only when marked P""")

OU, TRIANGLE, HAIFA = {"letters": "U", "shape": "circle"}, {"letters": "K", "shape": "triangle"}, {"shape": "oval", "hebrew": "הרבנות חיפה"}
EDA = {"shape": "other", "hebrew": 'בהשגחת הבד"ץ ירושלים העדה החרדית'}
YES = " — kosher for Passover for those who eat kitniyot"
TODAY = "2026-12-29"


def answer(*seals, **given):
    return ask(*seals, **{"passover": True, "today": TODAY, **given})


class Wording(unittest.TestCase):
    def test_who_may_eat_it(self):
        for texts, want in ((FOR, "kitniyot"), (CANOLA, "canola"), (NONE, "none"), (UNSAID, "")):
            for text in texts:
                with self.subTest(text):
                    self.assertEqual(kitniyot.who_eats(text), want)

    def test_a_condition_after_the_words(self):
        for text, yes in (("כשר לפסח לאוכלי קטניות", True), ("כשר לפסח רק לאוכלי קטניות", True), ("OU Kitniyot: Acceptable for those who consume kitniyot on Passover", True), ("כשר לפסח ללא קטניות", True),
                          ("Kosher for Passover for those who eat kitniyot only when marked P", False), ("כשר לפסח לאוכלי קטניות רק עם מדבקה", False),
                          ("Kosher for Passover for those who eat kitniyot certification pending", False), ("Not acceptable for those who eat kitniyot on Passover", False)):
            with self.subTest(text):
                self.assertEqual(kitniyot.passover_said(text), {"not": False, "yes": yes})

    def test_the_year_after_the_words(self):
        for text, over in (('כשר לפסח לאוכלי קטניות תשפ"ו', True), ("כשר לפסח לאוכלי קטניות בלבד תשפ״ו", True), ('כשר לפסח לאוכלי קטניות לשנת תשפ"ו', True), ("תשפ״ו - כשר לפסח לאוכלי קטניות", True),
                           ("Kosher for Passover for those who eat kitniyot 2026", True), ("Kosher for Passover - Kitniyot 5786", True), ("OU Kitniyot 2026", True), ('כשר לפסח לאוכלי קטניות תשפ"ז', False),
                           ("בציר תשפ״ה כשר לפסח", False)):
            with self.subTest(text):
                self.assertEqual(bool(dates.past_passover(text + " . " + kitniyot.without(text), TODAY)), over)
                self.assertEqual(answer(OU, label=text)["headline"].endswith(YES), "קטניות" in text and not over)

    def test_long_text(self):
        for bit in ("no ", "kitniyot ", "for those who eat ", "ללא חשש ", "corn, ", "לאוכלי ", "a"):
            kitniyot.passover_said((bit * 2500)[:5000] + " kitniyot"), kitniyot.who_eats((bit * 2500)[:5000] + " kitniyot")


class Answers(unittest.TestCase):
    def test_two_hechsherim_that_disagree_about_passover(self):
        """That one of them does not cover Passover takes nothing from what the label says of kitniyot."""
        out = answer(OU, label="כשר לפסח ללא חשש קטניות. השגחת הבד״ץ לא כולל פסח")
        self.assertIn("For Passover, rely only on the hechsher that covers it — the label says it has no kitniyot.", out["passover"])

    def test_the_ou_kitniyot_symbol(self):
        for more in ({"status_words": "Kitniyot"}, {"beside": "Kitniyot"}, {"status_words": "OU Kitniyot"}, {"beside": "P", "status_words": "Kitniyot"}):
            with self.subTest(more):
                self.assertEqual(answer(dict(OU, **more))["headline"], "✅ Recommended — Orthodox Union" + YES)
        self.assertNotIn(YES, answer(OU, label="Look for the OU Kitniyot symbol")["headline"])
        self.assertNotIn(YES, answer(dict(TRIANGLE, status_words="Kitniyot"))["headline"])

    def test_whose_passover_wording_it_is(self):
        for more, whose in ((dict(status_words="כשר לפסח לאוכלי קטניות"), "for those who eat kitniyot"), (dict(status_words="Kosher for Passover"), "(kitniyot not known)")):
            out = answer(OU, dict(TRIANGLE, **more), label=more["status_words"])
            self.assertEqual(out["headline"], "✅ Recommended — Orthodox Union")
            self.assertIn(whose, out["passover"])
            self.assertTrue(out["passover"].endswith("That wording stands with Triangle K, not with Orthodox Union."))
        words = "כשר לפסח לאוכלי קטניות בהשגחת הרבנות חיפה"
        for given in ({"in_words": [words]}, {"label": words}):
            out = answer(OU, **given)
            self.assertEqual(out["headline"], "✅ Recommended — Orthodox Union")
            self.assertTrue(out["passover"].endswith("That wording stands with the supervision that the package names in words, not with Orthodox Union."))
        out = answer(OU, dict(TRIANGLE, status_words="כשר לפסח"), label="Kosher for Passover for those who eat kitniyot")        # the label says it of the product
        self.assertEqual(out["headline"], "✅ Recommended — Orthodox Union" + YES)
        self.assertNotIn("stands with", out["passover"])

    def test_a_year_of_its_own(self):
        out = answer(dict(OU, status_words='כשר לפסח תשפ"ו'), dict(EDA, status_words='כשר לפסח תשפ"ז לאוכלי קטניות'))
        self.assertEqual(out["headline"], "✅ Recommended — Beth Din Zedek of Eda HaCharedith of Jerusalem" + YES)
        out = answer(dict(OU, status_words="כשר לפסח קטניות"), label="ייצור מיוחד כשר לפסח תשפ״ו. קטניות")
        self.assertEqual(out["headline"], "✅ Recommended — Orthodox Union")
        self.assertIn("a Passover that is over, תשפ״ו (spring 2026)", out["passover"])
        self.assertIn("a Passover that is over, תשפ״ו (spring 2026)", answer(OU, label="כשר לפסח תשפ״ו לאוכלי קטניות", passover=False)["say"])


if __name__ == "__main__":
    unittest.main()
